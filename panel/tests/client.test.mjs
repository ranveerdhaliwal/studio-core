import { test } from "node:test";
import assert from "node:assert/strict";
import { api } from "../src/api/client.ts";

test("upload preserves multipart boundaries and the original file", async (t) => {
  const file = new File(["fixture"], "example.wav", { type: "audio/wav" });
  t.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(url, "/api/ingest?force=false");
    assert.equal(options.method, "POST");
    assert.equal(new Headers(options.headers).has("content-type"), false);
    assert.equal(await options.body.get("file").text(), "fixture");
    return Response.json({ job_id: "test", source_id: "sample" });
  });
  assert.equal((await api.ingest(file)).job_id, "test");
});

test("a failed request rejects instead of returning an empty library", async (t) => {
  t.mock.method(globalThis, "fetch", async () => new Response("Unavailable", { status: 503 }));
  await assert.rejects(api.listSources(), /503/);
});

test("an incomplete upload receipt cannot start polling", async (t) => {
  t.mock.method(globalThis, "fetch", async () => Response.json({ source_id: "sample" }));
  await assert.rejects(api.ingest(new File(["fixture"], "example.wav")), /receipt/);
});

test("polling keeps a job identifier inside its URL segment", async (t) => {
  t.mock.method(globalThis, "fetch", async (url) => {
    assert.equal(url, "/api/jobs/key%2Fwith%3Fdata");
    return Response.json({ job_id: "key/with?data", status: "completed" });
  });
  assert.equal((await api.getJob("key/with?data")).status, "completed");
});

test("bad or mismatched sources cannot be treated as loaded or empty", async (t) => {
  let response = {};
  t.mock.method(globalThis, "fetch", async () => Response.json(response));
  await assert.rejects(api.listSources(), /source/i);
  const valid = { source_id: "fixture", asset_count: 0, assets: [], original_path: null };
  response = valid;
  await assert.rejects(api.getSource("other"), /source/i);
  response = { ...valid, assets: [{ kind: "stem", meta: null }], asset_count: 1 };
  await assert.rejects(api.getSource("fixture"), /source/i);
  response = [valid];
  assert.deepEqual(await api.listSources(), response);
});

test("invalid status payloads cannot be rendered as jobs", async (t) => {
  let response;
  t.mock.method(globalThis, "fetch", async () => Response.json(response));
  for (response of [
    { job_id: "other", status: "completed" },
    { job_id: "one", status: "unexpected" },
    { job_id: "one", status: "failed", error: { message: "bad payload" } },
    { job_id: "one", status: "completed", result: "wrong shape" },
  ])
    await assert.rejects(api.getJob("one"), /job/i);
});

test("empty files never reach the API", async (t) => {
  const fetch = t.mock.method(globalThis, "fetch", async () =>
    Response.json({ job_id: "one", source_id: "fixture" }),
  );
  await assert.rejects(api.ingest(new File([], "empty.wav")), /empty/i);
  assert.equal(fetch.mock.callCount(), 0);
});

test("malformed engine metadata cannot reach the React header", async (t) => {
  t.mock.method(globalThis, "fetch", async () =>
    Response.json({ status: "ok", version: {}, shared_root: "/fixture" }),
  );
  await assert.rejects(api.health(), /health/i);
});

test("a duplicate source or malformed asset invalidates the entire refresh", async (t) => {
  const a = { source_id: "a", asset_count: 0, assets: [], original_path: null };
  let rows;
  t.mock.method(globalThis, "fetch", async () => Response.json(rows));
  for (rows of [
    [a, a],
    [{ ...a, original_path: {} }],
    [{ ...a, asset_count: 1, assets: [{ kind: "stem", path: "fixture.wav", meta: { stem: {} } }] }],
  ]) {
    await assert.rejects(api.listSources(), /source/i);
  }
});

test("job receipts must include a usable ID for every worker", async (t) => {
  t.mock.method(globalThis, "fetch", async () => Response.json({ job_id: ".." }));
  for (const submit of [
    () => api.generate("fixture"),
    () => api.separate("a"),
    () => api.timbre("a", "b"),
    () => api.transcribe("a"),
  ]) {
    await assert.rejects(submit(), /receipt/i);
  }
});

test("analysis parameters preserve special characters", async (t) => {
  t.mock.method(globalThis, "fetch", async (url) => {
    const params = new URL(url, "http://localhost").searchParams;
    assert.deepEqual(
      [...params],
      [
        ["source_id", "take & #2"],
        ["stem", "a+b"],
      ],
    );
    return Response.json({});
  });
  await api.analyze("take & #2", "a+b");
});
