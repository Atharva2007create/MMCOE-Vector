import { randomUUID } from "node:crypto";
import { mkdir, writeFile } from "node:fs/promises";
import { freemem, totalmem } from "node:os";
import { dirname } from "node:path";
import { setTimeout as pause } from "node:timers/promises";
import { createChatApi } from "../src/lib/chat-api.ts";

const api = createChatApi("http://127.0.0.1:8000");
const output = process.argv[2];
if (!output) throw new Error("Select an evaluation checkpoint path.");

const requestTimeout = () => AbortSignal.timeout(20_000);
const questions = {
  structured: "What is the MBA approved annual fee for 2026-27?",
  retrieval: "Where is MMCOE’s campus in Karvenagar? Give the postal address.",
};
const report = { totalMemoryBytes: totalmem(), stages: [] };

for (const users of [1, 3, 5]) {
  const opened = [];
  const stage = {
    users,
    freeMemoryBefore: freemem(),
    outcomes: [],
    cleanup: [],
  };
  report.stages.push(stage);
  const create = await Promise.allSettled(
    Array.from({ length: users }, () => api.create(requestTimeout())),
  );
  for (const outcome of create) {
    if (outcome.status === "fulfilled") opened.push(outcome.value);
    else
      stage.outcomes.push({ path: "create", http: outcome.reason.status ?? 0 });
  }
  const runs = await Promise.all(
    opened.map(async (session, i) => {
      const path = i % 2 === 0 ? "structured" : "retrieval";
      const t0 = performance.now();
      try {
        const reply = await api.send(
          session,
          {
            message: questions[path],
            request_id: randomUUID(),
            response_language: "auto",
          },
          requestTimeout(),
        );
        return {
          path,
          http: 200,
          status: reply.status,
          cited: reply.citations.length > 0,
          correct:
            path === "structured"
              ? reply.blocks.some((block) => block.values.INR === "41500")
              : reply.citations.some(
                  (cite) => new URL(cite.url).pathname === "/contact-us/",
                ),
          ms: Math.round(performance.now() - t0),
        };
      } catch (error) {
        return {
          path,
          http: error.status ?? 0,
          ms: Math.round(performance.now() - t0),
        };
      }
    }),
  );
  stage.outcomes.push(...runs);
  stage.freeMemoryAfter = freemem();
  await mkdir(dirname(output), { recursive: true });
  await writeFile(output, JSON.stringify(report, null, 2) + "\n");
  console.log(JSON.stringify({ users, outcomes: stage.outcomes }));

  // Five creates plus five sends leave only two quota slots. Give owned cleanup a fresh minute.
  await pause(61_000 - (Date.now() % 60_000));
  const cleanup = await Promise.allSettled(
    opened.map((session) => api.remove(session, requestTimeout())),
  );
  stage.cleanup = cleanup.map((row) =>
    row.status === "fulfilled" ? 204 : (row.reason.status ?? 0),
  );
  await writeFile(output, JSON.stringify(report, null, 2) + "\n");
  if (stage.outcomes.some((row) => row.http === 0 || row.http >= 500)) break;
  // Six to ten operations in the next stage must have their own quota window.
  if (users < 5 && users === 3) await pause(61_000 - (Date.now() % 60_000));
}
