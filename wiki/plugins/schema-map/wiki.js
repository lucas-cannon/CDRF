// What the schema map does only in the wiki. index.js puts this in every page, between the lines that give it
// `schemas` (the names of the standard schemas) and `linksOpenMap` (an option in quartz.config.yaml).
//
// - The address says what is picked: `schemas/#joints`, or `schemas/#joints/rules` for a heading of its page, or a set,
//   `schemas/#set-kinematics-1-0`. So a link, a reload, and back and forward all lead to the same place.
// - The page of the schema picked (`Schemas/joints`) is loaded under the map.
// - A click on a link to a schema's page opens the map with that schema picked. The link itself stays as it is, so previews,
//   the graph, a new tab, and a reader without JavaScript get the page.
//
// Quartz sets a page up (diagrams, previews, copy buttons) on its event "nav", after undoing what it set up before. So a loaded page
// is put in at the start of "nav", as if it had always been there, and `spaNavigate(…, true)` asks for that event without a step
// in the history. This script is in the page's head, so that it hears "nav" before Quartz's own do.

const pageOf = new RegExp(`^(.*/schemas/)(${schemas.join("|")})(?:\\.html)?$`);
const mapAt = new RegExp(`/schemas/(?:index(?:\\.html)?)?#(?:set-|(?:${schemas.join("|")})(?:/|$))`); // and something picked on it
const loaded = new Map(); // a schema's name -> the body of its page, as it was written
let arriving = true; // by a link or an address, and not by a click on the map: then the map is scrolled to

const theMap = () => document.querySelector(".schema-map");
const target = (url) => decodeURIComponent(new URL(url).hash.slice(1));
const onMap = (name) => theMap()?.querySelector(`[data-schema="${CSS.escape(name)}"], [data-set="${CSS.escape(name)}"]`);
function picked() {
  const name = target(location).split("/")[0];
  return onMap(name) ? name : "";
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
  const name = picked();
  const { schema, set } = map?.querySelector('[aria-pressed="true"]')?.dataset ?? {};
  const lit = schema ?? set ?? "";
  if (name !== lit) onMap(name || lit).dispatchEvent(new MouseEvent("click", { bubbles: true }));
  const page = schemas.includes(name);
  if (page && !(setting && loaded.has(name))) return refresh(name);
  if (page) {
    const heading = document.createElement("h2");
    heading.id = heading.textContent = name;
    heading.className = "sm-title";
    map.querySelector(".sm-page").replaceChildren(heading, ...loaded.get(name).cloneNode(true).childNodes);
  } else map?.querySelector(".sm-page").replaceChildren();
  if (arriving && name) ((target(location).includes("/") && document.getElementById(target(location))) || map).scrollIntoView();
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
  if (linksOpenMap) openMap(new URL(`${folder}#${name}${page.hash && `/${page.hash.slice(1)}`}`, page));
  else window.spaNavigate(page);
}

function openMap(url) {
  const name = target(url).split("/")[0];
  arriving = true;
  if (url.pathname === location.pathname) {
    if (url.href !== location.href) history.pushState({}, "", url);
    sync();
  } else if (schemas.includes(name)) load(name, url).finally(() => window.spaNavigate(url));
  else window.spaNavigate(url);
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
  if (!link || link.target === "_blank" || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  const to = new URL(link.href, location);
  const map = mapAt.test(to.pathname + to.hash) && !document.getElementById(target(to)); // and not a heading on the page already
  const page = linksOpenMap && to.pathname !== location.pathname && pageOf.test(to.pathname);
  if (to.origin !== location.origin || !(map || page)) return;
  event.preventDefault();
  event.stopPropagation(); // Quartz would open the page, or only change the address
  if (map) openMap(to);
  else open(to);
});

// The names in the picture on a schema's own page, where there is no map to pick them on.
function name(event) {
  const at = event.target.closest("g[data-pick]");
  if (at && !at.closest(".schema-map")) open(new URL(at.dataset.pick, location));
}
document.addEventListener("click", name);
document.addEventListener("keydown", (event) => event.key === "Enter" && name(event));
