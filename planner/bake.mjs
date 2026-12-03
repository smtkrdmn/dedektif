// Bake a shot plan into per-frame camera data for Blender.
// Usage: node planner/bake.mjs planner/shots/p1_open10.json renders/plans/p1_open10.frames.json
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname } from "node:path";
import { bake } from "./plan.js";

const [src, out] = process.argv.slice(2);
const baked = bake(JSON.parse(readFileSync(src, "utf8")));
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, JSON.stringify(baked));
console.log(`baked ${baked.frames.length} frames -> ${out}`);
