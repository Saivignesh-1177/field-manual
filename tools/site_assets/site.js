/* Security Field Manual: site behaviour. No dependencies, works from file:// and any base path. */
(function () {
  "use strict";
  var doc = document.documentElement;
  var ROOT = doc.getAttribute("data-root") || "./";
  window.FM_ROOT = ROOT;

  function $(sel, el) { return (el || document).querySelector(sel); }
  function $$(sel, el) { return Array.prototype.slice.call((el || document).querySelectorAll(sel)); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  window.FM_esc = esc;

  function loadScript(src) {
    return new Promise(function (res, rej) {
      var s = document.createElement("script");
      s.src = src; s.onload = res; s.onerror = rej; document.head.appendChild(s);
    });
  }
  window.FM_loadScript = loadScript;

  /* ---------- theme */
  var themeBtn = $("#theme-toggle");
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var next = doc.getAttribute("data-theme") === "light" ? "dark" : "light";
      doc.setAttribute("data-theme", next);
      try { localStorage.setItem("fm-theme", next); } catch (e) {}
      themeBtn.setAttribute("aria-label", next === "light" ? "Switch to dark theme" : "Switch to light theme");
      var mc = document.querySelector('meta[name="theme-color"]');
      if (mc) mc.setAttribute("content", next === "light" ? "#ffffff" : "#0d0d0c");
    });
  }

  /* ---------- mobile menu */
  var menuBtn = $("#menu-btn"), nav = $("#site-nav");
  if (menuBtn && nav) {
    menuBtn.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  /* ---------- copy buttons */
  function copyText(text, btn) {
    function done() {
      if (!btn) return;
      var old = btn.textContent; btn.textContent = "Copied"; btn.classList.add("ok");
      setTimeout(function () { btn.textContent = old; btn.classList.remove("ok"); }, 1400);
    }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(done, function () { fallback(); });
    } else { fallback(); }
    function fallback() {
      var ta = document.createElement("textarea"); ta.value = text; ta.setAttribute("readonly", "");
      ta.style.position = "fixed"; ta.style.opacity = "0"; document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); } catch (e) {}
      document.body.removeChild(ta); done();
    }
  }
  window.FM_copy = copyText;
  $$(".code").forEach(function (block) {
    var pre = $("pre", block), head = $(".code-head", block);
    if (!pre || !head || $(".copy-btn", head)) return;
    var b = document.createElement("button");
    b.type = "button"; b.className = "copy-btn"; b.textContent = "Copy";
    b.setAttribute("aria-label", "Copy code to clipboard");
    b.addEventListener("click", function () { copyText(pre.innerText.replace(/\n$/, ""), b); });
    head.appendChild(b);
  });

  /* ---------- TOC scroll spy */
  var tocLinks = $$(".toc a");
  if (tocLinks.length && "IntersectionObserver" in window) {
    var map = {};
    tocLinks.forEach(function (a) { map[decodeURIComponent(a.getAttribute("href").slice(1))] = a; });
    var visible = {};
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { visible[e.target.id] = e.isIntersecting; });
      var heads = $$("article h2[id], article h3[id]");
      var current = null;
      for (var i = 0; i < heads.length; i++) {
        if (heads[i].getBoundingClientRect().top < 140) current = heads[i].id;
      }
      tocLinks.forEach(function (a) { a.classList.remove("active"); });
      if (current && map[current]) map[current].classList.add("active");
    }, { rootMargin: "-80px 0px -60% 0px" });
    $$("article h2[id], article h3[id]").forEach(function (h) { io.observe(h); });
  }

  /* ---------- search */
  var dlg = $("#search-dialog"), input = $("#search-input"), list = $("#search-results");
  var indexReady = null, sel = -1;
  function openSearch() {
    if (!dlg) return;
    if (typeof dlg.showModal === "function") dlg.showModal(); else dlg.setAttribute("open", "");
    input.focus(); input.select();
    if (!indexReady) {
      indexReady = loadScript(ROOT + "assets/data/search-index.js").then(function () { run(); });
    }
  }
  function closeSearch() { if (dlg && dlg.open) dlg.close(); }
  $$("[data-open-search]").forEach(function (b) { b.addEventListener("click", openSearch); });
  document.addEventListener("keydown", function (e) {
    var tag = (e.target.tagName || "").toLowerCase();
    var typing = tag === "input" || tag === "textarea" || tag === "select" || e.target.isContentEditable;
    if ((e.key === "k" && (e.ctrlKey || e.metaKey)) || (e.key === "/" && !typing)) {
      e.preventDefault(); openSearch();
    }
  });
  if (dlg) {
    dlg.addEventListener("click", function (e) { if (e.target === dlg) closeSearch(); });
    $("#search-close") && $("#search-close").addEventListener("click", closeSearch);
  }
  function tokenize(q) { return q.toLowerCase().split(/[^a-z0-9_.\-:&/]+/).filter(function (t) { return t.length > 1 || /\d/.test(t); }); }
  function highlight(text, terms) {
    var out = esc(text);
    terms.forEach(function (t) {
      var re = new RegExp("(" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "ig");
      out = out.replace(re, "<mark>$1</mark>");
    });
    return out;
  }
  function snippet(x, terms) {
    var lx = x.toLowerCase(), pos = -1;
    for (var i = 0; i < terms.length; i++) { pos = lx.indexOf(terms[i]); if (pos >= 0) break; }
    if (pos < 0) return x.slice(0, 160);
    var start = Math.max(0, pos - 60);
    return (start > 0 ? "... " : "") + x.slice(start, start + 200) + (start + 200 < x.length ? " ..." : "");
  }
  function run() {
    if (!window.FM_SEARCH || !list) return;
    var q = input.value.trim(), terms = tokenize(q);
    sel = -1;
    if (!terms.length) {
      list.innerHTML = '<li class="search-empty">Type to search ' + window.FM_SEARCH.length + " sections: commands, controls, tables, runbooks.</li>";
      return;
    }
    var res = [];
    window.FM_SEARCH.forEach(function (d) {
      var t = d.t.toLowerCase(), s = (d.s || "").toLowerCase(), x = d.lx || (d.lx = d.x.toLowerCase());
      var score = 0;
      for (var i = 0; i < terms.length; i++) {
        var term = terms[i], hit = false;
        if (t.indexOf(term) >= 0) { score += 12; hit = true; }
        if (s.indexOf(term) >= 0) { score += 7; hit = true; }
        var c = 0, p = x.indexOf(term);
        while (p >= 0 && c < 12) { c++; p = x.indexOf(term, p + term.length); }
        if (c) { score += 1 + Math.min(c, 12) * 0.6; hit = true; }
        if (!hit) return;
      }
      if (x.indexOf(q.toLowerCase()) >= 0) score += 8;
      res.push([score, d]);
    });
    res.sort(function (a, b) { return b[0] - a[0]; });
    if (!res.length) { list.innerHTML = '<li class="search-empty">No matches for "' + esc(q) + '".</li>'; return; }
    list.innerHTML = res.slice(0, 40).map(function (r) {
      var d = r[1];
      return '<li><a href="' + ROOT + d.u + '"><span class="r">' + esc(d.r) + '</span><span class="t">' + highlight(d.t + (d.s ? " / " + d.s : ""), terms) +
        '</span><span class="x">' + highlight(snippet(d.x, terms), terms) + "</span></a></li>";
    }).join("");
  }
  if (input) {
    input.addEventListener("input", function () { if (window.FM_SEARCH) run(); });
    input.addEventListener("keydown", function (e) {
      var items = $$("#search-results a");
      if (!items.length) return;
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        sel = e.key === "ArrowDown" ? Math.min(items.length - 1, sel + 1) : Math.max(0, sel - 1);
        items.forEach(function (a, i) { a.classList.toggle("sel", i === sel); });
        items[sel].scrollIntoView({ block: "nearest" });
      } else if (e.key === "Enter") {
        e.preventDefault();
        (items[sel >= 0 ? sel : 0]).click();
      }
    });
  }

  /* ---------- zone map */
  var zroot = $("[data-zonemap]");
  if (zroot && window.FM_ZONEMAP) zoneMap(zroot, window.FM_ZONEMAP);

  function zoneMap(root, D) {
    var grid = $(".zgrid", root), panel = $(".zpanel", root);
    var codeName = {};
    D.legend.forEach(function (l) { codeName[l.code || "-"] = l.meaning; });
    function zc(z) { return "z-" + z.slug; }
    function codeLabel(code) { return code ? (codeName[code] || code).split(":")[0] : "No regular duty"; }
    function swatch(code) { return '<i class="sw ' + (code ? esc(code) : "none") + '" aria-hidden="true"></i>'; }
    function chip(z) { return '<span class="zchip ' + zc(z) + '">' + esc(z.name) + "</span>"; }
    var h = '<colgroup><col class="rh">' + D.zones.map(function () { return "<col>"; }).join("") + '</colgroup><thead><tr><th scope="col">Chapter / role</th>';
    D.zones.forEach(function (z, zi) {
      h += '<th scope="col" class="' + zc(z) + '"><button type="button" data-zone="' + zi + '" aria-pressed="false"><span class="zn">' + esc(z.name) + '</span><span class="zt" aria-hidden="true"></span></button></th>';
    });
    h += "</tr></thead><tbody>";
    D.roles.forEach(function (r, ri) {
      h += '<tr data-r="' + ri + '"><th scope="row"><a href="' + ROOT + r.url + '"><span class="chno">' + (ri + 1) + '</span><span class="rn">' + esc(r.short) + "</span></a></th>";
      D.zones.forEach(function (z, zi) {
        var code = (D.codes[r.slug] || {})[z.name] || "";
        var label = r.short + " in " + z.name + ": " + codeLabel(code);
        h += '<td data-z="' + zi + '" class="' + zc(z) + '"><button type="button" class="zcell" data-r="' + ri + '" data-z="' + zi + '" aria-pressed="false" aria-label="' + esc(label) + '"><span class="blk ' + (code ? esc(code) : "none") + '" aria-hidden="true"></span></button></td>';
      });
      h += "</tr>";
    });
    grid.innerHTML = h + "</tbody>";
    var full = !!root.closest(".plate-col.full");

    function clearSel() {
      $$("[aria-pressed=true]", grid).forEach(function (b) { b.setAttribute("aria-pressed", "false"); });
      $$(".hl", grid).forEach(function (el) { el.classList.remove("hl"); });
    }
    function showCell(ri, zi) {
      clearSel();
      var r = D.roles[ri], z = D.zones[zi];
      var btn = $('.zcell[data-r="' + ri + '"][data-z="' + zi + '"]', grid);
      btn.setAttribute("aria-pressed", "true");
      $('tr[data-r="' + ri + '"]', grid).classList.add("hl");
      $$('td[data-z="' + zi + '"]', grid).forEach(function (td) { td.classList.add("hl"); });
      var code = (D.codes[r.slug] || {})[z.name] || "";
      var body = (D.snippets[r.slug] || {})[z.name];
      panel.innerHTML = '<div class="zp-head">' + chip(z) + "<h3>" + esc(r.title) + '</h3><p class="zcode">' + swatch(code) + esc(codeLabel(code)) + "</p></div>" +
        '<div class="body">' + (body || '<p class="empty">The handbook has no zone entry for this cell.</p>') + "</div>" +
        '<p class="zp-foot"><a class="btn small" href="' + ROOT + r.url + '">Chapter ' + (ri + 1) + ": " + esc(r.short) + " handbook</a></p>";
      if (window.matchMedia("(max-width: 1280px)").matches && root.dataset.scroll !== "0") panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
    function showZone(zi, scroll) {
      clearSel();
      var z = D.zones[zi];
      $('button[data-zone="' + zi + '"]', grid).setAttribute("aria-pressed", "true");
      $$('td[data-z="' + zi + '"]', grid).forEach(function (td) { td.classList.add("hl"); });
      var groups = {};
      D.roles.forEach(function (r, i) { var c = (D.codes[r.slug] || {})[z.name] || ""; (groups[c] = groups[c] || []).push([r, i]); });
      var html = '<div class="zp-head">' + chip(z) + "<h3>" + esc(z.name) + ' zone</h3></div><p class="scope">' + (z.scope || "") + "</p>";
      D.legend.forEach(function (l) {
        var rs = groups[l.code] || [];
        if (!rs.length || !l.code) return;
        html += '<p class="zcode">' + swatch(l.code) + esc(l.meaning.split(":")[0]) + '</p><ul class="rl">' +
          rs.map(function (x) { return '<li><a href="' + ROOT + x[0].url + '">' + (x[1] + 1) + ". " + esc(x[0].title) + "</a></li>"; }).join("") + "</ul>";
      });
      panel.innerHTML = html;
      if (scroll) root.scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
    }
    grid.addEventListener("click", function (e) {
      var c = e.target.closest(".zcell");
      if (c) { showCell(+c.dataset.r, +c.dataset.z); return; }
      var zb = e.target.closest("button[data-zone]");
      if (zb) showZone(+zb.dataset.zone);
    });
    grid.addEventListener("keydown", function (e) {
      var c = e.target.closest(".zcell"); if (!c) return;
      var r = +c.dataset.r, z = +c.dataset.z, nr = r, nz = z;
      if (e.key === "ArrowRight") nz = Math.min(D.zones.length - 1, z + 1);
      else if (e.key === "ArrowLeft") nz = Math.max(0, z - 1);
      else if (e.key === "ArrowDown") nr = Math.min(D.roles.length - 1, r + 1);
      else if (e.key === "ArrowUp") nr = Math.max(0, r - 1);
      else return;
      e.preventDefault();
      var n = $('.zcell[data-r="' + nr + '"][data-z="' + nz + '"]', grid); if (n) n.focus();
    });
    function fromHash(scroll) {
      var m = /^#zone-(.+)$/.exec(location.hash || "");
      if (!m) return false;
      for (var i = 0; i < D.zones.length; i++) if (D.zones[i].slug === m[1]) { showZone(i, scroll); return true; }
      return false;
    }
    window.addEventListener("hashchange", function () { fromHash(true); });
    if (fromHash(!full)) return;
    var start = root.getAttribute("data-start");
    var found = false;
    if (start) {
      var p = start.split(":"), ri = -1, zi = -1;
      D.roles.forEach(function (r, i) { if (r.slug === p[0]) ri = i; });
      D.zones.forEach(function (z, i) { if (z.name === p[1]) zi = i; });
      if (ri >= 0 && zi >= 0) { root.dataset.scroll = "0"; showCell(ri, zi); root.dataset.scroll = "1"; found = true; }
    }
    if (!found) showZone(0);
  }

  /* ---------- role picker */
  var picker = $("[data-role-picker]");
  if (picker) {
    var q = $("#role-q", picker), chips = $$(".fchip", picker), cards = $$("[data-text]", picker), count = $("#role-count", picker);
    var zone = "";
    function apply() {
      var t = (q.value || "").toLowerCase().trim(), n = 0;
      cards.forEach(function (c) {
        var okT = !t || c.getAttribute("data-text").indexOf(t) >= 0;
        var okZ = !zone || (c.getAttribute("data-zones") || "").split("|").indexOf(zone) >= 0;
        c.hidden = !(okT && okZ); if (!c.hidden) n++;
      });
      if (count) count.textContent = n + " of " + cards.length + " chapters";
    }
    q.addEventListener("input", apply);
    chips.forEach(function (ch) {
      ch.addEventListener("click", function () {
        var on = ch.getAttribute("aria-pressed") !== "true";
        chips.forEach(function (x) { x.setAttribute("aria-pressed", "false"); });
        ch.setAttribute("aria-pressed", on ? "true" : "false");
        zone = on ? ch.getAttribute("data-zone") : "";
        apply();
      });
    });
    apply();
  }

  /* ---------- role switcher in sidebar */
  var sw = $("#role-switch");
  if (sw) sw.addEventListener("change", function () { if (sw.value) location.href = ROOT + sw.value; });
})();
