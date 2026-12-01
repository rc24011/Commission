/* Small, dependency-free interactions shared by the public pages. */
(() => {
  const menuToggle = document.querySelector('[data-menu-toggle]');
  const mainNav = document.querySelector('[data-main-nav]');
  if (menuToggle && mainNav) {
    menuToggle.addEventListener('click', () => {
      const isOpen = mainNav.classList.toggle('is-open');
      menuToggle.setAttribute('aria-expanded', String(isOpen));
    });
  }

  const filterGroup = document.querySelector('[data-filter-group]');
  const artworkGrid = document.querySelector('[data-artwork-grid]');
  if (filterGroup && artworkGrid) {
    const chips = filterGroup.querySelectorAll('[data-filter]');
    const cards = artworkGrid.querySelectorAll('[data-category]');
    chips.forEach((chip) => {
      chip.addEventListener('click', () => {
        chips.forEach((item) => item.classList.remove('is-selected'));
        chip.classList.add('is-selected');
        const selected = chip.dataset.filter;
        cards.forEach((card) => {
          card.hidden = selected !== 'all' && card.dataset.category !== selected;
        });
      });
    });
  }

  const lightbox = document.querySelector('[data-lightbox]');
  if (lightbox) {
    const image = lightbox.querySelector('[data-lightbox-image]');
    const title = lightbox.querySelector('[data-lightbox-title]');
    document.querySelectorAll('[data-image-preview]').forEach((button) => {
      button.addEventListener('click', () => {
        image.src = button.dataset.imagePreview;
        image.alt = button.dataset.imageTitle || 'Artwork preview';
        title.textContent = button.dataset.imageTitle || '';
        lightbox.classList.add('is-open');
        lightbox.setAttribute('aria-hidden', 'false');
        document.body.style.overflow = 'hidden';
      });
    });
    const close = () => {
      lightbox.classList.remove('is-open');
      lightbox.setAttribute('aria-hidden', 'true');
      document.body.style.overflow = '';
    };
    lightbox.querySelector('[data-lightbox-close]')?.addEventListener('click', close);
    lightbox.addEventListener('click', (event) => {
      if (event.target === lightbox) close();
    });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && lightbox.classList.contains('is-open')) close();
    });
  }

  document.querySelectorAll('[data-video-card]').forEach((card) => {
    const video = card.querySelector('video');
    if (!video) return;
    card.querySelectorAll('[data-video-seek]').forEach((button) => {
      button.addEventListener('click', () => {
        const seconds = Number(button.dataset.seconds);
        if (!Number.isFinite(seconds)) return;
        video.currentTime = seconds;
        video.play().catch(() => {});
      });
    });
  });
})();
