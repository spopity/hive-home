"use strict";
const $ = (id) => document.getElementById(id);
let D = null;

function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) if (v != null) k === "style" ? e.style.cssText = v : e.setAttribute(k, v);
  e.append(...kids.filter((k) => k != null));
  return e;
}
const host = (u) => { const x = new URL(u); return x.host; };

function look(x) {
  const st = D.status[x.id];
  return !st ? ["", "not checked yet"] : st.up ? ["up", `up, answered in ${st.ms} ms`] : ["down", "not answering"];
}

function card(x, color, cat) {
  const checked = x.url && x.check !== false, [state, label] = checked ? look(x) : ["", ""];
  const foot = el("span", { class: "foot" },
    x.url ? el("span", { class: "host" }, host(x.url)) : el("span", {}, `Runs ${x.where}`),
    x.why ? el("span", { class: "why" }, x.why) : null,
    x.mine ? el("span", { class: "tag" }, "Built here") : null);
  const kids = [el("span", { class: "ico", "aria-hidden": "true" }, x.icon), el("b", {}, x.name), el("p", { class: "about" }, x.about), foot];
  if (checked) kids.push(el("span", { class: `dot ${state}`, title: label }, el("span", { class: "sr" }, label)));
  const c = x.url
    ? el("a", { class: `card ${state}`, href: x.url, style: `--c:${color}`, "data-id": checked ? x.id : null, "data-search": `${x.name} ${x.about} ${host(x.url)} ${cat}`.toLowerCase() }, ...kids)
    : el("div", { class: "card still", style: `--c:${color}`, "data-search": `${x.name} ${x.about} ${cat}`.toLowerCase() }, ...kids);
  if (x.away) foot.append(el("a", { class: "away", href: x.away, title: "Through Tailscale, works away from home" }, "Away from home ↗"));
  return c;
}

function render() {
  const groups = D.categories.map((c) => ({ ...c, links: D.links.filter((x) => x.cat === c.id) })).filter((c) => c.links.length);
  $("chips").replaceChildren(...groups.map((c) => el("a", { class: "chip", href: `#${c.id}`, style: `--c:${c.color}` }, `${c.icon} ${c.name}`, el("span", {}, c.links.length))));
  $("sections").replaceChildren(...groups.map((c) => el("section", { id: c.id, "aria-labelledby": `h-${c.id}` },
    el("h2", { id: `h-${c.id}`, style: `--c:${c.color}` }, el("i", { "aria-hidden": "true" }, c.icon), c.name),
    el("p", {}, c.about),
    el("div", { class: "grid" }, ...c.links.map((x) => card(x, c.color, c.name))))));
  summary();
  filter();
}

function summary() {
  const checked = D.links.filter((x) => x.url && x.check !== false && D.status[x.id]);
  const down = checked.filter((x) => !D.status[x.id].up);
  const p = $("summary");
  p.className = "pill " + (!checked.length ? "" : down.length ? "bad" : "ok");
  p.textContent = !checked.length ? "Checking…" : down.length ? `${down.length} not answering: ${down.map((x) => x.name).join(", ")}` : `All ${checked.length} pages up`;
}

function filter() {
  const q = $("q").value.trim().toLowerCase();
  let shown = 0;
  for (const s of document.querySelectorAll("section")) {
    let n = 0;
    for (const c of s.querySelectorAll(".card")) {
      const hit = !q || c.dataset.search.includes(q);
      c.hidden = !hit; n += hit;
    }
    s.hidden = !n; shown += n;
  }
  $("empty").hidden = shown > 0;
  $("chips").hidden = !!q;
}

async function load() {
  try {
    const r = await fetch("api/links", { cache: "no-store" });
    if (!r.ok) throw new Error(`error ${r.status}`);
    const first = !D;
    D = await r.json();
    $("error").hidden = true;
    if (first) return render();
    // Later refreshes only touch the dots, so nothing moves under the finger or loses focus.
    for (const c of document.querySelectorAll("a.card[data-id]")) {
      const [state, label] = look(D.links[c.dataset.id]), dot = c.querySelector(".dot");
      c.classList.toggle("up", state === "up"); c.classList.toggle("down", state === "down");
      dot.className = `dot ${state}`; dot.title = label; dot.firstChild.textContent = label;
    }
    summary();
  } catch (e) { $("error").textContent = `Can't load the links (${e.message})`; $("error").hidden = false; }
}

$("q").addEventListener("input", filter);
$("q").addEventListener("keydown", (e) => {
  if (e.key === "Enter") { const a = document.querySelector("a.card:not([hidden])"); if (a) location.href = a.href; }
  if (e.key === "Escape") { $("q").value = ""; filter(); $("q").blur(); }
});
document.addEventListener("keydown", (e) => {
  if (e.key === "/" && document.activeElement !== $("q")) { e.preventDefault(); $("q").focus(); }
});
load();
setInterval(() => { if (!document.hidden) load(); }, 60000);
