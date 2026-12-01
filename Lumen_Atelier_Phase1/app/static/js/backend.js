/* Small interactions used by the database-backed Phase 2 screens. */
(() => {
  const toast = document.querySelector('[data-toast]');
  const notify = (message) => {
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add('is-visible');
    window.setTimeout(() => toast.classList.remove('is-visible'), 2600);
  };

  document.querySelectorAll('[data-copy-target]').forEach((button) => {
    button.addEventListener('click', async () => {
      const field = document.getElementById(button.dataset.copyTarget);
      if (!field) return;
      const value = 'value' in field ? field.value : field.textContent;
      try {
        await navigator.clipboard.writeText(value);
        notify('Copied to clipboard.');
      } catch (_error) {
        if ('select' in field) {
          field.select();
          notify('Press Ctrl+C to copy the selected text.');
        } else {
          notify('Clipboard access is unavailable.');
        }
      }
    });
  });
})();
