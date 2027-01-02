import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { isKnown, scan } from "./scan.js";

const kinds = (text) =>
  Object.fromEntries(
    scan(text)
      .tokens.filter((t) => t.kind !== "punct")
      .map((t) => [t.text, t.kind]),
  );
const walker = readFileSync(new URL("../../../examples/walker.cdrf", import.meta.url), "utf8").trimEnd();

test("names, sections and plain fields differ", () => {
  const k = kinds('"knee_foot": {"joints": {"joints": {"hinge": {"type": "revolute", "axis": [0, 1, 0]}}, "moves": "foot"}}');
  assert.deepEqual(k, {
    '"knee_foot"': "name",
    '"joints"': "section",
    '"hinge"': "name",
    '"type"': "field",
    '"revolute"': "string",
    '"axis"': "field",
    '"moves"': "field",
    '"foot"': "name",
    0: "number",
    1: "number",
  });
});

test("references, patterns and expressions", () => {
  const k = kinds('"e1": {"type": "knee_knee"}, "on": {"node": ["Knee", "@feet"]}, "expr": "length > 1", "xyz": ["${length}", 0], "unit": "m"');
  assert.equal(k['"knee_knee"'], "name");
  assert.equal(k['"Knee"'], "name");
  assert.equal(k['"@feet"'], "expr");
  assert.equal(k['"length > 1"'], "expr");
  assert.equal(k["${length}"], "expr");
  assert.equal(k['"m"'], "string");
});

test("a field is read as its schema means it", () => {
  // friction holds numbers by joint in joint_dynamics, and is a class in contact
  assert.equal(kinds('"joint_dynamics": {"friction": {"hinge": 0.1}}')['"hinge"'], "name");
  assert.equal(kinds('"contact": {"surface": {"friction": {"static": 0.1}}}')['"static"'], "field");
});

test("a piece of a schema's data alone", () => {
  assert.equal(kinds('"drives": {"motor": {"joint": "hinge"}}')['"motor"'], "name");
  assert.equal(kinds('"drives": {"drives": {"motor": {"joint": "hinge"}}}')['"drives"'], "section");
  assert.equal(kinds('"friction": {"static": 1.5}')['"static"'], "field");
  assert.equal(kinds('"ports": {"in": {"type": "knee_in"}}')['"in"'], "name");
});

test("what the format does not have is left as it is", () => {
  const k = kinds('"bodies": {"links": {"geom": "x"}}, "space": {"gravity": 1}');
  assert.equal(k['"geom"'], "field");
  assert.equal(k['"gravity"'], "field");
});

test("the walker's keys are names where its author chose them, and known where not", () => {
  const { tokens } = scan(walker);
  const solid = tokens.filter((t) => t.text.trim());
  const keys = solid.filter((t, i) => solid[i + 1]?.text === ":");
  const named = new Set(keys.filter((t) => t.kind === "name").map((t) => t.text.slice(1, -1)));
  for (const name of ["Knee", "Foot/Flat", "plastic", "scale", "length", "slot0", "ball", "hinge", "motor", "tip", "walker", "l0", "e1", "left_leg"])
    assert.ok(named.has(name), name);
  for (const t of keys.filter((t) => t.kind !== "name")) assert.ok(isKnown(t.text.slice(1, -1)), t.text);
  for (const word of ["graph", "frames", "xyz", "geometry", "version", "port_type", "expr"]) assert.ok(!named.has(word), word);
});

test("the text survives, fragments included", () => {
  for (const text of [walker, '"a": {…},\n"b": […', "]}"])
    assert.equal(scan(text).tokens.map((t) => t.text).join(""), text);
});

test("ranges match the walker, parsed", () => {
  const { ranges } = scan(walker);
  const lines = walker.split("\n");
  const paths = [];
  (function walk(value, path) {
    if (value === null || typeof value !== "object") return;
    for (const [key, child] of Object.entries(value)) {
      if (!Array.isArray(value)) paths.push([...path, key]);
      walk(child, [...path, key]);
    }
  })(JSON.parse(walker), []);
  for (const path of paths) {
    const [start, end] = ranges.get(path.join("."));
    assert.ok(lines[start].includes(`"${path.at(-1)}"`), path.join("."));
    assert.ok(start <= end && end < lines.length);
  }
  assert.deepEqual(ranges.get(""), [0, lines.length - 1]);
});
