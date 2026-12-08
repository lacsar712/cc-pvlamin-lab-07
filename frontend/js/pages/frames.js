/* 光伏层压台 · 边框封装 */
(function () {
  const api = "/api/frames";
  const title = "边框封装";
  async function renderOccupancy() {
    const box = document.getElementById("occupancy-canvas");
    if (!box) return;
    const data = await PV.get("/api/gate/occupancy");
    const cells = data.cells || [];
    if (!cells.length) { box.innerHTML = '<p class="muted">暂无占用</p>'; return; }
    box.innerHTML = cells.map((c) => {
      const cls = c.locked ? "err" : (c.main_frames.length ? "ok" : "warn");
      const frames = c.main_frames.length ? c.main_frames.join("、") : "空";
      const lock = c.locked ? "EL红灯·禁压锁" : "可压";
      const shadow = c.shadow_count ? ` · 影子归档${c.shadow_count}` : "";
      return `<div class="wall-cell ${cls}"><b>${c.batch_no}</b><br/>` +
        `<span class="chip ${cls}">${lock}</span> <span class="muted">主边=${frames}${shadow}</span></div>`;
    }).join("");
  }
  async function refresh() {
    const rows = await PV.get(api);
    PV.renderTable(document.getElementById("data-table"), rows.items || [], ["id", "status", "note"]);
    const sum = await PV.get(api + "/summary");
    document.getElementById("summary-box").textContent = JSON.stringify(sum, null, 2);
    await renderOccupancy();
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
