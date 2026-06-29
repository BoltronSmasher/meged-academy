// static/convert_dates.js
//
// WHAT: Converts every element carrying a data-utc attribute from
//       its stored UTC timestamp into the viewer's own local time,
//       same pattern used for assignment due dates and submission
//       times across the project.
// NOTE: assignments/scripts.js has its own copy of this exact loop
//       for the assignments app specifically — this file is the
//       shared/global version meant for any other page that uses
//       the same .utc-datetime markup convention without pulling
//       in the rest of scripts.js.

document.addEventListener("DOMContentLoaded", () => {
  const elements = document.querySelectorAll(".utc-datetime");

  elements.forEach(el => {
    const utcString = el.dataset.utc;
    if (!utcString) return;

    const localDate = new Date(utcString);
    if (isNaN(localDate)) return;

    const formatted = localDate.toLocaleString(undefined, {
      year: "numeric",
      month: "short",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    });

    el.textContent = formatted;
  });
});