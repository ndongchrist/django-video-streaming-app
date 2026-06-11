/* base.js — tiny shared helpers (no frameworks). */

// Avatar dropdown in the nav
document.querySelectorAll(".nav-user .avatar").forEach((av) => {
  av.addEventListener("click", () => av.parentElement.classList.toggle("open"));
});
document.addEventListener("click", (e) => {
  const u = document.querySelector(".nav-user.open");
  if (u && !u.contains(e.target)) u.classList.remove("open");
});

// CSRF token for fetch() POSTs (Django reads it from this header)
function getCookie(name) {
  const m = document.cookie.match("(^|;)\\s*" + name + "\\s*=\\s*([^;]+)");
  return m ? decodeURIComponent(m.pop()) : "";
}
window.csrfFetch = (url) =>
  fetch(url, { method: "POST", headers: { "X-CSRFToken": getCookie("csrftoken") } });

// ws:// in dev, wss:// behind HTTPS
window.wsScheme = location.protocol === "https:" ? "wss" : "ws";
