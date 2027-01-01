// The clicks of the schema map (schema_map.py), in the wiki and on a page of its own. All it knows is in the page:
// each box has the schemas it needs (data-needs), and each button those it lights up (data-show).
(() => {
  function setup() {
    const map = document.querySelector(".schema-map");
    if (!map || map.classList.contains("ready")) return;
    const all = (what) => [...map.querySelectorAll(what)];
    const boxes = new Map(all("[data-schema]").map((b) => [b.dataset.schema, b]));
    const needs = new Map([...boxes].map(([n, b]) => [n, new Set(b.dataset.needs.split(" ").filter(Boolean))]));
    let shown = null; // the box or button whose schemas are lit

    function show(from) {
      shown = from;
      const picked = from?.dataset.schema;
      const held = new Set(from?.dataset.show?.split(" "));
      const role = (n) => {
        if (n === picked) return "picked";
        if (held.has(n)) return "held";
        if (picked && needs.get(picked).has(n)) return "needs";
        if (picked && needs.get(n).has(picked)) return "needed";
        return null;
      };
      // An arrow is lit when both its ends are, on the same side of the one picked.
      const between = (a, b) => (a === "picked" ? b : b === "picked" || a === b ? a : null);
      const mark = (el, r) => {
        for (const c of ["picked", "held", "needs", "needed"]) el.classList.toggle(c, c === r);
        el.classList.toggle("on", !!r);
      };
      map.classList.toggle("picking", !!from);
      map.classList.toggle("one", !!picked); // a schema, not a button
      for (const [n, b] of boxes) mark(b, role(n));
      for (const a of all("[data-from]")) mark(a, between(role(a.dataset.from), role(a.dataset.to)));
      for (const r of all("[data-row]")) r.classList.toggle("on", !!role(r.dataset.row));
      for (const c of all("[data-card]")) c.classList.toggle("on", c.dataset.card === picked);
      for (const b of all("[aria-pressed]")) b.setAttribute("aria-pressed", String(b === from));
    }

    map.addEventListener("click", (event) => {
      const at = event.target.closest("[data-schema], [data-show], [data-pick]");
      if (!at) return;
      const to = at.dataset.pick ? boxes.get(at.dataset.pick) : at;
      show(to === shown ? null : to);
    });
    map.addEventListener("keydown", (event) => {
      const box = event.target.closest("[data-schema]") ?? boxes.get(event.target.closest("g[data-pick]")?.dataset.pick);
      if (event.key === "Escape") show(null);
      else if (box && (event.key === "Enter" || event.key === " ")) {
        event.preventDefault(); // a space would scroll the page
        show(box === shown ? null : box);
      }
    });
    // The single fields of the schema picked; the tick stays as set from one schema to the next. It is a button because the
    // wiki rewrites an <input> and keeps its state by itself.
    const tick = map.querySelector(".sm-tick");
    tick.addEventListener("click", () => tick.setAttribute("aria-checked", String(map.classList.toggle("fields"))));
    map.classList.add("ready");
  }
  document.addEventListener("nav", setup); // the wiki changes pages without loading them again
  setup();
})();
