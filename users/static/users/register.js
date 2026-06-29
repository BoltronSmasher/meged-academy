// =============================================
//  MEGED ACADEMY — static/register.js
//  Blob animation · PW strength · Validation
// =============================================
//
// WHAT: Three independent behaviours on the registration page —
//       the animated background blobs, a live password strength
//       meter, and client-side form validation before submission.

/* ── Blob canvas animation ──
   WHAT: Draws and animates five soft, wobbling translucent shapes
         drifting around behind the signup card.
   HOW:  Wrapped in an immediately-invoked function (function(){...})()
         to keep all its variables (W, H, blobs, etc.) private to
         this block, rather than leaking them into the global scope
         where they could clash with variables from profile.js or
         any other script. */
(function () {
  const canvas = document.getElementById('blobCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  let W, H, blobs;

  // WHAT: One configuration object per blob — radius, colour,
  //       animation speed, and starting position as a fraction
  //       (ox/oy) of the screen width/height.
  const CFG = [
    { r: 320, color: 'rgba(224,123,42,0.07)',  speed: 0.0004, ox: 0.3, oy: 0.3 },
    { r: 260, color: 'rgba(255,107,61,0.06)',  speed: 0.0006, ox: 0.7, oy: 0.6 },
    { r: 200, color: 'rgba(245,197,24,0.05)',  speed: 0.0005, ox: 0.5, oy: 0.8 },
    { r: 180, color: 'rgba(28,36,50,0.04)',    speed: 0.0003, ox: 0.1, oy: 0.7 },
    { r: 150, color: 'rgba(224,123,42,0.05)',  speed: 0.0007, ox: 0.85,oy: 0.2 },
  ];

  function resize() {
    // WHAT: Resizes the canvas to fill the window, and (re)creates
    //       the live blob objects from the CFG templates above —
    //       called once on load and again any time the window resizes.
    // HOW:  {...c} spreads each CFG template's properties into a
    //       new object, then adds the blob's actual starting
    //       position (calculated from the screen's current size)
    //       and a small random velocity, without mutating the
    //       original CFG array itself.
    W = canvas.width  = window.innerWidth;
    H = canvas.height = window.innerHeight;
    blobs = CFG.map((c, i) => ({
      ...c,
      x: W * c.ox, y: H * c.oy, t: i * 1000,
      vx: (Math.random() - 0.5) * 0.3,
      vy: (Math.random() - 0.5) * 0.3,
    }));
  }

  function drawBlob(x, y, r, color, t) {
    // WHAT: Draws one blob as an irregular, organic-looking shape
    //       rather than a plain circle.
    // HOW:  Plots 7 points evenly spaced around a circle, but
    //       offsets each point's distance from the centre using
    //       Math.sin(t + i * 1.3) — a sine wave staggered slightly
    //       between points — which is what gives the shape its
    //       smooth, continuously wobbling outline as t increases
    //       on every animation frame.
    ctx.beginPath();
    const pts = 7;
    for (let i = 0; i <= pts; i++) {
      const angle  = (i / pts) * Math.PI * 2;
      const wobble = r * (0.85 + 0.15 * Math.sin(t + i * 1.3));
      const px = x + wobble * Math.cos(angle);
      const py = y + wobble * Math.sin(angle);
      i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.fillStyle = color;
    ctx.fill();
  }

  function animate() {
    // WHAT: The main animation loop — clears the canvas, updates
    //       and redraws every blob, then schedules itself again for
    //       the next frame.
    // HOW:  requestAnimationFrame(animate) is the standard way to
    //       drive smooth, efficient browser animations — it syncs
    //       drawing to the screen's actual refresh rate, rather
    //       than using a fixed setTimeout/setInterval that could
    //       run faster or slower than what the screen can display.
    //       Each blob bounces off the screen edges by flipping its
    //       velocity (vx/vy) once it drifts past a boundary.
    ctx.clearRect(0, 0, W, H);
    blobs.forEach(b => {
      b.t += b.speed * 16;
      b.x += b.vx; b.y += b.vy;
      if (b.x < -b.r) b.vx =  Math.abs(b.vx);
      if (b.x > W + b.r) b.vx = -Math.abs(b.vx);
      if (b.y < -b.r) b.vy =  Math.abs(b.vy);
      if (b.y > H + b.r) b.vy = -Math.abs(b.vy);
      drawBlob(b.x, b.y, b.r, b.color, b.t);
    });
    requestAnimationFrame(animate);
  }

  window.addEventListener('resize', resize);
  resize();
  animate();
})();

/* ── Password strength ── */
document.addEventListener('DOMContentLoaded', () => {

  const pw1    = document.getElementById('id_password1');
  const pwBar  = document.getElementById('pwBar');
  const pwText = document.getElementById('pwStrengthText');

  function strength(val) {
    // WHAT: Scores a password from 0–5 based on five independent
    //       criteria (length ≥8, length ≥12, has uppercase, has a
    //       digit, has a symbol) — each one met adds one point.
    let s = 0;
    if (val.length >= 8)          s++;
    if (val.length >= 12)         s++;
    if (/[A-Z]/.test(val))        s++;
    if (/[0-9]/.test(val))        s++;
    if (/[^A-Za-z0-9]/.test(val)) s++;
    return s;
  }

  pw1?.addEventListener('input', function () {
    // WHAT: Updates the strength bar's width/colour and label
    //       live, on every keystroke in the password field.
    // HOW:  The score (0–5) is used directly as an index into the
    //       widths/colors/labels arrays — Math.min(s,4) caps the
    //       colour index at 4 since there are only 5 colour
    //       entries (index 0–4) but scores can reach 5.
    const s = strength(this.value);
    const widths  = ['0%','25%','45%','65%','85%','100%'];
    const colors  = ['#dc2626','#f97316','#eab308','#22c55e','#16a34a'];
    const labels  = ['','Weak','Fair','Good','Strong','Excellent'];
    if (pwBar)  { pwBar.style.width = widths[s]; pwBar.style.background = colors[Math.min(s,4)]; }
    if (pwText) pwText.textContent = labels[s];
  });

  /* ── Password eye toggle ──
     WHAT: Each password field has its own 👁/🙈 button that
           switches that field between hidden and visible text. */
  document.querySelectorAll('.pw-eye').forEach(btn => {
    btn.addEventListener('click', function () {
      const id    = this.getAttribute('data-toggle');
      const input = document.getElementById(id);
      if (!input) return;
      input.type       = input.type === 'password' ? 'text' : 'password';
      this.textContent = input.type === 'password' ? '👁' : '🙈';
    });
  });

  /* ── Client-side validation ──
     WHAT: Checks every field for obvious problems (missing
           required fields, too-short password, mismatched
           passwords, invalid email format) before the form is
           even submitted to the server.
     WHY:  This is a UX improvement, not a security measure — the
           form still POSTs to Django and CustomUserCreationForm
           re-validates everything server-side regardless (the
           server never trusts client-side checks alone). The
           purpose here is purely to give the student instant
           feedback without waiting for a full page reload, on
           obvious mistakes that don't need a server round-trip to catch. */
  document.getElementById('regForm')?.addEventListener('submit', function (e) {
    let ok = true;

    // WHAT: A small reusable helper — checks one field against a
    //       true/false condition, and shows/hides that field's
    //       error tip and invalid/valid styling accordingly.
    // HOW:  Called once per field below rather than repeating this
    //       same six-line block by hand for every single field.
    function check(inputId, errId, condition, msg) {
      const input = document.getElementById(inputId);
      const tip   = document.getElementById(errId);
      if (condition) {
        input?.classList.add('invalid');
        input?.classList.remove('valid');
        if (tip) { tip.textContent = msg; tip.classList.add('show'); }
        ok = false;
      } else {
        input?.classList.remove('invalid');
        input?.classList.add('valid');
        tip?.classList.remove('show');
      }
    }

    const fn = document.getElementById('id_first_name')?.value.trim() || '';
    const ln = document.getElementById('id_last_name')?.value.trim()  || '';
    const u  = document.getElementById('id_username')?.value.trim() || '';
    const em = document.getElementById('id_email')?.value.trim() || '';
    const p1 = document.getElementById('id_password1')?.value || '';
    const p2 = document.getElementById('id_password2')?.value || '';

    check('id_first_name', 'err-first_name', !fn, 'First name is required.');
    check('id_last_name',  'err-last_name',  !ln, 'Last name is required.');

    check('id_username', 'err-username', !u || u.length > 150,
          !u ? 'Username is required.' : 'Username must be 150 characters or fewer.');

    // Email is optional — only validated if something was actually typed
    if (em) {
      check('id_email', 'err-email', !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(em),
            'Enter a valid email address.');
    }

    check('id_password1', 'err-password1', !p1 || p1.length < 8,
          !p1 ? 'Password is required.' : 'Password must be at least 8 characters.');

    // Password match is only checked once both fields have content
    if (p1 && p2) {
      check('id_password2', 'err-password2', p1 !== p2, 'Passwords do not match.');
    }

    // WHAT: If any check above failed, the actual form submission
    //       is cancelled — the student sees the inline errors
    //       instead of the page reloading.
    if (!ok) e.preventDefault();
  });

  /* ── Highlight server-side errors on load ──
     WHAT: If the page just reloaded after a failed submission
           (Django re-rendered the form with .errorlist errors
           already present), this marks those same fields as
           invalid visually, even though the client-side check()
           function above never actually ran for this page load. */
  document.querySelectorAll('.errorlist').forEach(list => {
    const field = list.closest('.reg-field');
    const input = field?.querySelector('.reg-input, .reg-select');
    input?.classList.add('invalid');
  });

  /* Show error tips that already have content from Django on load */
  document.querySelectorAll('.reg-error-tip').forEach(tip => {
    const field = tip.closest('.reg-field');
    const hasServerErr = field?.querySelector('.errorlist');
    if (hasServerErr) tip.classList.add('show');
  });

});
