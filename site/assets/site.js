// tempergraph site: theme toggle, phone menu, blog filter, copy buttons, reveal on scroll. The pages read fully without it.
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

    var filter = document.querySelector(".post-filter");
    if (filter) {
      filter.hidden = false;
      filter.querySelectorAll("button").forEach(function (b) {
        b.addEventListener("click", function () {
          var kind = b.getAttribute("data-kind");
          filter.querySelectorAll("button").forEach(function (o) { o.setAttribute("aria-pressed", o === b ? "true" : "false"); });
          document.querySelectorAll("[data-post-kind]").forEach(function (row) {
            row.hidden = kind !== "all" && row.getAttribute("data-post-kind") !== kind;
          });
          document.querySelectorAll(".post-year").forEach(function (y) {
            y.hidden = !y.querySelector("[data-post-kind]:not([hidden])");
          });
        });
      });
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

    var items = document.querySelectorAll(".reveal");
    if (!("IntersectionObserver" in window)) { items.forEach(function (el) { el.classList.add("in"); }); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } });
    }, { rootMargin: "0px 0px -8% 0px" });
    items.forEach(function (el) { io.observe(el); });
  });
})();
