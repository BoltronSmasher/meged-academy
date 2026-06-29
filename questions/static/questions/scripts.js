// questions/static/questions/scripts.js
// =============================================
//  Quick View toggle · Date range · Stats
// =============================================
//
// WHAT: Two independent behaviours on the question list page —
//       expanding/collapsing a question's "Quick View" answer
//       preview, and showing/hiding the custom date range inputs.

document.addEventListener('DOMContentLoaded', () => {

  // ── Quick View toggle ──
  // WHAT: Each question card has a "Quick View" button that
  //       expands a small panel showing its 2 most recent answers,
  //       without leaving the list page.
  // HOW:  data-target on the button holds the ID of the panel it
  //       controls, so one shared click handler works for every
  //       question card on the page rather than needing a separate
  //       function per card.
  document.querySelectorAll('.q-toggle-answers').forEach(btn => {
    btn.addEventListener('click', () => {
      const targetId = btn.getAttribute('data-target');
      const panel    = document.getElementById(targetId);
      if (!panel) return;

      const isOpen = panel.classList.contains('open');
      panel.classList.toggle('open', !isOpen);
      btn.textContent = isOpen ? 'Quick View' : 'Hide';
    });
  });

  // ── Date range toggle ──
  // WHAT: Shows/hides the custom From/To date inputs based on the
  //       Date Range dropdown, same pattern used across the rest
  //       of the project.
  const qDateSelect = document.getElementById('qDateSelect');
  if (qDateSelect) {
    qDateSelect.addEventListener('change', function () {
      const el = document.getElementById('q-date-range');
      if (el) el.style.display = this.value === 'custom' ? 'flex' : 'none';
    });
  }

});
