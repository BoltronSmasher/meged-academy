// adminvideos/static/adminvideos/scripts.js
//
// WHAT: Client-side behaviour for the admin video management pages —
//       subject-group accordion, bulk-selection with live count,
//       card highlight on select, and a confirm dialog before bulk submit.
// HOW:  Four independent concerns, each in its own function or event
//       listener so they can be read and modified independently:
//         toggleVidSubject    — opens/closes a subject accordion group
//         #select-all change  — checks/unchecks every visible checkbox
//         .video-select change — highlights individual cards and syncs count
//         confirmBulkAction   — validates and confirms bulk form submission
// NOTE: All DOM queries are performed at event time (not at script parse
//       time) so they work correctly even when the script loads before the
//       full page HTML is ready.


// ─────────────────────────────────────────────────────────────
// toggleVidSubject
//
// WHAT: Opens a subject accordion group, closing any other open group
//       first so only one group is visible at a time.
// HOW:  Checks whether the clicked group is already open. If it is,
//       the close-all loop that runs first is sufficient and the group
//       is left closed. If it isn't, it is opened after all groups
//       are closed.
// WHY:  Allowing multiple groups to be open simultaneously would make
//       the page very long and hard to scan when there are many subjects.
//       Single-open accordion behaviour matches the student-facing
//       materials/videos pages, keeping the UX consistent across the platform.
// NOTE: The isAlreadyOpen flag must be read BEFORE the close-all loop
//       runs, because the loop removes the 'open' class from all groups
//       including the clicked one — reading it after would always return false.
//
// @param {string}      code     — Subject code matching the container's id
//                                  (e.g. 'math' → 'container-math')
// @param {HTMLElement} headerEl — The .vid-subject-header that was clicked
// ─────────────────────────────────────────────────────────────
function toggleVidSubject(code, headerEl) {
  const clickedContainer = document.getElementById('container-' + code);
  if (!clickedContainer) return;

  const isAlreadyOpen = clickedContainer.classList.contains('open');

  // Close every currently open group
  document.querySelectorAll('.vid-subject-header.open').forEach(function (h) {
    h.classList.remove('open');
  });
  document.querySelectorAll('.vid-subject-container.open').forEach(function (c) {
    c.classList.remove('open');
  });

  // If the clicked group was closed, open it now
  // If it was already open, the loop above already closed it — leave it closed
  if (!isAlreadyOpen) {
    headerEl.classList.add('open');
    clickedContainer.classList.add('open');
  }
}


// ─────────────────────────────────────────────────────────────
// #select-all  (master checkbox)
//
// WHAT: Checks or unchecks every .video-select checkbox on the page
//       and updates the selected count badge accordingly.
// HOW:  Mirrors its own checked state to every individual checkbox,
//       then calls highlightCard() and updateSelectedCount() to keep
//       the visual state in sync.
// WHY:  Selecting 20+ videos one by one is tedious. The master checkbox
//       lets an admin select everything visible in a single click, which
//       is especially useful for a bulk delete of an entire subject.
// NOTE: The null check (if selectAllBox) prevents an error on pages
//       that don't render the bulk bar (e.g. the upload and edit pages).
// ─────────────────────────────────────────────────────────────
const selectAllBox = document.getElementById('select-all');
if (selectAllBox) {
  selectAllBox.addEventListener('change', function () {
    document.querySelectorAll('.video-select').forEach(function (cb) {
      cb.checked = selectAllBox.checked;
      highlightCard(cb);
    });
    updateSelectedCount();
  });
}


// ─────────────────────────────────────────────────────────────
// Individual checkbox — highlight + count sync
//
// WHAT: Listens for changes on any .video-select checkbox (including
//       those inside accordion groups that were opened after page load)
//       and keeps the card highlight and count badge in sync.
// HOW:  Uses event delegation on document so that checkboxes inside
//       dynamically shown accordion groups are covered without needing
//       to re-attach listeners when a group is opened.
// ─────────────────────────────────────────────────────────────
document.addEventListener('change', function (e) {
  if (e.target.classList.contains('video-select')) {
    highlightCard(e.target);
    updateSelectedCount();
  }
});


// ─────────────────────────────────────────────────────────────
// highlightCard
//
// WHAT: Adds or removes the .selected class on a video card to
//       give a visual "selected" state when its checkbox is ticked.
// HOW:  Walks up the DOM from the checkbox to its nearest .vid-card
//       ancestor, then toggles the class based on checkbox.checked.
// WHY:  Highlighting the whole card (not just the checkbox) makes it
//       immediately clear at a glance which videos are in the current
//       selection, particularly useful before a destructive bulk delete.
//
// @param {HTMLInputElement} checkbox — The .video-select checkbox
// ─────────────────────────────────────────────────────────────
function highlightCard(checkbox) {
  const card = checkbox.closest('.vid-card');
  if (!card) return;
  card.classList.toggle('selected', checkbox.checked);
}


// ─────────────────────────────────────────────────────────────
// updateSelectedCount
//
// WHAT: Updates the "N selected" badge in the bulk bar and sets the
//       master checkbox to checked, unchecked, or indeterminate to
//       reflect the current selection state.
// HOW:  Counts all checked .video-select checkboxes and compares
//       to the total number of checkboxes on the page.
//       Indeterminate state (some but not all checked) is set via
//       the checkbox's .indeterminate property — it cannot be set
//       in HTML alone.
// WHY:  The indeterminate state communicates "partial selection" more
//       clearly than either checked or unchecked, which helps admins
//       avoid accidentally deselecting a partial selection by clicking
//       the master checkbox again.
// ─────────────────────────────────────────────────────────────
function updateSelectedCount() {
  const count = document.querySelectorAll('.video-select:checked').length;
  const badge = document.getElementById('selected-count');
  if (badge) badge.textContent = count + ' selected';

  const all = document.querySelectorAll('.video-select');
  if (selectAllBox) {
    selectAllBox.checked       = all.length > 0 && count === all.length;
    selectAllBox.indeterminate = count > 0 && count < all.length;
  }
}


// ─────────────────────────────────────────────────────────────
// confirmBulkAction
//
// WHAT: Validates the bulk form before submission and asks the admin
//       to confirm the operation.
// HOW:  Returns false to cancel submission if no action or no videos
//       are selected. Otherwise shows a native confirm() dialog; the
//       form submits only if the admin clicks "OK".
// WHY:  Bulk delete is irreversible. A single confirmation step catches
//       accidental clicks on the "Apply" button without the admin
//       realising they had videos selected.
// NOTE: This is called via onclick="return confirmBulkAction()" on the
//       form's submit button. Returning false from an onclick handler
//       cancels the form submission.
// ─────────────────────────────────────────────────────────────
function confirmBulkAction() {
  const action = document.querySelector('[name="action"]').value;
  const count  = document.querySelectorAll('.video-select:checked').length;
  if (!action) { alert('Please select a bulk action first.'); return false; }
  if (count === 0) { alert('Please select at least one video.'); return false; }
  return confirm(`Apply "${action}" to ${count} video(s)?`);
}


// ─────────────────────────────────────────────────────────────
// handleBulkAction  (reserved hook)
//
// WHAT: Called by the bulk action <select> element's onchange handler.
//       Currently a no-op placeholder.
// WHY:  Reserved for future UI feedback — e.g. showing a preview of
//       how many videos will be affected before the admin clicks Apply.
// ─────────────────────────────────────────────────────────────
function handleBulkAction(select) {}


// ─────────────────────────────────────────────────────────────
// DOMContentLoaded — auto-open first group
//
// WHAT: Opens the first subject accordion group automatically when the
//       page loads so the admin sees content immediately without needing
//       to click.
// HOW:  Reads the subject code from the first header's onclick attribute
//       via a regex match, then adds the 'open' class to both the header
//       and its container.
// WHY:  An accordion where every section is collapsed on first load
//       forces an extra click before any content is visible. Auto-opening
//       the first group balances keeping the page compact (not all groups
//       open at once) with showing useful content immediately.
// NOTE: The onclick regex approach is used because the subject code is
//       not stored in a data attribute — it is embedded in the onclick
//       string as 'code'. If the HTML changes to use data attributes,
//       this should be updated to read dataset.code instead.
// ─────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function () {
  const firstHeader = document.querySelector('.vid-subject-header');
  if (!firstHeader) return;

  const match = firstHeader.getAttribute('onclick')?.match(/'([^']+)'/);
  if (!match) return;

  const firstCode      = match[1];
  const firstContainer = document.getElementById('container-' + firstCode);
  if (firstContainer) {
    firstContainer.classList.add('open');
    firstHeader.classList.add('open');
  }
});
