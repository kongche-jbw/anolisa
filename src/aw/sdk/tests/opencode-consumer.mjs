import assert from "node:assert/strict";
import plugin from "./opencode.mjs";

const executed = [];
const editor = new Map(["read", "write", "shell", "other"].map((name) => [
  name,
  {
    async execute(input, call) {
      executed.push([name, call.sessionID, input]);
      if (input.path === "missing") throw new Error("missing file");
      return { content: input.path, metadata: { retained: true } };
    },
  },
]));
const cleanup = await plugin.setup({
  location: { directory: process.cwd() },
  tool: {
    async transform(apply) {
      apply({ update: (key, edit) => edit(editor.get(key)) });
    },
  },
});
function run(tool, sessionID, input, signal = new AbortController().signal) {
  return editor.get(tool).execute(input, { sessionID, id: "shared", signal });
}
try {
  const pair = await Promise.all(["left", "right"].map((id) => run("read", id, { path: id })));
  assert.deepEqual(pair.map((r) => r.content), ["left", "right"]);
  assert.ok(pair.every((r) => r.metadata.retained));
  await assert.rejects(run("write", "blocked", { content: "deny" }), { code: "source_denied" });
  await assert.rejects(run("shell", "cancelled", {}, AbortSignal.abort()), { name: "AbortError" });
  await assert.rejects(run("read", "", {}), /Missing OpenCode tool identity/);
  await assert.rejects(run("read", "failed", { path: "missing" }), /missing file/);
  await run("other", "outside", { path: "outside" });
  assert.deepEqual(executed.map(([, session]) => session).sort(), ["failed", "left", "outside", "right"]);
} finally {
  await cleanup();
}
