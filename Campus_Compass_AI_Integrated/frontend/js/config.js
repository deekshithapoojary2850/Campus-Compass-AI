/* Shared API configuration and authenticated requests. */
(() => {
  const configured = localStorage.getItem("campusApiBase");
  window.CAMPUS_API_BASE = (configured || "http://127.0.0.1:8000").replace(/\/$/, "");
  window.campusApi = async (path, options = {}) => {
    const token = localStorage.getItem("campusAccessToken");
    const headers = { ...(options.headers || {}) };
    if (token) headers.Authorization = `Bearer ${token}`;
    const response = await fetch(`${window.CAMPUS_API_BASE}${path}`, { ...options, headers });
    const type = response.headers.get("content-type") || "";
    const data = type.includes("application/json") ? await response.json() : await response.text();
    if (response.status === 401 && !path.startsWith("/auth/")) {
      localStorage.removeItem("campusAccessToken"); localStorage.removeItem("campusUser");
      if (!location.pathname.endsWith("login.html")) location.href = "login.html";
    }
    if (!response.ok) throw new Error(data.detail || data.message || `Request failed (${response.status})`);
    return data;
  };
})();
document.addEventListener("DOMContentLoaded", async () => {
  const isLogin = location.pathname.endsWith("login.html");
  if (!isLogin && !localStorage.getItem("campusAccessToken")) { location.replace("login.html"); return; }
  const badge = document.getElementById("backendStatus");
  if (badge) { try { await window.campusApi("/health"); badge.textContent = "● System online"; badge.classList.add("online"); }
    catch (_) { badge.textContent = "● Backend offline"; badge.classList.add("offline"); } }
});
