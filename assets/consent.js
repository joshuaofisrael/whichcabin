(function () {
  var KEY = "whichcabin-consent";
  var banner = document.getElementById("consent-banner");

  function gtag() {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push(arguments);
  }
  if (!window.gtag) window.gtag = gtag;

  function callGtag() {
    window.gtag.apply(window, arguments);
  }
  function remember(value) {
    try { localStorage.setItem(KEY, value); } catch (e) {}
  }
  function stored() {
    try { return localStorage.getItem(KEY); } catch (e) { return null; }
  }
  function grant() {
    callGtag("consent", "update", { analytics_storage: "granted" });
  }
  function deny() {
    callGtag("consent", "update", { analytics_storage: "denied" });
  }
  function openBanner(focus) {
    if (!banner) return;
    banner.hidden = false;
    if (focus) {
      var btn = document.getElementById("consent-accept");
      if (btn) btn.focus();
    }
  }
  function closeBanner() {
    if (banner) banner.hidden = true;
  }
  function choose(value) {
    remember(value);
    closeBanner();
    if (value === "rejected") deny();
    else grant();
  }
  if (banner) {
    var accept = document.getElementById("consent-accept");
    var reject = document.getElementById("consent-reject");
    if (accept) accept.addEventListener("click", function () { choose("accepted"); });
    if (reject) reject.addEventListener("click", function () { choose("rejected"); });
  }
  document.addEventListener("click", function (e) {
    var t = e.target;
    if (!t || !t.closest) return;
    if (t.closest("#cookie-settings")) {
      e.preventDefault();
      openBanner(true);
    }
  });
  var choice = stored();
  if (choice !== "accepted" && choice !== "rejected") openBanner(false);
})();
