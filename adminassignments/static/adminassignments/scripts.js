// adminassignments/static/adminassignments/scripts.js
//
// WHAT: Date range toggle for the filter bar, plus the file-zone
//       logic shared between create and edit — pick a file, cancel
//       it, or (edit page only) remove the currently attached one.

// Called directly from the date_filter <select>'s inline onchange
// in assignment_list_admin.html — global rather than an event
// listener here so it stays callable from inline HTML.
function toggleAsDateRange(value) {
  const el = document.getElementById("as-date-range");
  if (el) el.style.display = value === "custom" ? "flex" : "none";
}

document.addEventListener("DOMContentLoaded", () => {
  const fileInput = document.querySelector('input[type="file"][name="file"]');
  const fileChosen = document.getElementById("asFileChosen");
  const fileNameEl = document.getElementById("asChosenFileName");
  const cancelNewBtn = document.getElementById("asCancelNewFile");

  // Swaps the drop-zone hint for the chosen-filename row once a
  // file is picked, on both create and edit pages.
  if (fileInput) {
    fileInput.addEventListener("change", function () {
      if (!this.files || !this.files[0]) return;
      if (fileNameEl) fileNameEl.textContent = this.files[0].name;
      if (fileChosen) {
        const hint = fileInput
          .closest(".as-file-zone")
          ?.querySelector(".as-file-zone-hint");
        if (hint) hint.style.display = "none";
        fileChosen.style.display = "flex";
      }
    });
  }

  // "Cancel" on a newly picked file — clears the input and, on the
  // edit page specifically, restores whatever the current-file row
  // looked like before Remove was clicked.
  cancelNewBtn?.addEventListener("click", () => {
    if (fileInput) {
      fileInput.value = "";
      try {
        fileInput.files = new DataTransfer().files;
      } catch (_) {}
    }
    if (fileChosen) fileChosen.style.display = "none";
    const hint = fileInput
      ?.closest(".as-file-zone")
      ?.querySelector(".as-file-zone-hint");
    if (hint) hint.style.display = "";

    const clearCb = document.getElementById("id_file-clear");
    const currentRow = document.getElementById("asCurrentFile");
    const picker = document.getElementById("asFilePicker");
    if (clearCb && currentRow && picker) {
      clearCb.checked = false;
      currentRow.style.display = "flex";
      picker.style.display = "none";
    }
  });

  // Edit page only — "Remove" on the existing attached file. Ticks
  // the hidden file-clear checkbox (which tells Django's
  // ClearableFileInput-style handling to actually clear the field
  // on save) and swaps in the upload picker.
  document.getElementById("asRemoveFileBtn")?.addEventListener("click", () => {
    const clearCb = document.getElementById("id_file-clear");
    const currentRow = document.getElementById("asCurrentFile");
    const picker = document.getElementById("asFilePicker");
    if (clearCb) clearCb.checked = true;
    if (currentRow) currentRow.style.display = "none";
    if (picker) picker.style.display = "";
  });
});
