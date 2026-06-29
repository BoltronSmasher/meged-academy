// materials/static/materials/scripts.js

document.addEventListener('DOMContentLoaded', () => {

  /* ── Date range toggle ── */
  const matDateSelect = document.getElementById('matDateSelect');
  if (matDateSelect) {
    matDateSelect.addEventListener('change', function () {
      const el = document.getElementById('mat-date-range');
      if (el) el.style.display = this.value === 'custom' ? 'flex' : 'none';
    });
  }

  /* ── Subject accordion ──────────────────────────────────────────────────
     ROOT CAUSE OF THE BUG:
     The template uses onclick="toggleMatSubject(this)" AND the script also
     adds an addEventListener('click', ...) to every header. This means
     every click fires the function TWICE — open then immediately close,
     so it looks like nothing happens.

     FIX:
     Remove the onclick= attribute from the template's HTML (done in the
     updated material_list.html) and use ONLY the addEventListener below.
     Never mix onclick= and addEventListener for the same element.
  ───────────────────────────────────────────────────────────────────── */
  function toggleMatSubject(header) {
    const body   = header.nextElementSibling;
    const isOpen = header.classList.contains('open');

    // Close ALL other open groups first
    document.querySelectorAll('.mat-subject-header.open').forEach(h => {
      if (h !== header) {
        h.classList.remove('open');
        const b = h.nextElementSibling;
        if (b) b.classList.remove('open');
      }
    });

    // Toggle clicked group
    header.classList.toggle('open', !isOpen);
    if (body) body.classList.toggle('open', !isOpen);
  }

  // Wire up — addEventListener ONLY, no onclick= in HTML
  document.querySelectorAll('.mat-subject-header').forEach(h => {
    h.addEventListener('click', () => toggleMatSubject(h));
  });

  /* ── Auto-open first group ── */
  const first = document.querySelector('.mat-subject-header');
  if (first) toggleMatSubject(first);

});