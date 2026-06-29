// adminmaterials/static/adminmaterials/scripts.js
//
// WHAT: Two independent behaviours on the materials admin list page
//       — the subject accordion (expand/collapse one group at a
//       time) and the bulk-delete checkbox selection system.

/* ─────────────────────────────────────────────────────────────
   SUBJECT ACCORDION
   WHAT: Each subject group expands/collapses on click of its
         header, with only one group open at a time.
   HOW:  toggleSubject() is called via inline onclick= on each
         header in material_list_admin.html, passing the subject
         code and the header element itself — unlike the student-
         facing materials app (which fixed a double-fire bug by
         removing onclick= and switching to addEventListener only),
         this admin accordion uses onclick= exclusively and has no
         duplicate listener, so the bug doesn't apply here.
─────────────────────────────────────────────────────────────── */
function toggleSubject(code, headerEl) {
  const container = document.getElementById("container-" + code);
  if (!container) return;

  // Close all other currently-open subject groups first
  document.querySelectorAll(".mat-subject-container.open").forEach((c) => {
    if (c !== container) {
      c.classList.remove("open");
      const h = c.previousElementSibling;
      if (h) h.classList.remove("open");
    }
  });

  const isOpen = container.classList.contains("open");
  container.classList.toggle("open", !isOpen);
  headerEl.classList.toggle("open", !isOpen);
}

document.addEventListener("DOMContentLoaded", function () {

  /* ── Auto-open first subject group ──
     WHAT: Opens the first subject group automatically on page load,
           same as the student-facing materials app — so the page
           never starts with every group collapsed. */
  const firstHeader = document.querySelector(".mat-subject-header");
  if (firstHeader) {
    const firstContainer = firstHeader.nextElementSibling;
    if (firstContainer) {
      firstContainer.classList.add("open");
      firstHeader.classList.add("open");
    }
  }

  /* ─────────────────────────────────────────────────────────────
     BULK DELETE CHECKBOX WIRING
     WHAT: Tracks how many material cards are checked, shows/hides
           the bulk-action bar, and wires up the "Select all on
           this page" checkbox for each subject group.
  ─────────────────────────────────────────────────────────────── */
  const bulkBar = document.getElementById("matBulkBar");
  const bulkCount = document.getElementById("matBulkCount");

  function updateBulkBar() {
    // WHAT: Counts all checked individual material checkboxes and
    //       updates the bulk bar's count label and visibility.
    const n = document.querySelectorAll(".mat-bulk-cb:checked").length;
    if (bulkBar) bulkBar.style.display = n > 0 ? "flex" : "none";
    if (bulkCount)
      bulkCount.textContent = `${n} material${n !== 1 ? "s" : ""} selected`;
  }

  // WHAT: Event delegation on the whole document so this listener
  //       catches checkboxes inside accordion groups that weren't
  //       open (and therefore not in the DOM) when the page first loaded.
  // HOW:  One listener handles two different checkbox types — the
  //       individual material checkboxes (.mat-bulk-cb) and the
  //       "Select all" per-group checkbox (.mat-select-all-cb),
  //       distinguished by their class name in the if/else below.
  document.addEventListener("change", function (e) {
    if (e.target.classList.contains("mat-bulk-cb")) {
      updateBulkBar();
    }
    if (e.target.classList.contains("mat-select-all-cb")) {
      // WHAT: When "Select all on this page" is checked/unchecked,
      //       all individual checkboxes in that same subject group
      //       are checked/unchecked to match it.
      const group = e.target.getAttribute("data-group");
      document
        .querySelectorAll(`.mat-bulk-cb[data-group="${group}"]`)
        .forEach((cb) => {
          cb.checked = e.target.checked;
        });
      updateBulkBar();
    }
  });

  // WHAT: The "Cancel" button in the bulk bar clears every checkbox
  //       (both individual and select-all) and hides the bar again.
  document
    .getElementById("matDeselectAll")
    ?.addEventListener("click", function () {
      document
        .querySelectorAll(".mat-bulk-cb, .mat-select-all-cb")
        .forEach((cb) => {
          cb.checked = false;
        });
      updateBulkBar();
    });
});
