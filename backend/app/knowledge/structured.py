"""Import exact records from recognised layouts and verified Phase 1 reviews."""

import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from urllib.parse import parse_qs, urlsplit

from app.ingestion.__main__ import DATA, ROOT, configs, digest, read_json
from app.ingestion.access import in_scope
from app.ingestion.extract import PLACEMENT_REPORT

from .common import stable_id
from .corpus import academic_year, add_evidence, cells, surfaces

PROGRAMMES = {"ENGG": "B.Tech", "ME": "M.Tech", "MBA": "MBA"}
MONEY = re.compile(r"\d+(?:\.\d+)?")
CHOICE = re.compile(r"0?6156\d{5}[A-Z]?")
FEE_FIELDS = ("tuition", "development", "approved_total")
FEE_HEADER = [
    "Sr. No.",
    "Inst ID",
    "Inst Name",
    "District",
    "Stream",
    "Status",
    "Date of Meeting",
    "Tuition Fee",
    "Development Fee",
    "Total Fee",
]
FACT_FIELDS = (
    "programme",
    "branch",
    "academic_year",
    "route",
    "round",
    "seat_category",
    "quota",
    "fee_type",
    "scheme",
    "exam",
    "institute_code",
    "choice_code",
    "amount",
    "unit",
    "event_date",
)
LEGACY_SCHEMES = {
    "E9DDFA703C38E51A3D30C2CB15631E4E31F4E2AFF5E4258B33E89887D583052E": "Dr. Panjabrao Deshmukh Vasatigruh Nirvah Bhatta Yojna.",
    "E9DDFA703C38E51A7F4D327BDEB7125DE0BA4AE1C51180C272281017EBEF6F7C": "Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavrutti Yojna.",
}


def number(value):
    text = str(value).replace(",", "").strip()
    if not MONEY.fullmatch(text):
        raise ValueError("invalid numeric cell in recognised evidence")
    return Decimal(text)


def dated(value):
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError("invalid date in recognised evidence")


def add_fact(
    result,
    version,
    kind,
    *,
    page=None,
    table=None,
    row=None,
    details=None,
    status="VERIFIED",
    **fields,
):
    coordinates = {key: fields.pop(key, None) for key in FACT_FIELDS}
    if fields:
        raise ValueError("unknown structured fact field")
    choice = coordinates["choice_code"]
    if choice and not CHOICE.fullmatch(choice):
        raise ValueError("invalid MMCOE choice code")
    amount = coordinates["amount"]
    if amount is not None:
        amount = number(amount)
        unit = coordinates["unit"]
        if not unit or (unit in {"PERCENT", "PERCENTILE"} and amount > 100):
            raise ValueError("invalid fact unit or percentage")
        if unit in {"SEATS", "RANK"} and amount != amount.to_integral_value():
            raise ValueError("seat or rank must be integral")
        coordinates["amount"] = str(amount)
    if coordinates["academic_year"] and not academic_year(coordinates["academic_year"]):
        raise ValueError("invalid fact academic year")
    identity = {
        key: value for key, value in coordinates.items() if key not in {"amount", "event_date"}
    }
    evidence = add_evidence(result, version, page=page, table_no=table, row_no=row)
    logical_id = stable_id(
        kind, identity, (details or {}).get("metric"), (details or {}).get("stage")
    )
    identifier = stable_id(
        logical_id, evidence, coordinates["amount"], coordinates["event_date"], details
    )
    result["fact"][identifier] = {
        "id": identifier,
        "logical_id": logical_id,
        "evidence_id": evidence,
        "kind": kind,
        "status": status,
        "details": details or {},
        "active": True,
        **coordinates,
    }


def tables(document):
    for surface in surfaces(document):
        for table in surface["tables"]:
            if table["rows"]:
                yield surface["page"], table["table"], table["rows"]


def fra(result, version, raw, document):
    subtype = parse_qs(urlsplit(raw["source_url"]).query).get("sub_type", [None])[0]
    year = academic_year(raw["academic_year"])
    if subtype not in PROGRAMMES or not year:
        return
    for page, table, rows in tables(document):
        if cells(rows[0]) != FEE_HEADER:
            continue
        for entry in rows[1:]:
            values = cells(entry)
            if len(values) != 10 or values[1] != "EN6156":
                continue
            _, _, name, district, stream, approval, meeting, tuition, development, total = values
            if stream != subtype or "KARVENAGAR" not in name.upper() or district != "Pune":
                raise ValueError("FRA institute or stream mismatch")
            amounts = [number(v) for v in (tuition, development, total)]
            if sum(amounts[:2]) != amounts[2]:
                raise ValueError("FRA tuition and development do not match total")
            status = "VERIFIED" if approval in {"Approved", "No Upward Revision"} else "UNVERIFIED"
            for component, amount in zip(FEE_FIELDS, amounts, strict=True):
                add_fact(
                    result,
                    version,
                    "approved_fee",
                    programme=PROGRAMMES[subtype],
                    academic_year=year,
                    institute_code="EN6156",
                    fee_type=component,
                    amount=amount,
                    unit="INR",
                    page=page,
                    table=table,
                    row=entry["row"],
                    status=status,
                    details={
                        "official_status": approval,
                        "meeting_date": dated(meeting),
                        "as_printed": values,
                    },
                )


def institute(result, version, raw, document):
    url = raw["source_url"]
    programme = {"fe": "B.Tech", "me": "M.Tech", "mba": "MBA"}.get(
        urlsplit(url).hostname.split(".")[0].rstrip("0123456789")
    )
    year = academic_year(raw["academic_year"])
    if not programme or not year:
        return
    for page, table, rows in tables(document):
        header = cells(rows[0])
        if not {"Choice Code", "Course Name", "Total Intake"}.issubset(header):
            continue
        for entry in rows[1:]:
            values = cells(entry)
            if len(values) != len(header):
                continue
            fields = dict(zip(header, values, strict=True))
            choice = fields["Choice Code"]
            if not CHOICE.fullmatch(choice):
                continue
            common = dict(
                programme=programme,
                branch=fields["Course Name"],
                academic_year=year,
                route="CAP",
                institute_code="06156",
                choice_code=choice,
                quota="TFWS" if choice.endswith("T") else None,
                page=page,
                table=table,
                row=entry["row"],
            )
            add_fact(
                result,
                version,
                "intake",
                amount=number(fields["Total Intake"]),
                unit="SEATS",
                details=fields,
                **common,
            )
            if not choice.endswith("T") and fields.get("University"):
                add_fact(result, version, "programme_offering", details=fields, **common)


def all_india_cutoff(result, version, raw, document):
    year = academic_year(raw["academic_year"])
    match = re.search(
        r"CAP[_ -]?([1-4])(?:\D|$)|Round[_ -]?(I{1,3}|IV)(?:\W|$)", raw["source_url"], re.I
    )
    if not year or not match:
        return
    stage = match.group(1) or str({"I": 1, "II": 2, "III": 3, "IV": 4}[match.group(2).upper()])
    for page, table, rows in tables(document):
        for entry in rows:
            values = cells(entry)
            if len(values) != 8:
                continue
            serial, score, choice, college, branch, exam, quota, seat = values
            merit = re.fullmatch(r"([\d,]+)\s+\(([\d.]+)\)", score)
            if not (
                merit
                and CHOICE.fullmatch(choice)
                and college.startswith("06156 -")
                and "Karvenagar" in college
                and seat == "AI"
                and exam == "JEE"
            ):
                continue
            add_fact(
                result,
                version,
                "cutoff",
                programme="B.Tech",
                branch=branch,
                academic_year=year,
                route="CAP",
                round=stage,
                seat_category=seat,
                quota=quota,
                exam=exam,
                institute_code="06156",
                choice_code=choice,
                amount=number(merit[2]),
                unit="PERCENTILE",
                page=page,
                table=table,
                row=entry["row"],
                details={"rank": int(number(merit[1])), "serial": serial, "as_printed": values},
            )


def placement(result, version, document):
    for page, table, rows in tables(document):
        header = cells(rows[0])
        if header[:2] != ["Sr. No.", "Department"]:
            continue
        years = [academic_year(x.removeprefix("AY: ")) for x in header[2:]]
        if not all(years):
            continue
        for entry in rows[1:]:
            values = cells(entry)
            if len(values) != len(header):
                continue
            for year, value in zip(years, values[2:], strict=True):
                if value in {"NA", ""}:
                    continue
                provisional = value.endswith("*")
                add_fact(
                    result,
                    version,
                    "placement",
                    branch=values[1],
                    academic_year=year,
                    amount=number(value.rstrip("*")),
                    unit="PERCENT",
                    page=page,
                    table=table,
                    row=entry["row"],
                    status="PARTIALLY_VERIFIED" if provisional else "VERIFIED",
                    details={
                        "metric": "Department-wise placement percentage",
                        "as_printed": value,
                        "cohort_definition": None,
                        "ongoing_as_marked": provisional,
                    },
                )


def scholarships(result, version, raw, document):
    key = parse_qs(urlsplit(raw["source_url"]).query).get("str", [None])[0]
    name = LEGACY_SCHEMES.get(key)
    if not name:
        return
    lines = document["text"].splitlines()
    try:
        title = lines.index(name)
        benefit = lines.index("Benefits", title)
        eligibility = lines.index("Eligibility", benefit)
        renewal = lines.index("Renewal Policy", eligibility)
        documents = lines.index("Documents Required", renewal)
        end = lines.index("Related Documents", documents)
    except ValueError:
        return
    for metric, first, last in (
        ("benefits", benefit, eligibility),
        ("eligibility", eligibility, renewal),
        ("renewal", renewal, documents),
        ("documents", documents, end),
    ):
        add_fact(
            result,
            version,
            "scholarship",
            scheme=name,
            status="PARTIALLY_VERIFIED",
            details={
                "metric": metric,
                "official_text": "\n".join(lines[first + 1 : last]),
                "applicability": "Legacy official portal. Target cycle and successor rules require verification.",
            },
        )


def contacts(result, version, document):
    text = document["text"]
    for kind, value in (
        ("college email", "mmcoe@mmcoe.edu.in"),
        ("principal office email", "principal@mmcoe.edu.in"),
    ):
        if value in text.splitlines():
            add_fact(
                result,
                version,
                "official_contact",
                institute_code="06156",
                details={"metric": kind, "value": value},
            )


def official_rules(result, version, raw, document):
    if "Information_Brochure_UG_PG" not in raw["source_url"]:
        return
    year = academic_year(raw.get("academic_year"))
    if not year:
        return
    rules = re.compile(
        r"^\d+\.\s+(?:Eligibility|Candidature Type|CAP|Reservation|Cancellation|Documents)\b.{0,150}$",
        re.I,
    )
    for surface in document["pages"]:
        for line in surface["text"].splitlines():
            if rules.fullmatch(line) and "...." not in line:
                add_fact(
                    result,
                    version,
                    "eligibility",
                    academic_year=year,
                    route="CAP",
                    page=surface["page"],
                    status="PARTIALLY_VERIFIED",
                    details={
                        "metric": line,
                        "scope": "Official rule heading. Read the source provision and exceptions.",
                    },
                )


class StructuredImporter:
    def __init__(self):
        reviews = DATA / "reports" / "scan-review"
        self.scans = {
            d["source_url"]: d
            for d in read_json(reviews / "visual-transcription.json")["documents"]
        }
        self.dse = read_json(reviews / "closure" / "dse-2023-seat-verification.json")
        self.hostel = next(
            d
            for d in read_json(reviews / "closure" / "retrieval.json")["results"]
            if "fee_and_mess_inr" in d
        )

    def import_supplements(self, result):
        """Import the exact visual reviews and hash-verified PDFs handed over from Phase 1."""
        reviews = DATA / "reports" / "scan-review"
        candidates = [
            (
                review,
                reviews / review["original_file"],
                review["original_sha256"],
                review["source_url"],
                review["retrieval_time"],
                "visual-transcription.json",
            )
            for review in self.scans.values()
        ]
        hostel_report = read_json(reviews / "closure" / "retrieval.json")
        candidates.append(
            (
                self.hostel,
                reviews / "closure" / "hostel-fee.pdf",
                self.hostel["sha256"],
                self.hostel["url"],
                hostel_report["checked_at"],
                "closure/retrieval.json",
            )
        )
        resources = {value["url"]: value for value in result["resource"].values()}
        active = {value["resource_id"] for value in result["version"].values() if value["active"]}
        scopes = configs()["MMCOE"]["scopes"]
        new = 0
        for review, artifact, sha, url, at, report_file in candidates:
            resource = resources.get(url)
            if (
                not resource
                or resource["id"] in active
                or resource["source_id"] != "MMCOE"
                or not in_scope(url, scopes)
            ):
                continue
            artifact = artifact.resolve()
            report_path = reviews / report_file
            if (
                not artifact.is_relative_to(reviews.resolve())
                or not artifact.is_file()
                or digest(artifact.read_bytes()) != sha
            ):
                raise ValueError("manually verified Phase 1 supplement fails artifact integrity")
            year = review["academic_year"]
            version = stable_id(resource["id"], sha)
            doc_id = stable_id(sha, year, "pdf")
            result["document"][doc_id] = {
                "id": doc_id,
                "canonical_hash": sha,
                "academic_year": year,
                "kind": "pdf",
            }
            result["version"][version] = {
                "id": version,
                "resource_id": resource["id"],
                "document_id": doc_id,
                "previous_id": None,
                "artifact_id": sha,
                "raw_path": artifact.relative_to(ROOT).as_posix(),
                "extracted_path": report_path.relative_to(ROOT).as_posix(),
                "extracted_hash": digest(report_path.read_bytes()),
                "final_url": url,
                "title": url.rsplit("/", 1)[-1],
                "language": None,
                "academic_year": year,
                "examination_year": None,
                "published_on": None,
                "effective_on": None,
                "retrieved_at": at
                if "T" in at
                else datetime.strptime(at, "%d-%m-%Y %H:%M:%S")
                .replace(tzinfo=timezone(timedelta(hours=5, minutes=30)))
                .isoformat(),
                "active": True,
                "review_status": "VERIFIED",
            }
            resource["status"] = "verified_supplement"
            self(result, version, {"source_url": url, "source_id": "MMCOE", "artifact_id": sha}, {})
            new += 1
        return new

    def __call__(self, result, version, raw, document):
        url = raw["source_url"]
        if raw["source_id"] == "MAHA_FRA":
            fra(result, version, raw, document)
        elif raw["source_id"] == "MAHA_CET" and "InstituteCode=06156" in url:
            institute(result, version, raw, document)
        elif raw["source_id"] == "MAHA_CET" and "ai_cutoff" in url.lower():
            all_india_cutoff(result, version, raw, document)
        elif raw["source_id"] == "MAHA_CET":
            official_rules(result, version, raw, document)
        elif raw["source_id"] == "MAHADBT":
            scholarships(result, version, raw, document)
        elif url == PLACEMENT_REPORT:
            placement(result, version, document)
        elif url == "https://mmcoe.edu.in/contact-us/":
            contacts(result, version, document)
        if url in self.scans:
            review = self.scans[url]
            if review["original_sha256"] != raw["artifact_id"]:
                return
            self.import_scan(result, version, review)
        if url == self.hostel["url"] and self.hostel["sha256"] == raw["artifact_id"]:
            h = self.hostel
            if h["fee_and_mess_inr"] + h["refundable_deposit_inr"] != h["total_inr"]:
                raise ValueError("hostel fee components do not match total")
            for field in ("fee_and_mess_inr", "refundable_deposit_inr", "total_inr"):
                add_fact(
                    result,
                    version,
                    "hostel_fee",
                    academic_year=h["academic_year"],
                    fee_type=field.removesuffix("_inr"),
                    amount=h[field],
                    unit="INR",
                    page=h["page"],
                    details={"notice_date": h["notice_date"], "verification": h["review"]},
                )
        if url == self.dse["source_url"] and self.dse["artifact_id"] == raw["artifact_id"]:
            for page, choice, branch, vacancy, lateral, ews in self.dse["rows"]:
                for kind, metric, value in (
                    ("vacancy", "vacant seats within SI", vacancy),
                    ("seat_matrix", "lateral entry", lateral),
                    ("seat_matrix", "total EWS", ews),
                ):
                    add_fact(
                        result,
                        version,
                        kind,
                        programme="B.Tech",
                        branch=branch,
                        academic_year=self.dse["academic_year"],
                        route="DSE CAP",
                        round="1",
                        seat_category="EWS" if metric == "total EWS" else None,
                        institute_code="6156",
                        choice_code=choice,
                        amount=value,
                        unit="SEATS",
                        page=page,
                        details={"metric": metric, "verification": self.dse["method"]},
                    )

    def import_scan(self, result, version, review):
        for table, content in enumerate(review["tables"], 1):
            for row, values in enumerate(content["rows"], 1):
                common = dict(
                    academic_year=review["academic_year"],
                    round="1",
                    page=review["page"],
                    table=table,
                    row=row,
                )
                if review["route"] == "DSE CAP I":
                    for category, value in zip(content["columns"][1:], values[1:], strict=True):
                        number_match = re.fullmatch(r"(\d+)\s*\(([\d.]+)%\)", value)
                        if not number_match:
                            continue
                        add_fact(
                            result,
                            version,
                            "cutoff",
                            programme="B.Tech",
                            route="DSE CAP",
                            seat_category=category,
                            branch=content["branch"],
                            institute_code="6156",
                            choice_code=content["choice_code"],
                            amount=number(number_match[2]),
                            unit="PERCENTILE",
                            **common,
                            details={
                                "rank": int(number_match[1]),
                                "stage": values[0],
                                "as_printed": value,
                                "cross_check": review["cet_cross_check"],
                            },
                        )
                    continue
                if not values[0].isdigit():
                    continue
                is_mtech = review["route"].startswith("M.Tech")
                if content["columns"] == ["Sr. No.", "Activity", "From", "To"]:
                    add_fact(
                        result,
                        version,
                        "admission_schedule",
                        programme="M.Tech",
                        route="M.Tech ACAP",
                        institute_code="06156",
                        event_date=dated(values[2]),
                        **common,
                        details={
                            "metric": values[1],
                            "end_date": dated(values[3]) if values[3] else None,
                            "notice_date": dated(review["notice_date_raw"]),
                        },
                    )
                    if values[3]:
                        add_fact(
                            result,
                            version,
                            "deadline",
                            programme="M.Tech",
                            route="M.Tech ACAP",
                            institute_code="06156",
                            event_date=dated(values[3]),
                            **common,
                            details={
                                "metric": values[1],
                                "notice_date": dated(review["notice_date_raw"]),
                            },
                        )
                    continue
                branch = values[-2]
                route = (
                    "M.Tech ACAP"
                    if is_mtech
                    else "DSE WP ACAP"
                    if "Working Professional" in branch
                    else "DSE ACAP"
                )
                add_fact(
                    result,
                    version,
                    "vacancy",
                    programme="M.Tech" if is_mtech else "B.Tech",
                    route=route,
                    branch=branch,
                    choice_code=values[1] if is_mtech else None,
                    institute_code="06156",
                    amount=number(values[-1]),
                    unit="SEATS",
                    **common,
                    details={
                        "notice_date": dated(review["notice_date_raw"]),
                        "verification": review["visual_recheck"],
                    },
                )
        if review.get("event_date_raw"):
            add_fact(
                result,
                version,
                "admission_schedule",
                programme="B.Tech",
                route="DSE ACAP",
                round="1",
                institute_code="06156",
                academic_year=review["academic_year"],
                page=review["page"],
                event_date=dated(review["event_date_raw"].split()[-1]),
                details={
                    "metric": "Reporting",
                    "venue": review["reporting_venue_raw"],
                    "time_as_printed": review["reporting_time_raw"],
                },
            )
