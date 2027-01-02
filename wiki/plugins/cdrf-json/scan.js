// Splits CDRF JSON into coloured tokens and finds which lines each value covers.
// Most of the wiki's blocks are fragments ("ports": {…}), so nothing here needs valid JSON.
import { readFileSync } from "node:fs";

// Made from the schemas by wiki/build_vocabulary.py, which says what is in it.
const { core: CORE, schemas: SCHEMAS } = JSON.parse(readFileSync(new URL("./vocabulary.json", import.meta.url), "utf8"));
const sets = (words) => Object.fromEntries(Object.entries(words).map(([k, list]) => [k, new Set(list)]));
const core = sets(CORE);
const schemas = new Map(Object.entries(SCHEMAS).map(([name, words]) => [name, sets(words)]));

// Which words hold for a key where no schema's data is open: the core's, or else those of the schema it is most likely a field of,
// by how many of the keys inside it that schema knows. A page may show a piece of a schema's data alone.
function wordsFor(key, inside) {
  if (core.fields.has(key)) return core;
  let best = null;
  let most = -1;
  for (const words of schemas.values()) {
    const known = words.fields.has(key) ? inside.filter((k) => words.fields.has(k)).length : -1;
    if (known > most) [best, most] = [words, known];
  }
  return best;
}

// Whether a key opens a schema's data. `joints` and some others are also a field of that schema: then what is inside tells.
const opens = (key, inside) =>
  schemas.has(key) && (!inside.length || schemas.get(key).fields.has(inside[0]) || !wordsFor(key, inside));

/** Whether any part of the format has an entry of this name. */
export const isKnown = (key) => core.fields.has(key) || schemas.has(key) || [...schemas.values()].some((w) => w.fields.has(key));

const TOKEN = /"(?:[^"\\]|\\.)*"|-?\d[\d.eE+-]*|\b(?:true|false|null)\b|[{}[\],:]|\s+|[^\s"{}[\],:]+/g;

/**
 * @returns {{ tokens: {text: string, kind: string}[], ranges: Map<string, [number, number]> }}
 * `ranges` maps each path (space.node_types.Knee) to its first and last line, from 0. "" is the whole text.
 */
export function scan(text) {
  const raw = [...text.matchAll(TOKEN)].map((m) => ({ text: m[0], line: 0 }));
  let line = 0;
  for (const t of raw) {
    t.line = line;
    line += t.text.split("\n").length - 1;
  }
  const solid = raw.filter((t) => t.text.trim());
  const tokens = new Map(raw.map((t) => [t, "punct"]));
  const ranges = new Map([["", [0, line]]]);

  // The keys inside the object that opens at solid[i], at any depth, those of its own first.
  const keysIn = (i) => {
    const own = [];
    const deeper = [];
    let depth = 0;
    for (let j = i; j < solid.length; j++) {
      const c = solid[j].text;
      if (c === "{" || c === "[") depth++;
      else if (c === "}" || c === "]") depth--;
      else if (c[0] === '"' && solid[j + 1]?.text === ":") (depth === 1 ? own : deeper).push(c.slice(1, -1));
      if (!depth) break;
    }
    return [...own, ...deeper];
  };

  // Each frame is one open { or [. A fragment starts inside an object with no key of its own. `words` are those of the schema
  // whose data is open, if any; `names` says that the keys of this object are names.
  const stack = [{ open: "{", path: [], field: null, names: false, key: null, words: null }];
  const top = () => stack[stack.length - 1];
  const here = (f) => (f.open === "[" ? [...f.path, String(f.index)] : f.key ? [...f.path, f.key.text] : f.path);
  const close = (f, endLine) => {
    if (f.key) ranges.set(here(f).join("."), [f.key.line, endLine]);
    f.key = null;
  };

  solid.forEach((t, i) => {
    const f = top();
    const next = solid[i + 1]?.text;
    const c = t.text;
    if (c === "{" || c === "[") {
      const path = here(f);
      if (f.open === "[") f.key = { text: String(f.index), line: t.line };
      // A list's items belong to the same field as the list; only an object starts a new one.
      const field = f.open === "[" ? f.field : f.key?.isName ? null : (f.key?.text ?? null);
      const names = c === "{" && f.open === "{" && !!f.key && !f.key.isName && !!f.key.words?.maps.has(f.key.text) && !f.key.opens;
      // What is inside is read with the words its key was read with: a schema's own, once its data is open.
      const words = f.open === "{" && f.key && !f.key.isName ? (f.key.words === core ? null : f.key.words) : f.words;
      stack.push({ open: c, path, field, names, key: null, index: 0, words });
    } else if (c === "}" || c === "]") {
      if (stack.length > 1) stack.pop();
      close(top(), t.line);
    } else if (c === ",") {
      f.key = null;
      f.index++;
    } else if (c[0] === '"' && next === ":" && f.open === "{") {
      const key = c.slice(1, -1);
      const isName = f.names || (stack.length === 1 && !isKnown(key));
      const inside = solid[i + 2]?.text === "{" ? keysIn(i + 2) : [];
      const isOpening = !isName && !f.words && opens(key, inside);
      const words = isName ? null : (isOpening ? schemas.get(key) : (f.words ?? wordsFor(key, inside)));
      f.key = { text: key, line: t.line, isName, words, opens: isOpening };
      const after = solid[i + 2]?.text;
      const inner = solid[i + 3]?.text ?? "";
      const section = after === "{" || (after === "[" && /^[{[…]/.test(inner));
      tokens.set(t, isName ? "name" : section ? "section" : "field");
    } else if (c !== ":") {
      const key = f.open === "[" ? f.field : f.key && !f.key.isName ? f.key.text : f.key ? f.field : null;
      if (c[0] === '"') {
        const value = c.slice(1, -1);
        const words = (f.open === "{" && f.key && !f.key.isName ? f.key.words : null) ?? f.words ?? wordsFor(key, []);
        if (core.exprs.has(key) || /^(re:|@)/.test(value)) tokens.set(t, "expr");
        else if (words?.refs.has(key) && !(words === core && core.words.has(value))) tokens.set(t, "name");
        else tokens.set(t, "string");
      } else if (/^(-?\d|true$|false$|null$)/.test(c)) tokens.set(t, "number");
      if (f.open === "{") close(f, t.line);
    }
  });

  // Pick ${…} out of longer strings, so `"${0.03 * scale}"` is an expression in quotes.
  const out = [];
  for (const t of raw) {
    const kind = tokens.get(t);
    if (kind !== "string") out.push({ text: t.text, kind });
    else
      for (const part of t.text.split(/(\$\{[^}]*\})/))
        if (part) out.push({ text: part, kind: part.startsWith("${") ? "expr" : "string" });
  }
  return { tokens: out, ranges };
}
