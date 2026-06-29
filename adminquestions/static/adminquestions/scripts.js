// adminquestions/static/adminquestions/scripts.js
//
// WHAT: Shared JavaScript for the adminquestions (and adminquiz) apps.
//       Handles two independent concerns — date range toggles on filter
//       bars, and the dynamic add/remove formset for quiz answer choices.
// HOW:  Each function is standalone (no framework, no imports) so the
//       file can be dropped into any static folder that needs it.
// NOTE: This file is identical to the one in adminquiz/static/adminquiz/.
//       Drop it into both static folders — whichever page loads it will
//       only call the functions relevant to the elements on that page.


// ─────────────────────────────────────────────────────────────
// toggleQzDateRange
//
// WHAT: Shows or hides the custom From/To date inputs on the
//       quiz filter bar.
// HOW:  Called automatically whenever the Date Range dropdown
//       changes. If the chosen value is "custom", the date row is
//       shown; for any other value, it is hidden.
// WHY:  The From/To fields are only meaningful when "Custom Range"
//       is selected — showing them at all times would clutter the
//       filter bar with inputs that don't apply to the other options.
// NOTE: The "if (el)" check prevents a crash on pages where the
//       quiz date range element doesn't exist in the DOM.
// ─────────────────────────────────────────────────────────────
function toggleQzDateRange(value) {
  const el = document.getElementById('qz-date-range');
  if (el) el.style.display = value === 'custom' ? 'flex' : 'none';
}


// ─────────────────────────────────────────────────────────────
// toggleAqDateRange
//
// WHAT: Shows or hides the custom From/To date inputs on the
//       questions filter bar.
// HOW:  Identical logic to toggleQzDateRange but targets the
//       'aq-date-range' element used by the questions list page.
// WHY:  Two separate functions are needed because the quiz and
//       questions filter bars use different element IDs — one
//       function calling the wrong ID would silently do nothing.
// ─────────────────────────────────────────────────────────────
function toggleAqDateRange(value) {
  const el = document.getElementById('aq-date-range');
  if (el) el.style.display = value === 'custom' ? 'flex' : 'none';
}


// ─────────────────────────────────────────────────────────────
// DYNAMIC CHOICE FORMSET
// (adminquiz add_question / edit_question pages)
//
// WHAT: Lets an admin add or remove answer-choice rows on the quiz
//       question form without a page reload.
// HOW:  addChoiceForm clones the first choice row, rewrites all
//       field names and IDs to use the next index, clears the
//       cloned values, and appends the new row to the container.
//       removeChoiceForm either removes the row from the DOM (if
//       it is a new, unsaved row) or marks it for deletion via
//       Django's DELETE checkbox (if it already exists in the DB).
// WHY:  Django formsets require sequential indices in field names
//       (e.g. choices-0-text, choices-1-text). Cloning and
//       reindexing is the standard client-side approach for
//       formsets that need to grow dynamically without a page reload.
// NOTE: TOTAL_FORMS must be kept in sync with the actual number of
//       form rows so Django's formset validation knows how many
//       rows to expect on submission.
// ─────────────────────────────────────────────────────────────

// ─────────────────────────────────────────────────────────────
// addChoiceForm
//
// WHAT: Clones the first choice row, reindexes its fields to the
//       next available index, clears its values, and appends it
//       to the formset container with a fade-in animation.
// HOW:  cloneNode(true) copies the full DOM subtree including
//       nested inputs. A regex replace (-\d+-) updates the index
//       in every name, id, and for attribute in one pass.
// NOTE: Returns early if either the container or the first form
//       row is missing, which prevents crashes on pages where
//       this formset does not exist.
// ─────────────────────────────────────────────────────────────
function addChoiceForm() {
  const container  = document.getElementById('formset-container');
  const totalInput = document.getElementById('id_choices-TOTAL_FORMS');
  if (!container || !totalInput) return;

  const currentTotal = parseInt(totalInput.value, 10);
  const firstForm    = container.querySelector('.qz-choice-form');
  if (!firstForm) return;

  // Clone the first row and stamp it with the new index
  const newForm = firstForm.cloneNode(true);
  newForm.setAttribute('data-index', currentTotal);

  // WHAT: Rewrite every name, id, and label-for attribute so the
  //       new row uses the correct sequential index.
  // WHY:  Django's formset processor matches fields by index — a
  //       duplicate index would silently overwrite existing data.
  newForm.querySelectorAll('input, select, textarea, label').forEach(el => {
    ['name', 'id', 'for'].forEach(attr => {
      const val = el.getAttribute(attr);
      if (val) el.setAttribute(attr, val.replace(/-\d+-/, `-${currentTotal}-`));
    });
    // Clear values in the cloned row so it starts blank
    if (el.tagName !== 'LABEL') {
      if (el.type === 'checkbox') el.checked = false;
      else if (el.type !== 'hidden') el.value = '';
    }
  });

  // WHAT: Uncheck the DELETE field on the new row.
  // WHY:  The cloned row inherits the source row's DELETE state.
  //       If the source was somehow checked, the new row would be
  //       immediately marked for deletion before the user touches it.
  const deleteField = newForm.querySelector('input[name$="-DELETE"]');
  if (deleteField) deleteField.checked = false;

  // Wire up the remove button on the cloned row
  const removeBtn = newForm.querySelector('.qz-remove-choice');
  if (removeBtn) removeBtn.setAttribute('onclick', 'removeChoiceForm(this)');

  container.appendChild(newForm);

  // WHAT: Increment TOTAL_FORMS so Django knows to validate the
  //       new row when the form is submitted.
  totalInput.value = currentTotal + 1;

  // Animate the new row in with a fade-and-rise effect
  newForm.style.opacity   = '0';
  newForm.style.transform = 'translateY(8px)';
  requestAnimationFrame(() => {
    newForm.style.transition = 'opacity 0.22s ease, transform 0.22s ease';
    newForm.style.opacity    = '1';
    newForm.style.transform  = 'translateY(0)';
  });
}


// ─────────────────────────────────────────────────────────────
// removeChoiceForm
//
// WHAT: Removes a choice row from the formset, handling new
//       (unsaved) rows and existing (already saved) rows differently.
// HOW:  Reads the row's data-index and compares it to
//       INITIAL_FORMS to decide whether the row exists in the DB.
//       New rows are removed from the DOM and TOTAL_FORMS is
//       decremented. Existing rows are hidden and their DELETE
//       checkbox is checked so Django deletes them on save.
// WHY:  Rows that already exist in the database cannot simply be
//       removed from the DOM — Django needs to see their DELETE
//       field checked in the submitted form to know they should
//       be deleted. Newly added rows haven't been saved yet, so
//       removing them from the DOM is sufficient.
// ─────────────────────────────────────────────────────────────
function removeChoiceForm(btn) {
  const formRow      = btn.closest('.qz-choice-form');
  const totalInput   = document.getElementById('id_choices-TOTAL_FORMS');
  const initialInput = document.getElementById('id_choices-INITIAL_FORMS');
  if (!formRow || !totalInput) return;

  const index   = parseInt(formRow.getAttribute('data-index'), 10);
  const initial = initialInput ? parseInt(initialInput.value, 10) : 0;

  if (index >= initial) {
    // WHAT: New row (not yet in the DB) — remove it from the DOM
    //       and decrement TOTAL_FORMS so the index stays accurate.
    formRow.style.transition = 'opacity 0.18s ease';
    formRow.style.opacity    = '0';
    setTimeout(() => {
      formRow.remove();
      totalInput.value = parseInt(totalInput.value, 10) - 1;
    }, 180);
  } else {
    // WHAT: Existing DB row — check its DELETE field and collapse
    //       it visually. Django will delete the row on form submit.
    // WHY:  The row must remain in the DOM (with DELETE checked)
    //       because Django's formset processor needs to find it in
    //       the POST data to know which record to remove.
    const deleteField = formRow.querySelector('input[name$="-DELETE"]');
    if (deleteField) deleteField.checked = true;

    formRow.style.transition = 'opacity 0.18s ease';
    formRow.style.opacity    = '0';
    setTimeout(() => {
      formRow.style.maxHeight = '0';
      formRow.style.padding   = '0';
      formRow.style.margin    = '0';
      formRow.style.overflow  = 'hidden';
    }, 180);
  }
}
