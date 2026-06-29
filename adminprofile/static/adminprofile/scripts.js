// adminprofile/static/adminprofile/scripts.js
//
// WHAT: Four independent UI behaviours for the profile page —
//       panel collapse/expand, avatar-button shortcut to the photo
//       panel, photo preview + drag-and-drop, password show/hide
//       and strength meter, and auto-open of any panel that has a
//       validation error from the last POST.

document.addEventListener('DOMContentLoaded', () => {

  // ── Panel collapse / expand ──
  // WHAT: Each panel's header has a toggle button (ap-panel-toggle)
  //       that shows/hides its body (ap-panel-collapsed).
  // HOW:  data-panel on the button matches the id of the body to
  //       toggle, so no extra JS state is needed.
  document.querySelectorAll('.ap-panel-toggle[data-panel]').forEach(btn => {
    btn.addEventListener('click', () => {
      const body        = document.getElementById(btn.dataset.panel);
      if (!body) return;
      const isCollapsed = body.classList.contains('ap-panel-collapsed');
      body.classList.toggle('ap-panel-collapsed', !isCollapsed);
      // Password panel uses "Change" / "Close", all others "Edit" / "Close"
      if (btn.dataset.panel === 'pwBody') {
        btn.textContent = isCollapsed ? 'Close' : 'Change';
      } else {
        btn.textContent = isCollapsed ? 'Close' : 'Edit';
      }
    });
  });

  // ── Avatar pencil button → open photo panel ──
  // Scrolls the photo panel into view and expands it if collapsed,
  // so clicking the avatar in the hero is a direct shortcut to
  // changing the photo without hunting for the panel.
  document.getElementById('apAvatarEditBtn')?.addEventListener('click', () => {
    const photoPanel = document.getElementById('apPhotoPanel');
    const photoBody  = document.getElementById('photoBody');
    const toggle     = photoPanel?.querySelector('[data-panel="photoBody"]');

    photoPanel?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    if (photoBody?.classList.contains('ap-panel-collapsed')) {
      photoBody.classList.remove('ap-panel-collapsed');
      if (toggle) toggle.textContent = 'Close';
    }
  });

  // ── Photo preview on file select ──
  const dropZone  = document.getElementById('apDropZone');
  const fileInput = dropZone?.querySelector('input[type="file"]');
  const preview   = document.getElementById('apPhotoPreview');

  fileInput?.addEventListener('change', function () {
    if (!this.files?.[0]) return;
    const reader = new FileReader();
    reader.onload = e => {
      if (preview) {
        preview.src           = e.target.result;
        preview.style.display = 'block';
      }
    };
    reader.readAsDataURL(this.files[0]);
  });

  // ── Drag and drop ──
  // WHY: DataTransfer.items.add() populates the hidden file input
  //      just as if the user picked it through the picker — browser
  //      security prevents setting fileInput.files directly from
  //      anything other than a DataTransfer object.
  dropZone?.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('drag-over'); });
  dropZone?.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
  dropZone?.addEventListener('drop', e => {
    e.preventDefault();
    dropZone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (!file || !fileInput) return;
    const dt = new DataTransfer();
    dt.items.add(file);
    fileInput.files = dt.files;
    fileInput.dispatchEvent(new Event('change'));
  });

  // ── Remove photo ──
  // Sets the hidden remove_photo=1 flag and submits immediately —
  // does NOT just clear the input. The view then deletes the file
  // from storage before nulling the DB field (see views.py).
  document.getElementById('apRemovePhotoBtn')?.addEventListener('click', () => {
    const flag = document.getElementById('apRemoveFlag');
    const form = document.getElementById('apPhotoForm');
    if (flag && form) {
      flag.value = '1';
      form.submit();
    }
  });

  // ── Password show / hide ──
  document.querySelectorAll('.ap-pw-toggle').forEach(btn => {
    btn.addEventListener('click', () => {
      const input = btn.previousElementSibling;
      if (!input) return;
      const isText    = input.type === 'text';
      input.type      = isText ? 'password' : 'text';
      btn.textContent = isText ? '👁' : '🙈';
    });
  });

  // ── Password strength meter ──
  // WHAT: Updates a colour-coded bar (weak/medium/strong) as the
  //       admin types in the new password field. Four criteria —
  //       length ≥8, uppercase, digit, special char — each add 1
  //       to the score; 0-1 = weak, 2-3 = medium, 4 = strong.
  const newPwInput    = document.getElementById('newPw');
  const strengthWrap  = document.getElementById('apPwStrengthWrap');
  const fill          = document.getElementById('apPwFill');
  const text          = document.getElementById('apPwText');

  newPwInput?.addEventListener('input', function () {
    const val = this.value;
    if (!val) {
      if (strengthWrap) strengthWrap.style.display = 'none';
      return;
    }
    if (strengthWrap) strengthWrap.style.display = 'flex';

    let score = 0;
    if (val.length >= 8)          score++;
    if (/[A-Z]/.test(val))        score++;
    if (/[0-9]/.test(val))        score++;
    if (/[^A-Za-z0-9]/.test(val)) score++;

    if (fill && text) {
      fill.className = 'ap-pw-strength-fill';
      if (score <= 1) {
        fill.classList.add('weak');
        text.textContent = 'Weak';
        text.style.color = '#dc2626';
      } else if (score <= 3) {
        fill.classList.add('medium');
        text.textContent = 'Moderate';
        text.style.color = '#f59e0b';
      } else {
        fill.classList.add('strong');
        text.textContent = 'Strong';
        text.style.color = '#10b981';
      }
    }
  });

  // ── Password match indicator ──
  // Turns the confirm input's border green/red as the admin types,
  // giving instant feedback before the form is submitted.
  const confirmPwInput = document.getElementById('confirmPw');
  confirmPwInput?.addEventListener('input', function () {
    const pw1 = newPwInput?.value;
    const pw2 = this.value;
    if (!pw2) return;
    this.style.borderColor = pw1 === pw2 ? '#10b981' : '#dc2626';
  });

  // ── Auto-open panels with validation errors ──
  // WHAT: If a form was submitted and failed validation, the view
  //       re-renders the page with error messages inside the
  //       collapsed panel — the panel stays collapsed so the errors
  //       are invisible. This opens any panel that contains an
  //       error so the admin sees them without having to click Edit.
  document.querySelectorAll('.ap-panel-body').forEach(body => {
    if (body.querySelector('.ap-field-error') && body.classList.contains('ap-panel-collapsed')) {
      body.classList.remove('ap-panel-collapsed');
      const toggle = body.closest('.ap-panel')?.querySelector('.ap-panel-toggle');
      if (toggle) toggle.textContent = 'Close';
    }
  });

});
