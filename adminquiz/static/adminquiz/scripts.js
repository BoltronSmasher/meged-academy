// adminquiz/static/adminquiz/scripts.js
//
// WHAT: Client-side behaviour for the admin quiz pages — date range
//       visibility, radio-style "correct answer" pill buttons, and
//       dynamic add/remove of choice form rows.
// HOW:  Three independent pieces of functionality, each scoped to
//       its own function:
//         toggleQzDateRange   — shows / hides custom date inputs
//         initCorrectRadios   — converts is_correct checkboxes into pill buttons
//         addChoiceForm       — clones and appends a new choice row
//         removeChoiceForm    — removes or marks-for-deletion a choice row
// NOTE: Django's inline formset relies on two hidden management form
//       fields — #id_choices-TOTAL_FORMS and #id_choices-INITIAL_FORMS —
//       to know how many forms were submitted and how many already exist
//       in the database. Any code that adds or removes form rows MUST
//       keep TOTAL_FORMS accurate, otherwise Django will silently ignore
//       the extra rows on save.


// ─────────────────────────────────────────────────────────────
// toggleQzDateRange
//
// WHAT: Shows or hides the "From / To" date inputs in the filter bar.
// HOW:  Called by the Date Range <select> element's onchange handler.
//       Displays the row when "custom" is selected, hides it otherwise.
// WHY:  The From/To inputs are only meaningful when "Custom Range" is
//       chosen — showing them for every other option would clutter the
//       filter bar with irrelevant fields.
// NOTE: The null check (if el) prevents a JS error if this function
//       is somehow called on a page that doesn't have the date range
//       row in the DOM.
// ─────────────────────────────────────────────────────────────
function toggleQzDateRange(value) {
  const el = document.getElementById("qz-date-range");
  if (el) el.style.display = value === "custom" ? "flex" : "none";
}


// ─────────────────────────────────────────────────────────────
// initCorrectRadios
//
// WHAT: Converts the raw is_correct checkboxes Django renders into
//       styled pill buttons that behave like radio inputs — selecting
//       one automatically deselects all others in the same formset.
// HOW:  For each choice row in the container:
//         1. The original checkbox is hidden (but kept in the DOM
//            so its value is still submitted with the form).
//         2. A <button> pill is inserted after it, reflecting the
//            checkbox's current checked state.
//         3. Clicking the pill toggles the matching checkbox and
//            clears all other checkboxes + pills in the container.
// WHY:  Django's formset renders a standard checkbox per choice, which
//       allows selecting multiple "correct" answers by mistake. The pill
//       overlay enforces single-correct-answer behaviour in the UI
//       without changing the underlying form field or model validation.
// NOTE: cb.dataset.radioInit guards against double-processing the same
//       checkbox if initCorrectRadios is called more than once (e.g.
//       after addChoiceForm adds a new row and re-runs this function
//       on the whole container).
//
// @param {HTMLElement} container - The #formset-container element that
//                                   holds all .qz-choice-form rows.
// ─────────────────────────────────────────────────────────────
function initCorrectRadios(container) {
  if (!container) return;

  const rows = container.querySelectorAll(".qz-choice-form");
  rows.forEach((row) => {
    const cb = row.querySelector('input[type="checkbox"][id*="-is_correct"]');
    if (!cb || cb.dataset.radioInit) return; // skip if already processed
    cb.dataset.radioInit = "1";

    // Build the pill button that sits next to the hidden checkbox
    const pill = document.createElement("button");
    pill.type  = "button";
    pill.className =
      "qz-correct-pill" + (cb.checked ? " qz-correct-pill--active" : "");
    pill.setAttribute("aria-pressed", cb.checked ? "true" : "false");
    pill.innerHTML = `
      <span class="qz-correct-pill-dot"></span>
      <span class="qz-correct-pill-label">${cb.checked ? "Correct Answer" : "Mark as Correct"}</span>
    `;

    // Visually hide the original checkbox but keep it in the DOM for
    // Django's form submission — removing it entirely would lose the value.
    cb.style.cssText =
      "position:absolute;width:1px;height:1px;opacity:0;pointer-events:none;";

    // Insert the pill immediately after the checkbox's wrapping element
    const pWrapper = cb.closest("p") || cb.parentElement;
    pWrapper.insertAdjacentElement("afterend", pill);

    // WHAT: On pill click, mark this choice as correct and clear all others.
    // HOW:  Iterates every choice row in the container, checking only the
    //       row whose pill was clicked (with toggle behaviour) and unchecking
    //       the rest.
    pill.addEventListener("click", () => {
      const allRows = container.querySelectorAll(".qz-choice-form");
      allRows.forEach((r) => {
        const otherCb   = r.querySelector('input[type="checkbox"][id*="-is_correct"]');
        const otherPill = r.querySelector(".qz-correct-pill");
        if (!otherCb || !otherPill) return;

        const shouldBeChecked = r === row && !cb.checked; // toggle current, clear rest

        otherCb.checked = r === row ? shouldBeChecked : false;
        otherPill.classList.toggle("qz-correct-pill--active", otherCb.checked);
        otherPill.setAttribute("aria-pressed", otherCb.checked ? "true" : "false");
        otherPill.querySelector(".qz-correct-pill-label").textContent =
          otherCb.checked ? "Correct Answer" : "Mark as Correct";
      });
    });
  });
}


// ─────────────────────────────────────────────────────────────
// addChoiceForm
//
// WHAT: Appends a blank choice form row to the formset.
// HOW:  Clones the first existing .qz-choice-form row, strips any
//       pill buttons that were injected by initCorrectRadios (they will
//       be re-created on the clone), updates every name/id/for attribute
//       to use the next index number, clears all input values, appends
//       the clone to #formset-container, and increments TOTAL_FORMS so
//       Django counts the new row on submission.
//       A short CSS animation fades the new row in.
// WHY:  Cloning the first row (rather than building HTML from scratch)
//       guarantees that any future field additions to the formset are
//       automatically included in new rows without needing to update
//       this function.
// NOTE: The regex /-\d+-/ replaces the formset index in attribute
//       values (e.g. "choices-0-text" → "choices-2-text"). It matches
//       any existing index so this works correctly regardless of which
//       row was cloned.
// ─────────────────────────────────────────────────────────────
function addChoiceForm() {
  const container  = document.getElementById("formset-container");
  const totalInput = document.getElementById("id_choices-TOTAL_FORMS");
  if (!container || !totalInput) return;

  const currentTotal = parseInt(totalInput.value, 10);
  const firstForm    = container.querySelector(".qz-choice-form");
  if (!firstForm) return;

  // Deep-clone the first form row
  const newForm = firstForm.cloneNode(true);

  // Remove any pills already injected — initCorrectRadios will re-create them
  newForm.querySelectorAll(".qz-correct-pill").forEach((p) => p.remove());

  // Update all name / id / for attributes to the next index
  newForm.setAttribute("data-index", currentTotal);
  newForm.querySelectorAll("input, select, textarea, label").forEach((el) => {
    ["name", "id", "for", "htmlFor"].forEach((attr) => {
      const val = el.getAttribute(attr);
      if (val) el.setAttribute(attr, val.replace(/-\d+-/, `-${currentTotal}-`));
    });
    // Clear field values in the new row (labels are left alone)
    if (el.tagName !== "LABEL") {
      if (el.type === "checkbox") {
        el.checked = false;
        delete el.dataset.radioInit; // allow initCorrectRadios to process this checkbox
        el.style.cssText = "";       // restore visibility so initCorrectRadios can hide it again
      } else if (el.type !== "hidden") {
        el.value = "";
      }
    }
  });

  // WHAT: Ensures the hidden DELETE checkbox on the cloned row is unchecked.
  // WHY:  If the first row happened to have DELETE checked (possible in the
  //       edit formset), the clone would inherit that state and mark the new
  //       row for deletion immediately on save.
  const deleteField = newForm.querySelector('input[name$="-DELETE"]');
  if (deleteField) deleteField.checked = false;

  // Wire the remove button on the new row
  const removeBtn = newForm.querySelector(".qz-remove-choice");
  if (removeBtn) removeBtn.setAttribute("onclick", "removeChoiceForm(this)");

  container.appendChild(newForm);
  totalInput.value = currentTotal + 1;

  // Wire up the correct-answer pill on the newly added row
  initCorrectRadios(container);

  // Animate the new row in with a brief fade-and-rise effect
  newForm.style.opacity   = "0";
  newForm.style.transform = "translateY(8px)";
  requestAnimationFrame(() => {
    newForm.style.transition = "opacity 0.22s ease, transform 0.22s ease";
    newForm.style.opacity    = "1";
    newForm.style.transform  = "translateY(0)";
  });
}


// ─────────────────────────────────────────────────────────────
// removeChoiceForm
//
// WHAT: Removes a choice row from the formset, handling new (unsaved)
//       and existing (already in the database) rows differently.
// HOW:  For NEW rows (index >= INITIAL_FORMS): the DOM node is removed
//       and TOTAL_FORMS is decremented so Django doesn't count a gap.
//       For EXISTING rows (index < INITIAL_FORMS): the hidden DELETE
//       checkbox is ticked and the row is visually collapsed, so Django
//       deletes the Choice record on save without removing the form from
//       the submission.
// WHY:  Django's formset protocol does not support simply omitting an
//       existing row from the POST data — that would be treated as a
//       data error. The only valid way to signal "delete this existing
//       choice" is to submit its DELETE field as True, which is what
//       can_delete=True in EditChoiceFormSet enables.
//
// @param {HTMLElement} btn - The "Remove" button that was clicked,
//                             used to locate the parent .qz-choice-form row.
// ─────────────────────────────────────────────────────────────
function removeChoiceForm(btn) {
  const formRow      = btn.closest(".qz-choice-form");
  const totalInput   = document.getElementById("id_choices-TOTAL_FORMS");
  const initialInput = document.getElementById("id_choices-INITIAL_FORMS");
  if (!formRow || !totalInput) return;

  const index   = parseInt(formRow.getAttribute("data-index"), 10);
  const initial = initialInput ? parseInt(initialInput.value, 10) : 0;

  if (index >= initial) {
    // Brand-new unsaved row — remove from the DOM entirely
    formRow.style.transition = "opacity 0.18s ease";
    formRow.style.opacity    = "0";
    setTimeout(() => {
      formRow.remove();
      totalInput.value = parseInt(totalInput.value, 10) - 1;
    }, 180);
  } else {
    // Existing DB row — mark as DELETE and visually collapse
    const deleteField = formRow.querySelector('input[name$="-DELETE"]');
    if (deleteField) deleteField.checked = true;
    formRow.style.transition = "opacity 0.18s ease, max-height 0.25s ease";
    formRow.style.opacity    = "0";
    formRow.style.maxHeight  = formRow.offsetHeight + "px";
    setTimeout(() => {
      formRow.style.maxHeight = "0";
      formRow.style.padding   = "0";
      formRow.style.margin    = "0";
      formRow.style.overflow  = "hidden";
    }, 180);
  }
}


// ─────────────────────────────────────────────────────────────
// DOMContentLoaded bootstrap
//
// WHAT: Runs initCorrectRadios once the page is fully parsed so that
//       any is_correct checkboxes rendered by Django on page load
//       (i.e. the initial formset rows on the edit page) are converted
//       to pills immediately without waiting for user interaction.
// WHY:  initCorrectRadios needs real DOM elements to work with, so it
//       must run after the HTML has been parsed — calling it at the
//       top of the script (before DOMContentLoaded) would find nothing.
// ─────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  const container = document.getElementById("formset-container");
  if (container) initCorrectRadios(container);
});
