// assignments/static/assignments/scripts.js
//
// WHAT: All interactive behaviour for the Assignments pages —
//       date range toggle, subject accordion, UTC time display,
//       countdown timer, and file upload preview/drag-and-drop.

document.addEventListener('DOMContentLoaded', () => {

  // ── Date range toggle ──
  // WHAT: Shows/hides the custom From/To date inputs based on the
  //       Date Range dropdown, same as in the announcements app.
  const asgnDateSelect = document.getElementById('asgnDateSelect');
  if (asgnDateSelect) {
    asgnDateSelect.addEventListener('change', function () {
      const el = document.getElementById('asgn-date-range');
      if (el) el.style.display = this.value === 'custom' ? 'flex' : 'none';
    });
  }

  // ── Subject accordion ──
  // WHAT: Each subject group can be expanded/collapsed by clicking
  //       its header. Opening one group automatically closes any
  //       other group that was open.
  // WHY:  With many subjects on the page, keeping every group open
  //       at once would make the page very long and hard to scan —
  //       only showing one expanded subject at a time keeps it tidy.
  function toggleAsgnSubject(clickedHeader) {
    const bodyId = clickedHeader.getAttribute('data-group');
    const body   = document.getElementById(bodyId);
    const isOpen = clickedHeader.classList.contains('open');

    // Close every other open group first
    document.querySelectorAll('.asgn-subject-header.open').forEach(h => {
      if (h !== clickedHeader) {
        h.classList.remove('open');
        const b = document.getElementById(h.getAttribute('data-group'));
        if (b) b.classList.remove('open');
      }
    });

    // Then toggle the one that was actually clicked
    clickedHeader.classList.toggle('open', !isOpen);
    if (body) body.classList.toggle('open', !isOpen);
  }

  document.querySelectorAll('.asgn-subject-header').forEach(h => {
    h.addEventListener('click', () => toggleAsgnSubject(h));
  });

  // NOTE: The first subject group is opened automatically on page
  // load, so the page never starts with every group collapsed.
  const firstHeader = document.querySelector('.asgn-subject-header');
  if (firstHeader) toggleAsgnSubject(firstHeader);

  // ── UTC datetime localisation ──
  // WHAT: Converts each stored UTC date/time into the viewer's own
  //       local time and date format before displaying it.
  // WHY:  Dates are stored in the database in UTC so they mean the
  //       same instant regardless of where the server is, but
  //       showing raw UTC to students would be confusing — this
  //       converts it to whatever time zone their own device is set to.
  document.querySelectorAll('.utc-datetime').forEach(el => {
    const utc = el.getAttribute('data-utc');
    if (!utc) return;
    try {
      const d = new Date(utc);
      el.textContent = d.toLocaleString(undefined, {
        year: 'numeric', month: 'short', day: 'numeric',
        hour: '2-digit', minute: '2-digit'
      });
    } catch (_) {}
  });

  // ── Countdown timer (detail page) ──
  // WHAT: Shows a live "time remaining until due" message that
  //       updates by itself every minute, without reloading the page.
  const countdownEl   = document.getElementById('asgnCountdown');
  const countdownText = document.getElementById('countdownText');

  function updateCountdown() {
    if (!countdownEl || !countdownText) return;
    const due  = new Date(countdownEl.getAttribute('data-due'));
    if (isNaN(due)) return;
    const diff = due - new Date();
    if (diff <= 0) {
      countdownText.textContent = 'Deadline passed';
      countdownEl.classList.add('urgent');
      return;
    }
    const days  = Math.floor(diff / 86400000);
    const hours = Math.floor((diff % 86400000) / 3600000);
    const mins  = Math.floor((diff % 3600000) / 60000);
    if (days > 0)       countdownText.textContent = `${days}d ${hours}h remaining`;
    else if (hours > 0) countdownText.textContent = `${hours}h ${mins}m remaining`;
    else                countdownText.textContent = `${mins}m remaining`;
    if (diff < 86400000) countdownEl.classList.add('urgent');
  }

  updateCountdown();
  setInterval(updateCountdown, 60000);

  // ── File upload preview (submit page) ──
  // WHAT: Shows the chosen file's name once selected, supports
  //       removing it, and supports dragging a file directly onto
  //       the drop zone instead of using the file picker.
  const dropZone    = document.getElementById('asgnDropZone');
  const fileInput   = dropZone?.querySelector('input[type="file"]');
  const filePreview = document.getElementById('asgnFilePreview');
  const fileNameEl  = document.getElementById('asgnFileName');
  const clearBtn    = document.getElementById('asgnClearFile');

  function showFilePreview(name) {
    if (!filePreview || !fileNameEl) return;
    fileNameEl.textContent     = name;
    filePreview.style.display  = 'flex';
  }

  fileInput?.addEventListener('change', function () {
    if (this.files?.[0]) showFilePreview(this.files[0].name);
  });

  // WHY: Assigning a brand new, empty DataTransfer().files object
  // is how a file input's selected file is cleared in plain
  // JavaScript — there's no simpler "remove file" method on the
  // input itself.
  clearBtn?.addEventListener('click', () => {
    if (fileInput) fileInput.files = new DataTransfer().files;
    if (filePreview) filePreview.style.display = 'none';
  });

  dropZone?.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('drag-over'); });
  dropZone?.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
  dropZone?.addEventListener('drop', e => {
    // WHY: e.preventDefault() stops the browser's default
    // behaviour of opening the dropped file in a new tab, so it
    // can instead be attached to the form's file input.
    e.preventDefault();
    dropZone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (!file || !fileInput) return;
    const dt = new DataTransfer();
    dt.items.add(file);
    fileInput.files = dt.files;
    showFilePreview(file.name);
  });

});
