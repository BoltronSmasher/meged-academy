// static/base.js
//
// WHAT: Truly global JS — loaded on every page, front and back end.
//       Currently just the generic message-dismiss button and the
//       shared date-range toggle used by several filter forms.

document.addEventListener("DOMContentLoaded", () => {

  // Generic dismiss button for global message banners — any
  // element with .dismiss-btn removes its closest .notif ancestor.
  document.querySelectorAll(".dismiss-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      const notif = btn.closest(".notif");
      if (notif) notif.remove();
    });
  });

});

// WHAT: Shows/hides a custom date-range row based on a filter
//       dropdown's selected value.
// HOW:  Called directly from a select's inline onchange, e.g.
//       onchange="toggleDateRange(this, 'date-range-id')" — kept
//       as a plain global function (rather than an event listener
//       here) so any filter form across the project can reuse it
//       just by referencing the element ids, without needing its
//       own copy of this logic.
function toggleDateRange(selectEl, targetId) {
  const el = document.getElementById(targetId);
  if (!el) return;

  const value = selectEl.value;
  el.classList.toggle('show', value === 'custom');
  el.classList.toggle('hide', value !== 'custom');
}