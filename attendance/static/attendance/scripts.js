// attendance/static/attendance/scripts.js

document.addEventListener('DOMContentLoaded', () => {

  const dataEl      = document.getElementById('attendedDates');
  const rawDates    = dataEl ? JSON.parse(dataEl.getAttribute('data-dates') || '[]') : [];
  const markedToday = dataEl?.getAttribute('data-marked-today') === 'true';
  const attendedSet = new Set(rawDates);

  const today     = new Date();
  let   viewYear  = today.getFullYear();
  let   viewMonth = today.getMonth();

  const MONTHS = ['January','February','March','April','May','June',
                  'July','August','September','October','November','December'];

  const calTitle    = document.getElementById('calTitle');
  const calSubtitle = document.getElementById('calSubtitle');
  const calGrid     = document.getElementById('calGrid');

  function fmt(d) {
    return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
  }

  function renderCalendar(year, month) {
    if (!calGrid || !calTitle) return;
    calTitle.textContent = `${MONTHS[month]} ${year}`;

    const prefix      = `${year}-${String(month+1).padStart(2,'0')}-`;
    const present     = rawDates.filter(d => d.startsWith(prefix)).length;
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const inView      = (year === today.getFullYear() && month === today.getMonth());
    const elapsed     = inView ? today.getDate() : daysInMonth;
    const rate        = elapsed > 0 ? Math.round((present / elapsed) * 100) : 0;

    if (calSubtitle) {
      calSubtitle.textContent = present > 0
        ? `${present} day${present !== 1 ? 's' : ''} present · ${rate}% rate`
        : 'No attendance recorded this month';
    }

    calGrid.innerHTML = '';

    const firstDate = new Date(year, month, 1);
    const lastDate  = new Date(year, month + 1, 0);
    let startDow    = firstDate.getDay();
    startDow        = startDow === 0 ? 6 : startDow - 1;

    for (let i = 0; i < startDow; i++) {
      const el = document.createElement('div');
      el.className = 'att-cal-cell empty';
      calGrid.appendChild(el);
    }

    for (let d = 1; d <= lastDate.getDate(); d++) {
      const cell      = new Date(year, month, d);
      const dateStr   = fmt(cell);
      const isFuture  = cell > today;
      const isToday   = fmt(cell) === fmt(today);
      const isPresent = attendedSet.has(dateStr);
      const isPast    = !isFuture && !isToday;

      const el = document.createElement('div');
      el.className = 'att-cal-cell';
      if (isFuture)           el.classList.add('future');
      if (isToday)            el.classList.add('today');
      if (isPresent)          el.classList.add('present');
      if (isPast && !isPresent) el.classList.add('absent');

      el.innerHTML = `<span class="att-cell-ring"></span><span class="att-cell-num">${d}</span>`;
      if (isPresent)    el.title = '✅ Present';
      else if (isToday) el.title = 'Today';
      else if (isPast)  el.title = 'Absent';

      calGrid.appendChild(el);
    }
  }

  document.getElementById('calPrev')?.addEventListener('click', () => {
    viewMonth--;
    if (viewMonth < 0) { viewMonth = 11; viewYear--; }
    renderCalendar(viewYear, viewMonth);
  });
  document.getElementById('calNext')?.addEventListener('click', () => {
    viewMonth++;
    if (viewMonth > 11) { viewMonth = 0; viewYear++; }
    renderCalendar(viewYear, viewMonth);
  });
  document.getElementById('calToday')?.addEventListener('click', () => {
    viewYear = today.getFullYear(); viewMonth = today.getMonth();
    renderCalendar(viewYear, viewMonth);
  });

  renderCalendar(viewYear, viewMonth);

  /* ── AJAX mark-attendance ─────────────────────────────────────────────
     FIX: CSRF token is read from the form's hidden <input name="csrfmiddlewaretoken">
     instead of from data-csrf on the attendedDates div, which was broken because
     {% csrf_token %} inside a data-* attribute renders the full <input> HTML
     tag, not just the token value, causing visible "style=display:none;" text.
  ───────────────────────────────────────────────────────────────────── */
  const markForm = document.getElementById('attMarkForm');
  const markBtn  = document.getElementById('attMarkBtn');
  const markHero = document.getElementById('attMarkHero');

  if (markForm && !markedToday) {
    markForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (markBtn) { markBtn.disabled = true; markBtn.classList.add('loading'); }

      // Read token from the form's own CSRF hidden input
      const csrfToken = markForm.querySelector('[name=csrfmiddlewaretoken]')?.value || '';

      try {
        const fd  = new FormData(markForm);
        const res = await fetch(markForm.action, {
          method:  'POST',
          headers: { 'X-Requested-With': 'XMLHttpRequest', 'X-CSRFToken': csrfToken },
          body:    fd,
        });
        const data = await res.json();

        if (data.success) {
          attendedSet.add(fmt(today));
          rawDates.push(fmt(today));

          if (markHero) {
            markHero.innerHTML = `
              <div class="att-mark-done att-mark-done--animate">
                <div class="att-mark-done-ring">
                  <svg class="att-check-svg" viewBox="0 0 52 52">
                    <circle class="att-check-circle" cx="26" cy="26" r="24" fill="none"/>
                    <path class="att-check-tick" fill="none" d="M14 27l8 8 16-16"/>
                  </svg>
                </div>
                <div class="att-mark-done-text">
                  <div class="att-mark-done-title">You're present today! 🎉</div>
                </div>
              </div>`;
          }
          renderCalendar(viewYear, viewMonth);
        }
      } catch (_) {
        markForm.submit();  // Fallback: standard POST if fetch fails
      }
    });
  }

});