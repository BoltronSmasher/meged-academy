// videos/static/videos/scripts.js
//
// WHAT: Date range toggle and subject accordion for the list page;
//       full progress-tracking and mark-watched wiring for the
//       detail/player page.

document.addEventListener('DOMContentLoaded', () => {

  // ── Date range toggle (list page) ──
  const vidDateSelect = document.getElementById('vidDateSelect');
  if (vidDateSelect) {
    vidDateSelect.addEventListener('change', function () {
      const el = document.getElementById('vid-date-range');
      if (el) el.style.display = this.value === 'custom' ? 'flex' : 'none';
    });
  }

  // ── Subject accordion (list page) ──
  // WHAT: Expand/collapse subject groups; opening one closes any
  //       other that was open, same behaviour as the assignments
  //       list page.
  function toggleVidSubject(clickedHeader) {
    const bodyId = clickedHeader.getAttribute('data-group');
    const body   = document.getElementById(bodyId);
    const isOpen = clickedHeader.classList.contains('open');

    document.querySelectorAll('.vid-subject-header.open').forEach(h => {
      if (h !== clickedHeader) {
        h.classList.remove('open');
        const b = document.getElementById(h.getAttribute('data-group'));
        if (b) b.classList.remove('open');
      }
    });

    clickedHeader.classList.toggle('open', !isOpen);
    if (body) body.classList.toggle('open', !isOpen);
  }

  document.querySelectorAll('.vid-subject-header').forEach(h => {
    h.addEventListener('click', () => toggleVidSubject(h));
  });

  // Opens the first subject group automatically so the page
  // doesn't start with everything collapsed.
  const firstHeader = document.querySelector('.vid-subject-header');
  if (firstHeader) toggleVidSubject(firstHeader);

  // ── Video player: progress tracking + mark-watched (detail page) ──
  //
  // WHAT: Wires three HTML5 video events to the two Django JSON
  //       endpoints (update_video_progress / mark_video_watched):
  //         · timeupdate — saves progress every 5 s while playing
  //         · ended      — marks fully watched when the video ends
  //         · pause      — saves progress immediately on pause
  //       Also restores the browser's playback position from the
  //       server-stored percentage on load, so a returning student
  //       picks up roughly where they left off.
  //
  // WHY:  Before this code was added, video_detail.html rendered
  //       the progress block server-side but nothing ever updated
  //       it during playback — the data-mark-url / data-progress-url
  //       attributes existed but were never read.

  const player = document.getElementById('videoPlayer');
  if (!player) return;  // not on the detail page — stop here

  const videoId     = player.getAttribute('data-id');
  const markUrl     = player.getAttribute('data-mark-url');
  const progressUrl = player.getAttribute('data-progress-url');

  // CSRF token read from the megedConfig JSON block that
  // layout.html renders into the page — the same approach used
  // by the notifications bell in layout.js.
  function getCsrf() {
    try {
      const cfg = document.getElementById('megedConfig');
      if (cfg) return JSON.parse(cfg.textContent).csrfToken || '';
    } catch (_) {}
    // Fallback for any page that doesn't have megedConfig.
    const match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? match[1] : '';
  }

  function postJSON(url, body) {
    return fetch(url, {
      method:  'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken':  getCsrf(),
      },
      body: JSON.stringify(body),
    }).then(r => r.json()).catch(() => ({}));
  }

  const progressBlock = document.getElementById('watchProgressBlock');
  const progressFill  = document.getElementById('watchProgressFill');
  const progressText  = document.getElementById('watchProgressText');

  function updateProgressUI(pct, fullyWatched) {
    if (!progressBlock || !progressFill || !progressText) return;

    progressBlock.style.display = 'block';
    progressFill.style.width    = Math.min(pct, 100) + '%';

    if (fullyWatched || pct >= 95) {
      progressText.textContent = '✅ Fully watched';
      progressText.style.color = '#16a34a';
    } else {
      progressText.textContent = Math.round(pct) + '% watched';
      progressText.style.color = '';
    }
  }

  let lastSaved     = 0;
  let markedWatched = false;

  // Server-rendered initial percentage (the student's last saved
  // position from a previous visit) — used both to seed the UI
  // and to restore the playback position below.
  const initPct = parseFloat(progressFill?.style.width) || 0;
  if (initPct > 0) updateProgressUI(initPct, initPct >= 95);

  // Fires ~4× per second during playback — throttled to one server
  // call per 5 s to keep the request rate reasonable.
  player.addEventListener('timeupdate', () => {
    if (!player.duration || player.duration === Infinity) return;

    const pct = (player.currentTime / player.duration) * 100;
    updateProgressUI(pct, false);

    const now = Date.now();
    if (now - lastSaved < 5000) return;
    lastSaved = now;

    postJSON(progressUrl, {
      video_id:      videoId,
      progress:      pct,
      fully_watched: pct >= 95,
    });

    if (!markedWatched && pct >= 95) {
      markedWatched = true;
      postJSON(markUrl, { video_id: videoId }).then(() => {
        updateProgressUI(100, true);
      });
    }
  });

  player.addEventListener('ended', () => {
    if (markedWatched) return;
    markedWatched = true;
    postJSON(markUrl, { video_id: videoId }).then(() => {
      updateProgressUI(100, true);
    });
  });

  // Saves immediately on pause rather than waiting for the next
  // 5 s tick — guards against a browser tab close or crash between
  // the last tick and when the student pauses before leaving.
  player.addEventListener('pause', () => {
    if (!player.duration || player.duration === Infinity) return;
    const pct = (player.currentTime / player.duration) * 100;
    postJSON(progressUrl, {
      video_id:      videoId,
      progress:      pct,
      fully_watched: pct >= 95,
    });
  });

  // Seeks to the stored position once the browser knows the video's
  // duration. Only applies for videos that aren't fully watched
  // (no point seeking to 100% of a completed video).
  player.addEventListener('loadedmetadata', () => {
    if (initPct > 0 && initPct < 95 && player.duration) {
      player.currentTime = (initPct / 100) * player.duration;
    }
  });

});
