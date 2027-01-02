// Quartz plugin: gives the map in "Schemas/index", and the pictures of fields on the schemas' pages, their colours and clicks.
// schema_map.css and .js belong to the Python package, which also puts them in the page it writes for a user's own schemas
// (src/cdrf/schema_map.py). wiki.js is what only the wiki can do: show a schema's page under the map.
import { readdirSync, readFileSync } from "node:fs";

const from = (name) => readFileSync(new URL(name, import.meta.url), "utf8");
const PACKAGE = "../../../src/cdrf/";

export default function SchemaMap({ linksOpenMap = true } = {}) {
  const schemas = readdirSync(new URL(`${PACKAGE}standard/`, import.meta.url)).filter((f) => f.endsWith(".json")).map((f) => f.slice(0, -5)).sort();
  const wiki = `(() => {\nconst schemas = ${JSON.stringify(schemas)};\nconst linksOpenMap = ${Boolean(linksOpenMap)};\n${from("wiki.js")}})();`;
  return {
    name: "SchemaMap",
    htmlPlugins: () => [], // Quartz skips a transformer without a step of its own
    externalResources() {
      return {
        css: [{ content: from(`${PACKAGE}schema_map.css`) + from("wiki.css"), inline: true }],
        js: [
          { script: wiki, loadTime: "beforeDOMReady", contentType: "inline" },
          { script: from(`${PACKAGE}schema_map.js`), loadTime: "afterDOMReady", contentType: "inline" },
        ],
      };
    },
  };
}
