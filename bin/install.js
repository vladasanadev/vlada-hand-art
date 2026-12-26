#!/usr/bin/env node
// Installs the vlada-hand-art skill into Claude Code's skills folder.
//
//   npx github:vladasanadev/vlada-hand-art            -> ~/.claude/skills/vlada-hand-art
//   npx github:vladasanadev/vlada-hand-art --project  -> ./.claude/skills/vlada-hand-art
//   npx github:vladasanadev/vlada-hand-art --dir PATH -> PATH/vlada-hand-art
//   add --setup to also build the Python env (runs setup.sh)
"use strict";
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");

const NAME = "vlada-hand-art";
const SRC = path.join(__dirname, "..", "skills", NAME);
const args = process.argv.slice(2);

if (args.includes("-h") || args.includes("--help")) {
  console.log(`usage: npx github:vladasanadev/${NAME} [--project | --dir PATH] [--setup]`);
  process.exit(0);
}

let base = path.join(os.homedir(), ".claude", "skills");
if (args.includes("--project")) base = path.join(process.cwd(), ".claude", "skills");
const di = args.indexOf("--dir");
if (di !== -1) {
  if (!args[di + 1]) {
    console.error("--dir needs a path");
    process.exit(1);
  }
  base = path.resolve(args[di + 1]);
}
const dest = path.join(base, NAME);

// never ship local build products or renders along with the skill
const SKIP = new Set([".venv", ".cache", "out", "__pycache__", ".DS_Store"]);
const skip = (p) => {
  const rel = path.relative(SRC, p);
  if (rel === path.join("bin", "cutout")) return true;
  return rel.split(path.sep).some((part) => SKIP.has(part));
};

fs.mkdirSync(base, { recursive: true });
fs.cpSync(SRC, dest, { recursive: true, force: true, filter: (p) => !skip(p) });
for (const f of ["setup.sh", "scripts/render.py", "scripts/prepare.py", "scripts/transcribe.py", "scripts/voiceover.py",
                 "scripts/masks.py", "scripts/cut_art.py"]) {
  const p = path.join(dest, f);
  if (fs.existsSync(p)) fs.chmodSync(p, 0o755);
}
console.log(`installed ${NAME} -> ${dest}`);

if (args.includes("--setup")) {
  const r = spawnSync("bash", [path.join(dest, "setup.sh")], { stdio: "inherit" });
  process.exit(r.status ?? 1);
} else {
  console.log(`next: bash "${path.join(dest, "setup.sh")}"   (or just ask Claude - it runs setup on first use)`);
}
