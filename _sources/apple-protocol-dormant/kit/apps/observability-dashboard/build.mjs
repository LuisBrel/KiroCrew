import { cp, mkdir, rm } from "node:fs/promises";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const dist = join(here, "dist");
await rm(dist, { recursive: true, force: true });
await mkdir(join(dist, "assets"), { recursive: true });
const result = spawnSync("tsc", ["-p", join(here, "tsconfig.json")], { stdio: "inherit" });
if (result.status !== 0) process.exit(result.status ?? 1);
await cp(join(here, "index.html"), join(dist, "index.html"));
await cp(join(here, "styles.css"), join(dist, "styles.css"));
console.log(JSON.stringify({ status: "PASS", output: dist }));
