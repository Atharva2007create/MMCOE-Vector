import ipaddress
import re
import socket
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qsl, unquote, urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

AGENT = "MMCOEVector"
PRIVATE = re.compile(
    r"(?:^|[/_.?=&\s-])(?:login|logout|signin|registeraccount|erp|captcha|scorecard|"
    r"candidateprofile|applicationstatus|studentlist|allotmentlist|meritlist)(?:$|[/_.?=&\s-])",
    re.I,
)
CANDIDATES = re.compile(
    r"\b(?:EN|DSE|ME|MB|MBA|MC|MCA)[23]\d{7}\b|"
    r"CAP application (?:number|no\.)\s*[:|]|"
    r"(?:candidate name|student name|name of (?:the )?candidate)\s*(?:[:|]|\s{2,})|"
    r"application id\s*(?:[:|]|\d)|"
    r"(?:jee|cet) roll number\s*(?:[:|]|\d)|(?:aadhaar|bank account)(?: number)?\s*:\s*\d",
    re.I,
)


class CollectionError(Exception):
    def __init__(self, reason, status=None):
        super().__init__(reason)
        self.status = status


def canonical(url):
    try:
        p = urlsplit(url.strip())
        path = unquote(p.path, errors="strict")
        if (
            p.scheme != "https"
            or not p.hostname
            or p.username
            or p.password
            or p.port not in (None, 443)
            or "%" in path
            or "\\" in path
            or any(part in {".", ".."} for part in path.split("/"))
            or any(ord(c) < 32 for c in url + path)
            or len(url) > 2048
        ):
            return None
        if any(
            re.search(r"token|password|session|oauth|signature|^sig$|^code$", k, re.I)
            for k, _ in parse_qsl(p.query)
        ):
            return None
        return p._replace(netloc=p.hostname.lower(), path=p.path or "/", fragment="").geturl()
    except (ValueError, UnicodeError):
        return None


def in_scope(url, scopes):
    if not url:
        return False
    p = urlsplit(url)
    return any(
        p.hostname == scope["host"]
        and (
            p.path in scope.get("paths", [])
            or any(p.path.startswith(prefix) for prefix in scope.get("prefixes", []))
        )
        for scope in scopes
    )


def verify_public_host(host):
    ips = {info[4][0] for info in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    if not ips or not all(ipaddress.ip_address(ip).is_global for ip in ips):
        raise CollectionError("non-public address rejected")


class Fetcher:
    def __init__(self, client, scopes, *, delay, timeout, max_bytes, retries, budget):
        self.client = client
        self.scopes = scopes
        self.delay = delay
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.retries = retries
        self.remaining = budget
        self.next_request = {}
        self.robots = {}

    def request(self, url, cap):
        host = urlsplit(url).hostname
        for attempt in range(self.retries + 1):
            if self.remaining <= 0:
                raise CollectionError("request budget exhausted")
            time.sleep(max(0, self.next_request.get(host, 0) - time.monotonic()))
            self.remaining -= 1
            try:
                verify_public_host(host)
                self.client.cookies.clear()
                with self.client.stream("GET", url, timeout=self.timeout) as response:
                    if response.status_code in {429, 503} and "retry-after" in response.headers:
                        wait = response.headers["retry-after"]
                        try:
                            seconds = float(wait)
                        except ValueError:
                            try:
                                seconds = (
                                    parsedate_to_datetime(wait) - datetime.now(UTC)
                                ).total_seconds()
                            except (ValueError, TypeError, OverflowError):
                                seconds = 61
                        if seconds > 30 or attempt == self.retries:
                            raise CollectionError(
                                "retry-after: defer to a later run", response.status_code
                            )
                        time.sleep(max(0, seconds))
                        continue
                    if response.status_code in {429, 500, 502, 503, 504} and attempt < self.retries:
                        time.sleep(2**attempt)
                        continue
                    body = bytearray()
                    deadline = time.monotonic() + max(30, self.timeout * 3)
                    if response.status_code == 200:
                        for chunk in response.iter_bytes(65536):
                            if len(body) + len(chunk) > cap or time.monotonic() > deadline:
                                raise CollectionError(
                                    "response exceeds size or duration limit", 200
                                )
                            body.extend(chunk)
                    return response.status_code, response.headers, bytes(body)
            except (httpx.TimeoutException, httpx.NetworkError, socket.gaierror) as exc:
                if attempt == self.retries:
                    raise CollectionError(type(exc).__name__) from None
                time.sleep(2**attempt)
            finally:
                self.next_request[host] = time.monotonic() + self.delay
        raise CollectionError("request exhausted")

    def check_robots(self, url):
        host = urlsplit(url).hostname
        if host not in self.robots:
            endpoint = "https://" + host + "/robots.txt"
            status, headers, body = self.request(endpoint, 512_000)
            # The dedicated CAP Blob endpoint has no root web site. Azure's
            # structural 400 on /robots.txt is distinct from an access denial.
            exact_cap_blob = (
                host == "cappublicdocs2026.blob.core.windows.net"
                and status == 400
                and headers.get("server", "").startswith("Blob Service")
                and all(not s.get("prefixes") for s in self.scopes if s["host"] == host)
            )
            if (status not in {200, 404, 410} and not exact_cap_blob) or (
                status == 200 and "html" in headers.get("content-type", "").lower()
            ):
                self.robots[host] = None
                raise CollectionError("robots unavailable or denied", status)
            parser = RobotFileParser(endpoint)
            parser.parse(body.decode("utf-8-sig", errors="replace").splitlines())
            self.robots[host] = parser
        parser = self.robots[host]
        if parser is None or not parser.can_fetch(AGENT, url):
            raise CollectionError("robots disallow or unavailable")
        rate = parser.request_rate(AGENT)
        pacing = max(
            parser.crawl_delay(AGENT) or 0,
            rate.seconds / rate.requests if rate and rate.requests else 0,
        )
        if pacing > 30:
            raise CollectionError("robots pacing exceeds unattended run limit")
        self.next_request[host] = (
            max(
                self.next_request.get(host, 0),
                self.next_request.get(host, 0) + max(0, pacing - self.delay),
            )
            if host in self.next_request
            else 0
        )

    def fetch(self, url):
        visited = set()
        for _ in range(6):
            if not in_scope(url, self.scopes) or PRIVATE.search(unquote(url)):
                raise CollectionError("redirect or resource outside approved public scope")
            if url in visited:
                raise CollectionError("redirect loop")
            visited.add(url)
            self.check_robots(url)
            status, headers, body = self.request(url, self.max_bytes)
            if status in {301, 302, 303, 307, 308}:
                url = canonical(urljoin(url, headers.get("location", "")))
                continue
            if status != 200:
                raise CollectionError("HTTP response unavailable", status)
            return url, headers, body
        raise CollectionError("redirect limit exceeded")
