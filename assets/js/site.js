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
