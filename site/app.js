// Reads data/leaderboard.json and draws the tables. No numbers are typed into the page.
function pct(x, d) {
  if (x === null || x === undefined) return "-";
  return (100 * x).toFixed(d === undefined ? 0 : d) + "%";
}
function num(x, d) {
  if (x === null || x === undefined) return "-";
  return Number(x).toFixed(d === undefined ? 3 : d);
}
function signedPct(x) {
  if (x === null || x === undefined) return "-";
  return (x >= 0 ? "+" : "") + x.toFixed(2) + "%";
}
function signed(x) {
  if (x === null || x === undefined) return "-";
  return (x >= 0 ? "+" : "") + x.toFixed(2);
}
function table(rows) {
  if (!rows.length) return "<p class=\"small\">None yet.</p>";
  const head = ["Forecaster", "Horizon", "n", "n indep", "Wins", "Losses", "Forfeit", "Hit rate (95% CI)", "Mean net", "Mean R", "p binom", "p perm", "Verdict"];
  let h = "<table><thead><tr>" + head.map((c, i) => "<th" + (i >= 2 && i <= 11 ? ' class="n"' : "") + ">" + c + "</th>").join("") + "</tr></thead><tbody>";
  for (const r of rows) {
    const ci = r.n ? (pct(r.hit_rate, 0) + " (" + pct(r.hit_ci95[0], 0) + " to " + pct(r.hit_ci95[1], 0) + ")") : "-";
    const cells = [r.forecaster, r.horizon, r.n, r.n_indep, r.wins, r.losses, r.forfeit, ci, signedPct(r.mean_net_pct), signed(r.mean_R), num(r.p_binomial), num(r.p_permutation), r.verdict];
    h += "<tr>" + cells.map((c, i) => "<td" + (i >= 2 && i <= 11 ? ' class="n"' : "") + ">" + c + "</td>").join("") + "</tr>";
  }
  return h + "</tbody></table>";
}
fetch("data/leaderboard.json").then(r => r.json()).then(lb => {
  const sc = lb.status_counts, cn = lb.counts;
  document.getElementById("n-blind").textContent = cn.blind;
  document.getElementById("n-hist").textContent = cn.historical;
  document.getElementById("n-graded").textContent = sc.graded;
  document.getElementById("asof").textContent =
    "Scoring " + lb.scoring_version + ". Costs " + lb.costs_bps_round_trip + " bps round trip. " +
    "Locked and waiting " + (sc.locked + sc.open) + ", forfeit " + sc.forfeit + ", late " + cn.late + ".";
  const hist = lb.table.filter(r => r.scope === "historical" && r.n > 0);
  const blind = lb.table.filter(r => r.scope === "blind" && (r.n > 0 || r.locked || r.open || r.pending));
  const gradedBlind = blind.filter(r => r.n > 0);
  document.getElementById("hist-table").innerHTML = table(hist);
  if (gradedBlind.length) {
    document.getElementById("blind-table").innerHTML = table(gradedBlind);
  } else {
    document.getElementById("blind-table").innerHTML = "<p>No blind call has reached its horizon yet.</p>";
  }
  const waiting = {};
  for (const r of lb.table.filter(r => r.scope === "blind")) {
    const w = (r.locked || 0) + (r.open || 0);
    if (w) waiting[r.forecaster] = (waiting[r.forecaster] || 0) + w;
  }
  const bits = Object.entries(waiting).map(([f, n]) => f + " " + n);
  document.getElementById("blind-note").textContent = bits.length
    ? ("Locked and still inside their horizon: " + bits.join(", ") + ". Coin and direction are hidden until reveal.")
    : "";
});
