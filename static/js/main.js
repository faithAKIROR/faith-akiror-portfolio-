(function () {
  'use strict';

  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Focus helpers for modal-like panels (mobile menu, lightbox).
  const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])';
  const focusableIn = (root) =>
    Array.from(root.querySelectorAll(FOCUSABLE)).filter((el) => el.offsetParent !== null);
  // Keeps Tab / Shift+Tab inside the panel while it is open.
  const trapTab = (e, root) => {
    if (e.key !== 'Tab') return;
    const items = focusableIn(root);
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    if (e.shiftKey && (document.activeElement === first || !root.contains(document.activeElement))) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && (document.activeElement === last || !root.contains(document.activeElement))) {
      e.preventDefault();
      first.focus();
    }
  };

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
    let drawerOpener = null;

    const setDrawerState = (open) => {
      navToggle.classList.toggle('is-open', open);
      mobileDrawer.classList.toggle('is-open', open);
      navToggle.setAttribute('aria-expanded', String(open));
      mobileDrawer.setAttribute('aria-hidden', String(!open));
      document.body.style.overflow = open ? 'hidden' : '';
      if (open) {
        drawerOpener = document.activeElement;
        const firstLink = mobileDrawer.querySelector('a');
        if (firstLink) firstLink.focus({ preventScroll: true });
      } else if (drawerOpener && typeof drawerOpener.focus === 'function') {
        drawerOpener.focus({ preventScroll: true });
        drawerOpener = null;
      }
    };

    navToggle.addEventListener('click', () => {
      const isOpen = mobileDrawer.classList.contains('is-open');
      setDrawerState(!isOpen);
    });

    mobileDrawer.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', () => setDrawerState(false));
    });

    document.addEventListener('keydown', (e) => {
      if (!mobileDrawer.classList.contains('is-open')) return;
      if (e.key === 'Escape') {
        setDrawerState(false);
      } else {
        trapTab(e, mobileDrawer);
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
    let lightboxOpener = null;

    const closeLightbox = () => {
      if (!lightbox.classList.contains('is-open')) return;
      lightbox.classList.remove('is-open');
      lightbox.setAttribute('aria-hidden', 'true');
      lightboxImg.src = '';
      if (lightboxOpener && typeof lightboxOpener.focus === 'function') {
        lightboxOpener.focus({ preventScroll: true });
      }
      lightboxOpener = null;
    };

    document.querySelectorAll('.lightbox-trigger').forEach((trigger) => {
      trigger.addEventListener('click', () => {
        const src = trigger.dataset.lightboxSrc || trigger.getAttribute('src');
        const cap = trigger.dataset.lightboxCaption || '';
        if (!src) return;
        lightboxOpener = trigger;
        lightboxImg.src = src;
        lightboxImg.alt = cap || 'Project preview';
        lightboxCaption.textContent = cap;
        lightbox.classList.add('is-open');
        lightbox.setAttribute('aria-hidden', 'false');
        if (lightboxClose) lightboxClose.focus({ preventScroll: true });
      });
    });

    if (lightboxClose) {
      lightboxClose.addEventListener('click', closeLightbox);
    }

    lightbox.addEventListener('click', (e) => {
      if (e.target === lightbox) closeLightbox();
    });

    document.addEventListener('keydown', (e) => {
      if (!lightbox.classList.contains('is-open')) return;
      if (e.key === 'Escape') {
        closeLightbox();
      } else {
        trapTab(e, lightbox);
      }
    });
  }

  // 9. Async Contact Form Submission
  // Sends the form with fetch to the Django view, which answers JSON. The
  // "Sending..." state is shown only while the request is in flight, always
  // reset in `finally`, and a failed request never shows the success message.
  const contactForm = document.getElementById('contact-form');
  const statusEl = document.getElementById('contact-form-status');
  const submitBtn = document.getElementById('contact-submit-btn');

  if (contactForm && statusEl && submitBtn) {
    // Backend base comes from js/config.js (empty = same origin when served by Django).
    const API_BASE = ((window.PORTFOLIO_CONFIG && window.PORTFOLIO_CONFIG.apiBase) || '').replace(/\/$/, '');
    const CONTACT_ENDPOINT = `${API_BASE}/api/v1/contact/`;
    const REQUEST_TIMEOUT_MS = 25000; // the server gives up on Brevo after 10 s
    const FIELD_LABELS = {
      name: 'Your Name',
      email: 'Email Address',
      subject: 'Subject',
      message: 'Message',
    };
    let isSubmitting = false;

    const showStatus = (kind, text) => {
      statusEl.className = `form-status ${kind}`;
      statusEl.textContent = text;
    };

    const firstErrorText = (errors) => {
      if (!errors || typeof errors !== 'object') return '';
      for (const field of Object.keys(errors)) {
        const list = errors[field];
        if (Array.isArray(list) && list.length && list[0] && list[0].message) {
          const label = FIELD_LABELS[field];
          return label ? `${label}: ${list[0].message}` : list[0].message;
        }
      }
      return '';
    };

    // Attach each server-side error to its field: aria-invalid, a linked message,
    // and focus on the first invalid field. Cleared again as the visitor edits.
    const FIELD_NAMES = Object.keys(FIELD_LABELS);
    const clearFieldErrors = () => {
      FIELD_NAMES.forEach((name) => {
        const input = contactForm.elements[name];
        if (input) {
          input.removeAttribute('aria-invalid');
          input.removeAttribute('aria-describedby');
        }
      });
      contactForm.querySelectorAll('.field-error[data-js-error]').forEach((el) => el.remove());
    };

    const markFieldErrors = (errors) => {
      clearFieldErrors();
      if (!errors || typeof errors !== 'object') return;
      let first = null;
      FIELD_NAMES.forEach((name) => {
        const list = errors[name];
        const input = contactForm.elements[name];
        if (!input || !Array.isArray(list) || !list.length || !list[0] || !list[0].message) return;
        const msgId = `${name}-error-js`;
        const msg = document.createElement('span');
        msg.className = 'field-error';
        msg.id = msgId;
        msg.dataset.jsError = 'true';
        msg.textContent = list[0].message;
        input.insertAdjacentElement('afterend', msg);
        input.setAttribute('aria-invalid', 'true');
        input.setAttribute('aria-describedby', msgId);
        if (!first) first = input;
        input.addEventListener('input', () => {
          input.removeAttribute('aria-invalid');
          input.removeAttribute('aria-describedby');
          msg.remove();
        }, { once: true });
      });
      if (first) first.focus({ preventScroll: false });
    };

    const setBusy = (busy) => {
      isSubmitting = busy;
      submitBtn.disabled = busy;
      submitBtn.setAttribute('aria-busy', busy ? 'true' : 'false');
      if (busy) {
        submitBtn.textContent = 'Sending...';
      } else {
        submitBtn.innerHTML = submitBtn.dataset.label || 'Send Message';
        if (window.lucide && typeof window.lucide.createIcons === 'function') {
          window.lucide.createIcons();
        }
      }
    };

    // Keep the original button markup so it can be restored after sending.
    submitBtn.dataset.label = submitBtn.innerHTML;

    contactForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (isSubmitting) return; // ignore double clicks / Enter while sending

      statusEl.className = 'form-status';
      statusEl.textContent = '';
      setBusy(true);

      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

      try {
        const response = await fetch(CONTACT_ENDPOINT, {
          method: 'POST',
          headers: { 'X-Requested-With': 'XMLHttpRequest', Accept: 'application/json' },
          body: new FormData(contactForm),
          signal: controller.signal,
        });

        let data = null;
        try {
          data = await response.json();
        } catch (_) {
          data = null; // HTML error page (for example a gateway timeout)
        }

        if (response.ok && data && data.ok === true) {
          showStatus('is-success', data.message);
          contactForm.reset();
          const firstField = contactForm.querySelector('input, textarea');
          if (firstField) firstField.focus({ preventScroll: true });
          // The message sits below the Send button; bring it into view on small screens.
          statusEl.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
        } else if (data && data.message) {
          showStatus('is-error', firstErrorText(data.errors) || data.message);
          markFieldErrors(data.errors);
        } else if (response.status === 429) {
          showStatus('is-error', 'Too many messages sent recently. Please wait a few minutes and try again.');
        } else {
          showStatus('is-error', 'Something went wrong on our side and your message was not sent. Please try again in a moment.');
        }
      } catch (err) {
        const timedOut = err && err.name === 'AbortError';
        showStatus(
          'is-error',
          timedOut
            ? 'The request took too long and your message may not have been sent. Please check your connection and try again.'
            : 'We could not reach the server. Check your connection and try again.',
        );
      } finally {
        clearTimeout(timer);
        setBusy(false);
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
