// Shared code: team info, data loading, nav, and the head-to-head ranking game used by two pages.
// Visitor counter: make a free account at goatcounter.com and put your code here, like "sundayledger".
const GOATCOUNTER = "";
// If anything fails while loading, say so on the page instead of leaving it blank.
function showError(e) {
  if (document.getElementById("loaderr")) return;
  const m = document.querySelector("main"); if (!m) return;
  m.insertAdjacentHTML("afterbegin", `<div id="loaderr" class="card" style="border-color:var(--acc);margin-bottom:18px"><b>Something didn't load.</b> Try refreshing the page. If it keeps happening, the data may be mid-update. <span class="small">(${String(e && e.message || e).slice(0, 120)})</span></div>`);
}
addEventListener("unhandledrejection", (ev) => showError(ev.reason)); addEventListener("error", (ev) => showError(ev.error || ev.message));
if (GOATCOUNTER) { const s = document.createElement("script"); s.async = true; s.src = "//gc.zgo.at/count.js"; s.dataset.goatcounter = `https://${GOATCOUNTER}.goatcounter.com/count`; document.head.append(s); }
const TEAMS = {
  ARI: ["Arizona", "Cardinals", "#97233F", "#FFB612"], ATL: ["Atlanta", "Falcons", "#A71930", "#101820"],
  BAL: ["Baltimore", "Ravens", "#241773", "#9E7C0C"], BUF: ["Buffalo", "Bills", "#00338D", "#C60C30"],
  CAR: ["Carolina", "Panthers", "#0085CA", "#101820"], CHI: ["Chicago", "Bears", "#0B162A", "#C83803"],
  CIN: ["Cincinnati", "Bengals", "#FB4F14", "#101820"], CLE: ["Cleveland", "Browns", "#311D00", "#FF3C00"],
  DAL: ["Dallas", "Cowboys", "#003594", "#869397"], DEN: ["Denver", "Broncos", "#FB4F14", "#002244"],
  DET: ["Detroit", "Lions", "#0076B6", "#B0B7BC"], GB: ["Green Bay", "Packers", "#203731", "#FFB612"],
  HOU: ["Houston", "Texans", "#03202F", "#A71930"], IND: ["Indianapolis", "Colts", "#002C5F", "#A2AAAD"],
  JAX: ["Jacksonville", "Jaguars", "#006778", "#D7A22A"], KC: ["Kansas City", "Chiefs", "#E31837", "#FFB81C"],
  LA: ["Los Angeles", "Rams", "#003594", "#FFA300"], LAC: ["Los Angeles", "Chargers", "#0080C6", "#FFC20E"],
  LV: ["Las Vegas", "Raiders", "#101820", "#A5ACAF"], MIA: ["Miami", "Dolphins", "#008E97", "#FC4C02"],
  MIN: ["Minnesota", "Vikings", "#4F2683", "#FFC62F"], NE: ["New England", "Patriots", "#002244", "#C60C30"],
  NO: ["New Orleans", "Saints", "#101820", "#D3BC8D"], NYG: ["New York", "Giants", "#0B2265", "#A71930"],
  NYJ: ["New York", "Jets", "#125740", "#FFFFFF"], PHI: ["Philadelphia", "Eagles", "#004C54", "#A5ACAF"],
  PIT: ["Pittsburgh", "Steelers", "#101820", "#FFB612"], SF: ["San Francisco", "49ers", "#AA0000", "#B3995D"],
  SEA: ["Seattle", "Seahawks", "#002244", "#69BE28"], TB: ["Tampa Bay", "Buccaneers", "#D50A0A", "#34302B"],
  TEN: ["Tennessee", "Titans", "#0C2340", "#4B92DB"], WAS: ["Washington", "Commanders", "#5A1414", "#FFB612"],
};
// teams that moved or were renamed are stored under today's code; show the old name in those seasons
const OLD = { LV: [2019, "Oakland"], LAC: [2016, "San Diego"], LA: [2015, "St. Louis"] };
const city = (t, y) => (OLD[t] && y && y <= OLD[t][0] ? OLD[t][1] : TEAMS[t][0]);
const fullName = (t, y) => (t === "WAS" && y && y <= 2021 ? "Washington" : `${city(t, y)} ${TEAMS[t][1]}`);
const shortName = (t, y) => (t === "WAS" && y && y <= 2021 ? "Washington" : TEAMS[t][1]);
function badge(t, size = 40) {
  const [, , c1, c2] = TEAMS[t];
  return `<span class="badge" style="--c1:${c1};--c2:${c2};--s:${size}px"><span>${t}</span></span>`;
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
function nav(active) {
  const pages = [["index.html", "Rankings", "Rankings"], ["customize.html", "Build your model", "Build"], ["gut.html", "Gut check", "Gut"], ["blind.html", "Blind test", "Blind"], ["how.html", "How it works", "How"]];
  document.body.insertAdjacentHTML("afterbegin", `<header class="top mast"><div class="rules"></div><a class="brand" href="index.html">The Sunday <b>Ledger</b></a><div class="tag">The unofficial almanac of professional football &middot; every game graded since 2006</div></header><nav class="menu">${pages
    .map(([h, n, s]) => `<a href="${h}"${h === active ? ' class="on"' : ""}><span class="long">${n}</span><span class="short">${s}</span></a>`).join("")}</nav>`);
  document.body.insertAdjacentHTML("beforeend", `<div class="sitefoot"><a href="index.html">Rankings</a> &middot; <a href="picks.html">Pick log</a> &middot; <a href="how.html">How it works</a> &middot; <a href="customize.html">Build your model</a></div>`);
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
