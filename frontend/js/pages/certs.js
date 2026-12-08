/* 光伏层压台 · 出厂层压签 */
(function () {
  const api = "/api/certs";
  const title = "出厂层压签";
  async function refresh() {
    const rows = await PV.get(api);
    PV.renderTable(document.getElementById("data-table"), rows.items || [], ["id", "status", "note"]);
    const sum = await PV.get(api + "/summary");
    document.getElementById("summary-box").textContent = JSON.stringify(sum, null, 2);
  }
  async function inquire() {
    const batch = document.getElementById("sign-batch").value.trim();
    const out = document.getElementById("sign-out");
    const data = await PV.get("/api/gate/sign?batch_no=" + encodeURIComponent(batch));
    const cls = data.signable ? "ok" : "err";
    const head = data.signable ? "可签发" : "拦截·禁假绿";
    out.innerHTML = `<span class="chip ${cls}">${head}</span> ` +
      `<span class="muted">EL判定=${data.el_verdict} 合格集=${(data.qualified_els || []).join("、") || "空"} ` +
      `主边=${(data.main_frames || []).join("、") || "空"} 影子归档=${data.shadow_count}</span><br/>` +
      (data.reasons || []).map((r) => `<span class="chip warn">${r}</span>`).join(" ");
  }
  function bind() {
    PV.wireChrome();
    document.getElementById("btn-sign").onclick = () => inquire().catch((e) => PV.flash(e, true));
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
