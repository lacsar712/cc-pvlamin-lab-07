/* 光伏层压台 · EL检测 */
(function () {
  const api = "/api/els";
  const title = "EL检测";
  function renderWall(wall) {
    const el = document.getElementById("card-wall");
    if (!el) return;
    if (!wall || !wall.length) { el.innerHTML = '<p class="muted">暂无EL结果</p>'; return; }
    el.innerHTML = wall.map((w) => {
      const cls = w.verdict === "red" ? "err" : (w.verdict === "green" ? "ok" : "warn");
      const tag = w.verdict === "red" ? "红灯·已拦截边框封装写口" : (w.verdict === "green" ? "绿灯·可进签发读轨" : "待定");
      return `<div class="wall-cell ${cls}"><b>${w.el_no}</b> · ${w.batch_no}<br/>` +
        `<span class="chip ${cls}">${tag}</span> <span class="muted">status=${w.status} dark_pct=${w.dark_pct}</span><br/>` +
        `<span class="muted">${w.note || ""}</span></div>`;
    }).join("");
  }
  async function refresh() {
    const rows = await PV.get(api);
    PV.renderTable(document.getElementById("data-table"), rows.items || [], ["id", "status", "note"]);
    const sum = await PV.get(api + "/summary");
    document.getElementById("summary-box").textContent = JSON.stringify(sum, null, 2);
    renderWall(sum.wall || []);
  }
  function bind() {
    PV.wireChrome();
    document.getElementById("btn-refresh").onclick = () => refresh().catch((e) => PV.flash(e, true));
    document.getElementById("action-form").onsubmit = async (e) => {
      e.preventDefault();
      try {
        const fd = new FormData(e.target);
        const body = {};
        fd.forEach((v, k) => { body[k] = v; });
        await PV.post(api, body);
        PV.flash(title + "已写入", false);
        e.target.reset();
        await refresh();
      } catch (ex) { PV.flash(ex, true); }
    };
    document.getElementById("btn-cross").onclick = async () => {
      try {
        const ref = document.getElementById("cross-ref").value.trim();
        const out = await PV.get("/api/gate/snapshot?ref=" + encodeURIComponent(ref));
        document.getElementById("cross-out").textContent = JSON.stringify(out, null, 2);
        PV.renderReadiness(document.getElementById("readiness-box"), out.readiness);
      } catch (ex) { PV.flash(ex, true); }
    };
  }
  function start() {
    bind();
    setTimeout(async () => {
      try { await PV.boot(title); await refresh(); }
      catch (e) { PV.flash(e, true); }
    }, 50);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
