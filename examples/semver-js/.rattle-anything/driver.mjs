import { readFileSync, writeSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

let printed = "";
process.stdout.write = (chunk) => {
  printed += chunk;
  return true;
};

const loaded = await import(pathToFileURL(resolve(process.argv[2])).href);
const all = { ...loaded };
const main = loaded.default;
if (main && typeof main === "object") Object.assign(all, main);
if (typeof main === "function") all[main.name || "default"] = main;

function encode(value) {
  if (value === undefined) return '{"$undefined":true}';
  if (typeof value === "bigint") return String(value);
  if (typeof value === "number") {
    if (Number.isNaN(value)) return '{"$float":"nan"}';
    if (!Number.isFinite(value)) return value > 0 ? '{"$float":"inf"}' : '{"$float":"-inf"}';
    return Object.is(value, -0) ? "-0.0" : String(value);
  }
  if (typeof value === "function" || typeof value === "symbol") return `{"$repr":${JSON.stringify(String(value))}}`;
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (value instanceof Uint8Array) return `{"$bytes":"${Buffer.from(value).toString("base64")}"}`;
  if (value instanceof Date) return `{"$date":${JSON.stringify(Number.isNaN(+value) ? "invalid" : value.toISOString())}}`;
  if (value instanceof Set) return encode([...value]);
  if (value instanceof Map) return encode(Object.fromEntries(value));
  if (Array.isArray(value)) return `[${Array.from(value, encode).join(",")}]`;
  return `{${Object.entries(value).map(([key, item]) => `${JSON.stringify(key)}:${encode(item)}`).join(",")}}`;
}

function decode(value) {
  if (Array.isArray(value)) return value.map(decode);
  if (value === null || typeof value !== "object") return value;
  if ("$float" in value) return { nan: NaN, inf: Infinity, "-inf": -Infinity }[value.$float];
  if ("$bytes" in value) return new Uint8Array(Buffer.from(value.$bytes, "base64"));
  return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, decode(item)]));
}

if (process.argv[3] === "--describe") {
  const functions = {};
  for (const [name, value] of Object.entries(all)) {
    if (typeof value === "function" && name !== "default") functions[name] = Array(value.length).fill("any");
  }
  writeSync(1, `${JSON.stringify({ functions })}\n`);
} else {
  for (const line of readFileSync(0, "utf8").split("\n")) {
    if (!line) continue;
    const { fn, args } = JSON.parse(line);
    printed = "";
    let result;
    try {
      result = `"ok":${encode(await all[fn](...decode(args)))}`;
    } catch (error) {
      result = `"error":${JSON.stringify(error instanceof Error ? `${error.name}: ${error.message}` : String(error))}`;
    }
    writeSync(1, `{${result}${printed ? `,"printed":${JSON.stringify(printed)}` : ""}}\n`);
  }
}
process.exit(0);
