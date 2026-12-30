// Shared code: team info, data loading, nav, and the head-to-head ranking game used by two pages.
// Visitor counter: make a free account at goatcounter.com and put your code here, like "sundayledger".
const GOATCOUNTER = "";
// If anything fails while loading, say so on the page instead of leaving it blank.
function showError(e) {
  if (document.getElementById("loaderr")) return;
  const m = document.querySelector("main"); if (!m) return;
  console.error(e);
  m.insertAdjacentHTML("afterbegin", `<div id="loaderr" class="card" role="alert" style="border-color:var(--acc);margin-bottom:18px"><b>Couldn't load the latest numbers.</b> Try refreshing the page. If it keeps happening, the site may be in the middle of its update, so give it a few minutes.</div>`);
}
addEventListener("unhandledrejection", (ev) => showError(ev.reason)); addEventListener("error", (ev) => { if (/ResizeObserver loop/.test(ev.message || "")) return; showError(ev.error || ev.message); });   // that one is a harmless browser warning from the photo resizing
if (GOATCOUNTER) { const s = document.createElement("script"); s.async = true; s.src = "//gc.zgo.at/count.js"; s.dataset.goatcounter = `https://${GOATCOUNTER}.goatcounter.com/count`; document.head.append(s); }
const TEAMS = {
  ARI: ["Arizona", "Cardinals", "#9B1B48", "#FFB612"], ATL: ["Atlanta", "Falcons", "#E0102F", "#101820"],
  BAL: ["Baltimore", "Ravens", "#5A2FB8", "#9E7C0C"], BUF: ["Buffalo", "Bills", "#1D5BD6", "#C60C30"],
  CAR: ["Carolina", "Panthers", "#0E9BE0", "#101820"], CHI: ["Chicago", "Bears", "#C2410C", "#0B162A"],
  CIN: ["Cincinnati", "Bengals", "#FF7A1A", "#101820"], CLE: ["Cleveland", "Browns", "#8B4A1C", "#FF3C00"],
  DAL: ["Dallas", "Cowboys", "#7F96B2", "#869397"], DEN: ["Denver", "Broncos", "#FF5A1F", "#002244"],
  DET: ["Detroit", "Lions", "#0077C8", "#B0B7BC"], GB: ["Green Bay", "Packers", "#1F7A4A", "#FFB612"],
  HOU: ["Houston", "Texans", "#9E1B32", "#A71930"], IND: ["Indianapolis", "Colts", "#2F5FA8", "#A2AAAD"],
  JAX: ["Jacksonville", "Jaguars", "#00858F", "#D7A22A"], KC: ["Kansas City", "Chiefs", "#F0203F", "#FFB81C"],
  LA: ["Los Angeles", "Rams", "#FFC20E", "#FFA300"], LAC: ["Los Angeles", "Chargers", "#38B6FF", "#FFC20E"],
  LV: ["Las Vegas", "Raiders", "#9AA3A8", "#A5ACAF"], MIA: ["Miami", "Dolphins", "#00B5B8", "#FC4C02"],
  MIN: ["Minnesota", "Vikings", "#8A48D8", "#FFC62F"], NE: ["New England", "Patriots", "#2B4C8C", "#C60C30"],
  NO: ["New Orleans", "Saints", "#C9A45C", "#D3BC8D"], NYG: ["New York", "Giants", "#0A3FA8", "#A71930"],
  NYJ: ["New York", "Jets", "#18A35F", "#FFFFFF"], PHI: ["Philadelphia", "Eagles", "#2E6B64", "#A5ACAF"],
  PIT: ["Pittsburgh", "Steelers", "#FFB612", "#FFB612"], SF: ["San Francisco", "49ers", "#D21F2E", "#B3995D"],
  SEA: ["Seattle", "Seahawks", "#69BE28", "#69BE28"], TB: ["Tampa Bay", "Buccaneers", "#8E8579", "#34302B"],
  TEN: ["Tennessee", "Titans", "#5BA4E6", "#4B92DB"], WAS: ["Washington", "Commanders", "#8C1D3A", "#FFB612"],
};
// teams that moved or were renamed are stored under today's code; show the old name in those seasons
const OLD = { LV: [2019, "Oakland"], LAC: [2016, "San Diego"], LA: [2015, "St. Louis"] };
const city = (t, y) => (OLD[t] && y && y <= OLD[t][0] ? OLD[t][1] : TEAMS[t][0]);
const fullName = (t, y) => (t === "WAS" && y && y <= 2021 ? "Washington" : `${city(t, y)} ${TEAMS[t][1]}`);
const shortName = (t, y) => (t === "WAS" && y && y <= 2021 ? "Washington" : TEAMS[t][1]);
// contrast helpers (WCAG relative luminance)
function lum(h) { const c = [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; }
function contrast(a, b) { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
const onColor = (c) => (contrast(c, "#ffffff") >= contrast(c, "#0e1116") ? "#ffffff" : "#0e1116"); // text that reads best on a team color
const isDark = () => document.documentElement.dataset.theme === "dark";
const pageBg = () => (isDark() ? "#0e1116" : "#ffffff");
// each team's line color: one distinctive color per team, picked to read on both light and dark pages: [light, dark]
const LINE = {
  ARI: ["#9B1B48", "#9B1B48"], ATL: ["#E0102F", "#E0102F"], BAL: ["#5A2FB8", "#5A2FB8"], BUF: ["#1D5BD6", "#1D5BD6"],
  CAR: ["#0E9BE0", "#0E9BE0"], CHI: ["#C2410C", "#C2410C"], CIN: ["#FF7A1A", "#FF7A1A"], CLE: ["#8B4A1C", "#8B4A1C"],
  DAL: ["#7F96B2", "#7F96B2"], DEN: ["#FF5A1F", "#FF5A1F"], DET: ["#0077C8", "#0077C8"], GB: ["#1F7A4A", "#1F7A4A"],
  HOU: ["#9E1B32", "#9E1B32"], IND: ["#2F5FA8", "#2F5FA8"], JAX: ["#00858F", "#00858F"], KC: ["#F0203F", "#F0203F"],
  LA: ["#FFC20E", "#FFC20E"], LAC: ["#38B6FF", "#38B6FF"], LV: ["#9AA3A8", "#9AA3A8"], MIA: ["#00B5B8", "#00B5B8"],
  MIN: ["#8A48D8", "#8A48D8"], NE: ["#2B4C8C", "#2B4C8C"], NO: ["#C9A45C", "#C9A45C"], NYG: ["#0A3FA8", "#0A3FA8"],
  NYJ: ["#18A35F", "#18A35F"], PHI: ["#2E6B64", "#2E6B64"], PIT: ["#FFB612", "#FFB612"], SEA: ["#69BE28", "#69BE28"],
  SF: ["#D21F2E", "#D21F2E"], TB: ["#8E8579", "#8E8579"], TEN: ["#5BA4E6", "#5BA4E6"], WAS: ["#8C1D3A", "#8C1D3A"],
};
const teamLine = (t) => (LINE[t] ? LINE[t][isDark() ? 1 : 0] : isDark() ? "#c9ced6" : "#2a2f37");
// a team color with letters on it: if neither white nor black letters reach 4.5:1, darken the color a little until white does
function tileColor(c) {
  if (Math.max(contrast(c, "#ffffff"), contrast(c, "#0e1116")) >= 4.5) return c;
  let [r, g, b] = [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)), k = 0;
  while (k++ < 40) { [r, g, b] = [r, g, b].map((v) => Math.round(v * 0.97)); const h = "#" + [r, g, b].map((v) => v.toString(16).padStart(2, "0")).join(""); if (contrast(h, "#ffffff") >= 4.5) return h; }
  return c;
}
// badge colors that differ from the team's line color: [fill, accent stripe]
const BADGE = {
  SEA: ["#002A5C", "#69BE28"], LA: ["#003594", "#FFC20E"], CHI: ["#0B1C3A", "#E64100"], PIT: ["#101820", "#FFB612"],
  LV: ["#101820", "#A5ACAF"], DAL: ["#002A5C", "#B0B7BC"], HOU: ["#03202F", "#E0102F"], NE: ["#002244", "#C60C30"], NO: ["#101820", "#C9A45C"],
};
function badge(t, size = 40) {
  const [, , c0, c2] = BADGE[t] ? [0, 0, ...BADGE[t]] : TEAMS[t], c1 = tileColor(c0);
  return `<span class="badge" style="--c1:${c1};--c2:${c2};--tx:${onColor(c1)};--s:${size}px"><span>${t}</span></span>`;
}
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const ord = (n) => n + (n % 100 >= 11 && n % 100 <= 13 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th");
const fmt = (x, d = 1, plus = false) => (plus && x > 0 ? "+" : "") + Number(x).toFixed(d).replace("-", "\u2212");
const cache = {};
async function getJSON(name) {
  if (!cache[name]) cache[name] = fetch(`data/${name}.json`).then((r) => { if (!r.ok) throw new Error(name); return r.json(); });
  return cache[name];
}
const store = {
  get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } },
};
const SUN = `<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4.5"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>`;
const MOON = `<svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>`;
function setTheme(t) {
  document.documentElement.dataset.theme = t;
  try { localStorage.setItem("sl_theme", t); } catch (e) { /* private mode */ }
  const m = document.querySelector('meta[name="theme-color"]'); if (m) m.content = t === "dark" ? "#0e1116" : "#ffffff";
  dispatchEvent(new Event("themechange")); // pages with charts redraw so team colors stay visible
}
const MENU = [["rankings.html", "Rankings"], ["playoffs.html", "Playoffs"], ["picks.html", "Games"], ["columns.html", "Writing"], ["customize.html", "Play"]];
// every section's subtabs, always open in the desktop sidebar like a table of contents
const TOC = {
  "rankings.html": [["rankings.html", "Power"], ["rankings.html?view=grade", "Season grade"], ["records.html", "All-time"]],
  "playoffs.html": [["playoffs.html", "Picture"], ["playoffs.html?tab=br", "Bracket"], ["playoffs.html?tab=stakes", "Stakes"], ["playoffs.html?tab=odds", "Odds"], ["playoffs.html?tab=race", "The race"]],
  "picks.html": [["picks.html", "This week"], ["picks.html?tab=record", "Track record"], ["picks.html?tab=dante", "Dante vs. the model"]],
  "columns.html": [["columns.html", "All writing"], ["columns.html?type=column", "Columns"], ["columns.html?type=feature", "Features"], ["columns.html?type=preview", "Previews"], ["columns.html?type=take", "Hot takes"]],
  "customize.html": [["customize.html", "Build your model"], ["gut.html", "Gut check"], ["blind.html", "Blind test"]],
};
const MENU_OF = { "records.html": "rankings.html", "gut.html": "customize.html", "blind.html": "customize.html" };   // pages that live under another menu item
function nav(active) {
  const on = MENU_OF[active] || active;
  document.body.insertAdjacentHTML("afterbegin", `<header class="top"><div class="in"><a class="brand" href="index.html" aria-label="The Sunday Ledger home"><img src="favicon.svg" alt=""><span>Sunday Ledger</span></a><nav class="menu">${MENU
    .map(([h, n]) => `<a href="${h}"${h === on ? ' class="on" aria-current="page"' : ""}>${n}</a>`).join("")}</nav><button class="tog" id="tog" aria-label="Switch between light and dark mode" title="Light or dark">${MOON}${SUN}</button></div></header>`);
  const grid = Object.keys(TEAM_DIV).sort((a, b) => TEAM_DIV[a].localeCompare(TEAM_DIV[b]) || a.localeCompare(b));
  document.body.insertAdjacentHTML("beforeend", `<footer class="sitefoot"><div class="in teams" aria-label="All 32 teams">${grid.map((t) => `<a href="team.html?t=${t}" title="${fullName(t)}" aria-label="${fullName(t)}">${badge(t, 30)}</a>`).join("")}</div><div class="in"><span class="small" id="updated" style="flex-basis:100%"></span></div><div class="in"><img src="favicon.svg" alt="">${[["index.html", "Home"], ...MENU, ["records.html", "Record book"], ["how.html", "How it works"]].map(([h, n]) => `<a href="${h}">${n}</a>`).join("")}<button class="tog" id="tog2" aria-label="Switch between light and dark mode">${MOON}${SUN}</button></div></footer>`);
  // desktop sidebar: the menu down the left, with the current section's tabs opened under it
  document.body.insertAdjacentHTML("afterbegin", `<aside class="side" aria-label="Site"><a class="brand" href="index.html" aria-label="The Sunday Ledger home"><img src="favicon.svg" alt=""></a>
    <nav class="snav">${[["index.html", "Home"], ...MENU].map(([h, n]) => `<a class="si${h === on ? " on" : ""}" href="${h}"${h === on ? ' aria-current="page"' : ""}>${n}</a>${h === on ? '<div class="ssub" id="sidesub"></div>' : TOC[h] ? `<div class="ssub stoc">${TOC[h].map(([u, n]) => `<a href="${u}">${n}</a>`).join("")}</div>` : ""}`).join("")}</nav>
    <nav class="snav low"><a class="si" href="how.html">How it works</a></nav>
    <button class="tog" id="tog3" aria-label="Switch between light and dark mode" title="Light or dark">${MOON}${SUN}</button></aside>`);
  document.body.classList.add("has-side");
  setTimeout(sideTabs, 0);
  [$("#tog"), $("#tog2"), $("#tog3")].forEach((b) => b.addEventListener("click", () => setTheme(isDark() ? "light" : "dark")));
  const hh = () => document.documentElement.style.setProperty("--hh", $("header.top").offsetHeight + "px"); hh(); addEventListener("resize", hh);
  getJSON("meta").then((m) => { const g = m.generated ? new Date(m.generated) : null;
    $("#updated").textContent = `${g ? `Updated ${g.toLocaleString("en-US", { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })}, through` : "Updated through"} games on ${new Date(m.updated + "T12:00").toLocaleDateString("en-US", { month: "short", day: "numeric" })}. New numbers every Tuesday and Thursday morning.`; }).catch(() => {});
}
// links to a team page light up in that team's colors on hover: one color that reads on the light page and one for dark
function hoverColors(t) {
  // A hover color has to (1) read on the page (3:1) and (2) look clearly different from the normal text color, by
  // brightness or by color, so the change is obvious. Try the team's main color, its second color, then lighter and
  // darker shades of each. Teams whose colors are all black, white or gray (the Raiders) get their gray.
  const [, , c1, c2] = TEAMS[t];
  const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), hex = (a) => "#" + a.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
  const sat = (h) => { const v = rgb(h).map((x) => x / 255), mx = Math.max(...v), mn = Math.min(...v), l = (mx + mn) / 2; return mx === mn ? 0 : (mx - mn) / (1 - Math.abs(2 * l - 1)); };
  const dist = (a, b) => Math.hypot(...rgb(a).map((x, i) => x - rgb(b)[i]));
  const pick = (bg, text, toward) => {
    const reads = (c) => contrast(c, bg) >= 3, differs = (c) => contrast(c, text) >= 1.7 || (sat(c) >= 0.35 && dist(c, text) >= 110);
    const shades = (base) => { const out = [base]; for (const goal of [toward, 255 - toward]) { let v = rgb(base); for (let k = 0; k < 30; k++) { v = v.map((x) => x + (goal - x) * 0.07); out.push(hex(v)); } } return out; };
    // among everything that reads and differs, take the most distinct from normal text, preferring the teams' real colors
    let best = null, bestScore = -Infinity;
    for (const [base, bonus] of [[c1, 120], [c2, 80]]) shades(base).forEach((c, k) => {
      if (!reads(c) || !differs(c)) return;
      const steps = k <= 30 ? k : k - 30;
      const score = 0.6 * dist(c, text) + 100 * sat(c) + (k === 0 ? bonus : 0) - 7 * steps - (sat(c) < 0.25 ? 150 : 0);   // grays only if nothing else works
      if (score > bestScore) { best = c; bestScore = score; }
    });
    if (best) return best;
    return bg === "#ffffff" ? "#0d7f48" : "#3fd08f";
  };
  return [pick("#ffffff", "#0e1116", 0), pick("#0e1116", "#eef1f4", 255)];
}
function paintTeamLinks() {
  document.querySelectorAll('a[href*="team.html?t="]:not([data-hc])').forEach((a) => {
    const t = (a.getAttribute("href").match(/[?&]t=([A-Z]{2,3})/) || [])[1]; if (!TEAMS[t]) return;
    const [l, d] = hoverColors(t); a.dataset.hc = t; a.style.setProperty("--hl", l); a.style.setProperty("--hd", d); a.style.setProperty("--h1", TEAMS[t][2]);
  });
}
// tappable rows and cards work from the keyboard too: Tab to reach them, Enter or Space to open
new MutationObserver(() => { document.querySelectorAll(".click:not([tabindex])").forEach((el) => el.setAttribute("tabindex", "0")); paintTeamLinks(); }).observe(document.documentElement, { childList: true, subtree: true });
addEventListener("keydown", (e) => { const el = document.activeElement; if ((e.key === "Enter" || e.key === " ") && el && el.classList && el.classList.contains("click")) { e.preventDefault(); el.click(); } });
// a row of tabs that are links to sibling pages (Play, and Rankings / All-time)
function pageTabs(items, active, where = $("main")) {
  where.insertAdjacentHTML("afterbegin", `<nav class="tabs pagetabs" data-side aria-label="Sections">${items.map(([h, n]) => `<a href="${h}"${h === active ? ' class="on" aria-current="page"' : ""}>${n}</a>`).join("")}</nav>`);
  sideTabs();
}
// a Getty Images embed from a column's photo line; scripts in the code are re-created so they run, and the frame scales to the column width
function photoEmbed(el, code) {
  if (!el || !code) return;
  const w = +(code.match(/w:\s*'(\d+)px'/) || code.match(/width="(\d+)"/) || [])[1] || 594, h = +(code.match(/h:\s*'(\d+)px'/) || code.match(/height="(\d+)"/) || [])[1] || 396;
  el.classList.add("photo"); el.style.setProperty("--ar", `${w} / ${h}`); el.innerHTML = code;
  el.querySelectorAll("script").forEach((s) => { const n = document.createElement("script"); [...s.attributes].forEach((a) => n.setAttribute(a.name, a.value)); n.textContent = s.textContent; s.replaceWith(n); });
  // Getty won't serve the photo wider than its embed size, so keep its frame at that size and scale the whole frame to the slot
  let lastW = 0;
  const fit = () => { const g = el.querySelector(".getty"); if (!g) return; const W = el.clientWidth; if (!W) return; lastW = W;
    let k = h > w ? Math.min(W / w, 1) : W / w;   // tall photos keep their own size, centered, instead of filling the width
    if (el.dataset.box && g.offsetHeight) k = Math.min(W / w, (W * +el.dataset.box) / g.offsetHeight);   // thumbnails: fit inside a fixed box, credit included
    g.style.setProperty("width", w + "px", "important"); g.style.setProperty("max-width", "none", "important"); g.style.transform = `scale(${k})`; g.style.transformOrigin = "0 0";
    g.style.marginLeft = w * k < W - 1 ? Math.max(0, (W - w * k) / 2) + "px" : "";
    el.style.height = g.offsetHeight * k + "px"; };
  let watched = null;   // Getty sizes its frame after it loads; refit whenever the frame's own height changes
  const ro = new ResizeObserver(() => fit());
  new MutationObserver(() => { fit(); const g = el.querySelector(".getty"); if (g && g !== watched) { watched = g; ro.observe(g); } }).observe(el, { childList: true, subtree: true });
  new ResizeObserver(() => { if (el.clientWidth !== lastW) fit(); }).observe(el);
}
// copies the page's main tab bar into the sidebar and keeps the two in step; on desktop the original bar is hidden
function sideTabs() {
  const sub = $("#sidesub"), bar = $("main [data-side]"); if (!sub || !bar || bar.dataset.mirrored) return;
  bar.dataset.mirrored = 1; bar.classList.add("side-mirrored");
  const items = [...bar.children];
  const draw = () => { sub.innerHTML = items.map((el, i) => el.classList.contains("hide") ? "" : `<a href="${el.getAttribute("href") || "#"}" data-i="${i}"${el.classList.contains("on") ? ' class="on" aria-current="true"' : ""}>${($(".lg", el) || el).textContent}</a>`).join(""); };
  sub.addEventListener("click", (e) => { const a = e.target.closest("a[data-i]"); if (!a) return; const el = items[+a.dataset.i]; if (el.tagName === "BUTTON") { e.preventDefault(); el.click(); const r = bar.parentElement.getBoundingClientRect(); if (r.top < -40 || r.top > innerHeight * 0.6) bar.parentElement.scrollIntoView({ behavior: "smooth" }); } });
  new MutationObserver(draw).observe(bar, { subtree: true, attributes: true, attributeFilter: ["class"], childList: true, characterData: true }); draw();
}
const PLAY_TABS = [["customize.html", "Build your model"], ["gut.html", "Gut check"], ["blind.html", "Blind test"]];
// tiny markdown: paragraphs, ## headings, > quotes, **bold**, *italic*, [links](url). Escapes everything else.
function md(src, link = false, y = null) {
  const esc = (x) => x.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const inline = (x) => esc(x).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/\*(.+?)\*/g, "<i>$1</i>")
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, t, u) => (/^(https?:|\/|[\w-]+\.html)/.test(u) ? `<a href="${u.replace(/"/g, "%22")}">${t}</a>` : t));
  return src.trim().split(/\n\s*\n/).map((b) => { b = b.trim();
    if (b.startsWith("## ")) return `<h2>${link ? linkTeams(inline(b.slice(3)), y) : inline(b.slice(3))}</h2>`;
    const L = (h) => (link ? linkTeams(h, y) : h);
    if (b.startsWith(">")) return `<blockquote>${L(inline(b.replace(/^>\s?/gm, "")))}</blockquote>`;
    return `<p>${L(inline(b).replace(/\n/g, "<br>"))}</p>`; }).join("");
}
const TEAM_DIV = Object.fromEntries(Object.entries({ "AFC East": "BUF MIA NE NYJ", "AFC North": "BAL CIN CLE PIT", "AFC South": "HOU IND JAX TEN", "AFC West": "DEN KC LV LAC",
  "NFC East": "DAL NYG PHI WAS", "NFC North": "CHI DET GB MIN", "NFC South": "ATL CAR NO TB", "NFC West": "ARI LA SF SEA" }).flatMap(([d, ts]) => ts.split(" ").map((t) => [t, d])));
// ---------- followed teams: saved in this browser only, no account ----------
function follows() { const v = store.get("sl_follow"); return Array.isArray(v) ? v.filter((t) => TEAMS[t]) : []; }
const isFollowed = (t) => follows().includes(t);
function toggleFollow(t) { const f = follows(), i = f.indexOf(t); if (i >= 0) f.splice(i, 1); else f.push(t); store.set("sl_follow", f); dispatchEvent(new Event("followchange")); return i < 0; }
const STAR = (on) => `<svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true"><path d="M12 2.8l2.8 5.9 6.4.8-4.7 4.4 1.2 6.4L12 17.2l-5.7 3.1 1.2-6.4-4.7-4.4 6.4-.8z" fill="${on ? "currentColor" : "none"}" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>`;
function followButton(el, t) {
  const draw = () => { const on = isFollowed(t); el.innerHTML = `${STAR(on)}<span>${on ? "Following" : "Follow"}</span>`; el.setAttribute("aria-pressed", on); el.title = on ? "Stop following" : "Follow this team: it shows up first on the front page"; };
  el.classList.add("followbtn"); el.addEventListener("click", () => { toggleFollow(t); draw(); }); draw();
}
// ---------- team links ----------
// a team's name as a link to its page (y = season, optional)
const tl = (t, y, label) => `<a class="tl" href="team.html?t=${t}${y ? "&y=" + y : ""}">${label || shortName(t, y)}</a>`;
// links every mention of a team in a block of prose (nicknames plus a few common short forms), skipping text already inside a link
const ALIAS = { Niners: "SF", Bucs: "TB", Jags: "JAX", Pats: "NE", Commies: "WAS", Commanders: "WAS", Rams: "LA", Chargers: "LAC", Raiders: "LV" };
const NICK = Object.fromEntries([...Object.entries(TEAMS).map(([t, v]) => [v[1], t]), ...Object.entries(ALIAS)]);
const NICK_RE = new RegExp(`\\b(${Object.keys(NICK).sort((a, b) => b.length - a.length).join("|")})\\b`, "g");
function linkTeams(html, y) {
  const seen = new Set(); let inA = 0;
  return html.split(/(<[^>]+>)/).map((part) => {
    if (part.startsWith("<")) { if (/^<a[\s>]/i.test(part)) inA++; else if (/^<\/a>/i.test(part)) inA = Math.max(0, inA - 1); return part; }
    if (inA) return part;
    return part.replace(NICK_RE, (m) => tl(NICK[m], y, m));
  }).join("");
}
// kickoff times, shown in the reader's own time zone
const kickId = (y, w, a, h) => `${y}_${String(w).padStart(2, "0")}_${a}_${h}`;
const fmtKick = (iso) => new Date(iso).toLocaleString("en-US", { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
// the kickoff of a game between a (away) and h (home) in season y: the one nearest `near` (a date), or else the next one coming up
function findKick(K, y, a, h, near) {
  const ids = Object.keys(K).filter((k) => k.startsWith(y + "_") && k.endsWith(`_${a}_${h}`)); if (!ids.length) return null;
  const t0 = near ? new Date(near + "T12:00").getTime() : Date.now();
  const id = near ? ids.sort((x, z) => Math.abs(new Date(K[x]) - t0) - Math.abs(new Date(K[z]) - t0))[0] : ids.filter((k) => new Date(K[k]) > t0).sort((x, z) => K[x].localeCompare(K[z]))[0] || ids.sort().at(-1);
  return { id, at: K[id] };
}
async function kickoffs() { try { return await getJSON("kickoffs"); } catch (e) { return {}; } }
// ---------- newsletter signup (Buttondown, list "sundayledger") ----------
function subscribeBox(el, line = "New NFL articles and the model's numbers in your inbox. Free.") {
  if (!el) return;
  el.innerHTML = `<form class="sub" action="https://buttondown.com/api/emails/embed-subscribe/sundayledger" method="post" target="_blank">
    <div><div class="kick">The newsletter</div><p>${line}</p></div>
    <div class="subrow"><label class="vh" for="sub_${el.id}">Email address</label><input type="email" name="email" id="sub_${el.id}" placeholder="you@example.com" required autocomplete="email"><input type="hidden" name="embed" value="1"><button class="btn acc" type="submit">Subscribe</button></div></form>`;
  $("form", el).addEventListener("submit", (e) => { setTimeout(() => { $("form", el).innerHTML = `<div><div class="kick">The newsletter</div><p>Almost done: check your inbox to confirm.</p></div>`; }, 50); });
}
// ---------- team notes from the weekly column ----------
const mdi = (x, link = false, y = null) => md(x, link, y).replace(/^<p>|<\/p>$/g, "");
// a piece dated in the future stays off lists until 5am Phoenix time on its date (12:00 UTC)
const isOut = (c) => !c.date || Date.now() >= Date.parse(c.date + "T12:00:00Z");
async function getColumns() { try { return (await getJSON("columns")).filter(isOut); } catch (e) { return []; } }
// ---------- articles: every piece of writing, the weekly column included ----------
const artKick = (c) => c.type === "column" || !c.type ? `The column &middot; Week ${c.week}` : `${c.label} &middot; ${new Date(c.date + "T12:00").toLocaleDateString("en-US", { month: "short", day: "numeric" })}`;
const artUrl = (c) => (c.draft ? `preview-${c.token}.html` : `col-${c.slug}.html`);
// turns an article's markdown into HTML: Getty codes in the text become photos, {{...}} lines become live graphics
function renderArticle(el, body, y) {
  const photos = [];
  const src = body.split(/\n\s*\n/).map((p) => { const t = p.trim();
    if (t.startsWith("<a id=") && t.includes("gettyimages.com")) { photos.push(t); return `{{photo ${photos.length - 1}}}`; }
    return p; }).join("\n\n");
  el.innerHTML = md(src, true, y).replace(/<p>\{\{\s*(photo|rating|odds|matchup|top|scoreboard)(?:\s+([^}]*))?\}\}<\/p>/g, (m, k, a = "") =>
    k === "photo" ? `<div class="photo inline" data-ph="${+a}"></div>` : `<div class="emb" data-k="${k}" data-a="${a.trim().toUpperCase()}"></div>`);
  el.querySelectorAll("[data-ph]").forEach((d) => photoEmbed(d, photos[+d.dataset.ph]));
  hydrateEmbeds(el).catch(() => {});
}
const ordinal = (n) => n + (n % 100 >= 11 && n % 100 <= 13 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th");
const winP = (rh, ra, hfa) => 1 / (1 + 10 ** (-(rh - ra + hfa) / 400));
const pctTxt = (x) => (x >= 0.995 ? ">99%" : x > 0 && x < 0.005 ? "<1%" : Math.round(x * 100) + "%");
// a small line chart: points [{x, y}], y range [lo, hi]
function sparkSVG(pts, lo, hi, color, fmtY, mid) {
  const W = 600, H = 150, l = 40, r = 12, t = 12, b = 22, X = (i) => l + (i / Math.max(1, pts.length - 1)) * (W - l - r), Y = (v) => t + (1 - (v - lo) / (hi - lo)) * (H - t - b);
  const ticks = [lo, mid ?? (lo + hi) / 2, hi];
  return `<svg viewBox="0 0 ${W} ${H}" class="spark" role="img">${ticks.map((v) => `<line x1="${l}" x2="${W - r}" y1="${Y(v)}" y2="${Y(v)}" class="${v === mid ? "zl" : "gl"}"/><text x="${l - 6}" y="${Y(v) + 4}" text-anchor="end" class="ax">${fmtY(v)}</text>`).join("")}
    <polyline points="${pts.map((p, i) => `${X(i)},${Y(p.y)}`).join(" ")}" style="fill:none;stroke:${color};stroke-width:2.5;stroke-linejoin:round"/>
    ${pts.map((p, i) => `<circle cx="${X(i)}" cy="${Y(p.y)}" r="2.6" style="fill:${color}"/>`).join("")}
    ${pts.map((p, i) => (i % Math.ceil(pts.length / 9) === 0 || i === pts.length - 1 ? `<text x="${X(i)}" y="${H - 5}" text-anchor="middle" class="ax">${p.x}</text>` : "")).join("")}</svg>`;
}
// fills every live graphic inside el with the latest numbers
async function hydrateEmbeds(el) {
  const E = [...el.querySelectorAll(".emb")]; if (!E.length) return;
  const meta = await getJSON("meta"), y = meta.current, W = (await getJSON(`weeks_${y}`)).weeks, now = W.at(-1), snap = [...W].reverse().find((w) => w.odds), K = await kickoffs();
  const live = `<span class="emb-live">Live &middot; updates every week</span>`;
  for (const d of E) {
    const k = d.dataset.k, A = d.dataset.a.split(/\s+/);
    try {
      if (k === "rating") { const t = A[0], pts = W.filter((w) => w.teams[t]).map((w) => ({ x: w.w, y: w.teams[t][0] })), v = now.teams[t];
        const lo = Math.min(1400, ...pts.map((p) => p.y)) - 10, hi = Math.max(1600, ...pts.map((p) => p.y)) + 10;
        d.innerHTML = `<div class="emb-h">${badge(t, 26)}<div><b>${tl(t, y, TEAMS[t][0] + " " + TEAMS[t][1])} power rating</b><span class="small">${v[0]}, ${ordinal(v[1])} in the NFL &middot; ${fmt(ptsVsAvg(v[0]), 1, true)} points vs. an average team</span></div>${live}</div>${sparkSVG(pts, lo, hi, teamLine(t), (x) => Math.round(x), 1500)}<p class="small">By week, ${y} season. 1500 is average.</p>`; }
      else if (k === "odds") { const t = A[0], o = snap.odds[t], pts = W.filter((w) => w.odds && w.odds[t]).map((w) => ({ x: w.w, y: w.odds[t][0] }));
        d.innerHTML = `<div class="emb-h">${badge(t, 26)}<div><b>${tl(t, y, TEAMS[t][0] + " " + TEAMS[t][1])} playoff chances</b><span class="small">From 10,000 simulations of the rest of the season</span></div>${live}</div>
          <div class="emb-stats">${[["Make the playoffs", o[0]], ["Win the division", o[1]], ["First-round bye", o[2]], ["Reach the Super Bowl", o[3]], ["Win it", o[4]]].map(([l, v]) => `<div><b>${pctTxt(v)}</b><span>${l}</span></div>`).join("")}</div>
          ${pts.length > 2 ? sparkSVG(pts, 0, 1, teamLine(t), (x) => Math.round(x * 100) + "%") : ""}`; }
      else if (k === "matchup") { const [a, h] = A, R = (t) => now.teams[t][0], f = findKick(K, y, a, h), BD = f ? await getJSON(`breakdowns_${y}`).catch(() => null) : null, bg = f && BD?.games[f.id];
        const p = winP(R(h), R(a), meta.params.hfa), side = (t, q, sc) => `<div class="emb-t">${badge(t, 34)}<div><b>${tl(t, y)}</b><span>${sc ?? pctTxt(q)}</span></div></div>`;
        d.innerHTML = `<div class="emb-h"><div><b>${shortName(a, y)} at ${shortName(h, y)}</b><span class="small">${bg ? "Final" : f ? fmtKick(f.at) : "Not on the schedule"}${bg ? "" : " &middot; the model's chance with today's ratings"}</span></div>${bg ? "" : live}</div>
          <div class="emb-mu">${side(a, 1 - p, bg?.as_)}<span class="at">at</span>${side(h, p, bg?.hs)}</div>${f ? `<a class="pv" href="matchup.html?g=${f.id}">${bg ? "Breakdown" : "Preview"}</a>` : ""}`; }
      else if (k === "top") { const n = +A[0], T = Object.entries(now.teams).sort((x, z) => x[1][1] - z[1][1]).slice(0, n);
        d.innerHTML = `<div class="emb-h"><div><b>The model's top ${n}</b><span class="small">Power rankings after Week ${now.w}</span></div>${live}</div><table class="mini">${T.map(([t, v]) => `<tr><td class="rk">${v[1]}</td><td><div class="team">${badge(t, 22)}${tl(t, y)}</div></td><td class="num small">${v[4]}-${v[5]}${v[6] ? "-" + v[6] : ""}</td><td class="num"><b>${fmt(ptsVsAvg(v[0]), 1, true)}</b></td></tr>`).join("")}</table><a class="pv" href="rankings.html">All 32</a>`; }
      else if (k === "scoreboard") { const mine = await getJSON("dante").catch(() => []), L = Object.fromEntries(meta.live.map((g) => [g.id, g]));
        const win = (g, a, h) => (g && g.S !== null && g.S !== undefined && g.S !== 0.5 ? (g.S === 1 ? h : a) : null), wk = {}, tot = { d: 0, m: 0, v: 0, n: 0 };
        for (const r of mine) { const [, w, a, h] = r.id.split("_"), g = L[r.id], x = win(g, a, h); if (!x) continue;
          const b = (wk[+w] ??= { d: 0, m: 0, v: 0, n: 0 }); for (const o of [b, tot]) { o.n++; o.d += r.pick === x; o.m += (g.p >= 0.5 ? h : a) === x; o.v += (g.line > 0 ? h : a) === x; } }
        const rec = (o, k) => `${o[k]}-${o.n - o[k]}`, lead = tot.d > tot.m ? `Dante leads the model by ${tot.d - tot.m}` : tot.d < tot.m ? `The model leads Dante by ${tot.m - tot.d}` : "Dante and the model are tied";
        d.innerHTML = `<div class="emb-h"><div><b>Dante vs. the model</b><span class="small">${tot.n ? `${lead} &middot; ${tot.n} games picked` : "No finished picks yet"}</span></div>${live}</div>
          <div class="emb-stats">${[["Dante", rec(tot, "d")], ["The model", rec(tot, "m")], ["Vegas favorites", rec(tot, "v")]].map(([l, v]) => `<div><b>${tot.n ? v : "-"}</b><span>${l}</span></div>`).join("")}</div>
          ${Object.keys(wk).length > 1 ? `<table class="mini"><tr><th>Week</th><th class="num">Dante</th><th class="num">Model</th><th class="num">Vegas</th></tr>${Object.entries(wk).map(([w, o]) => `<tr><td>Week ${w}</td><td class="num">${rec(o, "d")}</td><td class="num">${rec(o, "m")}</td><td class="num">${rec(o, "v")}</td></tr>`).join("")}</table>` : ""}<a class="pv" href="picks.html?tab=dante">Every pick</a>`; }
    } catch (e) { d.innerHTML = `<p class="small">This graphic couldn't load.</p>`; }
  }
}
// a dropdown of all 32 teams (in that week's power order) that shows the chosen team's note
function notePicker(el, col, snap) {
  const order = Object.keys(TEAMS).sort((a, b) => (snap?.teams[a] && snap?.teams[b] ? snap.teams[a][1] - snap.teams[b][1] : TEAMS[a][1].localeCompare(TEAMS[b][1])));
  const saved = store.get("sl_team"), first = TEAMS[saved] ? saved : follows()[0] || order[0];
  el.innerHTML = `<div class="notes"><div class="row" style="gap:10px"><label class="kick" for="np_${col.slug}">Team by team</label><select id="np_${col.slug}" aria-label="Pick a team">${order.map((t) => `<option value="${t}"${t === first ? " selected" : ""}>${snap?.teams[t] ? snap.teams[t][1] + ". " : ""}${shortName(t, col.season)}</option>`).join("")}</select></div><div class="note"></div></div>`;
  const sel = $("select", el), out = $(".note", el);
  const show = () => {
    const t = sel.value, v = snap?.teams[t], n = col.notes?.[t], rc = (col.recaps || []).find((x) => x.teams.includes(t));
    out.innerHTML = `<a class="team" href="team.html?t=${t}&y=${col.season}&tab=news">${badge(t, 30)}<span>${fullName(t, col.season)}${v ? `<small>${ord(v[1])} &middot; ${v[4]}-${v[5]}${v[6] ? "-" + v[6] : ""} &middot; ${v[0]}</small>` : ""}</span></a><p>${n ? mdi(n, true, col.season) : rc ? "" : `<span class="small">No note for the ${tl(t, col.season)} this week.</span>`}</p>${rc ? `<p class="small" style="margin:0"><b>The full breakdown:</b> <a href="${artUrl(rc)}">${rc.title.replace(/[*_]/g, "")} &rarr;</a></p>` : game(t)}`;
  };
  let K = {}; const game = (t) => {   // that team's game this week, with a link to its breakdown or preview
    const id = Object.keys(K).find((k) => k.startsWith(`${col.season}_${String(col.week).padStart(2, "0")}_`) && k.split("_").slice(2).includes(t)); if (!id) return "";
    const [, , a, h] = id.split("_"), o = t === a ? h : a, done = new Date(K[id]) < Date.now();
    return `<p class="small" style="margin:0">Week ${col.week}: ${t === a ? "at" : "vs"} ${tl(o, col.season)} <a class="pv" href="matchup.html?g=${id}">${done ? "Breakdown" : "Preview"}</a></p>`; };
  kickoffs().then((k) => { K = k || {}; show(); });
  sel.addEventListener("change", () => { store.set("sl_team", sel.value); show(); }); show();
}
async function seasonPicker(el, onChange, initial) {
  const meta = await getJSON("meta");
  el.innerHTML = meta.seasons.slice().reverse().map((y) => `<option value="${y}">${y}${y === meta.current ? " (this season)" : ""}</option>`).join("");
  el.value = initial || meta.current;
  el.addEventListener("change", () => onChange(+el.value));
  return meta;
}
const erf = (x) => { // Abramowitz and Stegun 7.1.26 is too loose; use a series/continued-fraction pair accurate to ~1e-12
  const s = Math.sign(x); x = Math.abs(x);
  if (x < 3) { let sum = x, term = x, n = 0; while (Math.abs(term) > 1e-16 * Math.abs(sum)) { n++; term *= -x * x / n; sum += term / (2 * n + 1); } return s * 2 / Math.sqrt(Math.PI) * sum; }
  let f = 0; for (let k = 60; k >= 1; k--) f = (k / 2) / (x + f); return s * (1 - Math.exp(-x * x) / Math.sqrt(Math.PI) / (x + f));
};
// a power rating as points against an average team on a neutral field (the spread an average team would get)
function ptsVsAvg(r) { const p = 1 / (1 + 10 ** (-(r - 1500) / 400)); let lo = -6, hi = 6; for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (ncdf(m) < p) lo = m; else hi = m; } return 13.5 * (lo + hi) / 2; }
const ncdf = (x) => 0.5 * (1 + erf(x / Math.SQRT2));
// a game or season grade as an inked letter-grade stamp. 0 is an average team's game, so 0 sits in the middle of a C.
function letter(g) { return g >= 0.45 ? "A+" : g >= 0.3 ? "A" : g >= 0.15 ? "B" : g >= -0.15 ? "C" : g >= -0.3 ? "D" : "F"; }
function stamp(g, sm) { const L = letter(g); return `<span class="grd g-${L[0].toLowerCase()}"><i>${fmt(g, 2, true)}</i><span class="stamp${sm ? " sm" : ""}"><b>${L}</b></span></span>`; }

// ---------- the head-to-head ranking game (Gut check and Blind test) ----------
const FEATURES = [
  ["record", "Record", "Win-loss record"],
  ["pd", "Point differential", "Average margin per game"],
  ["epa", "How well they play", "Net EPA per play, offense minus defense"],
  ["sos", "Schedule", "How tough their opponents were"],
  ["qw", "Big wins", "Wins over teams with winning records"],
  ["last4", "Recent form", "Average margin over the last four games"],
  ["qb", "Quarterback", "Current starter's play, per dropback"],
  ["close", "Close games", "Net record in one-score games"],
];
function featureTable(teams) {
  const raw = teams.map((t) => ({
    record: (t.w + 0.5 * t.ti) / Math.max(1, t.w + t.l + t.ti), pd: t.pd, epa: t.epa, sos: t.sos, qw: t.qw, last4: t.last4, qb: t.qbv, close: t.ow - t.ol,
  }));
  const z = {};
  for (const [k] of FEATURES) {
    const v = raw.map((r) => r[k]); const m = v.reduce((a, b) => a + b, 0) / v.length;
    const sd = Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / v.length) || 1;
    teams.forEach((t, i) => { (z[t.t] ||= {})[k] = (raw[i][k] - m) / sd; });
  }
  return z;
}
const dot = (w, a) => FEATURES.reduce((s, [k], i) => s + w[i] * a[k], 0);
// non-negative logistic fit: each pick says the chosen team's stats beat the other's
function fitWeights(picks, z, lambda = 0.6) {
  const w = FEATURES.map(() => 0.3);
  for (let it = 0; it < 800; it++) {
    const g = w.map((x) => lambda * x);
    for (const [a, b] of picks) {
      const d = FEATURES.map(([k]) => z[a][k] - z[b][k]); const p = 1 / (1 + Math.exp(-d.reduce((s, x, i) => s + x * w[i], 0)));
      d.forEach((x, i) => (g[i] -= (1 - p) * x));
    }
    for (let i = 0; i < w.length; i++) w[i] = Math.max(0, w[i] - 0.08 * g[i]);
  }
  return w;
}
function nextPair(teams, z, w, asked, used, power) {
  let best = null;
  for (let i = 0; i < teams.length; i++) for (let j = i + 1; j < teams.length; j++) {
    const a = teams[i].t, b = teams[j].t; if (asked.has(a + b) || asked.has(b + a)) continue;
    if (Math.abs(power[a] - power[b]) > 11) continue; // skip obvious mismatches
    const d = FEATURES.map(([k]) => z[a][k] - z[b][k]);
    const pos = d.filter((x) => x > 0).reduce((s, x) => s + x, 0), neg = -d.filter((x) => x < 0).reduce((s, x) => s + x, 0);
    const conflict = Math.min(pos, neg); // each team wins some categories: these picks reveal the most
    const p = 1 / (1 + Math.exp(-d.reduce((s, x, k) => s + x * w[k], 0)));
    const score = conflict - 2 * Math.abs(p - 0.5) - 0.6 * ((used[a] || 0) + (used[b] || 0)) + Math.random() * 0.5;
    if (!best || score > best[0]) best = [score, a, b];
  }
  return best && (Math.random() < 0.5 ? [best[1], best[2]] : [best[2], best[1]]);
}
function spearman(a, b) { // a, b: {team: rank}
  const k = Object.keys(a); const n = k.length; const s = k.reduce((t, x) => t + (a[x] - b[x]) ** 2, 0);
  return 1 - (6 * s) / (n * (n * n - 1));
}
function priorityText(shares) {
  const s = FEATURES.map(([k, n], i) => [n.toLowerCase(), shares[i]]).sort((x, y) => y[1] - x[1]);
  const top = s.filter((x) => x[1] >= 0.15).map((x) => x[0]); const low = s.filter((x) => x[1] < 0.03).map((x) => x[0]);
  const list = (a) => (a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1]);
  let t = top.length ? `You mostly go by ${list(top.slice(0, 3))}.` : `You spread your attention around pretty evenly, with ${s[0][0]} counting a little more than anything else.`;
  if (low.length) t += ` ${list(low).replace(/^./, (c) => c.toUpperCase())} barely moved your picks.`;
  return t;
}
