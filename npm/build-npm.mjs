// Assemble the npm package's data files from the generated exports.
//
// The npm package ships copies of dist/catalogue.json and dist/oscal-catalog.json, which are
// themselves generated from the Python source of truth. This script only copies; run
// `cra-controls export --format=all --write` first so the sources are current. A CI check
// (verify) fails if the copies drift from the committed exports.

import { readFileSync, writeFileSync, copyFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const repo = join(here, "..");

const files = [
  ["dist/catalogue.json", "catalogue.json"],
  ["dist/oscal-catalog.json", "oscal-catalog.json"],
  ["DISCLAIMER.md", "DISCLAIMER.md"],
];

const mode = process.argv[2] ?? "build";

let drift = false;
for (const [src, dest] of files) {
  const srcPath = join(repo, src);
  const destPath = join(here, dest);
  if (mode === "verify") {
    const a = readFileSync(srcPath, "utf8");
    const b = readFileSync(destPath, "utf8");
    if (a !== b) {
      console.error(`drift: ${dest} differs from ${src}`);
      drift = true;
    }
  } else {
    copyFileSync(srcPath, destPath);
    console.error(`copied ${src} -> npm/${dest}`);
  }
}

if (mode === "verify" && drift) {
  console.error("run: node npm/build-npm.mjs   (after cra-controls export --format=all --write)");
  process.exit(1);
}
