/**
 * AIDX embed widget.
 *
 *   <div class="aidx-widget" data-lang="ru" data-metric="index" data-theme="dark"></div>
 *   <script src="https://aidx.space/widget.js" async></script>
 *
 * The script is a few hundred bytes: it finds every .aidx-widget on the page and
 * replaces it with an iframe pointing at /embed/. Rendering happens inside the
 * iframe, so the host page gets no CSS or JS of ours in its global scope and a
 * broken widget can never take the article down with it.
 *
 * Options (data-* attributes, all optional):
 *   lang    ru | en | zh            (default: host page's <html lang>, then ru)
 *   metric  index | attention | adoption | innovation   (default: index)
 *   theme   dark | light            (default: dark)
 *   width   any CSS length          (default: 100%)
 *   height  any CSS length          (default: 210px)
 */
(function () {
  var script = document.currentScript;
  // Where the loader came from is where the embed page lives: on the custom
  // domain that is aidx.space/embed/, on the Pages mirror it is
  // dmirii.github.io/dash_ai/embed/. Deriving it means one file works on both.
  var self = script && script.src ? new URL(script.src) : null;
  var root = self ? self.origin + self.pathname.replace(/\/?widget\.js$/, "/") : "https://aidx.space/";
  var langs = ["ru", "en", "zh"];

  function mount(host) {
    if (host.dataset.aidxMounted) return;
    host.dataset.aidxMounted = "1";

    var htmlLang = (document.documentElement.lang || "").slice(0, 2).toLowerCase();
    var lang = host.dataset.lang || (langs.indexOf(htmlLang) >= 0 ? htmlLang : "ru");
    var metric = host.dataset.metric || "index";
    var theme = host.dataset.theme === "light" ? "light" : "dark";

    var url =
      root + "embed/?lang=" + encodeURIComponent(lang) +
      "&metric=" + encodeURIComponent(metric) +
      "&theme=" + encodeURIComponent(theme) +
      "&base=" + encodeURIComponent(root.slice((self ? self.origin : "").length) || "/");

    var frame = document.createElement("iframe");
    frame.src = url;
    frame.title = "AIDX — AI development & adoption index";
    frame.loading = "lazy";
    frame.style.width = host.dataset.width || "100%";
    frame.style.height = host.dataset.height || "210px";
    frame.style.border = "0";
    frame.style.display = "block";
    frame.style.colorScheme = theme;
    frame.setAttribute("scrolling", "no");
    host.appendChild(frame);
  }

  function run() {
    var nodes = document.querySelectorAll(".aidx-widget, [data-aidx-widget]");
    for (var i = 0; i < nodes.length; i++) mount(nodes[i]);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run);
  } else {
    run();
  }
})();
