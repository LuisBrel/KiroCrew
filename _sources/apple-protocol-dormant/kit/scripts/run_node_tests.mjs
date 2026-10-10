import { spawnSync } from "node:child_process";

const selection = process.argv[2] ?? "all";
const run = (command, args) => {
  const result = spawnSync(command, args, { stdio: "inherit" });
  if (result.status !== 0) process.exit(result.status ?? 1);
};
if (selection === "all" || selection === "dashboard") {
  run("node", ["apps/observability-dashboard/build.mjs"]);
  run("node", ["--test", "apps/observability-dashboard/tests/state.test.mjs"]);
}
if (selection === "all" || selection === "mcp") {
  run("node", ["packages/secure-mcp-gateway/build.mjs"]);
  run("node", ["--test", "packages/secure-mcp-gateway/tests/security.test.mjs"]);
}
