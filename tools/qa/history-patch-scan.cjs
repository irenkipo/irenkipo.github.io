const { spawnSync } = require("node:child_process");

function scanCommitPatches(root, commit, consume, maxBuffer = 256 * 1024 * 1024) {
  const run = (args, limit = maxBuffer) => spawnSync("git", ["-C", root, ...args], { encoding: "utf8", maxBuffer: limit });
  const patch = run(["log", "-1", "--patch", "--no-ext-diff", "--text", "--format=commit:%H", commit]);
  if (!patch.error && patch.status === 0) { consume(patch.stdout); return "complete"; }
  // Only buffer exhaustion can use the lossless per-path fallback. All other
  // Git errors and any failed individual patch remain fatal.
  if (patch.error?.code !== "ENOBUFS") throw new Error("Unable to scan Git history content for " + commit + ": " + (patch.error?.code || patch.status));
  const names = run(["diff-tree", "--root", "-r", "-m", "--no-commit-id", "--name-only", "--no-renames", "-z", commit], 256 * 1024 * 1024);
  if (names.error || names.status !== 0) throw new Error("Unable to enumerate oversized commit " + commit);
  const paths = [...new Set(names.stdout.split("\0").filter(Boolean))];
  if (!paths.length) throw new Error("Oversized commit has no enumerable paths " + commit);
  for (const file of paths) {
    const part = run(["--literal-pathspecs", "show", "--patch", "--no-ext-diff", "--text", "--no-renames", "--format=commit:%H", commit, "--", file]);
    if (part.error || part.status !== 0) throw new Error("Unable to scan individual history patch " + commit + " (" + (part.error?.code || part.status) + ")");
    consume(part.stdout);
  }
  return "per-path";
}
module.exports = { scanCommitPatches };
