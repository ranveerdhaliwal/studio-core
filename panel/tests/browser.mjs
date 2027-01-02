import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";
import { preview } from "vite";

let browser, server, origin;
before(async () => {
  // Never inherit the development proxy to the user's engine.
  server = await preview({
    root: fileURLToPath(new URL("..", import.meta.url)),
    configFile: false,
    preview: { host: "127.0.0.1", port: 0 },
  });
  origin = "http://127.0.0.1:" + server.httpServer.address().port;
  browser = await chromium.launch();
});
after(async () => {
  await browser?.close();
  await server?.close();
});

const source = {
  source_id: "fixture_" + "a".repeat(100),
  original_path: null,
  assets: [],
  asset_count: 0,
};
const upload = { name: "fixture.wav", mimeType: "audio/wav", buffer: Buffer.from("disposable") };
const job = (status) => ({
  job_id: "one",
  status,
  command: "ingest",
  args: {},
  error: null,
  result: status === "completed" ? { source_id: source.source_id } : null,
});
async function fixture(t, handle = () => null, { clock = false } = {}) {
  const p = await browser.newPage();
  const errors = [];
  p.setDefaultTimeout(8500);
  p.on("pageerror", (err) => errors.push(err.message));
  await p.route("**/*", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    if (url.origin !== origin) return route.abort();
    if (!url.pathname.startsWith("/api/")) return route.continue();
    const defaults = new Map([
      ["/api/health", { status: "ok", version: "test", shared_root: "/tmp/" + "x".repeat(160) }],
      ["/api/sources", [source]],
      ["/api/sources/" + source.source_id, source],
    ]);
    const reply = await handle(url.pathname, req);
    if (reply) return route.fulfill(reply);
    if (!defaults.has(url.pathname)) {
      errors.push(req.method() + " " + url.pathname);
      return route.fulfill({ status: 404 });
    }
    return route.fulfill({ json: defaults.get(url.pathname) });
  });
  t.after(async () => {
    await p.close();
    assert.deepEqual(errors, []);
  });
  if (clock) await p.clock.install();
  await p.goto(origin);
  await p.getByTestId("upload-view").waitFor();
  return p;
}
const tab = (p, name) => p.locator("nav").getByRole("button", { name, exact: true }).click();

test("503, same file retry, failed job reads and manual recovery without another POST", async (t) => {
  let posts = 0,
    reads = 0;
  const p = await fixture(t, (path, req) => {
    if (path === "/api/ingest") {
      assert.match(req.headers()["content-type"], /multipart\/form-data; boundary=/);
      assert.ok(req.postDataBuffer().includes(upload.buffer));
      return ++posts === 1
        ? { status: 503 }
        : { json: { job_id: "one", source_id: source.source_id } };
    }
    if (path === "/api/jobs/one")
      return ++reads <= 3 ? { status: 503 } : { json: job("completed") };
  });
  const input = p.getByTestId("upload-view-input");
  await input.setInputFiles(upload);
  await p.getByTestId("upload-error").waitFor();
  assert.equal(await input.inputValue(), "");
  await input.setInputFiles(upload);
  await p.getByTestId("retry-status").click();
  await p.getByTestId("job-status").getByText("completed").waitFor();
  assert.equal(posts, 2);
  assert.equal(reads, 4);
});

test("an accepted upload stays tracked while navigating, including the first status read", async (t) => {
  let release;
  const waiting = new Promise((r) => {
    release = r;
  });
  t.after(release);
  const p = await fixture(t, async (path) => {
    if (path === "/api/ingest") return { json: { job_id: "one", source_id: source.source_id } };
    if (path === "/api/jobs/one") {
      await waiting;
      return { json: job("running") };
    }
  });
  const sent = p.waitForRequest("**/api/jobs/one");
  await p.getByTestId("upload-view-input").setInputFiles(upload);
  await sent;
  const button = p.getByTestId("upload-view-button");
  assert.ok(await button.isDisabled(), "upload should stay disabled after acceptance");
  release();
  await p.getByTestId("job-status").waitFor();
  await tab(p, "Patterns");
  await tab(p, "Upload");
  assert.ok(await p.getByTestId("job-status").isVisible());
  assert.ok(await button.isDisabled());
});

test("refused source detail blocks separation, then recovers on retry", async (t) => {
  let refuse = true;
  const p = await fixture(t, (path) => {
    if (path.startsWith("/api/sources/") && refuse) return { status: 503 };
  });
  await p.getByTestId("source-list-on-select").click();
  const start = p.getByTestId("stems-view-do-separate");
  assert.ok(await start.isDisabled(), "no write before source is ready");
  await p.getByTestId("source-detail-retry").waitFor();
  refuse = false;
  await p.getByTestId("source-detail-retry").click();
  await p.locator('[data-testid="stems-view-do-separate"]:enabled').waitFor();
});

test("default hi-hat subdivision reaches the pattern API", async (t) => {
  let spec;
  const p = await fixture(t, (path, req) => {
    if (path === "/api/pattern") {
      spec = req.postDataJSON();
      return { json: { path: "fixture.mid" } };
    }
  });
  await tab(p, "Patterns");
  await p.getByTestId("patterns-view-do-pattern").click();
  await p.getByText("fixture.mid").waitFor();
  assert.deepEqual(spec.tracks[2], { instrument: "hihat", subdivision: "16th" });
});

test("navigation, responsive rails, long labels and minimum targets", async (t) => {
  const p = await fixture(t);
  await p.getByTestId("source-list-on-select").click();
  const failures = new Set();
  for (const width of [320, 390, 639, 640, 768, 1023, 1024, 1360]) {
    await p.setViewportSize({ width, height: 800 });
    for (const name of ["Upload", "Stems", "Generate", "Timbre", "Patterns"]) {
      await tab(p, name);
      const view = p.getByTestId(name.toLowerCase() + "-view");
      await view.waitFor();
      const issues = await p.evaluate(() => {
        const errors = [];
        const pad = innerWidth >= 1024 ? 32 : innerWidth >= 640 ? 24 : 16;
        const app = document.querySelector(".app"),
          box = app.getBoundingClientRect();
        const main = document.querySelector("main").getBoundingClientRect();
        if (Math.abs(main.x - box.x - pad) > 1 || Math.abs(box.right - main.right - pad) > 1)
          errors.push("gutter");
        if (document.documentElement.scrollWidth > innerWidth)
          errors.push("overflow " + innerWidth);
        for (const c of document.querySelectorAll("button,input")) {
          const r = c.getBoundingClientRect();
          if (
            r.width &&
            (r.width < 43 || r.height < 43 || r.right > main.right + 1 || r.left < main.left - 1)
          )
            errors.push(c.dataset.testid + " " + Math.round(r.width) + "x" + Math.round(r.height));
        }
        return errors;
      });
      issues.forEach((issue) => failures.add(issue));
    }
  }
  assert.deepEqual([...failures], []);
});

test("library failure recovers without an upload, malformed receipt never polls", async (t) => {
  let reads = 0;
  const p = await fixture(t, (path) => {
    if (path === "/api/sources" && !reads++) return { status: 503 };
    if (path === "/api/ingest") return { json: { source_id: "missing-job" } };
  });
  await p.getByTestId("source-list-retry").click();
  await p.getByTestId("source-list-on-select").waitFor();
  await p.getByTestId("upload-view-input").setInputFiles(upload);
  await p.getByTestId("upload-error").waitFor();
  assert.equal(await p.getByTestId("job-status").count(), 0);
});

test("an unconfirmed mock submission keeps the draft and a failed job releases the action", async (t) => {
  let posts = 0;
  const p = await fixture(t, (path, req) => {
    if (path === "/api/timbre") {
      assert.deepEqual(req.postDataJSON(), { input_path: "fixture.wav", model_name: "fixture" });
      return ++posts === 1 ? { status: 503 } : { json: { job_id: "one" } };
    }
    if (path === "/api/jobs/one")
      return { json: { ...job("failed"), command: "timbre", error: "fixture failure" } };
  });
  await tab(p, "Timbre");
  const input = p.getByTestId("timbre-view-input-path"),
    submit = p.getByTestId("timbre-view-do-timbre");
  await input.fill("fixture.wav");
  await p.getByTestId("timbre-view-model-name").fill("fixture");
  await submit.click();
  await p.getByTestId("timbre-submission-error").waitFor();
  assert.equal(await input.inputValue(), "fixture.wav");
  await submit.click();
  await p.getByTestId("job-failure").waitFor();
  assert.ok(await submit.isEnabled());
  assert.equal(posts, 2);
});

test("changing sources cannot lose an active separation or submit it twice", async (t) => {
  const other = { ...source, source_id: "other" };
  let posts = 0;
  const p = await fixture(t, (path) => {
    if (path === "/api/sources") return { json: [source, other] };
    if (path === "/api/sources/other") return { json: other };
    if (path === "/api/separate") {
      posts++;
      return { json: { job_id: "one" } };
    }
    if (path === "/api/jobs/one") return { json: { ...job("running"), command: "separate" } };
  });
  const select = (id) => p.getByTestId("source-list-on-select").filter({ hasText: id }).click();
  await select(source.source_id);
  await p.getByTestId("stems-view-do-separate").click();
  await p.getByTestId("job-status").waitFor();
  await tab(p, "Upload");
  await select("other");
  assert.match(await p.getByTestId("separation-owner").innerText(), /fixture_/);
  await tab(p, "Upload");
  await select(source.source_id);
  assert.ok(await p.getByTestId("job-status").isVisible());
  assert.ok(await p.getByTestId("stems-view-do-separate").isDisabled());
  assert.equal(posts, 1);
});

test("a mismatched status and long results on a narrow screen never turn into another POST", async (t) => {
  let recover = false,
    posts = 0;
  const p = await fixture(t, (path) => {
    if (path === "/api/ingest") {
      posts++;
      return { json: { job_id: "one", source_id: source.source_id } };
    }
    if (path === "/api/jobs/one")
      return { json: recover ? job("completed") : { ...job("completed"), job_id: "different" } };
  });
  await p.setViewportSize({ width: 320, height: 700 });
  await p.getByTestId("upload-view-input").setInputFiles(upload);
  await p.getByTestId("job-error").waitFor();
  assert.equal(await p.getByTestId("job-result").count(), 0);
  assert.ok(await p.getByTestId("upload-view-button").isDisabled());
  recover = true;
  await p.getByTestId("retry-status").click();
  await p.getByTestId("job-result").waitFor();
  assert.equal(posts, 1);
  assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
});

test("keyboard focus and 200 percent text reflow", async (t) => {
  const p = await fixture(t);
  await p.setViewportSize({ width: 640, height: 850 });
  await p.addStyleTag({ content: "html{font-size:200%}" });
  await p.keyboard.press("Tab");
  assert.equal(await p.locator(":focus").innerText(), "Upload");
  assert.ok(await p.locator(":focus").evaluate((e) => getComputedStyle(e).outlineStyle !== "none"));
  for (const name of ["Upload", "Stems", "Generate", "Timbre", "Patterns"]) {
    await tab(p, name);
    assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), name);
  }
});

test("upload completion must match both the command and the source receipt", async (t) => {
  let reads = 0,
    posts = 0;
  const p = await fixture(t, (path) => {
    if (path === "/api/ingest") {
      posts++;
      return { json: { job_id: "one", source_id: source.source_id } };
    }
    if (path === "/api/jobs/one") {
      const good = job("completed");
      return {
        json: [
          { ...good, command: "separate" },
          { ...good, result: { source_id: "different" } },
          { ...good, result: null },
          good,
        ][reads++],
      };
    }
  });
  await p.getByTestId("upload-view-input").setInputFiles(upload);
  await p.getByTestId("retry-status").click();
  await p.getByTestId("job-result").waitFor();
  assert.equal(posts, 1);
  assert.equal(reads, 4);
});

test("library refresh failures keep the last list read-only until retry", async (t) => {
  let invalid = false;
  const p = await fixture(t, (path) => {
    if (path === "/api/sources" && invalid) return { json: [source, {}] };
    if (path === "/api/ingest") return { json: { job_id: "one", source_id: source.source_id } };
    if (path === "/api/jobs/one") return { json: job("completed") };
  });
  const row = p.getByTestId("source-list-on-select");
  await row.waitFor();
  invalid = true;
  await p.getByTestId("upload-view-input").setInputFiles(upload);
  await p.getByTestId("source-list-retry").waitFor();
  assert.equal(await row.count(), 1);
  assert.ok(await row.isDisabled());
  invalid = false;
  await p.getByTestId("source-list-retry").click();
  await row.click();
  await p.getByTestId("stems-view").waitFor();
});

test("opening Sample Desk keeps the panel session and drafts", async (t) => {
  const p = await fixture(t, (path) => (path === "/api/extractor" ? { body: "fixture" } : null));
  await tab(p, "Generate");
  const prompt = p.getByTestId("generate-view-prompt");
  await prompt.fill("fixture draft");
  await tab(p, "Upload");
  const link = p.getByTestId("open-extractor");
  assert.equal(await link.getAttribute("target"), "_blank");
  const popup = p.waitForEvent("popup");
  await link.click();
  await (await popup).close();
  await tab(p, "Generate");
  assert.equal(await prompt.inputValue(), "fixture draft");
});

test("320px with doubled text keeps controls and stem names readable", async (t) => {
  const p = await fixture(t, (path) =>
    path.startsWith("/api/sources/")
      ? {
          json: {
            ...source,
            asset_count: 1,
            assets: [
              {
                kind: "stem",
                meta: { stem: "background" },
                created_at: "2027-01-01T00:00:00Z",
                path: "x".repeat(192) + ".wav",
              },
            ],
          },
        }
      : null,
  );
  await p.setViewportSize({ width: 320, height: 800 });
  await p.addStyleTag({ content: "html{font-size:200%}" });
  await p.getByTestId("source-list-on-select").click();
  await p.getByTestId("stem-assets").waitFor();
  const issues = [];
  for (const name of ["Stems", "Generate", "Timbre", "Patterns", "Upload"]) {
    await tab(p, name);
    const problems = await p.evaluate(() =>
      [...document.querySelectorAll("button,input,.asset-path")]
        .filter(
          (e) =>
            e.getClientRects().length &&
            (e.clientWidth < 42 ||
              e.scrollWidth > e.clientWidth + 1 ||
              e.getBoundingClientRect().right > innerWidth - 31),
        )
        .map((e) => e.dataset.testid || e.className),
    );
    issues.push(...problems);
  }
  assert.deepEqual(issues, []);
});

test("stopping a status retry releases the action without canceling or repeating the worker", async (t) => {
  let posts = 0,
    reads = 0,
    release;
  const hold = new Promise((resolve) => {
    release = resolve;
  });
  t.after(release);
  const p = await fixture(t, async (path) => {
    if (path === "/api/generate") {
      posts++;
      return { json: { job_id: "one" } };
    }
    if (path === "/api/jobs/one") {
      if (++reads > 3) await hold;
      return { status: 503 };
    }
  });
  await tab(p, "Generate");
  const submit = p.getByTestId("generate-view-do-generate");
  await p.getByTestId("generate-view-prompt").fill("fixture only");
  await submit.click();
  await p.getByTestId("retry-status").waitFor();
  const read = p.waitForRequest("**/api/jobs/one");
  await p.getByTestId("retry-status").click();
  await read;
  await Promise.all([
    p.waitForEvent("requestfailed", {
      predicate: (r) => r.url().endsWith("/api/jobs/one"),
      timeout: 2000,
    }),
    p.getByTestId("stop-status").click({ timeout: 1500 }),
  ]);
  release();
  assert.ok(await submit.isEnabled());
  assert.equal(posts, 1);
});

test("inactive library views stop refreshing while the active job stays tracked", async (t) => {
  let reads = 0;
  const p = await fixture(
    t,
    (path) => {
      if (path === "/api/sources") reads++;
    },
    { clock: true },
  );
  await p.getByTestId("source-list-on-select").waitFor();
  await tab(p, "Patterns");
  const before = reads;
  await p.clock.runFor(6000);
  await p.evaluate(() => new Promise((r) => requestAnimationFrame(() => r())));
  assert.equal(reads, before);
});

test("a tempo outside the MIDI range never submits a pattern", async (t) => {
  let posts = 0;
  const p = await fixture(t, (path) => {
    if (path === "/api/pattern") {
      posts++;
      return { status: 422 };
    }
  });
  await tab(p, "Patterns");
  await p.getByTestId("patterns-view-bpm").fill("1");
  await p.getByTestId("patterns-view-do-pattern").click();
  await p.getByTestId("pattern-error").waitFor();
  assert.equal(posts, 0);
});
