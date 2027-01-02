// What the schema map does only in the wiki. index.js puts this in every page, between the lines that give it
// `schemas` (the names of the standard schemas) and `linksOpenMap` (an option in quartz.config.yaml).
//
// - The address says which schema is picked: `Schemas/#joints`, or `Schemas/#joints/rules` for a heading of its page. So a link,
//   a reload, and back and forward all lead to the same place.
// - The page of the schema picked (`Schemas/joints`) is loaded under the map.
// - A click on a link to a schema's page opens the map with that schema picked. The link itself stays as it is, so previews,
//   the graph, a new tab, and a reader without JavaScript get the page.
//
// Quartz sets a page up (diagrams, previews, copy buttons) on its event "nav", after undoing what it set up before. So a loaded page
// is put in at the start of "nav", as if it had always been there, and `spaNavigate(…, true)` asks for that event without a step
// in the history. This script is in the page's head, so that it hears "nav" before Quartz's own do.

const pageOf = new RegExp(`^(.*/schemas/)(${schemas.join("|")})(?:\\.html)?$`);
const loaded = new Map(); // a schema's name -> the body of its page, as it was written
let arriving = true; // by a link or an address, and not by a click on the map: then the map is scrolled to

const theMap = () => document.querySelector(".schema-map");
const target = (url) => decodeURIComponent(new URL(url).hash.slice(1));
function picked() {
  const name = target(location).split("/")[0];
  return schemas.includes(name) ? name : "";
}

async function load(name, folder) {
  if (loaded.has(name)) return;
  const at = new URL(name, folder);
  const answer = await fetch(at);
  if (!answer.ok) throw new Error(`${at}: ${answer.status}`);
  const page = new DOMParser().parseFromString(await answer.text(), "text/html");
  const body = page.querySelector("article .markdown-rendered") ?? page.querySelector("article");
  // Its headings get the schema's name in front, as the map's page has headings too; its links were written for another address.
  for (const h of body.querySelectorAll("h1, h2, h3, h4, h5, h6")) if (h.id) h.id = `${name}/${h.id}`;
  for (const what of ["href", "src"])
    for (const el of body.querySelectorAll(`[${what}]`)) {
      const to = el.getAttribute(what);
      if (to.startsWith("#")) el.setAttribute(what, `#${name}/${to.slice(1)}`);
      else if (!/^([a-z]+:|\/)/i.test(to)) el.setAttribute(what, new URL(to, at).href);
    }
  loaded.set(name, body);
}

// Make the page say what the address says. `setting`: Quartz is about to set the page up, so the loaded page can go in.
function sync(setting) {
  const map = theMap();
  const name = map ? picked() : "";
  const lit = map?.querySelector(".sm-box.picked")?.dataset.schema ?? "";
  if (name !== lit) map.querySelector(`[data-schema="${name || lit}"]`).dispatchEvent(new MouseEvent("click", { bubbles: true }));
  if (name && !(setting && loaded.has(name))) return refresh(name);
  if (name) {
    const heading = document.createElement("h2");
    heading.id = heading.textContent = name;
    heading.className = "sm-title";
    map.querySelector(".sm-page").replaceChildren(heading, ...loaded.get(name).cloneNode(true).childNodes);
    if (arriving) ((target(location).includes("/") && document.getElementById(target(location))) || map).scrollIntoView();
  } else map?.querySelector(".sm-page").replaceChildren();
  arriving = false;
}

function refresh(name) {
  load(name, location).then(
    // Another schema may be picked by now, or another page open. If Quartz is busy, its own "nav" is still to come.
    () => theMap() && picked() === name && window.spaNavigate(new URL(location), true),
    () => location.assign(new URL(name, location)), // it can't be loaded: open the page itself
  );
}

// Go to a schema's page, or to the map with that schema picked.
function open(page) {
  const [, folder, name] = pageOf.exec(page.pathname);
  if (!linksOpenMap) return window.spaNavigate(page);
  const url = new URL(`${folder}#${name}${page.hash && `/${page.hash.slice(1)}`}`, page);
  arriving = true;
  if (url.pathname === location.pathname) {
    if (url.href !== location.href) history.pushState({}, "", url);
    sync();
  } else load(name, url).finally(() => window.spaNavigate(url));
}

document.addEventListener("nav", () => sync(true));

// A click on the map, which has lit it up already.
document.addEventListener("picked", (event) => {
  if (event.detail === picked()) return;
  history.pushState({}, "", event.detail ? `#${event.detail}` : location.pathname + location.search);
  sync();
});

document.addEventListener("click", (event) => {
  const link = event.target.closest("a[href]");
  if (!linksOpenMap || !link || link.target === "_blank") return;
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  const page = new URL(link.href, location);
  if (page.origin !== location.origin || page.pathname === location.pathname || !pageOf.test(page.pathname)) return;
  event.preventDefault();
  event.stopPropagation(); // Quartz would open the page
  open(page);
});

// The names in the picture on a schema's own page, where there is no map to pick them on.
function name(event) {
  const at = event.target.closest("g[data-pick]");
  if (at && !at.closest(".schema-map")) open(new URL(at.dataset.pick, location));
}
document.addEventListener("click", name);
document.addEventListener("keydown", (event) => event.key === "Enter" && name(event));
