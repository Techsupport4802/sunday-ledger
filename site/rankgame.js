// The head-to-head ranking game. MODE is "gut" (logos only) or "blind" (stats only, no names).
function rankGame(MODE) {
  const OTHER = MODE === "gut" ? "blind" : "gut", ROUND = 20;
  let lastResult, season, meta, S, z, power, picks = [], asked = new Set(), used = {}, pair, target = ROUND, w;
  const key = (y) => `gg_${MODE}_${y}`, okey = (y) => `gg_${OTHER}_${y}`;
  const view = (id) => ["intro", "play", "done"].forEach((v) => $("#" + v).classList.toggle("hide", v !== id));
  const wp = (t) => (t.w + 0.5 * t.ti) / Math.max(1, t.w + t.l + t.ti);
  const rankBy = (f) => Object.fromEntries(S.teams.slice().sort((a, b) => f(b) - f(a)).map((t, i) => [t.t, i + 1]));
  async function load(y) {
    season = y; S = await getJSON(`season_${y}`); z = featureTable(S.teams); power = Object.fromEntries(S.teams.map((t) => [t.t, t.prank]));
    const saved = store.get(key(y));
    $("#resume").classList.toggle("hide", !saved);
  }
  function start(keep) {
    if (!keep) { picks = []; asked = new Set(); used = {}; target = ROUND; }
    view("play"); next();
  }
  function next() {
    if (picks.length >= target) return finish();
    w = fitWeights(picks.filter((p) => !p[2]), z); pair = nextPair(S.teams, z, w, asked, used, power);
    if (!pair) return finish();
    $("#bar").style.width = (100 * (picks.length - (target - ROUND)) / ROUND) + "%";
    $("#count").textContent = `${picks.length - (target - ROUND) + 1} of ${ROUND}`;
    $("#undo").disabled = !picks.length;
    MODE === "gut" ? drawGut() : drawBlind();
  }
  function choose(i) {
    const [a, b] = pair, win = i === 0 ? a : b, lose = i === 0 ? b : a;
    picks.push(i === null ? [a, b, 1] : [win, lose]);
    asked.add(a + b); used[a] = (used[a] || 0) + 1; used[b] = (used[b] || 0) + 1;
    next();
  }
  function drawGut() {
    $("#pair").innerHTML = `<div class="vs">${pair.map((t, i) => `<button class="pickcard" data-i="${i}">${badge(t, 96)}<div class="nm">${shortName(t, season)}</div><div class="small">${city(t, season)}</div></button>`).join("")}</div>`;
    $$("#pair .pickcard").forEach((b) => b.addEventListener("click", () => choose(+b.dataset.i)));
  }
  function drawBlind() {
    const [A, B] = pair.map((t) => S.teams.find((x) => x.t === t));
    const r = { rec: rankBy(wp), pd: rankBy((t) => t.pd), epa: rankBy((t) => t.epa), sos: rankBy((t) => t.sos), qb: rankBy((t) => t.qbv), l4: rankBy((t) => t.last4) };
    const rows = [
      ["Record", (t) => `${t.w}-${t.l}${t.ti ? "-" + t.ti : ""}`, (t) => -r.rec[t.t], (t) => `${ord(r.rec[t.t])} best`],
      ["Points per game", (t) => `${fmt(t.pf)} to ${fmt(t.pa)}`, (t) => t.pd, (t) => `${fmt(t.pd, 1, true)} per game`],
      ["How well they play", (t) => ord(r.epa[t.t]), (t) => t.epa, () => "net EPA per play"],
      ["Schedule", (t) => `${ord(t.sosr)} toughest`, (t) => -t.sosr, () => ""],
      ["Vs. winning teams", (t) => `${t.qw}-${t.qg - t.qw}`, (t) => t.qw, () => ""],
      ["Last 4 games", (t) => `${fmt(t.last4, 1, true)}`, (t) => t.last4, () => "per game"],
      ["Quarterback", (t) => ord(r.qb[t.t]), (t) => t.qbv, () => "of 32 starters"],
      ["One-score games", (t) => `${t.ow}-${t.ol}`, (t) => t.ow - t.ol, () => ""],
    ];
    $("#pair").innerHTML = `<div class="card" style="padding:6px 8px"><table class="blindt"><tr><th></th><th style="text-align:center"><button class="btn acc" data-i="0">Team A</button></th><th style="text-align:center"><button class="btn acc" data-i="1">Team B</button></th></tr>${rows.map(([n, f, cmp, sub]) => {
      const ca = cmp(A), cb = cmp(B);
      return `<tr><td>${n}</td>${[A, B].map((t, i) => `<td class="v${(i ? cb > ca : ca > cb) ? " win" : ""}">${f(t)}<small>${sub(t)}</small></td>`).join("")}</tr>`;
    }).join("")}<tr><td></td><td style="text-align:center"><button class="btn acc" data-i="0">Pick A</button></td><td style="text-align:center"><button class="btn acc" data-i="1">Pick B</button></td></tr></table></div><p class="small" style="text-align:center">Shaded cells show which team is better in that row.</p>`;
    $$("#pair button").forEach((b) => b.addEventListener("click", () => choose(+b.dataset.i)));
  }
  function finish() {
    const real = picks.filter((p) => !p[2]); w = fitWeights(real, z); const tot = w.reduce((a, b) => a + b, 0) || 1, shares = w.map((x) => x / tot);
    const score = Object.fromEntries(S.teams.map((t) => [t.t, dot(w, z[t.t])])), mine = rankBy((t) => score[t.t]);
    const agree = real.filter(([a, b]) => score[a] > score[b]).length;
    store.set(key(season), { picks, mine, shares });
    view("done");
    $("#bar").style.width = "100%";
    $("#pri").innerHTML = FEATURES.map((f, i) => [f, shares[i]]).sort((a, b) => b[1] - a[1]).map(([[, n, help], s]) => `<span title="${help}">${n}</span><div class="bar"><i style="width:${Math.min(100, s * 100 / 0.5 * 1)}%"></i></div><b>${Math.round(s * 100)}%</b>`).join("");
    $("#pritext").textContent = priorityText(shares) + ` That explains ${agree} of your ${real.length} picks.`;
    const agreeWith = (r) => real.filter(([a, b]) => r[a] < r[b]).length / Math.max(1, real.length);
    const comps = [["Record alone", rankBy(wp)], ["My power rating", Object.fromEntries(S.teams.map((t) => [t.t, t.prank]))], ["My season grade", Object.fromEntries(S.teams.map((t) => [t.t, t.grank]))]].map(([n, r]) => [n, agreeWith(r)]);
    const best = comps.reduce((a, b) => (b[1] > a[1] ? b : a));
    $("#match").innerHTML = comps.map(([n, c]) => `<div class="card${n === best[0] ? " best" : ""}"><div class="stat">${Math.round(c * 100)}%</div><div class="small">of your picks agree with ${n.toLowerCase()}</div></div>`).join("");
    $("#list").innerHTML = `<tr><th></th><th>Team</th><th class="num">Record</th><th class="num">My power rank</th></tr>` + S.teams.slice().sort((a, b) => mine[a.t] - mine[b.t]).map((t) => {
      return `<tr><td class="rk" style="font-size:18px">${mine[t.t]}</td><td><div class="team">${badge(t.t, 28)}${shortName(t.t, season)}</div></td><td class="num" style="white-space:nowrap">${t.w}-${t.l}${t.ti ? "-" + t.ti : ""}</td><td class="num">${t.prank}</td></tr>`;
    }).join("");
    lastResult = { shares, mine, agree, n: real.length };
    const o = store.get(okey(season)); $("#cmp").classList.toggle("hide", !o); $("#cmpCta").classList.toggle("hide", !!o);
    if (o) {
      const gut = MODE === "gut" ? mine : o.mine, blind = MODE === "gut" ? o.mine : mine;
      const diff = S.teams.map((t) => [t.t, blind[t.t] - gut[t.t]]).sort((a, b) => b[1] - a[1]);
      const line = ([t, d]) => `<li>${badge(t, 22)} <span><b>${shortName(t, season)}</b>: ${ord(gut[t])} with the logo, ${ord(blind[t])} blind</span></li>`;
      const up = diff.filter((x) => x[1] >= 4).slice(0, 3), down = diff.filter((x) => x[1] <= -4).reverse().slice(0, 3);
      $("#cmpBody").innerHTML = `<p>Your two rankings line up ${Math.round(spearman(gut, blind) * 100)}% (100% would be identical). ${up.length || down.length ? "The biggest gaps:" : "No team moved more than three spots, so the logos didn't sway you much."}</p>` +
        (up.length ? `<h3>You liked them more when you could see who they were</h3><ul class="plain">${up.map(line).join("")}</ul>` : "") +
        (down.length ? `<h3>You liked them more when you couldn't</h3><ul class="plain">${down.map(line).join("")}</ul>` : "");
    }
  }
  async function shareCard() {
    const { shares, mine } = lastResult, c = document.createElement("canvas"); c.width = 1080; c.height = 1350; const g = c.getContext("2d");
    await Promise.all(["italic 900 80px Archivo", "900 80px Archivo", "700 30px Inter", "500 30px Inter", "600 30px 'IBM Plex Mono'"].map((f) => document.fonts.load(f)));
    const dark = isDark(), BG = dark ? "#0e1116" : "#ffffff", I = dark ? "#eef1f4" : "#0e1116", GR = dark ? "#3fd08f" : "#0d7f48", M = dark ? "#9aa4b0" : "#5f6773", TR = dark ? "#222934" : "#eef0f2", LN = dark ? "#2a313b" : "#e3e6ea";
    const rr = (x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
    g.fillStyle = BG; g.fillRect(0, 0, 1080, 1350); g.fillStyle = GR; g.fillRect(0, 0, 1080, 14);
    g.fillStyle = GR; g.font = "900 26px Archivo"; g.letterSpacing = "3px"; g.fillText(MODE === "gut" ? "GUT CHECK" : "BLIND TEST", 72, 112); g.letterSpacing = "0px";
    g.fillStyle = I; g.font = "900 84px Archivo"; g.fillText("What I really look for", 72, 200);
    g.fillStyle = M; g.font = "500 32px Inter"; g.fillText(`in an NFL team, ${season} season`, 72, 252);
    const top = FEATURES.map((f, i) => [f[1], shares[i]]).sort((a, b) => b[1] - a[1]).slice(0, 5);
    top.forEach(([n, s], i) => {
      const y = 350 + i * 78; g.fillStyle = I; g.font = "700 32px Inter"; g.fillText(n, 72, y);
      g.fillStyle = TR; rr(470, y - 26, 400, 26, 13); g.fillStyle = GR; rr(470, y - 26, Math.max(26, 400 * Math.min(1, s / 0.5)), 26, 13);
      g.fillStyle = I; g.font = "600 32px 'IBM Plex Mono'"; g.textAlign = "right"; g.fillText(Math.round(s * 100) + "%", 1008, y); g.textAlign = "left";
    });
    g.fillStyle = LN; g.fillRect(72, 770, 936, 2);
    g.fillStyle = I; g.font = "900 54px Archivo"; g.fillText("My top five", 72, 850);
    Object.entries(mine).sort((a, b) => a[1] - b[1]).slice(0, 5).forEach(([t], i) => {
      const y = 920 + i * 70, [, , c0, c2] = TEAMS[t], c1 = tileColor(c0);
      g.fillStyle = M; g.font = "900 40px Archivo"; g.fillText(String(i + 1), 72, y + 14);
      g.fillStyle = c2; rr(130, y - 26, 56, 56, 13); g.fillStyle = c1; rr(130, y - 26, 56, 49, 13); g.fillRect(130, y - 10, 56, 33);
      g.fillStyle = onColor(c1); g.font = "900 19px Archivo"; g.textAlign = "center"; g.fillText(t, 158, y + 6); g.textAlign = "left";
      g.fillStyle = I; g.font = "700 34px Inter"; g.fillText(fullName(t, season), 210, y + 12);
    });
    g.fillStyle = LN; g.fillRect(72, 1250, 936, 2);
    const logo = new Image(); logo.src = "favicon.svg"; await logo.decode().catch(() => {}); try { g.drawImage(logo, 72, 1270, 52, 52); } catch (e) { /* skip the logo if it didn't load */ }
    g.fillStyle = I; g.font = "italic 900 34px Archivo"; g.fillText("SUNDAY LEDGER", 138, 1308);
    g.fillStyle = M; g.font = "500 24px Inter"; g.textAlign = "right"; g.fillText(`Take it at ${location.host || "sundayledger.org"}/${MODE}.html`, 1008, 1305); g.textAlign = "left";
    const blob = await new Promise((r) => c.toBlob(r, "image/png")), file = new File([blob], `sunday-ledger-${MODE}.png`, { type: "image/png" });
    if (navigator.canShare && navigator.canShare({ files: [file] })) { try { await navigator.share({ files: [file], title: "My NFL rankings" }); return; } catch (e) { if (e.name === "AbortError") return; } }
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = file.name; a.click();
  }
  (async () => {
    meta = await seasonPicker($("#season"), (y) => load(y)); await load(meta.current);
    $("#go").addEventListener("click", () => start(false));
    $("#resume").addEventListener("click", () => { const s = store.get(key(season)); picks = s.picks || []; asked = new Set(); used = {}; picks.forEach(([a, b]) => { asked.add(a + b); used[a] = (used[a] || 0) + 1; used[b] = (used[b] || 0) + 1; }); target = picks.length; finish(); });
    $("#skip").addEventListener("click", () => choose(null));
    $("#undo").addEventListener("click", () => { const p = picks.pop(); if (p) asked.delete(p[0] + p[1]), asked.delete(p[1] + p[0]); next(); });
    $("#more").addEventListener("click", () => { target = picks.length + ROUND; view("play"); next(); });
    $("#again").addEventListener("click", () => { view("intro"); });
    $("#share").addEventListener("click", () => shareCard());
  })();
}
