(function () {
  'use strict';

  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // 1. Initialize Lucide icons
  if (window.lucide && typeof window.lucide.createIcons === 'function') {
    window.lucide.createIcons();
  }

  // 2. Sticky Header Scroll State
  const header = document.getElementById('site-header');
  if (header) {
    const updateHeader = () => {
      header.classList.toggle('is-scrolled', window.scrollY > 24);
    };
    updateHeader();
    window.addEventListener('scroll', updateHeader, { passive: true });
  }

  // 3. Mobile Navigation Drawer
  const navToggle = document.getElementById('nav-toggle');
  const mobileDrawer = document.getElementById('mobile-drawer');

  if (navToggle && mobileDrawer) {
    const setDrawerState = (open) => {
      navToggle.classList.toggle('is-open', open);
      mobileDrawer.classList.toggle('is-open', open);
      navToggle.setAttribute('aria-expanded', String(open));
      mobileDrawer.setAttribute('aria-hidden', String(!open));
      document.body.style.overflow = open ? 'hidden' : '';
    };

    navToggle.addEventListener('click', () => {
      const isOpen = mobileDrawer.classList.contains('is-open');
      setDrawerState(!isOpen);
    });

    mobileDrawer.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', () => setDrawerState(false));
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && mobileDrawer.classList.contains('is-open')) {
        setDrawerState(false);
        navToggle.focus();
      }
    });
  }

  // 4. Hero Animated Role Titles (Typewriter / Fade / Slide)
  const typedEl = document.getElementById('hero-typed');
  const titlesDataEl = document.getElementById('animated-titles-data');

  if (typedEl && titlesDataEl && !prefersReducedMotion) {
    let titles = [];
    try {
      titles = JSON.parse(titlesDataEl.textContent || '[]');
    } catch (_) {
      titles = [];
    }

    if (Array.isArray(titles) && titles.length > 1) {
      const mode = typedEl.dataset.animationType || 'typewriter';
      const speed = Math.max(25, parseInt(typedEl.dataset.speed || '70', 10));
      const pause = Math.max(600, parseInt(typedEl.dataset.pause || '1800', 10));
      let index = 0;

      if (mode === 'typewriter') {
        let charIndex = titles[0].length;
        let deleting = true;

        const tick = () => {
          const current = titles[index];
          if (deleting) {
            charIndex = Math.max(0, charIndex - 1);
            typedEl.textContent = current.slice(0, charIndex);
            if (charIndex === 0) {
              deleting = false;
              index = (index + 1) % titles.length;
              window.setTimeout(tick, 320);
            } else {
              window.setTimeout(tick, Math.max(25, Math.round(speed * 0.55)));
            }
          } else {
            charIndex = Math.min(current.length, charIndex + 1);
            typedEl.textContent = current.slice(0, charIndex);
            if (charIndex === current.length) {
              deleting = true;
              window.setTimeout(tick, pause);
            } else {
              window.setTimeout(tick, speed);
            }
          }
        };

        window.setTimeout(tick, pause);
      } else {
        window.setInterval(() => {
          typedEl.classList.add('is-fading');
          window.setTimeout(() => {
            index = (index + 1) % titles.length;
            typedEl.textContent = titles[index];
            typedEl.classList.remove('is-fading');
          }, 260);
        }, pause + 400);
      }
    }
  }

  // 5. Scroll-triggered Reveals
  const revealNodes = document.querySelectorAll('[data-reveal]');
  if (revealNodes.length) {
    if (prefersReducedMotion || !('IntersectionObserver' in window)) {
      revealNodes.forEach((el) => el.classList.add('is-revealed'));
    } else {
      const observer = new IntersectionObserver(
        (entries, obs) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add('is-revealed');
              obs.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.1, rootMargin: '0px 0px -40px 0px' }
      );
      revealNodes.forEach((el) => observer.observe(el));
    }
  }

  // 6. Subtle Hero Portrait Parallax
  if (!prefersReducedMotion) {
    const parallaxNodes = document.querySelectorAll('[data-parallax]');
    if (parallaxNodes.length) {
      window.addEventListener(
        'scroll',
        () => {
          const y = window.scrollY;
          if (y > window.innerHeight * 1.3) return;
          parallaxNodes.forEach((node) => {
            const factor = parseFloat(node.dataset.parallax || '0.05');
            node.style.transform = `translate3d(0, ${Math.round(y * factor)}px, 0)`;
          });
        },
        { passive: true }
      );
    }
  }

  // 7. Instant Project Category Filtering (progressive enhancement)
  const filterPills = document.querySelectorAll('.filter-pill[data-filter]');
  const projectCards = document.querySelectorAll('#projects-grid .project-card');
  const emptyClient = document.getElementById('projects-empty-client');

  if (filterPills.length && projectCards.length) {
    filterPills.forEach((pill) => {
      pill.addEventListener('click', (e) => {
        e.preventDefault();
        const selected = pill.dataset.filter || 'all';

        filterPills.forEach((btn) => {
          const active = btn === pill;
          btn.classList.toggle('is-active', active);
          btn.setAttribute('aria-selected', String(active));
        });

        let visibleCount = 0;
        projectCards.forEach((card) => {
          const cats = (card.dataset.categories || '').split(',').filter(Boolean);
          const match = selected === 'all' || cats.includes(selected);
          card.classList.toggle('is-hidden', !match);
          if (match) {
            card.classList.add('is-revealed');
            visibleCount += 1;
          }
        });

        if (emptyClient) {
          emptyClient.classList.toggle('is-hidden', visibleCount > 0);
        }

        if (window.history && window.history.replaceState) {
          const url = new URL(window.location.href);
          if (selected === 'all') {
            url.searchParams.delete('category');
          } else {
            url.searchParams.set('category', selected);
          }
          window.history.replaceState({}, '', url.pathname + url.search + '#projects');
        }
      });
    });
  }

  // 8. Lightbox Modal for Screenshots & Mockups
  const lightbox = document.getElementById('lightbox');
  const lightboxImg = document.getElementById('lightbox-img');
  const lightboxCaption = document.getElementById('lightbox-caption');
  const lightboxClose = document.getElementById('lightbox-close');

  if (lightbox && lightboxImg && lightboxCaption) {
    const closeLightbox = () => {
      lightbox.classList.remove('is-open');
      lightbox.setAttribute('aria-hidden', 'true');
      lightboxImg.src = '';
    };

    document.querySelectorAll('.lightbox-trigger').forEach((trigger) => {
      trigger.addEventListener('click', () => {
        const src = trigger.dataset.lightboxSrc || trigger.getAttribute('src');
        const cap = trigger.dataset.lightboxCaption || '';
        if (!src) return;
        lightboxImg.src = src;
        lightboxImg.alt = cap || 'Project preview';
        lightboxCaption.textContent = cap;
        lightbox.classList.add('is-open');
        lightbox.setAttribute('aria-hidden', 'false');
      });
    });

    if (lightboxClose) {
      lightboxClose.addEventListener('click', closeLightbox);
    }

    lightbox.addEventListener('click', (e) => {
      if (e.target === lightbox) closeLightbox();
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && lightbox.classList.contains('is-open')) {
        closeLightbox();
      }
    });
  }

  // 9. Async Contact Form Submission (falls back cleanly to standard POST)
  const contactForm = document.getElementById('contact-form');
  const statusEl = document.getElementById('contact-form-status');
  const submitBtn = document.getElementById('contact-submit-btn');
  const successEl = document.getElementById('contact-success');
  const sendAnotherBtn = document.getElementById('contact-send-another');
  const GENERIC_ERROR = 'Sorry, your message could not be sent right now. Please try again in a few minutes or reach me through the contact links on this page.';

  if (contactForm && statusEl && submitBtn) {
    const showSuccess = (message) => {
      contactForm.hidden = true;
      statusEl.className = 'form-status';
      statusEl.textContent = '';
      if (successEl) {
        const lead = successEl.querySelector('.contact-success__lead');
        if (lead && message) lead.textContent = message;
        successEl.hidden = false;
        const title = successEl.querySelector('.contact-success__title');
        if (title) title.focus({ preventScroll: true });
      }
    };

    const showForm = () => {
      if (successEl) successEl.hidden = true;
      contactForm.hidden = false;
      const first = contactForm.querySelector('input[name="name"]');
      if (first) first.focus();
    };

    if (sendAnotherBtn) sendAnotherBtn.addEventListener('click', showForm);

    contactForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      statusEl.className = 'form-status';
      statusEl.textContent = '';

      const originalLabel = submitBtn.innerHTML;
      submitBtn.disabled = true;
      submitBtn.textContent = 'Sending...';

      try {
        const response = await fetch(contactForm.action, {
          method: 'POST',
          headers: { 'X-Requested-With': 'XMLHttpRequest' },
          body: new FormData(contactForm),
        });

        let data = null;
        try {
          data = await response.json();
        } catch (_) {
          data = null;
        }

        if (response.ok && data && data.ok === true) {
          // Brevo accepted the message: clear the fields and show the thank-you panel.
          contactForm.reset();
          showSuccess(data.message);
        } else {
          statusEl.className = 'form-status is-error';
          let errMsg = (data && data.message) || GENERIC_ERROR;
          if (data && data.errors) {
            const firstKey = Object.keys(data.errors)[0];
            if (firstKey && Array.isArray(data.errors[firstKey])) {
              errMsg = `${firstKey}: ${data.errors[firstKey][0]}`;
            }
          }
          statusEl.textContent = errMsg;
        }
      } catch (_) {
        // Network failure or no response: never show the success panel.
        statusEl.className = 'form-status is-error';
        statusEl.textContent = GENERIC_ERROR;
      } finally {
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalLabel;
        if (window.lucide && typeof window.lucide.createIcons === 'function') {
          window.lucide.createIcons();
        }
      }
    });
  }

  // 10. Dismiss Flash Messages
  document.querySelectorAll('.flash__close').forEach((btn) => {
    btn.addEventListener('click', () => {
      const flash = btn.closest('.flash');
      if (flash) flash.remove();
    });
  });
})();
