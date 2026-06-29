// dashboard/static/dashboard/scripts.js

document.addEventListener('DOMContentLoaded', () => {

  /* ─── Time-of-day greeting from BROWSER clock ─── */
  const greetEl    = document.getElementById('dashGreeting');
  const usernameEl = document.getElementById('dashUsername');

  if (greetEl && usernameEl) {
    const name = usernameEl.getAttribute('data-name') || '';
    const h    = new Date().getHours();
    let text, emoji;

    if      (h >= 5  && h < 12) { text = 'Good morning';   emoji = '☀️';  }
    else if (h >= 12 && h < 17) { text = 'Good afternoon'; emoji = '🌤️'; }
    else if (h >= 17 && h < 21) { text = 'Good evening';   emoji = '🌇'; }
    else                         { text = 'Good night';     emoji = '🌙'; }

    greetEl.textContent = `${text}, ${name} ${emoji}`;
  }

});