// =============================================
//  PROFILE PAGE — users/static/users/profile.js
// =============================================
//
// WHAT: All the interactive behaviour on the profile page —
//       collapsible panels, avatar preview/upload/removal,
//       password visibility and strength, and the toast
//       notification shown after AJAX submissions.

document.addEventListener('DOMContentLoaded', () => {

  /* ─── Panel collapse/expand ───────────────
     WHAT: Each editable panel (Account Info, Profile Picture,
           Change Password) starts collapsed, with an Edit/Change
           button that expands it on click.
     HOW:  data-panel on the button holds the ID of the body it
           controls, so one shared click handler works for every
           panel rather than needing a separate function per panel.
           The button's own text switches between "Edit"/"Change"
           and "Close" depending on the panel's current state —
           "Change" specifically for the password panel
           (panelId === 'pwBody'), "Edit" for every other panel. */
  document.querySelectorAll('.profile-panel-toggle[data-panel]').forEach(btn => {
    btn.addEventListener('click', () => {
      const panelId = btn.getAttribute('data-panel');
      const body    = document.getElementById(panelId);
      if (!body) return;
      const isCollapsed = body.classList.contains('profile-panel-body--collapsed');
      body.classList.toggle('profile-panel-body--collapsed', !isCollapsed);
      btn.textContent = isCollapsed
        ? 'Close'
        : (panelId === 'pwBody' ? 'Change' : 'Edit');
    });
  });

  /* ─── Scroll to avatar section ────────────
     WHAT: The small edit-pencil icon on the hero avatar smoothly
           scrolls down to the Profile Picture panel and expands
           it automatically, rather than requiring the student to
           manually scroll and click Edit themselves. */
  document.getElementById('scrollToAvatarBtn')?.addEventListener('click', () => {
    const section = document.getElementById('avatarSection');
    section?.scrollIntoView({ behavior: 'smooth' });
    const body = document.getElementById('avatarBody');
    const btn  = document.querySelector('[data-panel="avatarBody"]');
    if (body && body.classList.contains('profile-panel-body--collapsed')) {
      body.classList.remove('profile-panel-body--collapsed');
      if (btn) btn.textContent = 'Close';
    }
  });

  /* ─── Avatar file preview ─────────────────
     WHAT: Shows a live preview of the chosen image file before it's
           actually uploaded/saved.
     HOW:  FileReader.readAsDataURL() converts the selected file
           into a base64 data URL entirely in the browser — no
           server round-trip needed just to preview what was picked. */
  const avatarFile = document.getElementById('avatarFile');
  const preview    = document.getElementById('avatar-preview');

  avatarFile?.addEventListener('change', function () {
    if (!this.files || !this.files[0]) return;
    const reader = new FileReader();
    reader.onload = e => {
      if (preview) {
        preview.src           = e.target.result;
        preview.style.display = 'block';
      }
    };
    reader.readAsDataURL(this.files[0]);
  });

  /* ─── Remove avatar button ──────────────────────────────────────────
     FIX: The button was calling form.submit() which POSTed the already-
     selected file to the server, effectively saving Picture A even though
     the user wanted to discard it and pick Picture B.

     Correct behaviour:
       1. Clear the <input type="file"> so no file is staged.
       2. Hide the preview image.
       3. Do NOT submit the form — just reset the UI so the user can
          pick a different file and then click "Save Photo" manually.
  ───────────────────────────────────────────────────────────────────── */
  //
  // WHAT: Resets the upload form's local state — clears the
  //       staged file and hides the preview — WITHOUT submitting
  //       anything to the server.
  // WHY:  This button is for backing out of a file the student just
  //       picked but changed their mind about. The actual "delete
  //       my current saved profile picture" action lives entirely
  //       server-side, in views.py's profile_view 'remove_image'
  //       branch — that's a deliberately separate form submission,
  //       triggered only when the student explicitly wants their
  //       existing saved picture deleted, not just when they
  //       reconsider a file they were about to upload.
  document.getElementById('removeAvatarBtn')?.addEventListener('click', () => {
    // Clear the file input
    if (avatarFile) {
      avatarFile.value = '';           // works in most browsers
      try {
        avatarFile.files = new DataTransfer().files;  // extra reset for Chrome
      } catch (_) {}
    }

    // Hide the preview
    if (preview) {
      preview.src           = '';
      preview.style.display = 'none';
    }

    // Also clear the removeFlag in case it was set previously
    const flag = document.getElementById('removeFlag');
    if (flag) flag.value = '';

    // Do NOT submit — user picks another file then clicks Save Photo
  });

  /* ─── Drag & drop on upload zone ──────────
     WHAT: Lets a student drag an image file directly onto the
           upload box instead of clicking to browse.
     HOW:  preventDefault() on dragover is required — without it,
           the browser's default behaviour (usually opening the
           file in a new tab) would fire instead of allowing a drop.
           On drop, the dropped file is wrapped in a DataTransfer
           object and assigned to the actual <input type="file">,
           then a 'change' event is dispatched manually — this
           makes the dropped file behave exactly as if the student
           had selected it through the normal file picker,
           triggering the same preview logic above. */
  const dropZone = document.getElementById('dropZone');

  dropZone?.addEventListener('dragover', e => {
    e.preventDefault();
    dropZone.classList.add('drag-over');
  });
  dropZone?.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
  dropZone?.addEventListener('drop', e => {
    e.preventDefault();
    dropZone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (!file || !avatarFile) return;
    const dt = new DataTransfer();
    dt.items.add(file);
    avatarFile.files = dt.files;
    avatarFile.dispatchEvent(new Event('change'));
  });

  /* ─── Show/hide password ──────────────────
     WHAT: Each password field's own 👁/🙈 toggle button.
     HOW:  btn.previousElementSibling assumes the password <input>
           always sits immediately before its toggle button in the
           HTML — this works because profile.html consistently
           wraps each one inside a .pw-input-wrap with the input
           first, button second. */
  document.querySelectorAll('[data-toggle-pw]').forEach(btn => {
    btn.addEventListener('click', () => {
      const input     = btn.previousElementSibling;
      if (!input) return;
      const isText    = input.type === 'text';
      input.type      = isText ? 'password' : 'text';
      btn.textContent = isText ? '👁' : '🙈';
    });
  });

  /* ─── Password strength meter ───────────── */
  document.getElementById('newPw')?.addEventListener('input', function () {
    checkPwStrength(this.value);
  });
  document.getElementById('confirmPw')?.addEventListener('input', checkPwMatch);

  /* ─── Toast — read from Django messages ───
     WHAT: Converts any Django messages framework messages from
           this page load into the floating toast notification,
           even on a normal (non-AJAX) form submission that
           redirected back to this page.
     HOW:  profile.html serialises every message into one string
           using "|||" between messages and ":" between a message's
           tags and its text (e.g. "success:Profile updated|||error:..."),
           stored in data-messages on a hidden #profileMessages
           element. This script splits that string back apart here
           — a workaround since Django's messages are only available
           server-side at render time, but the toast itself is a
           purely client-side, JavaScript-driven UI element. */
  const msgEl = document.getElementById('profileMessages');
  if (msgEl && msgEl.dataset.messages) {
    msgEl.dataset.messages.split('|||').forEach(entry => {
      const [tags, ...rest] = entry.split(':');
      const text = rest.join(':').trim();
      showToast(text, tags.includes('error') ? 'error' : 'success');
    });
  }

});


function checkPwStrength(val) {
  // WHAT: Live strength meter for the New Password field —
  //       similar idea to register.js's version, but with its own
  //       independent scoring scale (0–4 levels here vs 0–5 there).
  const bar  = document.getElementById('pwBar');
  const text = document.getElementById('pwStrengthText');
  if (!bar) return;
  let score = 0;
  if (val.length >= 8)           score++;
  if (/[A-Z]/.test(val))         score++;
  if (/[0-9]/.test(val))         score++;
  if (/[^A-Za-z0-9]/.test(val))  score++;
  const levels = [
    { w: '0%',   cls: '',       label: '' },
    { w: '33%',  cls: 'weak',   label: 'Weak' },
    { w: '66%',  cls: 'medium', label: 'Moderate' },
    { w: '100%', cls: 'strong', label: 'Strong' },
  ];
  // WHY: Math.max(Math.min(score, 3), 1) clamps the raw score into
  // the 1–3 range that actually has a matching "levels" entry
  // (level 0 is reserved purely for an empty/untyped field) — so
  // even a password that scores all 4 points still maps to the
  // "Strong" (level 3) bar rather than running off the end of the array.
  const idx        = val.length === 0 ? 0 : Math.max(Math.min(score, 3), 1);
  bar.style.width  = levels[idx].w;
  bar.className    = 'pw-strength-bar ' + levels[idx].cls;
  text.textContent = levels[idx].label;
  text.style.color =
    levels[idx].cls === 'strong' ? '#16a34a' :
    levels[idx].cls === 'medium' ? '#d97706' : '#dc2626';
}

function checkPwMatch() {
  // WHAT: Live "passwords match" / "do not match" feedback as the
  //       student types into the Confirm New Password field.
  const pw1 = document.getElementById('newPw')?.value;
  const pw2 = document.getElementById('confirmPw')?.value;
  const txt = document.getElementById('pwMatchText');
  if (!txt || !pw2) return;
  if (pw1 === pw2) {
    txt.textContent = '✓ Passwords match';   txt.style.color = '#16a34a';
  } else {
    txt.textContent = '✗ Passwords do not match'; txt.style.color = '#dc2626';
  }
}

function showToast(msg, type = 'success') {
  // WHAT: Slides the toast notification into view with the given
  //       message, then automatically hides it again after 3.5 seconds.
  const toast = document.getElementById('profileToast');
  if (!toast) return;
  toast.textContent = (type === 'success' ? '✓ ' : '✗ ') + msg;
  toast.className   = 'profile-toast show ' + type;
  setTimeout(() => toast.classList.remove('show'), 3500);
}
