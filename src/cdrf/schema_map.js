// The clicks of the schema map (schema_map.py), in the wiki and on a page of its own. All it knows is in the page: each box has
// the schemas it needs (data-needs), each button those it lights up (data-show), and a name or a link the one it picks (data-pick).
// It keeps nothing of its own, since the wiki may put a page back to how it was written; the event "picked" says what is picked:
// a schema, a set by what the address calls it (data-set), or nothing that has an address.
(() => {
  const all = (map, what) => [...map.querySelectorAll(what)];

  function show(map, from) {
    const boxes = new Map(all(map, "[data-schema]").map((b) => [b.dataset.schema, b]));
    const needs = new Map([...boxes].map(([n, b]) => [n, new Set(b.dataset.needs.split(" ").filter(Boolean))]));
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
    for (const a of all(map, "[data-from]")) mark(a, between(role(a.dataset.from), role(a.dataset.to)));
    for (const r of all(map, "[data-row]")) r.classList.toggle("on", !!role(r.dataset.row));
    for (const c of all(map, "[data-card]")) c.classList.toggle("on", c.dataset.card === picked);
    for (const b of all(map, "[aria-pressed]")) b.setAttribute("aria-pressed", String(b === from));
    map.querySelector(".sm-said").textContent = from?.title ? `${from.textContent}: ${from.title}` : "";
    map.dispatchEvent(new CustomEvent("picked", { bubbles: true, detail: picked ?? from?.dataset.set ?? "" }));
  }

  // A box or a button that is lit goes out again; a name or a link only ever picks.
  function press(map, at) {
    if (at.dataset.pick) show(map, map.querySelector(`[data-schema="${at.dataset.pick}"]`));
    else show(map, at.getAttribute("aria-pressed") === "true" ? null : at);
  }

  document.addEventListener("click", (event) => {
    const at = event.target.closest("[data-schema], [data-show], [data-pick]");
    const map = at?.closest(".schema-map");
    if (!map) return;
    press(map, at);
    if (!at.hash) return;
    event.preventDefault(); // the address would go on naming this one after another is picked
    document.getElementById(at.hash.slice(1)).scrollIntoView();
  });
  document.addEventListener("keydown", (event) => {
    const map = event.target.closest(".schema-map");
    if (!map) return;
    const at = event.target.closest("g[data-schema], g[data-pick]"); // what is no button or link, and so has no keys
    if (event.key === "Escape") show(map, null);
    else if (at && (event.key === "Enter" || event.key === " ")) {
      event.preventDefault(); // a space would scroll the page
      press(map, at);
    }
  });
  document.querySelector(".schema-map")?.classList.add("ready");
})();
