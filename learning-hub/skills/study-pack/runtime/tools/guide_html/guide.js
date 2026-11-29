(function () {
  "use strict";
  var doc = document, root = doc.documentElement, body = doc.body;
  var course = body.getAttribute("data-course") || "guide";
  function store(key, val) {
    try {
      if (val === undefined) { return window.localStorage.getItem(key); }
      window.localStorage.setItem(key, val);
    } catch (e) { return null; }
    return null;
  }

  // Reader chrome language (B3): a page may carry a label map (#lh-chrome); English otherwise.
  var chromeMap = null, chromeLang = "en";
  var chromeEl = doc.getElementById("lh-chrome");
  if (chromeEl) { try { chromeMap = JSON.parse(chromeEl.textContent); } catch (e) { chromeMap = null; } }
  function T(s) { return (chromeLang !== "en" && chromeMap && chromeMap[s]) || s; }

  // Theme: auto -> light -> dark.
  var themeBtn = doc.getElementById("theme");
  function setTheme(t) {
    root.setAttribute("data-theme", t);
    if (themeBtn) { themeBtn.textContent = T("Theme") + ": " + T(t); }
    store("lh-theme", t);
  }
  setTheme(store("lh-theme") || "auto");
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var order = ["auto", "light", "dark"];
      setTheme(order[(order.indexOf(root.getAttribute("data-theme")) + 1) % 3]);
    });
  }

  // Reading width (G3): comfortable / wide / full, saved on this device; wide by default.
  var WIDTHS = ["comfortable", "wide", "full"];
  var widthBtns = doc.querySelectorAll("#widths button[data-w]");
  function setWidth(w, save) {
    if (WIDTHS.indexOf(w) < 0) { w = "wide"; }
    var main = doc.getElementById("main"), mark = null, top = 0;
    if (save && main && doc.elementFromPoint) {     // keep the line being read where it is
      var mr = main.getBoundingClientRect();
      mark = doc.elementFromPoint(mr.left + mr.width / 2, Math.max(80, window.innerHeight * 0.25));
      if (mark && !main.contains(mark)) { mark = null; }
      if (mark) { top = mark.getBoundingClientRect().top; }
    }
    root.setAttribute("data-width", w);
    widthBtns.forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-w") === w ? "true" : "false"); });
    if (mark) { window.scrollBy(0, mark.getBoundingClientRect().top - top); }
    if (save) { store("lh-width", w); }
  }
  setWidth(store("lh-width"), false);
  widthBtns.forEach(function (b) {
    b.addEventListener("click", function () { setWidth(b.getAttribute("data-w"), true); });
  });

  // Contents pane (G3): collapsible units, filter, done counts, and the lesson being read.
  var toc = doc.getElementById("toc");
  var tocBtn = doc.getElementById("toc-toggle");
  if (tocBtn) {
    tocBtn.addEventListener("click", function () {
      var hidden = body.classList.toggle("no-toc");
      tocBtn.setAttribute("aria-expanded", hidden ? "false" : "true");
    });
  }
  var units = toc ? Array.prototype.slice.call(toc.querySelectorAll("li.tu[data-unit]")) : [];
  var follow = !!toc && toc.querySelectorAll("a[data-sid]").length > 40;  // long guides: the unit being read stays open
  var allBtn = doc.getElementById("toc-all"), q = doc.getElementById("toc-q"), tocNote = doc.getElementById("toc-n");
  var savedOpen = null, current = null, links = {};
  function unitToggle(li) { return li.querySelector(":scope > .tr > .tx"); }
  function isOpen(li) { var b = unitToggle(li); return !b || b.getAttribute("aria-expanded") === "true"; }
  function setOpen(li, open) {
    var b = unitToggle(li), list = li.querySelector(":scope > ol.ts");
    if (b) { b.setAttribute("aria-expanded", open ? "true" : "false"); }
    if (list) { list.hidden = !open; }
    li.classList.toggle("closed", !open);
  }
  function filtering() { return !!(q && q.value.trim()); }
  function syncAll() {
    if (!allBtn) { return; }
    allBtn.hidden = units.length < 2 || filtering();
    var label = units.some(isOpen) ? "Collapse all" : "Expand all";
    allBtn.setAttribute("data-en", label);
    allBtn.textContent = T(label);
  }
  function visible(el) { return !!el && el.getClientRects().length > 0; }
  function keepVisible(a) {
    if (!toc || toc.scrollHeight <= toc.clientHeight || !visible(a)) { return; }
    var t = toc.getBoundingClientRect(), r = a.getBoundingClientRect();
    var head = toc.querySelector(".toc-head"), off = head ? head.offsetHeight : 0;
    if (r.top < t.top + off) { toc.scrollTop -= t.top + off - r.top + 8; }
    else if (r.bottom > t.bottom) { toc.scrollTop += r.bottom - t.bottom + 8; }
  }
  function markCurrent(id) {
    var a = links[id];
    if (!a) { return; }
    var li = a.closest("li.tu");
    if (follow && li && li.hasAttribute("data-unit") && !filtering()) {
      units.forEach(function (u) {
        var user = u.getAttribute("data-user");
        if (u === li) { if (user !== "closed" && !isOpen(u)) { setOpen(u, true); } }
        else if (!user && isOpen(u)) { setOpen(u, false); }
      });
      syncAll();
    }
    var shown = visible(a) ? a : (li && li.querySelector(":scope > .tr a.tl")) || a;
    if (current && current !== shown) { current.removeAttribute("aria-current"); }
    current = shown;
    shown.setAttribute("aria-current", "location");
    units.forEach(function (u) { u.classList.toggle("has-cur", u === li); });
    keepVisible(shown);
  }
  function applyFilter() {
    var needle = q.value.trim().toLowerCase(), hits = 0;
    if (needle && !savedOpen) { savedOpen = units.map(isOpen); }
    toc.querySelectorAll(".toc-list > li").forEach(function (li) {
      var head = li.querySelector(":scope > .tr");
      var headHit = !!needle && !!head && head.textContent.toLowerCase().indexOf(needle) >= 0;
      var subs = li.querySelectorAll(":scope > ol > li"), subHits = 0;
      subs.forEach(function (s) {
        var hit = !needle || headHit || s.textContent.toLowerCase().indexOf(needle) >= 0;
        s.hidden = !hit;
        if (hit) { subHits += 1; }
      });
      var show = !needle || headHit || subHits > 0;
      li.hidden = !show;
      if (needle && show) {
        hits += subs.length ? subHits : 1;
        if (subs.length) { setOpen(li, true); }
      }
    });
    if (!needle && savedOpen) {
      units.forEach(function (li, i) { setOpen(li, savedOpen[i]); });
      savedOpen = null;
    }
    if (tocNote) {
      tocNote.textContent = !needle ? "" : hits ? hits + " " + T(hits === 1 ? "match" : "matches") : T("No lesson matches that filter.");
    }
    syncAll();
    if (current && !needle) { keepVisible(current); }
  }
  if (toc) {
    toc.querySelectorAll("a.tl").forEach(function (a) { links[decodeURIComponent(a.getAttribute("href").slice(1))] = a; });
    units.forEach(function (li) {
      var b = unitToggle(li);
      if (!b) { return; }
      b.addEventListener("click", function () {
        var open = !isOpen(li);
        setOpen(li, open);
        li.setAttribute("data-user", open ? "open" : "closed");
        syncAll();
      });
    });
    if (allBtn) {
      allBtn.addEventListener("click", function () {
        var open = !units.some(isOpen);
        units.forEach(function (li) { setOpen(li, open); li.setAttribute("data-user", open ? "open" : "closed"); });
        syncAll();
      });
    }
    if (q) {
      q.addEventListener("input", applyFilter);
      q.addEventListener("keydown", function (ev) {
        if (ev.key === "Escape" && q.value) { q.value = ""; applyFilter(); ev.stopPropagation(); }
      });
    }
    if (follow) {
      var start = links[decodeURIComponent(location.hash.slice(1))];
      var first = start ? start.closest("li.tu") : units[0];
      units.forEach(function (li) { setOpen(li, li === first); });
    }
    syncAll();
    // The lesson crossing a band near the top of the window is the one being read.
    var targets = [], seen = {};
    Object.keys(links).forEach(function (id) { var el = doc.getElementById(id); if (el) { targets.push(el); } });
    if (targets.length && "IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) { if (en.isIntersecting) { seen[en.target.id] = en.target; } else { delete seen[en.target.id]; } });
        var best = null;
        targets.forEach(function (el) {
          if (!seen[el.id]) { return; }
          if (!best || (best.contains(el) && best !== el)) { best = el; }
        });
        if (best) { markCurrent(best.id); }
      }, {rootMargin: "-12% 0px -78% 0px"});
      targets.forEach(function (el) { io.observe(el); });
    }
  }

  // Open every <details> around a target, then scroll to it.
  function reveal(id) {
    if (!id) { return; }
    var el = doc.getElementById(id);
    if (!el) { return; }
    for (var p = el; p; p = p.parentElement) {
      if (p.tagName === "DETAILS") { p.open = true; }
      if (p.classList && p.classList.contains("later")) { p.classList.remove("later"); }
    }
    el.scrollIntoView({ block: "start" });
    if (el.tabIndex < 0 && !/^(A|BUTTON|INPUT)$/.test(el.tagName)) { el.setAttribute("tabindex", "-1"); }
    el.focus({ preventScroll: true });
  }
  doc.addEventListener("click", function (ev) {
    var a = ev.target.closest ? ev.target.closest("a[href^='#']") : null;
    if (!a) { return; }
    var id = decodeURIComponent(a.getAttribute("href").slice(1));
    if (doc.getElementById(id)) {
      ev.preventDefault();
      history.replaceState(null, "", "#" + id);
      reveal(id);
      if (toc && toc.contains(a)) { markCurrent(id); }
    }
  });
  window.addEventListener("hashchange", function () { reveal(decodeURIComponent(location.hash.slice(1))); });

  // Lesson ticks, saved on this device only.
  var key = "lh-done:" + course, done = {};
  try { done = JSON.parse(store(key) || "{}") || {}; } catch (e) { done = {}; }
  var boxes = doc.querySelectorAll("input[data-done]");
  function paint() {
    var n = 0;
    boxes.forEach(function (box) {
      var sid = box.getAttribute("data-done"), on = !!done[sid];
      box.checked = on;
      if (on) { n += 1; }
      var art = doc.getElementById(sid);
      if (art) { art.classList.toggle("is-done", on); }
      doc.querySelectorAll("#toc a[data-sid='" + sid + "']").forEach(function (a) { a.classList.toggle("done", on); });
    });
    var pr = doc.getElementById("progress");
    if (pr && boxes.length) { pr.textContent = n + " " + T("of") + " " + boxes.length + " " + T("lessons done"); }
    units.forEach(function (li) {
      var all = li.querySelectorAll("a[data-sid]"), k = 0;
      all.forEach(function (a) { if (a.classList.contains("done")) { k += 1; } });
      var c = li.querySelector(":scope > .tr .tcn"), sr = li.querySelector(":scope > .tr .tc .sr");
      if (c) { c.textContent = k + "/" + all.length; }
      if (sr) { sr.textContent = " " + T("lessons done"); }
      li.classList.toggle("all-done", all.length > 0 && k === all.length);
    });
  }
  boxes.forEach(function (box) {
    box.addEventListener("change", function () {
      var sid = box.getAttribute("data-done");
      if (box.checked) { done[sid] = true; } else { delete done[sid]; }
      store(key, JSON.stringify(done));
      paint();
    });
  });
  paint();

  // Glossary popover on the first use of a term.
  var pop = doc.getElementById("pop");
  function definition(href) {
    var entry = doc.getElementById(href.slice(1));
    if (!entry) { return ""; }
    var dd = entry.querySelector("dd");
    if (!dd) { return ""; }
    var ref = dd.querySelector("a.ref");
    if (ref) {
      var t = doc.getElementById(ref.getAttribute("href").slice(1));
      if (t) { return t.textContent; }
    }
    return dd.textContent;
  }
  function showPop(a) {
    var text = definition(a.getAttribute("href"));
    if (!pop || !text) { return; }
    pop.textContent = text.trim();
    pop.hidden = false;
    var r = a.getBoundingClientRect();
    var left = Math.min(r.left, root.clientWidth - pop.offsetWidth - 8);
    var top = r.bottom + 6;
    if (top + pop.offsetHeight > root.clientHeight && r.top >= pop.offsetHeight + 14) {
      top = r.top - pop.offsetHeight - 6;
    }
    pop.style.left = (Math.max(8, left) + window.scrollX) + "px";
    pop.style.top = (top + window.scrollY) + "px";
  }
  function hidePop() { if (pop) { pop.hidden = true; } }
  doc.querySelectorAll("a.gl").forEach(function (a) {
    a.addEventListener("mouseenter", function () { showPop(a); });
    a.addEventListener("focus", function () { showPop(a); });
    a.addEventListener("mouseleave", hidePop);
    a.addEventListener("blur", hidePop);
  });
  doc.addEventListener("keydown", function (ev) { if (ev.key === "Escape") { hidePop(); } });

  // Print everything: open all collapsed parts, restore afterwards.
  var opened = [];
  window.addEventListener("beforeprint", function () {
    opened = [];
    doc.querySelectorAll("details:not([open])").forEach(function (d) { d.open = true; opened.push(d); });
  });
  window.addEventListener("afterprint", function () { opened.forEach(function (d) { d.open = false; }); });
  var printBtn = doc.getElementById("print");
  if (printBtn) { printBtn.addEventListener("click", function () { window.print(); }); }

  // ---- B3 course-type views ---------------------------------------------------------------
  var bar = doc.querySelector(".bar");
  function button(text, cls) {
    var b = doc.createElement("button");
    b.type = "button";
    if (cls) { b.className = cls; }
    b.textContent = text;
    return b;
  }

  // Reading views of the same guide (#lh-views): full guide, master path, grammar companion.
  var viewsEl = doc.getElementById("lh-views");
  if (viewsEl && bar) {
    var list = [];
    try { list = JSON.parse(viewsEl.textContent) || []; } catch (e) { list = []; }
    if (list.length > 1) {
      var sel = doc.createElement("select"), vkey = "lh-view:" + course;
      sel.className = "viewsel";
      sel.setAttribute("aria-label", "View");
      list.forEach(function (v) {
        var o = doc.createElement("option");
        o.value = v.id;
        o.textContent = v.label;
        sel.appendChild(o);
      });
      var setView = function (id) {
        if (id === "full") { body.removeAttribute("data-view"); } else { body.setAttribute("data-view", id); }
        sel.value = id;
        store(vkey, id);
        if (id === "master") { doc.querySelectorAll(".front details.grp").forEach(function (d) { d.open = true; }); }
      };
      sel.addEventListener("change", function () { setView(sel.value); });
      bar.insertBefore(sel, themeBtn);
      var saved = store(vkey);
      setView(list.some(function (v) { return v.id === saved; }) ? saved : "full");
    }
  }

  // Word lists: filter the cards of one list.
  doc.querySelectorAll(".vfilter").forEach(function (inp) {
    var sec = inp.closest(".records");
    if (!sec) { return; }
    var cards = sec.querySelectorAll(".vcard");
    inp.addEventListener("input", function () {
      var n = inp.value.trim().toLowerCase();
      cards.forEach(function (c) { c.hidden = n !== "" && c.textContent.toLowerCase().indexOf(n) < 0; });
    });
  });

  // Lab code: Copy button.
  doc.querySelectorAll(".lab pre").forEach(function (pre) {
    var b = button(T("Copy"), "copy");
    b.addEventListener("click", function () {
      var text = pre.textContent;
      var ok = function () { b.textContent = T("Copied"); setTimeout(function () { b.textContent = T("Copy"); }, 1500); };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(ok, function () { return null; });
        return;
      }
      var r = doc.createRange(), s = window.getSelection();
      r.selectNodeContents(pre);
      s.removeAllRanges();
      s.addRange(r);
      try { if (doc.execCommand("copy")) { ok(); } } catch (e) { return; }
    });
    pre.parentNode.insertBefore(b, pre);
  });

  // Worked solutions: reveal one step at a time (print shows every step).
  doc.querySelectorAll("ol.reveal-steps").forEach(function (ol) {
    var items = ol.querySelectorAll(":scope > li");
    if (items.length < 2) { return; }
    ol.classList.add("stepping");
    for (var i = 1; i < items.length; i += 1) { items[i].classList.add("later"); }
    var sb = doc.createElement("div"), next = button(T("Next step")), all = button(T("Show all"));
    sb.className = "stepbar";
    var left = function () { return ol.querySelectorAll(":scope > li.later"); };
    next.addEventListener("click", function () {
      var l = left();
      if (l.length) { l[0].classList.remove("later"); }
      if (!left().length) { sb.hidden = true; }
    });
    all.addEventListener("click", function () {
      left().forEach(function (li) { li.classList.remove("later"); });
      sb.hidden = true;
    });
    sb.appendChild(next);
    sb.appendChild(all);
    ol.parentNode.insertBefore(sb, ol.nextSibling);
  });

  // Diagrams: Enlarge over the page; Escape closes.
  function unzoom() {
    doc.querySelectorAll("figure.zoomed").forEach(function (f) {
      f.classList.remove("zoomed");
      var z = f.querySelector("button.zoom");
      if (z) { z.textContent = T("Enlarge"); }
    });
  }
  doc.addEventListener("click", function (ev) {
    var z = ev.target.closest ? ev.target.closest("button.zoom") : null;
    if (!z) { return; }
    var fig = z.closest("figure");
    if (fig.classList.contains("zoomed")) { unzoom(); return; }
    unzoom();
    fig.classList.add("zoomed");
    z.textContent = T("Close");
  });
  doc.addEventListener("keydown", function (ev) { if (ev.key === "Escape") { unzoom(); } });

  // Reader chrome language: swap exact label strings on elements that carry no atom.
  if (chromeMap && bar) {
    var cbtn = button("", "chrome"), ckey = "lh-chrome";
    cbtn.id = "chrome";
    var sels = ".k, summary, h4, h5, th, dt, option, .labkind, .lbl, .ls-h, .rf-h, .symhead, .bar button, " +
      "#toc .toc-lbl, #toc-all, .program .k, .stepbar button, button.zoom, button.copy";
    var swap = function () {
      doc.querySelectorAll(sels).forEach(function (el) {
        if (el.children.length || el.hasAttribute("data-atom")) { return; }
        var en = el.getAttribute("data-en");
        if (en === null) {
          en = el.textContent.trim();
          if (!chromeMap[en]) { return; }
          el.setAttribute("data-en", en);
        }
        el.textContent = T(en);
      });
      doc.querySelectorAll("input[placeholder]").forEach(function (inp) {
        var en = inp.getAttribute("data-en-ph") || inp.getAttribute("placeholder");
        if (!chromeMap[en]) { return; }
        inp.setAttribute("data-en-ph", en);
        inp.setAttribute("placeholder", T(en));
      });
    };
    var setChrome = function (lang) {
      chromeLang = lang === "de" ? "de" : "en";
      swap();
      cbtn.textContent = chromeLang === "de" ? "Beschriftung: Deutsch" : "Labels: English";
      cbtn.setAttribute("aria-label", "Label language");
      store(ckey, chromeLang);
      setTheme(root.getAttribute("data-theme") || "auto");
      paint();
      syncAll();
    };
    cbtn.addEventListener("click", function () { setChrome(chromeLang === "de" ? "en" : "de"); });
    bar.insertBefore(cbtn, themeBtn);
    setChrome(store(ckey) || "en");
  }

  // The controls may wrap on narrow screens or when translated.
  if (bar) {
    var syncBarHeight = function () { root.style.setProperty("--lh-bar-height", bar.offsetHeight + "px"); };
    syncBarHeight();
    if ("ResizeObserver" in window) { new ResizeObserver(syncBarHeight).observe(bar); }
  }
  if (location.hash) { reveal(decodeURIComponent(location.hash.slice(1))); }
}());
