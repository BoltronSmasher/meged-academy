// adminattendance/static/adminattendance/scripts.js
//
// WHAT: Accordion toggle for date groups, bulk-select bar, and
//       auto-open of the first group on page load.

// ── Accordion ──
// WHAT: Collapses/expands a date group when its header is clicked.
//       Opening one group closes every other open group first —
//       same "only one open at a time" pattern as the subject
//       accordions in the student-facing apps.
// WHY:  Called from an inline onclick in the template rather than
//       as a delegated listener, so it needs to be a global
//       function rather than scoped inside DOMContentLoaded.
function toggleAtGroup(id, headerEl) {
  const clickedBody = document.getElementById("body-" + id);
  if (!clickedBody) return;

  const isAlreadyOpen = clickedBody.classList.contains("open");

  document.querySelectorAll(".at-group-header.open").forEach(function (h) {
    h.classList.remove("open");
  });
  document.querySelectorAll(".at-group-body.open").forEach(function (b) {
    b.classList.remove("open");
  });

  // If it was closed before the click, open it.
  // If it was already open, the loops above already closed it — done.
  if (!isAlreadyOpen) {
    headerEl.classList.add("open");
    clickedBody.classList.add("open");
  }
}

document.addEventListener("DOMContentLoaded", function () {

  // ── Bulk selection bar ──
  const selectAllChk = document.getElementById("at-select-all");
  const bulkDeleteBtn = document.getElementById("at-bulk-delete-btn");
  const bulkCountEl = document.getElementById("at-bulk-count");
  const itemCheckboxes = () => document.querySelectorAll(".at-item-checkbox");

  // WHAT: Keeps the count text, delete button's disabled state, and
  //       select-all indeterminate state in sync as boxes are ticked.
  function updateBulkBar() {
    const checked = [...itemCheckboxes()].filter((c) => c.checked);
    const count = checked.length;
    const total = itemCheckboxes().length;

    if (bulkCountEl)
      bulkCountEl.textContent = count === 0 ? "0 selected" : `${count} selected`;
    if (bulkDeleteBtn) bulkDeleteBtn.disabled = count === 0;

    if (selectAllChk) {
      selectAllChk.indeterminate = count > 0 && count < total;
      selectAllChk.checked = total > 0 && count === total;
    }
  }

  if (selectAllChk) {
    selectAllChk.addEventListener("change", function () {
      itemCheckboxes().forEach((chk) => { chk.checked = this.checked; });
      updateBulkBar();
    });
  }

  // Delegated — works for checkboxes inside any collapsed group that
  // gets expanded after DOMContentLoaded fires.
  document.addEventListener("change", function (e) {
    if (e.target.classList.contains("at-item-checkbox")) updateBulkBar();
  });

  // One native confirm() before bulk delete — same pattern used in
  // adminannouncement/scripts.js.
  const bulkForm = document.getElementById("at-bulk-form");
  if (bulkForm) {
    bulkForm.addEventListener("submit", function (e) {
      const count = [...itemCheckboxes()].filter((c) => c.checked).length;
      if (count === 0) { e.preventDefault(); return; }
      if (!confirm(
        `Permanently delete ${count} attendance record${count !== 1 ? "s" : ""}? This cannot be undone.`
      )) {
        e.preventDefault();
      }
    });
  }

  // Auto-opens the most recent date group (always body-1 since the
  // register is sorted newest-first) so the page doesn't start
  // completely collapsed.
  const firstHeader = document.querySelector(".at-group-header");
  if (firstHeader) {
    const firstBody = document.getElementById("body-1");
    if (firstBody) {
      firstBody.classList.add("open");
      firstHeader.classList.add("open");
    }
  }
});
