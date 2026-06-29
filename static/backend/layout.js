// static/backend/layout.js
//
// WHAT: Sidebar toggle + mobile overlay for every admin page.
//       Lighter than the student frontend/layout.js — no dark
//       mode or notification bell on the admin side.

document.addEventListener("DOMContentLoaded", () => {

  const sidebar    = document.getElementById("sidebar");
  const toggleBtn  = document.getElementById("sidebarToggle");
  const overlay    = document.getElementById("sidebarOverlay");
  const BREAKPOINT = 992;   // matches the sidebar collapse breakpoint in layout.css

  if (!sidebar || !toggleBtn) return;

  function openSidebar() {
    sidebar.classList.add("open");
    overlay?.classList.add("active");
    toggleBtn.setAttribute("aria-expanded", "true");
    // Remembered separately from the student sidebar's state so an
    // admin and a student session on the same browser don't fight
    // over the same localStorage key.
    localStorage.setItem("adminSidebarState", "open");
  }

  function closeSidebar() {
    sidebar.classList.remove("open");
    overlay?.classList.remove("active");
    toggleBtn.setAttribute("aria-expanded", "false");
    localStorage.setItem("adminSidebarState", "closed");
  }

  // Restores whatever state the sidebar was left in last time —
  // mobile only, since desktop always shows the sidebar regardless.
  if (window.innerWidth <= BREAKPOINT) {
    if (localStorage.getItem("adminSidebarState") === "open") openSidebar();
  }

  toggleBtn.addEventListener("click", () => {
    sidebar.classList.contains("open") ? closeSidebar() : openSidebar();
  });

  overlay?.addEventListener("click", closeSidebar);

  // Closes the sidebar after a nav link is tapped on mobile, so the
  // new page isn't immediately hidden behind it.
  sidebar.querySelectorAll(".sidebar-links a").forEach(link => {
    link.addEventListener("click", () => {
      if (window.innerWidth <= BREAKPOINT) closeSidebar();
    });
  });

  // Debounced resize handler — forces the sidebar back to its
  // permanent desktop state once the screen is wide enough, even
  // if it was left "open" from a previous mobile session.
  let resizeTimer;
  window.addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      if (window.innerWidth > BREAKPOINT) closeSidebar();
    }, 100);
  });

  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && sidebar.classList.contains("open")) closeSidebar();
  });

});