// adminannouncement/static/adminannouncement/scripts.js
//
// WHAT: Three independent UI behaviours for the announcement list
//       page — date range toggle, bulk-select bar, and the
//       show more/less message preview.

document.addEventListener("DOMContentLoaded", function () {

  // ── Custom date range ──
  // WHAT: Reveals the From/To inputs for "Custom Range"; any other
  //       option submits the filter form immediately instead of
  //       waiting for the user to click Filter.
  const dateSelect = document.getElementById("annDateSelect");
  const dateRange = document.getElementById("custom-range-inputs");

  if (dateSelect && dateRange) {
    dateSelect.addEventListener("change", function () {
      const isCustom = this.value === "custom";
      dateRange.style.display = isCustom ? "flex" : "none";

      // Custom range still needs the From/To dates filled in
      // first, so it waits for the Filter button instead of
      // auto-submitting like the quick options do.
      if (!isCustom) {
        this.closest("form").submit();
      }
    });
  }

  // ── Bulk selection bar ──
  const selectAllChk = document.getElementById("ann-select-all");
  const bulkDeleteBtn = document.getElementById("ann-bulk-delete-btn");
  const bulkCountEl = document.getElementById("ann-bulk-count");
  const itemCheckboxes = () => document.querySelectorAll(".ann-item-checkbox");

  // WHAT: Keeps the count text, delete button's disabled state,
  //       the select-all checkbox's indeterminate state, and each
  //       card's highlighted look all in sync with the current
  //       set of checked boxes.
  function updateBulkBar() {
    const checked = [...itemCheckboxes()].filter((c) => c.checked);
    const count = checked.length;

    bulkCountEl.textContent = count === 0 ? "0 selected" : `${count} selected`;
    bulkDeleteBtn.disabled = count === 0;

    const total = itemCheckboxes().length;
    selectAllChk.indeterminate = count > 0 && count < total;
    selectAllChk.checked = total > 0 && count === total;

    itemCheckboxes().forEach((chk) => {
      chk.closest(".ann-card").classList.toggle("is-selected", chk.checked);
    });
  }

  if (selectAllChk) {
    selectAllChk.addEventListener("change", function () {
      itemCheckboxes().forEach((chk) => {
        chk.checked = this.checked;
      });
      updateBulkBar();
    });
  }

  // Delegated rather than bound per-checkbox, so it still works for
  // cards rendered on whichever page the pagination lands on.
  document.addEventListener("change", function (e) {
    if (e.target.classList.contains("ann-item-checkbox")) {
      updateBulkBar();
    }
  });

  // One native confirm() before the bulk delete actually submits —
  // cheap insurance against an accidental click wiping out several
  // announcements at once.
  const bulkForm = document.getElementById("ann-bulk-form");
  if (bulkForm) {
    bulkForm.addEventListener("submit", function (e) {
      const count = [...itemCheckboxes()].filter((c) => c.checked).length;
      if (
        !confirm(
          `Delete ${count} announcement${count !== 1 ? "s" : ""}? This cannot be undone.`,
        )
      ) {
        e.preventDefault();
      }
    });
  }

  // ── Show more / show less ──
  // Toggles between the truncated preview span and the full
  // message span rendered in the template — both already exist in
  // the DOM, so this just swaps which one is visible rather than
  // fetching anything.
  document.querySelectorAll(".ann-toggle-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const card = btn.closest(".ann-card-body");
      const preview = card.querySelector(".preview");
      const full = card.querySelector(".full-message");
      const hidden = full.style.display === "none";

      full.style.display = hidden ? "inline" : "none";
      preview.style.display = hidden ? "none" : "inline";
      btn.textContent = hidden ? "Show less" : "Show more";
    });
  });
});
