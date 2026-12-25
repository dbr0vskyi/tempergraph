// tempergraph site: theme toggle, phone menu, copy buttons, docs search, the run and the dial on the home page, the file tabs. The pages read fully without it.
(function () {
  var root = document.documentElement;
  root.classList.add("js");

  var KEY = "tg-theme";
  function stored() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function store(v) { try { localStorage.setItem(KEY, v); } catch (e) { /* private mode */ } }
  function current() {
    var t = root.getAttribute("data-theme");
    if (t) return t;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  var s = stored();
  if (s === "light" || s === "dark") root.setAttribute("data-theme", s);

  document.addEventListener("DOMContentLoaded", function () {
    var btn = document.querySelector(".theme-toggle");
    if (btn) {
      var label = function () { btn.setAttribute("aria-label", current() === "dark" ? "Switch to light theme" : "Switch to dark theme"); };
      label();
      btn.addEventListener("click", function () {
        var next = current() === "dark" ? "light" : "dark";
        root.setAttribute("data-theme", next);
        store(next);
        label();
      });
    }

    var header = document.querySelector(".site-header");
    var menu = document.querySelector(".menu-toggle");
    if (header && menu) {
      var setMenu = function (open) {
        header.classList.toggle("menu-open", open);
        menu.setAttribute("aria-expanded", open ? "true" : "false");
        menu.setAttribute("aria-label", open ? "Close menu" : "Open menu");
      };
      menu.addEventListener("click", function () { setMenu(!header.classList.contains("menu-open")); });
      header.querySelectorAll(".nav-links a").forEach(function (a) { a.addEventListener("click", function () { setMenu(false); }); });
      document.addEventListener("keydown", function (e) { if (e.key === "Escape") setMenu(false); });
    }

    document.querySelectorAll(".code").forEach(function (block) {
      var b = block.querySelector(".copy");
      var pre = block.querySelector("pre");
      if (!b || !pre || !navigator.clipboard) { if (b) b.remove(); return; }
      b.addEventListener("click", function () {
        var text = pre.innerText.split("\n").filter(function (l) { return !/^\s*#/.test(l); }).join("\n").trim();
        navigator.clipboard.writeText(text).then(function () {
          b.textContent = "Copied";
          setTimeout(function () { b.textContent = "Copy"; }, 1600);
        });
      });
    });

    // Home page: the run in the first screen plays once when it comes into view; the dial; the files of a workflow.
    var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    document.querySelectorAll("[data-run]").forEach(function (fig) {
      if (still) return;
      var lines = fig.querySelectorAll(".run-log li"), token = fig.querySelector(".run-token"), b = fig.querySelector(".run-play");
      var last = lines.length - 1, at = 0, timer = null;
      var show = function (n) {
        at = n;
        fig.setAttribute("data-f", n);
        token.style.setProperty("--at", lines[n].getAttribute("data-at"));
        lines.forEach(function (l, k) { l.classList.toggle("said", k <= n); l.classList.toggle("now", k === n); });
      };
      var stop = function () { clearTimeout(timer); timer = null; b.textContent = at === last ? "Play again" : "Play"; };
      var next = function () {
        if (at === last) { stop(); return; }
        show(at + 1);
        timer = setTimeout(next, at === last ? 0 : 2300);
      };
      var play = function () { if (at === last) show(0); b.textContent = "Pause"; timer = setTimeout(next, 1800); };
      fig.classList.add("live");
      b.hidden = false;
      b.textContent = "Play";
      show(0);
      b.addEventListener("click", function () { if (timer) stop(); else play(); });
      if (!("IntersectionObserver" in window)) { show(last); stop(); return; }
      var seen = new IntersectionObserver(function (e) { if (e[0].isIntersecting) { seen.disconnect(); if (!timer && at === 0) play(); } }, { threshold: .35 });
      seen.observe(fig);
    });
    document.querySelectorAll("[data-reveal]").forEach(function (box) {
      if (still || !("IntersectionObserver" in window)) return;
      box.classList.add("wait");
      var seen = new IntersectionObserver(function (e) { if (e[0].isIntersecting) { seen.disconnect(); box.classList.remove("wait"); } }, { threshold: .25 });
      seen.observe(box);
    });
    // The temperspec diagram: a dot takes one route through it, once.
    document.querySelectorAll(".dg-token").forEach(function (dot) {
      var route = dot.ownerSVGElement.querySelector(".dg-route");
      if (still || !route || !("IntersectionObserver" in window)) return;
      var long = route.getTotalLength(), began = null, follow = true;
      // On a narrow screen the diagram scrolls sideways: keep the dot in view until the reader scrolls it.
      var pane = dot.ownerSVGElement.closest(".scroll-x") || dot.ownerSVGElement.parentNode;
      ["pointerdown", "wheel", "keydown"].forEach(function (n) { pane.addEventListener(n, function () { follow = false; }, { passive: true }); });
      var step = function (now) {
        if (began === null) began = now;
        var p = Math.min(1, (now - began) / 14000), at = route.getPointAtLength(long * p);
        dot.setAttribute("cx", at.x);
        dot.setAttribute("cy", at.y);
        if (follow && pane.scrollWidth > pane.clientWidth) {
          var d = dot.getBoundingClientRect(), v = pane.getBoundingClientRect();
          pane.scrollLeft += d.left - v.left - v.width / 2;
        }
        if (p < 1) requestAnimationFrame(step);
      };
      var seen = new IntersectionObserver(function (e) { if (e[0].isIntersecting) { seen.disconnect(); dot.classList.add("go"); requestAnimationFrame(step); } }, { threshold: .5 });
      seen.observe(pane);
    });
    document.querySelectorAll("[data-dial]").forEach(function (box) {
      var range = box.querySelector("input"), stops = box.querySelectorAll(".stop");
      var turn = function () {
        box.style.setProperty("--v", range.value);
        stops.forEach(function (s, k) { s.classList.toggle("on", k === +range.value); });
        range.setAttribute("aria-valuetext", stops[+range.value].querySelector("h3").textContent);
      };
      range.hidden = false;
      range.addEventListener("input", turn);
      var knob = box.querySelector(".knob");
      var point = function (e) {
        var r = knob.getBoundingClientRect(), k = r.width / 300;
        var a = Math.atan2(e.clientX - r.left - 150 * k, r.top + 150 * k - e.clientY) * 180 / Math.PI;
        var v = Math.max(0, Math.min(4, Math.round(a / 36 + 2)));
        if (v !== +range.value) { range.value = v; turn(); }
      };
      knob.addEventListener("pointerdown", function (e) { knob.setPointerCapture(e.pointerId); point(e); });
      knob.addEventListener("pointermove", function (e) { if (knob.hasPointerCapture(e.pointerId)) point(e); });
      turn();
    });
    document.querySelectorAll("[data-files]").forEach(function (box) {
      var open = function (name) {
        box.querySelectorAll("pre").forEach(function (p) { p.hidden = p.getAttribute("data-name") !== name; });
        box.querySelectorAll("[data-file]").forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-file") === name ? "true" : "false"); });
      };
      box.querySelectorAll("[data-file]").forEach(function (b) { b.addEventListener("click", function () { open(b.getAttribute("data-file")); }); });
      open(box.querySelector("[aria-pressed=true]").getAttribute("data-file"));
    });

    var wrap = document.querySelector(".doc-nav-wrap");
    if (wrap && window.matchMedia && window.matchMedia("(max-width: 820px)").matches) wrap.open = false;

    var search = document.querySelector(".doc-search");
    if (search) {
      var q = search.querySelector("input");
      var list = search.querySelector(".doc-results");
      // The site root, from this page's own path: every docs page sits under /docs/.
      var path = location.pathname, base = path.slice(0, path.lastIndexOf("/docs/") + 1) || "/";
      var index = null, hits = [], sel = -1;
      var load = function () {
        if (index) return Promise.resolve(index);
        return fetch(base + "docs/search.json").then(function (r) { return r.json(); }).then(function (d) { index = d; return d; });
      };
      var href = function (u) { var i = u.indexOf("#"); return base + (i < 0 ? u + "index.html" : u.slice(0, i) + "index.html" + u.slice(i)); };
      var show = function () {
        var words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
        if (!words.length) { list.hidden = true; return; }
        var seen = {}, scored = [];
        index.forEach(function (e) {
          var title = e.t.toLowerCase(), head = e.h.toLowerCase(), text = e.x.toLowerCase(), score = 0;
          for (var i = 0; i < words.length; i++) {
            var w = words[i], s = 0;
            if (title.indexOf(w) >= 0) s += 6;
            if (head.indexOf(w) >= 0) s += 8;
            if (text.indexOf(w) >= 0) s += e.b ? 1 : 3;
            if (!s) return;
            score += s;
          }
          if (seen[e.u]) return;
          seen[e.u] = 1;
          var snip = "";
          if (e.b) { var at = text.indexOf(words[0]); snip = "…" + e.x.slice(Math.max(0, at - 40), at + 80) + "…"; }
          scored.push({ e: e, s: score, snip: snip || e.x.slice(0, 110) });
        });
        scored.sort(function (a, b) { return b.s - a.s; });
        hits = scored.slice(0, 10);
        sel = -1;
        list.textContent = "";
        if (!hits.length) {
          var none = document.createElement("li");
          none.className = "none";
          none.textContent = "No match";
          list.appendChild(none);
        }
        hits.forEach(function (h) {
          var li = document.createElement("li"), a = document.createElement("a"), small = document.createElement("span");
          a.href = href(h.e.u);
          a.textContent = h.e.h ? h.e.t + " › " + h.e.h : h.e.t;
          small.textContent = h.snip;
          a.appendChild(small);
          li.appendChild(a);
          list.appendChild(li);
        });
        list.hidden = false;
      };
      var pick = function (i) {
        var links = list.querySelectorAll("a");
        if (!links.length) return;
        sel = (i + links.length) % links.length;
        links.forEach(function (a, k) { a.setAttribute("aria-selected", k === sel ? "true" : "false"); });
        links[sel].scrollIntoView({ block: "nearest" });
      };
      q.addEventListener("input", function () { load().then(show); });
      q.addEventListener("focus", function () { load(); });
      q.addEventListener("keydown", function (e) {
        if (e.key === "ArrowDown") { e.preventDefault(); pick(sel + 1); }
        else if (e.key === "ArrowUp") { e.preventDefault(); pick(sel - 1); }
        else if (e.key === "Enter") { e.preventDefault(); var a = list.querySelectorAll("a")[sel < 0 ? 0 : sel]; if (a) location.href = a.href; }
        else if (e.key === "Escape") { list.hidden = true; q.blur(); }
      });
      search.addEventListener("submit", function (e) { e.preventDefault(); });
      document.addEventListener("click", function (e) { if (!search.contains(e.target)) list.hidden = true; });
      document.addEventListener("keydown", function (e) {
        var typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName);
        if ((e.key === "/" && !typing) || (e.key === "k" && (e.metaKey || e.ctrlKey))) { e.preventDefault(); q.focus(); q.select(); }
      });
    }
  });
})();
