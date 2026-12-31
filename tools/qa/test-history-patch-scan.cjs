const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const { scanCommitPatches } = require("./history-patch-scan.cjs");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "history-scan-test-"));
try {
  const git = (...args) => execFileSync("git", ["-C", dir, ...args], { encoding: "utf8", stdio: ["ignore","pipe","pipe"] });
  git("init", "-q");
  git("config", "user.email", "fixture@example.invalid");
  git("config", "user.name", "Fixture");
  fs.writeFileSync(path.join(dir,"alpha.txt"), "FIRST_SENTINEL\n" + "A".repeat(6000) + "\n");
  fs.writeFileSync(path.join(dir,"beta [literal].txt"), "SECOND_SENTINEL\n" + "B".repeat(6000) + "\n");
  git("add", ".");
  git("commit", "-qm", "fixture");
  const head = git("rev-parse","HEAD").trim();
  let patches = [];
  assert.equal(scanCommitPatches(dir, head, p => patches.push(p), 10000), "per-path");
  assert.equal(patches.length, 2);
  assert(patches.some(p => p.includes("FIRST_SENTINEL")));
  assert(patches.some(p => p.includes("SECOND_SENTINEL")));
  assert.throws(() => scanCommitPatches(dir, head, () => {}, 1000));
  assert.throws(() => scanCommitPatches(dir, "missing", () => {}));
  console.log("HISTORY_PATCH_SCAN_TEST=PASS");
} finally { fs.rmSync(dir, { recursive: true, force: true }); }
