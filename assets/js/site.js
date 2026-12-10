// Small enhancements for the single-page site. The page works without this.
(function () {
  var topbar = document.getElementById("topbar");
  var menu = document.getElementById("menu");
  var toggle = document.querySelector(".menu-toggle");

  // shadow under the top bar once the page is scrolled
  function onScroll() { topbar.classList.toggle("scrolled", window.scrollY > 10); }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // mobile menu
  toggle.addEventListener("click", function () {
    var open = menu.classList.toggle("open");
    toggle.setAttribute("aria-expanded", open);
  });
  menu.addEventListener("click", function (e) {
    if (e.target.tagName === "A") { menu.classList.remove("open"); toggle.setAttribute("aria-expanded", false); }
  });

  // highlight the menu link of the section currently on screen
  var links = {};
  menu.querySelectorAll("a[data-section]").forEach(function (a) { links[a.dataset.section] = a; });
  var sections = Object.keys(links).map(function (id) { return document.getElementById(id); }).filter(Boolean);
  if ("IntersectionObserver" in window && sections.length) {
    var visible = {};
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) { visible[entry.target.id] = entry.isIntersecting; });
      var current = sections.filter(function (s) { return visible[s.id]; })[0];
      Object.keys(links).forEach(function (id) { links[id].classList.toggle("active", current && current.id === id); });
    }, { rootMargin: "-45% 0px -50% 0px" });
    sections.forEach(function (s) { observer.observe(s); });
  }

  // sideways scrolling rows (videos, team): arrow buttons, arrow keys, edge fade
  document.querySelectorAll("[data-scroller]").forEach(function (box) {
    var track = box.querySelector(".scroll-track");
    var prev = box.querySelector('[data-dir="-1"]');
    var next = box.querySelector('[data-dir="1"]');
    function update() {
      var max = track.scrollWidth - track.clientWidth;
      box.classList.toggle("no-overflow", max <= 2);
      box.classList.toggle("at-end", track.scrollLeft >= max - 2);
      prev.disabled = track.scrollLeft <= 2;
      next.disabled = track.scrollLeft >= max - 2;
    }
    function step(dir) {
      var item = track.firstElementChild;
      var gap = parseFloat(getComputedStyle(track).columnGap) || 0;
      var size = item ? item.getBoundingClientRect().width + gap : track.clientWidth;
      var count = Math.max(1, Math.floor(track.clientWidth / size));
      track.scrollBy({ left: dir * size * count, behavior: "smooth" });
    }
    prev.addEventListener("click", function () { step(-1); });
    next.addEventListener("click", function () { step(1); });
    track.addEventListener("keydown", function (e) {
      if (e.target !== track) return;
      if (e.key === "ArrowRight") { e.preventDefault(); step(1); }
      if (e.key === "ArrowLeft") { e.preventDefault(); step(-1); }
    });
    track.addEventListener("scroll", update, { passive: true });
    if ("ResizeObserver" in window) { new ResizeObserver(update).observe(track); }
    window.addEventListener("resize", update);
    update();
  });

  // "Publications" tray on each team member's card
  document.querySelectorAll(".pub-toggle").forEach(function (button) {
    var tray = document.getElementById(button.getAttribute("aria-controls"));
    button.addEventListener("click", function () {
      var open = button.getAttribute("aria-expanded") !== "true";
      button.setAttribute("aria-expanded", open);
      tray.classList.toggle("open", open);
      tray.setAttribute("aria-hidden", !open);
    });
  });
})();
