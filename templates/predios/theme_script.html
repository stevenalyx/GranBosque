(function () {
  const root = document.documentElement;
  const button = document.getElementById('themeToggle');
  const icon = document.getElementById('themeIcon');
  const label = document.getElementById('themeLabel');
  if (!button) return;

  function paint(theme) {
    const dark = theme === 'dark';
    root.setAttribute('data-bs-theme', dark ? 'dark' : 'light');
    button.setAttribute('aria-pressed', dark ? 'true' : 'false');
    button.setAttribute(
      'aria-label',
      dark ? 'Activar modo claro' : 'Activar modo oscuro'
    );
    label.textContent = dark ? 'Modo claro' : 'Modo oscuro';
    icon.className = dark ? 'bi bi-sun' : 'bi bi-moon-stars';
    try {
      localStorage.setItem('bosque-theme', dark ? 'dark' : 'light');
    } catch (error) {}
    document.dispatchEvent(
      new CustomEvent('bosque:themechange', {
        detail: {theme: dark ? 'dark' : 'light'},
      })
    );
  }

  button.addEventListener('click', function () {
    paint(root.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark');
  });
  paint(root.getAttribute('data-bs-theme') || 'light');
})();
