/** Copy as .opencode/plugins/aw.js alongside an installed @anolisa/aw-sdk. */
import { LanguageSource } from "@anolisa/aw-sdk/sources";

function checkedTool(source, endpoint, name, execute) {
  return async (input, call) => {
    // OpenCode can skip a plugin that fails during setup. Keep the check on
    // the registered execution path so an unavailable service stops this call.
    if (!endpoint) throw new Error("AW_SOCKET is required");
    if (!call.sessionID || !call.id) throw new Error("Missing OpenCode tool identity");
    call.signal.throwIfAborted();
    await source.connect();
    // A single Scope covers both callbacks and closes on failure or cancellation.
    return source.withSession({ sessionId: call.sessionID }, (session) => {
      const checked = session.wrapTool((args) => execute(args, call), {
        name,
        extractCallId: () => call.id,
        extractSignal: () => call.signal,
        extractResult: (result) => result.content ?? null,
      });
      return checked(input);
    });
  };
}

export default {
  id: "aw-tools",
  async setup(ctx) {
    const endpoint = process.env.AW_SOCKET;
    const source = LanguageSource.create({
      endpoint,
      target: "app",
      events: ["tool.before", "tool.after"],
      availability: "required",
      cwd: ctx.location.directory,
      environment: {},
    });
    await ctx.tool.transform((editor) => {
      for (const name of ["read", "write", "shell"]) {
        editor.update(name, (tool) => {
          tool.execute = checkedTool(source, endpoint, name, tool.execute);
        });
      }
    });
    return () => source.close();
  },
};
