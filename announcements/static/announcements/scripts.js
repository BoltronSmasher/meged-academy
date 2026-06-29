// announcements/static/announcements/scripts.js
//
// toggleAnnDateRange
//
// WHAT: Shows or hides the custom "From / To" date inputs on the
//       filter bar.
// HOW:  Called automatically whenever the Date Range dropdown
//       changes. If the chosen value is "custom", the date row is
//       displayed; for any other value, it's hidden.
// WHY:  The From/To fields are only useful when "Custom Range" is
//       selected — showing them all the time would clutter the
//       filter bar with inputs that don't apply to the other options.
// NOTE: The "if (el)" check exists because trying to change the
//       style of an element that doesn't exist on the page would
//       cause an error and stop the script.

function toggleAnnDateRange(value) {
  const el = document.getElementById('ann-date-range');
  if (el) el.style.display = value === 'custom' ? 'flex' : 'none';
}
