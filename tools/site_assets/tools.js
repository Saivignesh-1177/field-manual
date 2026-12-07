/* Security Field Manual: built-in tools. Pure client-side; data comes from assets/data/*.js generated from the Markdown sources. */
(function () {
  "use strict";
  var esc = window.FM_esc, ROOT = window.FM_ROOT || "./";
  function $(s, el) { return (el || document).querySelector(s); }
  function $$(s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); }
  function h(tag, attrs, html) {
    var e = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) { if (attrs[k] !== null && attrs[k] !== undefined) e.setAttribute(k, attrs[k]); });
    if (html !== undefined) e.innerHTML = html;
    return e;
  }
  function download(name, text, mime) {
    var blob = new Blob([text], { type: (mime || "text/plain") + ";charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 500);
  }
  function iso(d) { var z = new Date(d.getTime() - d.getTimezoneOffset() * 60000); return z.toISOString().slice(0, 10); }
  function parseDate(s) { if (!s) return null; var p = s.split("-"); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function addDays(d, n) { var x = new Date(d.getTime()); x.setDate(x.getDate() + n); return x; }
  function seg(name, options, value, onChange) {
    var wrap = h("div", { class: "seg", role: "group", "aria-label": name });
    options.forEach(function (o) {
      var b = h("button", { type: "button", "aria-pressed": String(o[0] === value) }, esc(o[1]));
      b.addEventListener("click", function () {
        $$("button", wrap).forEach(function (x) { x.setAttribute("aria-pressed", "false"); });
        b.setAttribute("aria-pressed", "true"); onChange(o[0]);
      });
      wrap.appendChild(b);
    });
    return wrap;
  }
  function mdCell(s) { return String(s == null ? "" : s).replace(/\|/g, "\\|").replace(/\n+/g, "<br>"); }
  function csvCell(s) { s = String(s == null ? "" : s); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }
  function store(key, val) { try { if (val === undefined) return JSON.parse(localStorage.getItem(key) || "null"); localStorage.setItem(key, JSON.stringify(val)); } catch (e) { return null; } }

  var D = window.FM_TOOLDATA || {};

  /* ================================================================ risk */
  var riskEl = $("#tool-risk");
  if (riskEl && D.risk) (function () {
    var R = D.risk;
    var st = { which: "residual", inherent: { l: 4, i: 4 }, residual: { l: 3, i: 4 } };
    function band(score) {
      for (var k = 0; k < R.bands.length; k++) { var b = R.bands[k]; if (score >= b.min && score <= b.max) return b; }
      return null;
    }
    function bandColor(score) { var b = band(score); return b ? b.band : ""; }
    var left = $("#risk-inputs"), right = $("#risk-output");
    left.innerHTML = "";
    var segWrap = h("div", { class: "field" }, '<span class="lbl">Score which view</span>');
    segWrap.appendChild(seg("Score view", [["inherent", "Inherent"], ["residual", "Residual"]], st.which, function (v) { st.which = v; renderInputs(); render(); }));
    segWrap.appendChild(h("span", { class: "hint" }, "Inherent: controls absent or assumed failed. Residual: with current, tested controls."));
    left.appendChild(segWrap);
    var lField = h("div", { class: "field" }), iField = h("div", { class: "field" });
    left.appendChild(lField); left.appendChild(iField);
    var meta = h("div", { class: "field" },
      '<label for="risk-id">Risk ID and title (optional, for the export)</label>' +
      '<input class="input" id="risk-id" placeholder="R-2026-001" style="width:9.5em"> <input class="input" id="risk-title" placeholder="Short title, under 10 words" style="width:calc(100% - 10.5em);min-width:12em">');
    left.appendChild(meta);
    function anchors(el, kind, list) {
      var cur = st[st.which][kind === "Likelihood" ? "l" : "i"];
      el.innerHTML = '<span class="lbl" id="lbl-' + kind + '">' + kind + " (" + st.which + ")</span>";
      var ul = h("ul", { class: "anchor-list", role: "group", "aria-labelledby": "lbl-" + kind });
      list.forEach(function (a) {
        var li = h("li");
        var b = h("button", { type: "button", "aria-pressed": String(a.score === cur) }, "<b>" + a.score + "</b><span><strong>" + esc(a.label) + "</strong> " + a.html + "</span>");
        b.addEventListener("click", function () { st[st.which][kind === "Likelihood" ? "l" : "i"] = a.score; renderInputs(); render(); });
        li.appendChild(b); ul.appendChild(li);
      });
      el.appendChild(ul);
    }
    function renderInputs() { anchors(lField, "Likelihood", R.likelihood); anchors(iField, "Impact", R.impact); }
    function render() {
      var inh = st.inherent.l * st.inherent.i, res = st.residual.l * st.residual.i;
      var b = band(res);
      var above = res > R.appetite;
      var html = '<div class="result" aria-live="polite"><div class="kicker">Residual score</div><div><span class="big">' + res + '</span><span class="band band-' + esc(b ? b.band : "") + '">' + esc(b ? b.band : "?") + "</span></div>" +
        '<dl class="kv"><dt>Formula</dt><dd>' + st.residual.l + " likelihood x " + st.residual.i + " impact = " + res + "</dd>" +
        "<dt>Inherent</dt><dd>" + st.inherent.l + " x " + st.inherent.i + " = " + inh + " (" + esc(bandColor(inh)) + ")</dd>";
      if (b) {
        html += "<dt>Treatment deadline</dt><dd>" + esc(b.deadline) + "</dd><dt>Who may accept</dt><dd>" + esc(b.accept) + "</dd><dt>Max acceptance</dt><dd>" + esc(b.maxlen) + "</dd>";
      }
      html += "<dt>Appetite</dt><dd>" + (above ? '<span class="bad-txt">Above appetite (&gt; ' + R.appetite + "): needs a funded treatment plan or a signed acceptance</span>" : '<span class="ok-txt">Within appetite (&le; ' + R.appetite + ")</span>") + "</dd></dl>";
      html += '<div class="heat" role="img" aria-label="5 by 5 heat map. Filled outline marks the residual cell, inner border marks the inherent cell.">';
      for (var i = 5; i >= 1; i--) {
        html += '<div class="ax">' + i + "</div>";
        for (var l = 1; l <= 5; l++) {
          var s = l * i, bb = band(s), cls = "band-" + (bb ? bb.band : "");
          if (l === st.residual.l && i === st.residual.i) cls += " on";
          if (l === st.inherent.l && i === st.inherent.i) cls += " inh";
          html += '<div class="' + cls + '">' + s + "</div>";
        }
      }
      html += '<div class="ax"></div>';
      for (var l2 = 1; l2 <= 5; l2++) html += '<div class="ax">L' + l2 + "</div>";
      html += "</div>" + '<p class="hint" style="font-size:.8rem;color:var(--muted)">Rows: impact. Columns: likelihood. Outline: residual. Inner border: inherent.</p></div>';
      html += '<div class="row-actions"><button class="btn small" type="button" id="risk-copy">Copy register row (Markdown)</button><button class="btn small" type="button" id="risk-dl">Download CSV row</button></div>';
      html += '<p class="notice">Scale, bands and appetite come from <a href="' + ROOT + R.source + '">the GRC risk register template</a>. Rebuild the site after editing it.</p>';
      right.innerHTML = html;
      function row() {
        var id = $("#risk-id").value || "R-YYYY-nnn", t = $("#risk-title").value || "";
        return { id: id, t: t, inh: st.inherent.l + " / " + st.inherent.i + " / " + inh, res: st.residual.l + " / " + st.residual.i + " / " + res + " (" + (b ? b.band : "") + ")" };
      }
      $("#risk-copy").addEventListener("click", function (e) {
        var r = row();
        var md = "| Risk ID | Title | Inherent L / I / score | Residual L / I / score |\n|---|---|---|---|\n| " + [r.id, mdCell(r.t), r.inh, r.res].join(" | ") + " |\n";
        window.FM_copy(md, e.target);
      });
      $("#risk-dl").addEventListener("click", function () {
        var r = row();
        download((r.id || "risk") + ".csv", "Risk ID,Title,Inherent L,Inherent I,Inherent score,Residual L,Residual I,Residual score,Band\n" +
          [r.id, r.t, st.inherent.l, st.inherent.i, inh, st.residual.l, st.residual.i, res, b ? b.band : ""].map(csvCell).join(",") + "\n", "text/csv");
      });
    }
    renderInputs(); render();
  })();

  /* ================================================================ vuln SLA */
  var vEl = $("#tool-vuln");
  if (vEl && D.vuln) (function () {
    var V = D.vuln;
    var st = { kev: false, exploited: false, internet: false, tier0: false, epss: 0.02, cvss: 7.5, detected: iso(new Date()), kevAdded: "" };
    var left = $("#vuln-inputs"), right = $("#vuln-output");
    function yn(label, key, hint) {
      var f = h("div", { class: "field" }, '<span class="lbl">' + esc(label) + "</span>");
      f.appendChild(seg(label, [[true, "Yes"], [false, "No"]], st[key], function (v) { st[key] = v; render(); toggle(); }));
      if (hint) f.appendChild(h("span", { class: "hint" }, hint));
      left.appendChild(f);
    }
    left.innerHTML = "";
    yn("In CISA KEV", "kev", "Known Exploited Vulnerabilities catalog listing.");
    yn("Internet-facing", "internet", "Asset tag exposure=internet.");
    yn("Tier-0 asset", "tier0", "Identity providers, domain controllers, CI/CD control plane and similar. Asset tag tier=0.");
    yn("Confirmed exploited (outside KEV)", "exploited", "Vendor, CTI or your own incident confirms exploitation.");
    var nf = h("div", { class: "field" },
      '<label for="v-epss">EPSS probability (0 to 1)</label><input class="input" id="v-epss" type="number" min="0" max="1" step="0.01" value="' + st.epss + '" style="width:8em"> ' +
      '<input id="v-epss-r" type="range" min="0" max="1" step="0.01" value="' + st.epss + '" aria-label="EPSS slider" style="width:calc(100% - 9.5em);vertical-align:middle;accent-color:var(--green)">' +
      '<span class="hint">Threshold from the standard: ' + V.epss + "</span>");
    left.appendChild(nf);
    var cf = h("div", { class: "field" },
      '<label for="v-cvss">CVSS 4.0 score (CVSS-BTE, or CVSS-B if that is all you have)</label><input class="input" id="v-cvss" type="number" min="0" max="10" step="0.1" value="' + st.cvss + '" style="width:8em">');
    left.appendChild(cf);
    var df = h("div", { class: "field" },
      '<label for="v-det">First detected in your estate</label><input class="input" id="v-det" type="date" value="' + st.detected + '">' +
      '<div id="v-kev-wrap" style="margin-top:10px"><label for="v-kevd">KEV dateAdded (if the finding was already open)</label><input class="input" id="v-kevd" type="date"></div>');
    left.appendChild(df);
    function toggle() { $("#v-kev-wrap").style.display = st.kev ? "" : "none"; }
    $("#v-epss").addEventListener("input", function (e) { st.epss = parseFloat(e.target.value) || 0; $("#v-epss-r").value = st.epss; render(); });
    $("#v-epss-r").addEventListener("input", function (e) { st.epss = parseFloat(e.target.value) || 0; $("#v-epss").value = st.epss; render(); });
    $("#v-cvss").addEventListener("input", function (e) { st.cvss = parseFloat(e.target.value) || 0; render(); });
    $("#v-det").addEventListener("input", function (e) { st.detected = e.target.value; render(); });
    $("#v-kevd").addEventListener("input", function (e) { st.kevAdded = e.target.value; render(); });
    toggle();

    function tierOf() {
      var exploited = st.kev || st.exploited, epssHit = st.epss >= V.epss;
      if (exploited && (st.internet || st.tier0)) return ["P0", (st.kev ? "In KEV" : "Confirmed exploited") + " and " + (st.internet ? "internet-facing" : "tier-0 asset") + "."];
      if (st.kev) return ["P1", "In KEV on an asset that is neither internet-facing nor tier-0."];
      if (st.cvss >= V.cvss.p1 && (st.internet || epssHit)) return ["P1", "CVSS " + st.cvss + " (" + V.cvss.p1 + "+) with " + (st.internet ? "internet exposure" : "EPSS " + st.epss + " at or above " + V.epss) + "."];
      if (st.cvss >= V.cvss.p2) return ["P2", "CVSS " + st.cvss + " in the " + V.cvss.p2 + " to " + (V.cvss.p1 - 0.1).toFixed(1) + " band" + (st.cvss >= V.cvss.p1 ? " (9.0+ but no internet exposure and EPSS below threshold)" : "") + "."];
      if (epssHit) return ["P2", "EPSS " + st.epss + " is at or above " + V.epss + " (any asset)."];
      if (st.exploited) return ["P2", "Confirmed exploited but not internet-facing or tier-0: treated as at least P2. Check with VM engineering."];
      if (st.cvss >= V.cvss.p3) return ["P3", "CVSS " + st.cvss + " in the " + V.cvss.p3 + " to " + (V.cvss.p2 - 0.1).toFixed(1) + " band."];
      return ["P4", "CVSS " + st.cvss + " below " + V.cvss.p3 + "."];
    }
    function due(start, d) {
      if (!d || d.none) return null;
      if (d.hours) { var x = new Date(start.getTime() + d.hours * 3600000); return { date: x, text: iso(x) + " (" + d.hours + " hours)" }; }
      var y = addDays(start, d.days); return { date: y, text: iso(y) + " (" + d.days + " days" + (d.note ? ", " + d.note : "") + ")" };
    }
    function render() {
      var t = tierOf(), tier = V.tiers.filter(function (x) { return x.tier === t[0]; })[0];
      var det = parseDate(st.detected) || new Date(), start = det, startWhy = "first detection";
      if (st.kev && st.kevAdded) { var k = parseDate(st.kevAdded); if (k && k > det) { start = k; startWhy = "KEV dateAdded (later than first detection)"; } }
      var m = due(start, tier.mitigate), r = due(start, tier.remediate);
      var today = new Date(); today.setHours(0, 0, 0, 0);
      var late = r && r.date < today;
      var html = '<div class="result" aria-live="polite"><div class="kicker">Tier</div><div><span class="big">' + esc(tier.tier) + '</span><span class="band tier-' + esc(tier.tier) + '">' + esc(tier.name) + "</span></div>" +
        '<dl class="kv"><dt>Clock starts</dt><dd>' + iso(start) + " (" + esc(startWhy) + ")</dd>" +
        "<dt>Mitigate by</dt><dd>" + (m ? esc(m.text) : "n/a") + "</dd>" +
        "<dt>Remediate by</dt><dd>" + (r ? esc(r.text) : "n/a") + (late ? ' <span class="bad-txt">already past due</span>' : "") + "</dd>" +
        "<dt>Exception approver</dt><dd>" + esc(tier.approver) + "</dd>" +
        (tier.exception ? "<dt>Max exception</dt><dd>" + esc(tier.exception) + "</dd>" : "") +
        "</dl><ul class=\"reason\"><li>Why: " + esc(t[1]) + "</li><li>Tier criteria: " + tier.criteria_html + "</li></ul></div>";
      html += '<div class="row-actions"><button class="btn small" type="button" id="v-copy">Copy finding summary</button></div>';
      html += '<details class="notice"><summary>Rules from the standard</summary><ol>' + V.rules.map(function (x) { return "<li>" + x + "</li>"; }).join("") + "</ol></details>";
      html += '<p class="notice">Tiers, thresholds and SLAs come from <a href="' + ROOT + V.source + '">the vulnerability management standard template</a>. Values in angle brackets there are suggested defaults; set your own and rebuild.</p>';
      right.innerHTML = html;
      $("#v-copy").addEventListener("click", function (e) {
        var txt = "Tier " + tier.tier + " (" + tier.name + "). KEV: " + (st.kev ? "yes" : "no") + ", internet-facing: " + (st.internet ? "yes" : "no") + ", tier-0: " + (st.tier0 ? "yes" : "no") +
          ", EPSS " + st.epss + ", CVSS " + st.cvss + ". Clock start " + iso(start) + ". Mitigate by " + (m ? m.text : "n/a") + ". Remediate by " + (r ? r.text : "n/a") + ". Exception approver: " + tier.approver + ".";
        window.FM_copy(txt, e.target);
      });
    }
    render();
  })();

  /* ================================================================ RACI */
  var raciEl = $("#tool-raci");
  if (raciEl && D.raci) (function () {
    var X = D.raci, KEY = "fm-raci-v1";
    var LET = ["", "R", "A", "A/R", "C", "I"];
    var st = store(KEY) || { process: "", roles: ["GRC Analyst", "IAM Engineer", "Application owner", "Security lead"], rows: [{ a: "", c: {}, ev: "" }] };
    var tbl = $("#raci-table"), out = $("#raci-out"), chk = $("#raci-checks");
    var addSel = $("#raci-add-role");
    addSel.innerHTML = '<option value="">Add a role...</option>' + X.roles.map(function (r) { return '<option value="' + esc(r) + '">' + esc(r) + "</option>"; }).join("") + '<option value="__custom">Custom role...</option>';
    addSel.addEventListener("change", function () {
      var v = addSel.value; addSel.value = "";
      if (!v) return;
      if (v === "__custom") { v = prompt("Role name"); if (!v) return; }
      if (st.roles.indexOf(v) < 0) st.roles.push(v);
      save(); render();
    });
    $("#raci-add-row").addEventListener("click", function () { st.rows.push({ a: "", c: {}, ev: "" }); save(); render(); var ins = $$(".act input", tbl); ins[ins.length - 1].focus(); });
    $("#raci-example").addEventListener("click", function () {
      st = JSON.parse(JSON.stringify(X.example)); save(); render();
    });
    $("#raci-clear").addEventListener("click", function () {
      if (!confirm("Clear the matrix?")) return;
      st = { process: "", roles: [], rows: [{ a: "", c: {}, ev: "" }] }; save(); render();
    });
    $("#raci-process").addEventListener("input", function (e) { st.process = e.target.value; save(); exportView(); });
    function save() { store(KEY, st); }
    function render() {
      $("#raci-process").value = st.process || "";
      var hh = '<thead><tr><th scope="col">#</th><th scope="col">Activity (verb + object)</th>';
      st.roles.forEach(function (r, i) {
        hh += '<th scope="col"><input class="input" data-role="' + i + '" value="' + esc(r) + '" aria-label="Role name ' + (i + 1) + '"><button type="button" class="btn small" data-delrole="' + i + '" aria-label="Remove role ' + esc(r) + '" style="margin-top:4px;padding:2px 8px">Remove</button></th>';
      });
      hh += '<th scope="col">Evidence produced</th><th scope="col">Check</th><th scope="col"><span class="sr-only">Row actions</span></th></tr></thead><tbody>';
      st.rows.forEach(function (row, ri) {
        hh += "<tr><td>" + (ri + 1) + '</td><td class="act"><input class="input" data-act="' + ri + '" value="' + esc(row.a) + '" aria-label="Activity ' + (ri + 1) + '"></td>';
        st.roles.forEach(function (r, ci) {
          var v = row.c[r] || "";
          hh += '<td><select class="input" data-cell="' + ri + '|' + ci + '" aria-label="' + esc(r) + " for activity " + (ri + 1) + '">' +
            LET.map(function (L) { return '<option' + (L === v ? " selected" : "") + ' value="' + L + '">' + (L || "-") + "</option>"; }).join("") + "</select></td>";
        });
        hh += '<td><input class="input" data-ev="' + ri + '" value="' + esc(row.ev || "") + '" aria-label="Evidence for activity ' + (ri + 1) + '"></td><td class="chk" id="chk-' + ri + '"></td>' +
          '<td><button type="button" class="btn small" data-delrow="' + ri + '" aria-label="Delete activity ' + (ri + 1) + '">Delete</button></td></tr>';
      });
      tbl.innerHTML = hh + "</tbody>";
      validate(); exportView();
    }
    tbl.addEventListener("input", function (e) {
      var t = e.target;
      if (t.dataset.act !== undefined) st.rows[+t.dataset.act].a = t.value;
      else if (t.dataset.ev !== undefined) st.rows[+t.dataset.ev].ev = t.value;
      else if (t.dataset.role !== undefined) {
        var i = +t.dataset.role, old = st.roles[i], nv = t.value;
        st.rows.forEach(function (r) { if (r.c[old] !== undefined) { r.c[nv] = r.c[old]; delete r.c[old]; } });
        st.roles[i] = nv;
      } else return;
      save(); validate(); exportView();
    });
    tbl.addEventListener("change", function (e) {
      var t = e.target;
      if (t.dataset.cell) { var p = t.dataset.cell.split("|"); st.rows[+p[0]].c[st.roles[+p[1]]] = t.value; save(); validate(); exportView(); }
    });
    tbl.addEventListener("click", function (e) {
      var t = e.target.closest("button"); if (!t) return;
      if (t.dataset.delrow !== undefined) { st.rows.splice(+t.dataset.delrow, 1); if (!st.rows.length) st.rows.push({ a: "", c: {}, ev: "" }); }
      else if (t.dataset.delrole !== undefined) { var r = st.roles.splice(+t.dataset.delrole, 1)[0]; st.rows.forEach(function (row) { delete row.c[r]; }); }
      else return;
      save(); render();
    });
    function validate() {
      var issues = [], rCount = {};
      st.roles.forEach(function (r) { rCount[r] = 0; });
      st.rows.forEach(function (row, ri) {
        var a = 0, r = 0;
        st.roles.forEach(function (role) {
          var v = row.c[role] || "";
          if (v === "A" || v === "A/R") a++;
          if (v === "R" || v === "A/R") { r++; rCount[role]++; }
        });
        var cell = $("#chk-" + ri), msg = [];
        if (a !== 1) msg.push(a === 0 ? "no A" : a + " A's");
        if (r < 1) msg.push("no R");
        if (row.a && !/^[A-Z][a-z]+/.test(row.a.trim())) msg.push("start with a verb");
        if (cell) cell.innerHTML = msg.length ? '<span class="bad-txt">' + esc(msg.join(", ")) + "</span>" : '<span class="ok-txt">OK</span>';
        if (msg.length && (row.a || a || r)) issues.push("Row " + (ri + 1) + ": " + msg.join(", "));
      });
      var n = st.rows.length;
      st.roles.forEach(function (role) {
        if (n >= 3 && rCount[role] / n > 0.6) issues.push(role + " is R on " + rCount[role] + " of " + n + " rows (over 60%): overloaded?");
        var any = st.rows.some(function (row) { var v = row.c[role] || ""; return v && v !== "I"; });
        if (!any && n) issues.push(role + " has only I or nothing: does it need to be on the matrix?");
      });
      chk.innerHTML = issues.length ? '<ul class="reason">' + issues.map(function (i) { return '<li class="warn-txt">' + esc(i) + "</li>"; }).join("") + "</ul>" : '<p class="ok-txt">All rows have exactly one A and at least one R.</p>';
    }
    function rowsOut() {
      return st.rows.filter(function (r) { return r.a || Object.keys(r.c).some(function (k) { return r.c[k]; }); });
    }
    function toMd() {
      var rows = rowsOut();
      var md = "# RACI matrix" + (st.process ? ": " + st.process : "") + "\n\nR = Responsible, A = Accountable, C = Consulted, I = Informed.\n\n";
      md += "| # | Activity | " + st.roles.map(mdCell).join(" | ") + " | Evidence produced |\n";
      md += "|---|---|" + st.roles.map(function () { return "---"; }).join("|") + "|---|\n";
      rows.forEach(function (r, i) { md += "| " + (i + 1) + " | " + mdCell(r.a) + " | " + st.roles.map(function (role) { return r.c[role] || ""; }).join(" | ") + " | " + mdCell(r.ev) + " |\n"; });
      return md;
    }
    function toCsv() {
      var rows = rowsOut();
      var csv = ["#", "Activity"].concat(st.roles).concat(["Evidence produced"]).map(csvCell).join(",") + "\n";
      rows.forEach(function (r, i) { csv += [i + 1, r.a].concat(st.roles.map(function (role) { return r.c[role] || ""; })).concat([r.ev]).map(csvCell).join(",") + "\n"; });
      return csv;
    }
    function exportView() { out.textContent = toMd(); }
    $("#raci-md").addEventListener("click", function () { download("raci-matrix.md", toMd(), "text/markdown"); });
    $("#raci-csv").addEventListener("click", function () { download("raci-matrix.csv", toCsv(), "text/csv"); });
    $("#raci-copy").addEventListener("click", function (e) { window.FM_copy(toMd(), e.target); });
    render();
  })();

  /* ================================================================ 30/60/90 */
  var planEl = $("#tool-plan");
  if (planEl && D.plans) (function () {
    var P = D.plans, sel = $("#plan-role"), start = $("#plan-start"), box = $("#plan-phases"), out = $("#plan-out");
    sel.innerHTML = P.map(function (p, i) { return '<option value="' + i + '">' + esc(p.title) + "</option>"; }).join("");
    var hash = decodeURIComponent((location.hash || "").slice(1));
    P.forEach(function (p, i) { if (p.slug === hash) sel.value = String(i); });
    start.value = iso(new Date());
    var checks = {}, extra = {};
    function phaseDates(k) {
      var s = parseDate(start.value) || new Date();
      var a = addDays(s, k * 30), b = addDays(s, k * 30 + 29);
      return [a, b];
    }
    function render() {
      var p = P[+sel.value];
      box.innerHTML = p.phases.map(function (ph, k) {
        var d = phaseDates(k);
        return '<section class="phase"><h3>' + esc(ph.title) + '</h3><div class="dates">' + iso(d[0]) + " to " + iso(d[1]) + "</div><ul>" +
          ph.items.map(function (it, j) {
            var id = "pl-" + k + "-" + j;
            return '<li><input type="checkbox" id="' + id + '" data-k="' + id + '"' + (checks[p.slug + id] ? " checked" : "") + '><label for="' + id + '">' + (it.kind ? '<span class="k">' + esc(it.kind) + "</span>" : "") + it.html + "</label></li>";
          }).join("") + "</ul>" +
          '<label class="lbl" for="ex-' + k + '" style="font-size:.8rem;color:var(--muted)">Your own items for this phase (one per line)</label><textarea class="input" id="ex-' + k + '" data-ex="' + k + '">' + esc(extra[p.slug + k] || "") + "</textarea></section>";
      }).join("");
      exportView();
    }
    function toMd() {
      var p = P[+sel.value];
      var md = "# 30/60/90 day plan: " + p.title + "\n\nStart date: " + start.value + "\nSource: Field Manual, " + p.title + " handbook, section \"First 30 / 60 / 90 days\".\n";
      p.phases.forEach(function (ph, k) {
        var d = phaseDates(k);
        md += "\n## " + ph.title + " (" + iso(d[0]) + " to " + iso(d[1]) + ")\n\n";
        ph.items.forEach(function (it, j) { md += "- [" + (checks[p.slug + "pl-" + k + "-" + j] ? "x" : " ") + "] " + (it.kind ? "**" + it.kind + ":** " : "") + it.md + "\n"; });
        (extra[p.slug + k] || "").split("\n").forEach(function (l) { if (l.trim()) md += "- [ ] " + l.trim() + "\n"; });
      });
      return md;
    }
    function exportView() { out.textContent = toMd(); }
    sel.addEventListener("change", function () { history.replaceState(null, "", "#" + P[+sel.value].slug); render(); });
    start.addEventListener("input", render);
    box.addEventListener("change", function (e) { if (e.target.dataset.k) { checks[P[+sel.value].slug + e.target.dataset.k] = e.target.checked; exportView(); } });
    box.addEventListener("input", function (e) { if (e.target.dataset.ex !== undefined) { extra[P[+sel.value].slug + e.target.dataset.ex] = e.target.value; exportView(); } });
    $("#plan-md").addEventListener("click", function () { download("30-60-90-" + P[+sel.value].slug + ".md", toMd(), "text/markdown"); });
    $("#plan-copy").addEventListener("click", function (e) { window.FM_copy(toMd(), e.target); });
    $("#plan-print").addEventListener("click", function () { window.print(); });
    render();
  })();

  /* ================================================================ template filler */
  var fillEl = $("#tool-fill");
  if (fillEl && D.templates) (function () {
    var T = D.templates, sel = $("#fill-tpl"), form = $("#fill-form"), out = $("#fill-out"), keepG = $("#fill-guidance");
    sel.innerHTML = T.map(function (t, i) { return '<option value="' + i + '">' + esc(t.title) + "</option>"; }).join("");
    var hash = decodeURIComponent((location.hash || "").slice(1));
    T.forEach(function (t, i) { if (t.slug === hash) sel.value = String(i); });
    var vals = {};
    function key(k) { return T[+sel.value].slug + ":" + k; }
    function val(k, d) { var v = vals[key(k)]; return v === undefined ? (d || "") : v; }
    function ta(k, ph, d, label, rows) {
      return '<textarea class="input" rows="' + (rows || 1) + '" data-k="' + esc(k) + '" placeholder="' + esc(ph || "") + '" aria-label="' + esc(label || ph || "value") + '">' + esc(val(k, d)) + "</textarea>";
    }
    function render() {
      var t = T[+sel.value], html = "";
      html += '<div class="form-block"><h2>Document control</h2><table class="ftable"><tbody>';
      t.fm.forEach(function (f) {
        html += '<tr><td class="lbl">' + esc(f.key) + "</td><td>" + ta("fm:" + f.key, f.ph, f.val, f.key) + "</td></tr>";
      });
      html += "</tbody></table></div>";
      t.blocks.forEach(function (b, bi) {
        var k = "b" + bi;
        if (b.t === "h") { html += "<h" + Math.min(4, b.level) + ' class="form-block">' + esc(b.text) + "</h" + Math.min(4, b.level) + ">"; return; }
        if (b.t === "guide") { html += '<div class="guide">' + b.html + "</div>"; return; }
        if (b.t === "static") { html += '<div class="static-md form-block">' + b.html + "</div>"; return; }
        if (b.t === "text") { html += '<div class="form-block">' + ta(k, "", b.md, "Text block " + bi, Math.min(8, Math.max(2, Math.ceil(b.md.length / 70)))) + "</div>"; return; }
        if (b.t === "checks") {
          html += '<div class="form-block">' + b.items.map(function (it, j) {
            var id = "fc-" + bi + "-" + j;
            return '<div><input type="checkbox" id="' + id + '" data-k="' + k + ":" + j + '"' + (val(k + ":" + j) ? " checked" : "") + '> <label for="' + id + '">' + it.html + "</label></div>";
          }).join("") + "</div>"; return;
        }
        if (b.t === "table") {
          var rows = val(k + ":rows", null) || b.rows.length;
          html += '<div class="form-block table-wrap"><table class="ftable"><thead><tr>' + b.header.map(function (c) { return "<th>" + esc(c) + "</th>"; }).join("") + "</tr></thead><tbody>";
          for (var r = 0; r < rows; r++) {
            var src = b.rows[r] || [];
            html += "<tr>" + b.header.map(function (c, ci) {
              var cell = src[ci] || { v: "", ph: "" };
              if (cell.label) return '<td class="lbl">' + cell.html + "</td>";
              return "<td>" + ta(k + ":" + r + ":" + ci, cell.ph || c, cell.v, c + " row " + (r + 1)) + "</td>";
            }).join("") + "</tr>";
          }
          html += "</tbody></table></div>";
          if (b.grow) html += '<div class="form-block"><button type="button" class="btn small" data-addrow="' + k + '" data-n="' + rows + '">Add row</button></div>';
          return;
        }
      });
      form.innerHTML = html;
      exportView();
    }
    function toMd() {
      var t = T[+sel.value], md = "---\n";
      t.fm.forEach(function (f) { md += f.key + ": " + (val("fm:" + f.key, f.val) || f.ph) + "\n"; });
      md += "---\n\n";
      t.blocks.forEach(function (b, bi) {
        var k = "b" + bi;
        if (b.t === "h") { md += "#".repeat(b.level) + " " + b.text + "\n\n"; return; }
        if (b.t === "guide") { if (keepG.checked) md += b.md.split("\n").map(function (l) { return "> " + l; }).join("\n") + "\n\n"; return; }
        if (b.t === "static") { md += b.md + "\n\n"; return; }
        if (b.t === "text") { md += val(k, b.md) + "\n\n"; return; }
        if (b.t === "checks") { b.items.forEach(function (it, j) { md += "- [" + (val(k + ":" + j) ? "x" : " ") + "] " + it.md + "\n"; }); md += "\n"; return; }
        if (b.t === "table") {
          var rows = val(k + ":rows", null) || b.rows.length;
          md += "| " + b.header.map(mdCell).join(" | ") + " |\n|" + b.header.map(function () { return "---"; }).join("|") + "|\n";
          for (var r = 0; r < rows; r++) {
            var src = b.rows[r] || [];
            md += "| " + b.header.map(function (c, ci) {
              var cell = src[ci] || { v: "" };
              if (cell.label) return cell.md;
              return mdCell(val(k + ":" + r + ":" + ci, cell.v));
            }).join(" | ") + " |\n";
          }
          md += "\n";
        }
      });
      return md.replace(/\n{3,}/g, "\n\n");
    }
    function exportView() { out.textContent = toMd(); }
    form.addEventListener("input", function (e) {
      var k = e.target.dataset.k; if (!k) return;
      vals[key(k)] = e.target.type === "checkbox" ? e.target.checked : e.target.value; exportView();
    });
    form.addEventListener("change", function (e) { if (e.target.type === "checkbox" && e.target.dataset.k) { vals[key(e.target.dataset.k)] = e.target.checked; exportView(); } });
    form.addEventListener("click", function (e) {
      var b = e.target.closest("[data-addrow]"); if (!b) return;
      vals[key(b.dataset.addrow + ":rows")] = (+b.dataset.n) + 1; render();
    });
    sel.addEventListener("change", function () { history.replaceState(null, "", "#" + T[+sel.value].slug); render(); });
    keepG.addEventListener("change", exportView);
    $("#fill-md").addEventListener("click", function () { var t = T[+sel.value]; download(t.slug + "-" + iso(new Date()) + ".md", toMd(), "text/markdown"); });
    $("#fill-copy").addEventListener("click", function (e) { window.FM_copy(toMd(), e.target); });
    $("#fill-reset").addEventListener("click", function () { var p = T[+sel.value].slug + ":"; Object.keys(vals).forEach(function (k) { if (k.indexOf(p) === 0) delete vals[k]; }); render(); });
    render();
  })();
})();
