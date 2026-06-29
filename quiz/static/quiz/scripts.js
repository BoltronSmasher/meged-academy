// =============================================
//  QUIZ APP — static/quiz/scripts.js
//  Answer tracker · Countdown timer · Score ring · Calculator · Date range
// =============================================
//
// WHAT: Five independent behaviours, active across three different
//       pages of the quiz app (list, take, result) — each section
//       below checks for its own elements first, so this single
//       file can be safely loaded on every page without errors.

document.addEventListener('DOMContentLoaded', () => {

  /* ─────────────────────────────────────────────────────────────────────
     QUIZ LIST: date range toggle
  ───────────────────────────────────────────────────────────────────── */
  // WHAT: Shows/hides the custom From/To date inputs based on the
  //       Date Range dropdown, same pattern used across the rest
  //       of the project.
  const quizDateSelect = document.getElementById('quizDateSelect');
  if (quizDateSelect) {
    quizDateSelect.addEventListener('change', function () {
      const el = document.getElementById('quiz-date-range');
      if (el) el.style.display = this.value === 'custom' ? 'flex' : 'none';
    });
  }

  /* ─────────────────────────────────────────────────────────────────────
     TAKE QUIZ: answer counter
     ──────────────────────────────────────────────────────────────────
     ROOT CAUSE OF THE BUG:
     The old code defined window.trackAnswer() but never wired any event
     listeners to the radio buttons.  The template used data-qid and
     data-total attributes on each <input type="radio"> but nothing ever
     read them.

     FIX:
     Use event delegation on the form — listen for 'change' on #quizForm
     and, when the target is a radio with data-qid, call the tracker.
     This handles all questions in one listener and is robust to DOM order.
  ───────────────────────────────────────────────────────────────────── */
  //
  // WHAT: Live "X / Y answered" counter and progress message shown
  //       while a student is taking a quiz.
  // HOW:  Event delegation — ONE listener on the whole form catches
  //       every radio button's change event, rather than attaching
  //       a separate listener to each individual radio input. This
  //       is what "delegation" means here: the form delegates
  //       handling to a single shared function, checking
  //       e.target to find out which specific radio was actually clicked.
  // WHY:  This approach also automatically works correctly no
  //       matter how many questions a quiz has, or what order
  //       they're rendered in — nothing needs to be wired up
  //       per-question by hand.
  const quizForm = document.getElementById('quizForm');

  if (quizForm) {
    const answeredSet = new Set();

    quizForm.addEventListener('change', function (e) {
      const input = e.target;

      // Only care about our quiz radio buttons
      if (input.type !== 'radio' || !input.classList.contains('quiz-radio')) return;

      const qId   = input.getAttribute('data-qid');
      const total = parseInt(input.getAttribute('data-total'), 10) || 0;

      if (qId) answeredSet.add(qId);

      const count = answeredSet.size;
      const badge = document.getElementById('answeredCount');
      const text  = document.getElementById('submitProgress');

      if (badge) badge.textContent = `${count} / ${total} answered`;

      if (text) {
        if (count === total) {
          text.textContent = '✓ All questions answered — ready to submit!';
          text.style.color = '#16a34a';
        } else {
          const rem = total - count;
          text.textContent = `${rem} question${rem !== 1 ? 's' : ''} remaining`;
          text.style.color = '';
        }
      }

      // Visual feedback on the question block
      const block = document.getElementById(`qblock-${qId}`);
      if (block) block.classList.add('answered');
    });
  }

  /* ─────────────────────────────────────────────────────────────────────
     TAKE QUIZ: countdown timer
     ──────────────────────────────────────────────────────────────────
     Reads data-timelimit (minutes) from #takeQuizHeader.
     If 0 or absent, no timer is shown.
     When time expires, the form auto-submits so the attempt is recorded.
  ───────────────────────────────────────────────────────────────────── */
  //
  // WHAT: A live countdown that auto-submits the quiz the instant
  //       time runs out, so a timed-out student's answers are still
  //       recorded rather than lost.
  // HOW:  tick() recalculates the display every second using
  //       setTimeout(tick, 1000) rather than setInterval — calling
  //       itself again only after finishing each update avoids
  //       overlapping calls if a tick ever takes slightly longer
  //       than expected.
  const header       = document.getElementById('takeQuizHeader');
  const timerDisplay = document.getElementById('quizTimerDisplay');
  const timerBadge   = document.getElementById('quizTimerBadge');

  if (header && timerDisplay) {
    const timeLimitMinutes = parseInt(header.getAttribute('data-timelimit'), 10) || 0;

    if (timeLimitMinutes > 0) {
      let secondsLeft = timeLimitMinutes * 60;

      function formatTime(secs) {
        const m = Math.floor(secs / 60);
        const s = secs % 60;
        return `${m}:${String(s).padStart(2, '0')}`;
      }

      function tick() {
        if (secondsLeft <= 0) {
          // Time's up — auto-submit
          timerDisplay.textContent = '0:00';
          if (timerBadge) timerBadge.classList.add('timer-expired');

          const progress = document.getElementById('submitProgress');
          if (progress) {
            progress.textContent = '⏰ Time is up! Submitting…';
            progress.style.color = '#dc2626';
          }

          // Submit after a brief pause so the user sees the message
          setTimeout(() => {
            const form = document.getElementById('quizForm');
            if (form) form.submit();
          }, 800);

          return;
        }

        timerDisplay.textContent = formatTime(secondsLeft);

        // Warning colours — escalates as time runs lower
        if (timerBadge) {
          if (secondsLeft <= 60)  timerBadge.classList.add('timer-warning');   // < 1 min
          else if (secondsLeft <= 300) timerBadge.classList.add('timer-caution'); // < 5 min
        }

        secondsLeft--;
        setTimeout(tick, 1000);
      }

      // Start immediately
      tick();
    }
  }

  /* ─────────────────────────────────────────────────────────────────────
     RESULTS: animated score ring
  ───────────────────────────────────────────────────────────────────── */
  //
  // WHAT: Animates the circular score indicator on the results page
  //       from empty to the student's actual score, and colours it
  //       based on performance.
  // HOW:  An SVG circle's stroke-dasharray/stroke-dashoffset pair
  //       controls how much of its outline is visible. The full
  //       circumference (2 * π * radius, radius=45 here) is the
  //       starting offset — fully hidden. Animating the offset down
  //       toward 0 visually "fills in" the ring proportional to the
  //       score. The 200ms setTimeout delay before applying the
  //       final offset gives the browser one render frame to paint
  //       the ring in its starting (empty) state first, so the
  //       fill-in animation actually has something to transition
  //       FROM — without the delay, the ring could jump straight to
  //       its final state with no visible animation at all.
  const ring = document.getElementById('scoreRing');
  if (ring) {
    const score        = parseInt(ring.getAttribute('data-score'), 10) || 0;
    const circumference = 2 * Math.PI * 45;
    const offset       = circumference - (score / 100) * circumference;

    if      (score >= 80) ring.style.stroke = '#16a34a';
    else if (score >= 60) ring.style.stroke = '#2563eb';
    else if (score >= 40) ring.style.stroke = '#d97706';
    else                  ring.style.stroke = '#dc2626';

    setTimeout(() => { ring.style.strokeDashoffset = offset; }, 200);
  }

  /* ─────────────────────────────────────────────────────────────────────
     CALCULATOR
  ───────────────────────────────────────────────────────────────────── */
  //
  // WHAT: A floating, draggable scientific calculator available
  //       while taking a quiz.
  const toggleBtn  = document.getElementById('toggle-calculator');
  const calcBox    = document.getElementById('calculator-box');
  const display    = document.getElementById('calc-display');
  const clearBtn   = document.getElementById('calc-clear');
  const equalsBtn  = document.getElementById('calc-equals');
  const dragHandle = document.getElementById('calc-drag-handle');

  if (toggleBtn && calcBox) {
    toggleBtn.addEventListener('click', () => {
      calcBox.style.display = calcBox.style.display === 'block' ? 'none' : 'block';
    });

    // Number/operator buttons — just append their value to the display
    calcBox.querySelectorAll('[data-value]').forEach(btn => {
      btn.addEventListener('click', () => {
        if (display) display.value += btn.getAttribute('data-value');
      });
    });

    // WHAT: Scientific function buttons (sin/cos/tan/√/log/etc).
    // HOW:  Trig functions convert the input from degrees to
    //       radians first (val * Math.PI / 180), since JavaScript's
    //       Math.sin/cos/tan expect radians, but a calculator
    //       intended for general use is more intuitive in degrees.
    calcBox.querySelectorAll('[data-fn]').forEach(btn => {
      btn.addEventListener('click', () => {
        const fn  = btn.getAttribute('data-fn');
        const val = parseFloat(display?.value) || 0;
        let result;
        switch (fn) {
          case 'sin':  result = Math.sin(val * Math.PI / 180); break;
          case 'cos':  result = Math.cos(val * Math.PI / 180); break;
          case 'tan':  result = Math.tan(val * Math.PI / 180); break;
          case 'sqrt': result = Math.sqrt(val); break;
          case 'log':  result = Math.log10(val); break;
          case 'pow':  if (display) { display.value += '**'; return; } break;
          case 'pi':   if (display) { display.value += Math.PI.toFixed(8); return; } break;
          case 'e':    if (display) { display.value += Math.E.toFixed(8); return; } break;
          default: return;
        }
        if (display) display.value = isNaN(result) ? 'Error' : parseFloat(result.toFixed(8));
      });
    });

    // WHAT: Evaluates whatever expression is currently in the display.
    // HOW:  Function('"use strict"; return (' + display.value + ')')()
    //       builds and immediately runs a new, isolated JavaScript
    //       function out of the typed text, which is what lets the
    //       calculator evaluate an arbitrary expression like
    //       "12*(3+4)" without writing a full expression parser by hand.
    // WHY:  This is safe specifically because the calculator's
    //       buttons only ever insert digits, decimal points, and a
    //       small fixed set of operators/symbols (+ - * / . ( ) and
    //       the ** from the xʸ button) — there is no path for a
    //       student to type arbitrary free text into the display, so
    //       this avoids the security risk Function()/eval() would
    //       normally carry with truly unrestricted user input.
    equalsBtn?.addEventListener('click', () => {
      if (!display) return;
      try {
        const result = Function('"use strict"; return (' + display.value + ')')();
        display.value = parseFloat(result.toFixed(10));
      } catch { display.value = 'Error'; }
    });

    clearBtn?.addEventListener('click', () => { if (display) display.value = ''; });

    // WHAT: Lets the calculator be operated entirely from the
    //       keyboard while it's open, not just by clicking buttons.
    document.addEventListener('keydown', e => {
      if (!display || calcBox.style.display !== 'block') return;
      if (/^[0-9+\-*/.()]$/.test(e.key)) display.value += e.key;
      if (e.key === 'Enter')     equalsBtn?.click();
      if (e.key === 'Backspace') display.value = display.value.slice(0, -1);
      if (e.key === 'Escape')    calcBox.style.display = 'none';
    });
  }

  /* ─── Drag calculator ───
     WHAT: Lets the calculator window be dragged anywhere on screen
           by its header bar.
     HOW:  On mousedown, the calculator's current on-screen position
           is recorded (origLeft/origTop), along with where the
           cursor started (startX/startY). As the mouse moves, the
           calculator's new position is calculated as its original
           position plus however far the cursor has moved — this is
           the standard pattern for drag behaviour without a
           library: track the starting state, then apply the delta
           continuously until mouseup. */
  if (dragHandle && calcBox) {
    let isDragging = false, startX, startY, origLeft, origTop;

    dragHandle.addEventListener('mousedown', e => {
      isDragging = true;
      startX = e.clientX; startY = e.clientY;
      const rect = calcBox.getBoundingClientRect();
      origLeft = rect.left; origTop = rect.top;
      // Switch from right/bottom-anchored to left/top-anchored
      // positioning, since dragging needs absolute left/top values
      // to update — the calculator starts pinned to the bottom-right
      // corner via CSS, which isn't compatible with free dragging.
      calcBox.style.right  = 'auto';
      calcBox.style.bottom = 'auto';
      calcBox.style.left   = origLeft + 'px';
      calcBox.style.top    = origTop  + 'px';
      document.body.style.userSelect = 'none';
    });

    document.addEventListener('mousemove', e => {
      if (!isDragging) return;
      calcBox.style.left = (origLeft + e.clientX - startX) + 'px';
      calcBox.style.top  = (origTop  + e.clientY - startY) + 'px';
    });

    document.addEventListener('mouseup', () => {
      isDragging = false;
      document.body.style.userSelect = '';
    });
  }

});
