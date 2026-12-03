"use strict";

const fs = require("node:fs");
const path = require("node:path");
const prompt = require("../src/neuroharuko/character.js");

function install(root, character) {
  if (!root || !/^[A-Za-z][A-Za-z0-9_-]*$/.test(character)) {
    throw new Error('Usage: node tools/install_haruko_prompt.cjs "NeuroMita directory" Cappie');
  }
  const base = fs.realpathSync(root);
  if (!fs.statSync(path.join(base, "run.py")).isFile()) throw new Error("Missing NeuroMita run.py");
  const characterDir = path.join(base, "Prompts", character);
  if (fs.realpathSync(characterDir).toLowerCase() !== characterDir.toLowerCase() ||
      !fs.statSync(characterDir).isDirectory()) throw new Error("Expected an existing character directory inside Prompts");
  const destination = path.join(characterDir, "Haruko");
  if (fs.existsSync(destination)) throw new Error(`The Haruko prompt set already exists: ${destination}`);
  const temporary = fs.mkdtempSync(path.join(characterDir, ".haruko-"));
  try {
    fs.writeFileSync(path.join(temporary, "main_template.txt"), "support_intents=False\n\n" + prompt + "\n");
    fs.writeFileSync(path.join(temporary, "config.json"), "{}\n");
    fs.writeFileSync(path.join(temporary, "info.json"), JSON.stringify({
      character, author: "NeuroHaruko", version: "1.0", description: "Compact Haruko character prompt for the AI sandbox.",
    }, null, 2) + "\n");
    fs.renameSync(temporary, destination);
  } finally {
    for (const name of ["main_template.txt", "config.json", "info.json"]) {
      const file = path.join(temporary, name);
      if (fs.existsSync(file)) fs.unlinkSync(file);
    }
    if (fs.existsSync(temporary)) fs.rmdirSync(temporary);
  }
  return destination;
}

try {
  console.log(install(process.argv[2], process.argv[3] || "Cappie"));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
