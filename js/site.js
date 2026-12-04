// Light/dark toggle, the mobile menu, and inline BibTeX. The pages work without this file.
(function () {
  var root = document.documentElement;

  var toggle = document.querySelector(".theme-toggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var dark = root.dataset.theme
        ? root.dataset.theme === "dark"
        : window.matchMedia("(prefers-color-scheme: dark)").matches;
      root.dataset.theme = dark ? "light" : "dark";
      try { localStorage.setItem("theme", root.dataset.theme); } catch (e) { /* storage unavailable */ }
    });
  }

  var menu = document.querySelector(".menu-toggle");
  var nav = document.getElementById("site-nav");
  if (menu && nav) {
    menu.addEventListener("click", function () {
      var open = menu.getAttribute("aria-expanded") !== "true";
      menu.setAttribute("aria-expanded", String(open));
      nav.classList.toggle("is-open", open);
    });
  }

  // Without JavaScript the BibTeX link opens the .bib file; with it, the entry opens in place.
  document.querySelectorAll("[data-bibtex]").forEach(function (link) {
    link.addEventListener("click", function (event) {
      var box = document.getElementById(link.dataset.bibtex);
      if (!box) return;
      event.preventDefault();
      box.hidden = !box.hidden;
      link.setAttribute("aria-expanded", String(!box.hidden));
    });
  });
})();
