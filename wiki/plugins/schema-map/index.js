// Quartz plugin: gives the page "Reference/Schema map" its colours and its clicks. Both files belong to the Python package,
// which also puts them in the page it writes for a user's own schemas (src/cdrf/schema_map.py).
import { readFileSync } from "node:fs";

const from = (name) => readFileSync(new URL(`../../../src/cdrf/${name}`, import.meta.url), "utf8");

export default function SchemaMap() {
  return {
    name: "SchemaMap",
    htmlPlugins: () => [], // Quartz skips a transformer without a step of its own
    externalResources() {
      return {
        css: [{ content: from("schema_map.css"), inline: true }],
        js: [{ script: from("schema_map.js"), loadTime: "afterDOMReady", contentType: "inline" }],
      };
    },
  };
}
