import { cpSync, mkdirSync } from "node:fs";
import { resolve } from "node:path";

const source = resolve("dist");
const destination = resolve("../app/frontend_dist");

mkdirSync(destination, { recursive: true });
cpSync(source, destination, { recursive: true, force: true });

console.log(`Copied the React dashboard from ${source} to ${destination}.`);
