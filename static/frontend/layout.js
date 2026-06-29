// static/frontend/layout.js
//
// WHAT: Shared behaviour for every student-facing page — sidebar
//       toggle, time-of-day greeting, dark mode, the notification
//       bell/dropdown, and the generic subject accordion used on
//       materials/videos/assignments pages.
// HOW:  megedConfig is a small JSON block layout.html renders into
//       the page (CSRF token + notification endpoint URLs) so this
//       file doesn't need to hardcode Django URLs.

document.addEventListener('DOMContentLoaded', () => {

  // WHAT: Reads the CSRF token and notification URLs out of the
  //       megedConfig <script> tag rendered by layout.html.
  // WHY:  Wrapped in try/catch because a missing or malformed tag
  //       shouldn't crash the rest of the page — it just means the
  //       notification buttons silently no-op below.
  let M = {};
  try {
    const cfg = document.getElementById('megedConfig');
    if (cfg) M = JSON.parse(cfg.textContent);
  } catch (e) {}

  // dismissUrl is built from a URL that takes a real pk (.../0/) —
  // strip the placeholder "0/" so a real notification id can be
  // appended directly (see csrfPost calls below).
  if (M.dismissUrl) M.dismissUrl = M.dismissUrl.replace(/\/0\/$/, '/');

  const sidebar       = document.getElementById('sidebar');
  const toggleBtn     = document.getElementById('sidebarToggle');
  const overlay       = document.getElementById('sidebarOverlay');
  const themeToggle   = document.getElementById('themeToggle');
  const notifBell     = document.getElementById('notifBell');
  const notifDropdown = document.getElementById('notifDropdown');
  const BREAKPOINT    = 992;   // matches the sidebar collapse breakpoint in layout.css

  // ── Logo fallback ──
  // WHAT: Swaps in the inline SVG mark if the PNG logo fails to load.
  // WHY:  Keeps the sidebar branding intact even if the logo file is
  //       missing or static files aren't collected yet.
  const logoImg      = document.getElementById('sidebarLogoImg');
  const logoFallback = document.getElementById('sidebarLogoFallback');
  if (logoImg && logoFallback) {
    logoImg.addEventListener('error', () => {
      logoImg.style.display      = 'none';
      logoFallback.style.display = 'flex';
    });
  }

  // ── Sidebar (mobile slide-in) ──
  function openSidebar() {
    sidebar?.classList.add('open');
    overlay?.classList.add('active');
    toggleBtn?.setAttribute('aria-expanded', 'true');
    // Locks page scroll behind the open sidebar on mobile only —
    // on desktop the sidebar is always visible, so there's nothing to lock.
    if (window.innerWidth <= BREAKPOINT) document.body.style.overflow = 'hidden';
  }
  function closeSidebar() {
    sidebar?.classList.remove('open');
    overlay?.classList.remove('active');
    toggleBtn?.setAttribute('aria-expanded', 'false');
    document.body.style.overflow = '';
  }
  toggleBtn?.addEventListener('click', e => { e.stopPropagation(); sidebar?.classList.contains('open') ? closeSidebar() : openSidebar(); });
  overlay?.addEventListener('click', closeSidebar);

  // Closes the sidebar automatically after a nav link is tapped on
  // mobile, so the user lands on the new page without the sidebar
  // still covering it.
  sidebar?.querySelectorAll('.sidebar-links a').forEach(l => {
    l.addEventListener('click', () => { if (window.innerWidth <= BREAKPOINT) closeSidebar(); });
  });

  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') { closeSidebar(); notifDropdown?.classList.remove('open'); }
  });

  // Debounced resize handler — re-checks the breakpoint after the
  // user finishes resizing, so the sidebar never gets stuck open in
  // its mobile "slide-in" state once the screen is wide enough for
  // the permanent desktop sidebar.
  let resizeTimer;
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => { if (window.innerWidth > BREAKPOINT) closeSidebar(); }, 120);
  });

  // ── Greeting ──
  // WHAT: Sets the top-bar "Good morning/afternoon/evening/night"
  //       text and emoji based on the visitor's local device clock.
  (function () {
    const h = new Date().getHours();
    let text, emoji;
    if      (h >= 5  && h < 12) { text = 'Good morning,';   emoji = '☀️'; }
    else if (h >= 12 && h < 17) { text = 'Good afternoon,'; emoji = '🌤️'; }
    else if (h >= 17 && h < 21) { text = 'Good evening,';   emoji = '🌇'; }
    else                         { text = 'Good night,';     emoji = '🌙'; }
    const g = document.getElementById('greetingText');
    const e = document.getElementById('greetingEmoji');
    if (g) g.textContent = text;
    if (e) e.textContent = emoji;
  })();

  // ── Dark mode ──
  // WHAT: Toggles body.dark-mode (the class layout.css's CSS
  //       variables key off) and remembers the choice in
  //       localStorage so it persists across page loads.
  const body       = document.body;
  const savedTheme = localStorage.getItem('megedTheme') || 'light';
  function applyTheme(t) {
    body.classList.toggle('dark-mode', t === 'dark');
    if (themeToggle) themeToggle.textContent = t === 'dark' ? '☀️' : '🌙';
  }
  applyTheme(savedTheme);
  themeToggle?.addEventListener('click', () => {
    const isDark = body.classList.toggle('dark-mode');
    localStorage.setItem('megedTheme', isDark ? 'dark' : 'light');
    themeToggle.textContent = isDark ? '☀️' : '🌙';
  });

  // ── Notifications ──
  // WHAT: Opens/closes the dropdown and, the moment it's opened,
  //       silently marks every notification as read.
  // WHY:  Matches how most notification bells behave (read state
  //       resets on open, not on a separate click) — there's no
  //       extra "mark all read" button for the student to find.
  notifBell?.addEventListener('click', e => {
    e.stopPropagation();
    const opening = !notifDropdown?.classList.contains('open');
    notifDropdown?.classList.toggle('open');
    notifBell.setAttribute('aria-expanded', String(!!notifDropdown?.classList.contains('open')));
    if (opening && M.markReadUrl) {
      csrfPost(M.markReadUrl).then(() => {
        document.querySelectorAll('.notif-item.unread').forEach(el => el.classList.remove('unread'));
        updateBadge(0);
      });
    }
  });

  // Closes the dropdown on any click outside it — standard dropdown
  // behaviour, otherwise it would only close via the bell or Escape.
  document.addEventListener('click', e => {
    if (notifDropdown && !notifBell?.contains(e.target) && !notifDropdown.contains(e.target)) {
      notifDropdown.classList.remove('open');
      notifBell?.setAttribute('aria-expanded', 'false');
    }
  });

  // WHAT: Small wrapper around fetch for the notification endpoints
  //       — all of them are CSRF-protected POSTs with no real body.
  function csrfPost(url) {
    return fetch(url, {
      method:  'POST',
      headers: { 'X-CSRFToken': M.csrfToken || '', 'Content-Type': 'application/json' },
      body:    JSON.stringify({}),
    }).then(r => r.json()).catch(() => ({}));
  }

  function updateBadge(count) {
    const badge = document.getElementById('notifBadge');
    if (!badge) return;
    badge.textContent   = count;
    badge.style.display = count > 0 ? '' : 'none';
  }

  // WHAT: Shows the "No new notifications" placeholder once the
  //       list is empty (after a clear/dismiss), since the server
  //       only renders that placeholder on the initial page load.
  function maybeShowEmpty() {
    const list = document.getElementById('notifItemsList');
    if (!list || list.querySelectorAll('.notif-item').length > 0) return;
    if (!document.getElementById('notifEmpty')) {
      const d = document.createElement('div');
      d.id = 'notifEmpty'; d.className = 'notif-empty';
      d.textContent = 'No new notifications';
      list.appendChild(d);
    }
  }

  // Clear all
  document.getElementById('notifClearAll')?.addEventListener('click', e => {
    e.stopPropagation();
    if (!M.clearAllUrl) return;
    csrfPost(M.clearAllUrl).then(() => {
      document.querySelectorAll('#notifItemsList .notif-item').forEach(el => el.remove());
      maybeShowEmpty();
      updateBadge(0);
    });
  });

  // Dismiss single — event delegation, so this still works for
  // notification items rendered after the page first loads.
  document.getElementById('notifItemsList')?.addEventListener('click', e => {
    const btn = e.target.closest('.notif-dismiss-btn');
    if (!btn) return;
    e.stopPropagation();
    const id = btn.getAttribute('data-id');
    if (!id || !M.dismissUrl) return;
    csrfPost(M.dismissUrl + id + '/').then(data => {
      const item = document.getElementById('notif-item-' + id);
      if (item) {
        // Animates the item collapsing to zero height before removing
        // it from the DOM, instead of having it disappear abruptly.
        item.style.transition   = 'opacity 0.2s, max-height 0.3s, padding 0.3s';
        item.style.opacity      = '0';
        item.style.maxHeight    = '0';
        item.style.overflow     = 'hidden';
        item.style.paddingTop   = '0';
        item.style.paddingBottom = '0';
        setTimeout(() => { item.remove(); maybeShowEmpty(); }, 320);
      }
      if (data.unread_count !== undefined) updateBadge(data.unread_count);
    });
  });

  // WHAT: Clicking a notification's text navigates to its linked
  //       page — but first does a HEAD request to confirm the link
  //       still resolves.
  // WHY:  A notification can outlive the thing it points to (e.g.
  //       an announcement gets deleted after the notification was
  //       sent). Without this check, clicking it would land the
  //       student on a raw 404 page. Catching the 404 here lets the
  //       notification be auto-dismissed with an inline message
  //       instead.
  document.getElementById('notifItemsList')?.addEventListener('click', async e => {
    if (e.target.closest('.notif-dismiss-btn')) return;
    const item = e.target.closest('.notif-item');
    if (!item) return;
    const link = item.getAttribute('data-link')?.trim();
    if (!link) return;

    try {
      const res = await fetch(link, { method: 'HEAD', credentials: 'same-origin' });

      if (res.status === 404) {
        const id = item.getAttribute('data-id');
        if (id && M.dismissUrl) {
          csrfPost(M.dismissUrl + id + '/');
        }

        const textEl = item.querySelector('.notif-item-text');
        if (textEl) textEl.textContent = '(Content no longer available)';
        item.style.opacity = '0.5';
        item.style.cursor  = 'default';
        item.style.pointerEvents = 'none';

        // Brief pause so the "no longer available" message is
        // actually readable before the item collapses and disappears.
        setTimeout(() => {
          item.style.transition  = 'opacity 0.3s, max-height 0.3s, padding 0.3s';
          item.style.opacity     = '0';
          item.style.maxHeight   = '0';
          item.style.overflow    = 'hidden';
          item.style.paddingTop  = '0';
          item.style.paddingBottom = '0';
          setTimeout(() => { item.remove(); maybeShowEmpty(); }, 320);
        }, 800);
        return;
      }
    } catch (_) {
      // Network error on the HEAD check — navigating anyway is the
      // safer fallback rather than leaving the click doing nothing.
    }

    window.location.href = link;
  });

  // ── Generic subject accordion ──
  // WHAT: Powers the expand/collapse subject groups on materials,
  //       videos, and assignments pages — any page using the shared
  //       .subject-header / .subject-container markup gets this for
  //       free without per-page JS.
  // HOW:  Each header only toggles its own sibling container, so
  //       multiple subjects can be open at once here (unlike the
  //       assignments page's own scripts.js, which closes others —
  //       that's a deliberate per-page override, not a bug).
  document.querySelectorAll('.subject-header').forEach(header => {
    header.addEventListener('click', () => {
      const isOpen    = header.classList.contains('open');
      const container = header.nextElementSibling;
      header.classList.toggle('open', !isOpen);
      container?.classList.toggle('open', !isOpen);
    });
    header.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); header.click(); }
    });
  });

});