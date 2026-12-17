import test from "node:test";
import assert from "node:assert/strict";
import { loadProxy } from "./load-proxy.mjs";

const { GET } = await loadProxy();
const success = () => Response.json({ status: "ok" }, {
  headers: { "X-AgentAI-Service": "agentai-api" },
});
const cases = [
  ["Docker OK", "http://api:8000", "1", success, 200, 1],
  ["loopback OK", "http://127.0.0.1:8000", "0", success, 200, 1],
  ["Docker name forbidden locally", "http://api:8000", "0", success, 503, 0],
  ["external URL forbidden", "http://evil.example", "1", success, 503, 0],
  ["wrong identity", "http://api:8000", "1", () => Response.json({ status: "ok" }), 502, 1],
  ["extra key forbidden", "http://api:8000", "1", () => Response.json({ status: "ok", x: 1 },
    { headers: { "X-AgentAI-Service": "agentai-api" } }), 502, 1],
  ["network failure", "http://api:8000", "1", () => { throw new Error("offline"); }, 503, 1],
  ["invalid JSON", "http://api:8000", "1", () => new Response("not-json"), 503, 1],
];
for (const [name, origin, mode, upstream, expected, calls] of cases) {
  test(`proxy: ${name}`, async () => {
    const oldFetch = globalThis.fetch;
    const oldOrigin = process.env.AGENTAI_API_ORIGIN;
    const oldMode = process.env.AGENTAI_CONTAINER_MODE;
    let count = 0;
    process.env.AGENTAI_API_ORIGIN = origin;
    process.env.AGENTAI_CONTAINER_MODE = mode;
    globalThis.fetch = async (url, options) => {
      count += 1;
      assert.equal(url, `${origin}/health`);
      assert.equal(options.redirect, "error");
      assert.equal(options.cache, "no-store");
      return upstream();
    };
    try {
      const response = await GET();
      assert.equal(response.status, expected);
      assert.equal(response.headers.get("Cache-Control"), "no-store");
      assert.equal(count, calls);
    } finally {
      globalThis.fetch = oldFetch;
      if (oldOrigin === undefined) delete process.env.AGENTAI_API_ORIGIN;
      else process.env.AGENTAI_API_ORIGIN = oldOrigin;
      if (oldMode === undefined) delete process.env.AGENTAI_CONTAINER_MODE;
      else process.env.AGENTAI_CONTAINER_MODE = oldMode;
    }
  });
}
