// adminpanel/static/adminpanel/scripts.js
//
// WHAT: Dashboard JavaScript — live clock, animated number counters,
//       bar chart reveal, activity feed stagger, KPI card hover glow,
//       and nav tile stagger.
// HOW:  All initialisation is deferred until DOMContentLoaded so that
//       every element queried by the scripts is guaranteed to exist in
//       the DOM before any code runs.
// NOTE: Each feature is a separate named function so they can be read,
//       tested, and debugged independently.


// ─────────────────────────────────────────────────────────────
// startClock
//
// WHAT: Renders a live HH:MM:SS clock in the dashboard topbar
//       and updates it every second.
// HOW:  Calls tick() immediately on startup so the clock shows the
//       current time at once rather than displaying "--:--:--" for
//       the first second.
//       setInterval then keeps it updating every 1000 ms.
// WHY:  tick() is called once before setInterval to eliminate the
//       visible "--:--:--" placeholder that would otherwise flash
//       for a full second on page load.
// NOTE: The `if (!el)` guard prevents an error on any page that
//       loads this script but does not have the #db-clock element.
// ─────────────────────────────────────────────────────────────
function startClock() {
  const el = document.getElementById("db-clock");
  if (!el) return;

  function tick() {
    const now = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    el.textContent = `${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`;
  }

  tick();
  setInterval(tick, 1000);
}


// ─────────────────────────────────────────────────────────────
// animateCounter
//
// WHAT: Counts a single KPI card's number up from 0 to its target
//       value over 1.2 seconds using a smooth ease-out curve.
// HOW:  Reads the target from the element's data-target attribute.
//       Uses requestAnimationFrame for smooth, frame-rate-aware
//       animation. An ease-out cubic formula (1 - (1 - t)³) makes
//       the counter decelerate as it approaches the final value,
//       which feels more natural than a linear count.
// WHY:  Running counters via requestAnimationFrame ties the animation
//       to the browser's repaint cycle rather than a fixed timer,
//       so it stays smooth even on slower devices.
// NOTE: Targets of 0 are handled immediately to avoid a no-op
//       animation loop.
// ─────────────────────────────────────────────────────────────
function animateCounter(el) {
  const target = parseInt(el.getAttribute("data-target"), 10) || 0;
  if (target === 0) {
    el.textContent = "0";
    return;
  }

  const duration = 1200;
  const startTs  = performance.now();

  function step(now) {
    const elapsed  = now - startTs;
    const progress = Math.min(elapsed / duration, 1);
    const eased    = 1 - Math.pow(1 - progress, 3); // ease-out cubic
    el.textContent = Math.round(eased * target).toLocaleString();
    if (progress < 1) requestAnimationFrame(step);
    else el.textContent = target.toLocaleString();
  }

  requestAnimationFrame(step);
}


// ─────────────────────────────────────────────────────────────
// revealBars
//
// WHAT: Animates the subject bar chart by expanding each bar from
//       0% to its target width with a staggered delay.
// HOW:  Reads each bar's target percentage from its data-width
//       attribute and sets it as the CSS width property. The CSS
//       transition (defined in styles.css) handles the actual
//       animation. Each bar is delayed by an extra 70 ms relative
//       to the previous one.
// WHY:  Starting bars at width:0% in the HTML and setting the real
//       width here via JS means bars animate in on load even though
//       there is no Intersection Observer — the 300 ms setTimeout
//       in the init block provides just enough delay for the page
//       to paint before the animation begins.
// WHY (stagger):
//       Revealing bars one after another draws the eye across the
//       chart and makes the data feel dynamic rather than static.
// ─────────────────────────────────────────────────────────────
function revealBars() {
  document.querySelectorAll(".db-bar-fill").forEach((bar, i) => {
    const pct = bar.getAttribute("data-width") || "0";
    setTimeout(() => {
      bar.style.width = pct + "%";
    }, 200 + i * 70);
  });
}


// ─────────────────────────────────────────────────────────────
// DOMContentLoaded — init block
//
// WHAT: Entry point — starts all dashboard animations in sequence.
// HOW:  Six initialisation steps, each targeting a different part
//       of the dashboard:
//         1. Clock       — starts immediately (no delay)
//         2. Counters    — fire immediately (no scroll trigger needed)
//         3. Bar chart   — short delay for visual drama
//         4. Feed stagger — each item slides in 60 ms after the last
//         5. KPI glow    — colour-matched box-shadow on mouseenter
//         6. Nav tiles   — staggered fade-and-rise after the KPIs settle
// ─────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {

  // 1. Clock — paint the time immediately, no "--:--:--" flash
  startClock();

  // 2. Counters — fire straight away; no scroll trigger is needed
  //    because the KPI cards are always visible above the fold.
  document.querySelectorAll(".db-counter").forEach(animateCounter);

  // 3. Bar chart — 300 ms delay lets the page settle before bars grow
  setTimeout(revealBars, 300);

  // 4. Activity feed — each item slides in from the left with a
  //    staggered 60 ms delay, starting 400 ms after page load.
  document.querySelectorAll(".db-feed-item").forEach((item, i) => {
    item.style.opacity   = "0";
    item.style.transform = "translateX(-8px)";
    item.style.transition = "opacity 0.3s ease, transform 0.3s ease";
    setTimeout(() => {
      item.style.opacity   = "1";
      item.style.transform = "translateX(0)";
    }, 400 + i * 60);
  });

  // 5. KPI card hover glow — applies a colour-matched box-shadow
  //    on mouseenter and removes it on mouseleave.
  //    WHY: Using JS rather than CSS alone allows the glow colour to
  //    match the card's data-color without needing six separate CSS
  //    :hover rules or CSS custom properties per card.
  const glowMap = {
    blue:   "rgba(30,99,233,0.25)",
    cyan:   "rgba(6,182,212,0.25)",
    purple: "rgba(139,92,246,0.25)",
    green:  "rgba(16,185,129,0.25)",
    amber:  "rgba(245,158,11,0.25)",
    rose:   "rgba(244,63,94,0.25)",
  };

  document.querySelectorAll(".db-kpi-card").forEach((card) => {
    const color = card.getAttribute("data-color");
    card.addEventListener("mouseenter", () => {
      card.style.boxShadow = `0 0 40px ${glowMap[color] || glowMap.blue}`;
    });
    card.addEventListener("mouseleave", () => {
      card.style.boxShadow = "";
    });
  });

  // 6. Quick nav tiles — staggered fade-and-rise starting 600 ms
  //    after page load, each tile 40 ms after the previous.
  //    WHY: Starting after the KPI counters finish (≈ 1.2 s) would
  //    feel too late; 600 ms gives a natural cascading sequence.
  document.querySelectorAll(".db-nav-tile").forEach((tile, i) => {
    tile.style.opacity   = "0";
    tile.style.transform = "translateY(10px)";
    tile.style.transition = "opacity 0.3s ease, transform 0.3s ease";
    setTimeout(() => {
      tile.style.opacity   = "1";
      tile.style.transform = "translateY(0)";
    }, 600 + i * 40);
  });
});
