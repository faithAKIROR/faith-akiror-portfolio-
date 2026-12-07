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

  // 4. Hero Animated Role Titles (CMS-restartable).
  const typedEl = document.getElementById('hero-typed');
  const titlesDataEl = document.getElementById('animated-titles-data');

  let heroAnimationTimer = null;
  let heroAnimationInterval = null;
  let heroFadeTimer = null;

  const startHeroAnimation = (incomingTitles) => {
    if (!typedEl) return;

    window.clearTimeout(heroAnimationTimer);
    window.clearInterval(heroAnimationInterval);
    window.clearTimeout(heroFadeTimer);

    const titles = Array.isArray(incomingTitles)
      ? incomingTitles.filter((item) => typeof item === 'string' && item.trim()).map((item) => item.trim())
      : [];

    if (!titles.length) return;

    typedEl.textContent = titles[0];

    if (prefersReducedMotion || titles.length < 2) return;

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
            heroAnimationTimer = window.setTimeout(tick, 320);
          } else {
            heroAnimationTimer = window.setTimeout(tick, Math.max(25, Math.round(speed * 0.55)));
          }
        } else {
          charIndex = Math.min(current.length, charIndex + 1);
          typedEl.textContent = current.slice(0, charIndex);

          if (charIndex === current.length) {
            deleting = true;
            heroAnimationTimer = window.setTimeout(tick, pause);
          } else {
            heroAnimationTimer = window.setTimeout(tick, speed);
          }
        }
      };

      heroAnimationTimer = window.setTimeout(tick, pause);
    } else {
      heroAnimationInterval = window.setInterval(() => {
        typedEl.classList.add('is-fading');

        heroFadeTimer = window.setTimeout(() => {
          index = (index + 1) % titles.length;
          typedEl.textContent = titles[index];
          typedEl.classList.remove('is-fading');
        }, 260);
      }, pause + 400);
    }
  };

  if (typedEl && titlesDataEl) {
    try {
      startHeroAnimation(JSON.parse(titlesDataEl.textContent || '[]'));
    } catch (_) {
      startHeroAnimation([typedEl.textContent]);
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

  // 7. Projects: CMS-driven grid (progressive enhancement).
  // The static cards in index.html stay as the fallback if the API is unreachable.
  const projectsGrid = document.getElementById('projects-grid');
  const filterBar = document.querySelector('.filter-bar');
  const PROJECTS_API_BASE = ((window.PORTFOLIO_CONFIG && window.PORTFOLIO_CONFIG.apiBase) || '').replace(/\/$/, '');

  // Reuse one CMS request across all homepage sections.
  // Each section receives its own response clone.
  let siteContentRequest = null;
  const fetchSiteContent = () => {
    if (!siteContentRequest) {
      siteContentRequest = fetch(`${PROJECTS_API_BASE}/api/v1/site/`);
    }
    return siteContentRequest.then((response) => response.clone());
  };


  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  };


  const safeHttpUrl = (value) => {
    if (typeof value !== 'string' || !value.trim()) return null;
    try {
      const url = new URL(value.trim());
      return ['http:', 'https:'].includes(url.protocol) && url.hostname
        ? url.href
        : null;
    } catch (_) {
      return null;
    }
  };

  const safeNavHref = (value) => {
    if (typeof value !== 'string') return null;
    const href = value.trim();
    if (!href || href.includes('\\')) return null;
    if (href.startsWith('#')) return href;
    if (href.startsWith('/') && !href.startsWith('//')) return href;
    return safeHttpUrl(href);
  };

  const safeSocialHref = (value) => {
    if (typeof value !== 'string' || !value.trim()) return null;
    try {
      const url = new URL(value.trim());
      if (url.protocol === 'https:' && url.hostname) return url.href;
      if (url.protocol === 'mailto:' && url.pathname && !/[\r\n]/.test(url.pathname)) {
        return url.href;
      }
    } catch (_) {}
    return null;
  };


  // CMS-driven site identity, hero, About, navigation and section copy.
  fetchSiteContent()
    .then((response) => {
      if (!response.ok) throw new Error('Could not load site content');
      return response.json();
    })
    .then((data) => {
      const settings = data.settings || {};
      const hero = data.hero || {};
      const about = data.about || {};
      const titles = Array.isArray(data.animated_titles) ? data.animated_titles : [];

      const setText = (selector, value) => {
        const node = document.querySelector(selector);
        if (node && typeof value === 'string') node.textContent = value;
      };

      // Branding and identity.
      document.querySelectorAll('.brand-mark__name').forEach((node) => {
        if (settings.full_name) node.textContent = settings.full_name;
      });
      document.querySelectorAll('.brand-mark__monogram').forEach((node) => {
        if (settings.monogram) node.textContent = settings.monogram;
      });
      document.querySelectorAll('.brand-mark__role').forEach((node) => {
        if (settings.professional_title) node.textContent = settings.professional_title;
      });

      // Hero content and animation settings.
      setText('.hero__greeting', hero.greeting);
      setText('.hero__intro', hero.introduction);
      setText('.hero__meta span:last-child',
        [settings.location, settings.professional_title].filter(Boolean).join(' · '));
      setText('.portrait-frame__quote', about.brand_statement || settings.brand_statement);

      if (typedEl) {
        if (hero.animation_type) typedEl.dataset.animationType = hero.animation_type;
        if (hero.animation_speed_ms) typedEl.dataset.speed = String(hero.animation_speed_ms);
        if (hero.animation_pause_ms) typedEl.dataset.pause = String(hero.animation_pause_ms);
      }

      if (titlesDataEl && titles.length) {
        titlesDataEl.textContent = JSON.stringify(titles);
        startHeroAnimation(titles);
      }

      // About section.
      setText('#about-heading', (data.sections || []).find((item) => item.key === 'about')?.heading);
      setText('.about-body__heading', about.heading);
      setText('.about-body__lead', about.lead_statement);
      setText('.editorial-manifesto__quote', about.brand_statement);
      setText('.about-transition__title', about.hr_transition_title);

      const paragraphTexts = Array.isArray(about.paragraphs)
        ? about.paragraphs
            .filter((paragraph) => typeof paragraph === 'string')
            .flatMap((paragraph) => paragraph.split(/\r?\n\s*\r?\n/))
            .map((paragraph) => paragraph.trim())
            .filter(Boolean)
        : [];

      if (paragraphTexts.length) {
        const existing = Array.from(document.querySelectorAll('.about-body__text'));
        const first = existing[0];
        const transition = document.querySelector('.about-transition');
        const parent = first?.parentNode || transition?.parentNode;

        if (parent) {
          const fragment = document.createDocumentFragment();
          paragraphTexts.forEach((paragraph) => {
            fragment.appendChild(el('p', 'about-body__text', paragraph));
          });

          if (first) {
            first.replaceWith(fragment);
          } else if (transition) {
            parent.insertBefore(fragment, transition);
          }

          existing.slice(1).forEach((node) => node.remove());
        }
      }

      setText('.about-transition p', about.hr_transition_story);

      if (Array.isArray(data.about_highlights)) {
        const pillars = document.querySelector('.about-pillars');
        if (pillars) {
          const fragment = document.createDocumentFragment();
          data.about_highlights.forEach((item) => {
            const article = el('article', 'pillar-item');
            const iconWrap = el('span', 'pillar-item__icon');
            iconWrap.setAttribute('aria-hidden', 'true');
            const icon = el('i');
            icon.setAttribute('data-lucide', item.icon_name || 'sparkles');
            iconWrap.appendChild(icon);

            const content = el('div');
            content.appendChild(el('h4', 'pillar-item__title', item.title || ''));
            content.appendChild(el('p', 'pillar-item__desc', item.description || ''));
            article.append(iconWrap, content);
            fragment.appendChild(article);
          });
          pillars.replaceChildren(fragment);
        }
      }

      // CMS section headings, eyebrow labels and descriptions.
      const sectionTargets = {
        experience: '#experience-heading',
        design: '#design-heading',
        projects: '#projects-heading',
        skills: '#skills-heading',
        education: '#education-heading',
        contact: '#contact-heading'
      };

      (data.sections || []).forEach((section) => {
        const headingSelector = sectionTargets[section.key];
        if (headingSelector) setText(headingSelector, section.heading);

        const sectionNode = document.getElementById(section.key);
        if (sectionNode) {
          setText(`#${section.key} .eyebrow`, section.eyebrow);
          setText(`#${section.key} .section-subtitle`, section.description);
          if (section.key === 'contact') setText('.contact-info__copy', section.description);
        }
      });

      // Navigation lists: desktop, mobile and footer.
      const renderNav = (selector, className) => {
        const list = document.querySelector(selector);
        if (!list || !Array.isArray(data.nav)) return;

        const fragment = document.createDocumentFragment();
        data.nav.forEach((item) => {
          const href = safeNavHref(item.href);
          if (!item.label || !href) return;
          const li = el('li');
          const link = el('a', className, item.label);
          link.href = href;
          if (item.open_in_new_tab) {
            link.target = '_blank';
            link.rel = 'noopener noreferrer';
          }
          li.appendChild(link);
          fragment.appendChild(li);
        });
        list.replaceChildren(fragment);
      };

      renderNav('.site-nav__list', 'site-nav__link');
      renderNav('.mobile-drawer__list', 'mobile-drawer__link');
      renderNav('.site-footer__nav ul', '');

      // Close the mobile drawer when a CMS-rendered link is selected.
      if (mobileDrawer && navToggle && !mobileDrawer.dataset.cmsNavHandler) {
        mobileDrawer.dataset.cmsNavHandler = 'true';
        mobileDrawer.addEventListener('click', (event) => {
          if (event.target.closest('a') && mobileDrawer.classList.contains('is-open')) {
            navToggle.click();
          }
        });
      }

      // Footer content and copyright.
      setText('.site-footer__tagline', settings.footer_tagline);
      setText('.site-footer__note', settings.footer_note);
      setText('.site-footer__bottom p:first-child',
        `© ${new Date().getFullYear()} ${settings.copyright_text || settings.full_name || ''}`);

      if (window.lucide && typeof window.lucide.createIcons === 'function') {
        window.lucide.createIcons();
      }
    })
    .catch((error) => {
      console.warn('CMS site content could not be loaded; keeping the built-in content:', error);
    });

  const externalLink = (href, label, title, iconName) => {
    const safeHref = safeHttpUrl(href);
    if (!safeHref) return null;

    const a = el('a');
    a.href = safeHref;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    a.setAttribute('aria-label', label);
    a.title = title;
    const icon = el('i');
    icon.setAttribute('data-lucide', iconName);
    icon.setAttribute('aria-hidden', 'true');
    a.appendChild(icon);
    return a;
  };

  // Technology chip: brand icon (Simple Icons) with a generic fallback, a tooltip and a visible text label.
  const techChip = (item) => {
    const chip = el('span', 'tech-tag tech-tag--icon');
    chip.title = item.name;

    const makeGeneric = () => {
      const icon = el('i', 'tech-tag__icon');
      icon.setAttribute('data-lucide', 'code-2');
      icon.setAttribute('aria-hidden', 'true');
      return icon;
    };

    const iconHref = safeHttpUrl(item.icon_url);
    if (iconHref) {
      const img = new Image(14, 14);
      img.alt = '';
      img.decoding = 'async';
      img.loading = 'lazy';
      img.className = 'tech-tag__icon';
      img.onerror = () => {
        img.replaceWith(makeGeneric());
        if (window.lucide) window.lucide.createIcons();
      };
      img.src = iconHref;
      chip.appendChild(img);
    } else {
      chip.appendChild(makeGeneric());
    }

    chip.appendChild(el('span', 'tech-tag__name', item.name));
    return chip;
  };

  const projectCard = (project) => {
    if (typeof project.slug !== 'string' || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(project.slug)) {
      return null;
    }

    const card = el('article', 'project-card' + (project.is_featured ? ' project-card--featured' : ''));
    card.dataset.categories = (project.category_slugs || []).join(',');
    card.classList.add('is-revealed');

    const href = `projects/${project.slug}/`;
    const primary = project.primary_category ? project.primary_category.name : '';
    const statusText = project.status_display || '';

    // Cover image, or the text plate when no cover is uploaded.
    const media = el('a', 'project-card__media');
    media.href = href;
    media.setAttribute('aria-label', `View ${project.name} details`);
    const coverHref = safeHttpUrl(project.cover_image_url);
    if (coverHref) {
      const img = new Image();
      img.alt = project.cover_alt || project.name;
      img.loading = 'lazy';
      img.decoding = 'async';
      img.src = coverHref;
      media.appendChild(img);
    } else {
      const plate = el('div', 'project-card__plate');
      plate.appendChild(el('span', 'project-card__plate-cat', primary));
      plate.appendChild(el('span', 'project-card__plate-title', project.name));
      plate.appendChild(el('span', 'project-card__plate-status', statusText));
      media.appendChild(plate);
    }
    card.appendChild(media);

    const body = el('div', 'project-card__body');
    const top = el('div', 'project-card__top');
    if (project.is_featured) top.appendChild(el('span', 'badge badge--outline', 'Featured'));
    if (primary) top.appendChild(el('span', 'badge badge--primary', primary));
    if (statusText) top.appendChild(el('span', 'badge badge--neutral', statusText));
    body.appendChild(top);

    const title = el('h3', 'project-card__title');
    const titleLink = el('a', null, project.name);
    titleLink.href = href;
    title.appendChild(titleLink);
    body.appendChild(title);

    body.appendChild(el('p', 'project-card__desc', project.short_description || ''));

    const items = Array.isArray(project.technology_items) ? project.technology_items : [];
    if (items.length) {
      const row = el('div', 'tag-row');
      items.slice(0, 8).forEach((item) => row.appendChild(techChip(item)));
      body.appendChild(row);
    }

    const footer = el('div', 'project-card__footer');
    const explore = el('a', 'project-card__link');
    explore.href = href;
    explore.appendChild(el('span', null, 'Explore Project'));
    const arrow = el('i');
    arrow.setAttribute('data-lucide', 'arrow-up-right');
    arrow.setAttribute('aria-hidden', 'true');
    explore.appendChild(arrow);
    footer.appendChild(explore);

    // Only the links the CMS actually has are shown.
    const ext = el('div', 'project-card__ext');
    const projectLinks = [
      externalLink(project.github_url, `${project.name} GitHub repository`, 'GitHub', 'github'),
      externalLink(project.figma_url, `${project.name} Figma prototype`, 'Figma', 'figma'),
      externalLink(project.live_demo_url, `${project.name} Live demo`, 'Live Site', 'external-link'),
    ];

    projectLinks.forEach((link) => {
      if (link) ext.appendChild(link);
    });
    if (ext.children.length) footer.appendChild(ext);

    body.appendChild(footer);
    card.appendChild(body);
    return card;
  };

  const renderProjects = (data) => {
    const projects = Array.isArray(data.projects) ? data.projects : [];
    const categories = Array.isArray(data.categories) ? data.categories : [];

    if (filterBar) {
      const selected = new URLSearchParams(window.location.search).get('category') || 'all';
      const pill = (slug, label) => {
        const a = el('a', 'filter-pill' + (selected === slug ? ' is-active' : ''), label);
        a.href = `?category=${encodeURIComponent(slug)}#projects`;
        a.dataset.filter = slug;
        a.setAttribute('role', 'tab');
        a.setAttribute('aria-selected', String(selected === slug));
        return a;
      };
      filterBar.replaceChildren(
        pill('all', 'All Work'),
        ...categories.map((cat) => pill(cat.slug, cat.name)),
      );
    }

    projectsGrid.replaceChildren(...projects.map(projectCard).filter(Boolean));
    if (window.lucide) window.lucide.createIcons();
    bindProjectFilters();

    // Keep a shared "?category=" link working: apply the active pill's filter.
    const active = filterBar && filterBar.querySelector('.filter-pill.is-active');
    if (active && active.dataset.filter !== 'all') active.click();
  };

  // Instant category filtering (progressive enhancement). Re-run after the CMS render.
  const bindProjectFilters = () => {
    const filterPills = document.querySelectorAll('.filter-pill[data-filter]');
    const projectCards = document.querySelectorAll('#projects-grid .project-card');
    const emptyClient = document.getElementById('projects-empty-client');

    if (!filterPills.length || !projectCards.length) return;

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
  };

  bindProjectFilters();

  if (projectsGrid) {
    fetchSiteContent()
      .then((response) => {
        if (!response.ok) throw new Error('Could not load projects');
        return response.json();
      })
      .then((data) => {
        if (Array.isArray(data.projects) && data.projects.length) renderProjects(data);
      })
      .catch((error) => {
        console.warn('Projects could not be loaded from the CMS, showing the built-in list:', error);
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

    // Event delegation also supports gallery images added after the page loads.
    document.addEventListener('click', (event) => {
      const trigger = event.target.closest('.lightbox-trigger');
      if (!trigger) return;

      const srcValue = trigger.dataset.lightboxSrc || trigger.getAttribute('src');
      const cap = trigger.dataset.lightboxCaption || '';
      if (!srcValue) return;

      let src;
      try {
        const parsed = new URL(srcValue, window.location.href);
        if (!['http:', 'https:'].includes(parsed.protocol)) return;
        src = parsed.href;
      } catch (_) {
        return;
      }

      lightboxOpener = trigger;
      lightboxImg.src = src;
      lightboxImg.alt = cap || 'Project preview';
      lightboxCaption.textContent = cap;
      lightbox.classList.add('is-open');
      lightbox.setAttribute('aria-hidden', 'false');
      if (lightboxClose) lightboxClose.focus({ preventScroll: true });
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


  // Load the current case-study gallery from its matching published CMS project.
  // Static case-study content remains available if the API or media is unavailable.
  const caseStudy = document.querySelector('.case-study');

  if (caseStudy) {
    fetchSiteContent()
      .then((response) => {
        if (!response.ok) throw new Error('Could not load project gallery data');
        return response.json();
      })
      .then((data) => {
        const pathParts = window.location.pathname.split('/').filter(Boolean);
        const currentSlug = pathParts[pathParts.length - 1] || '';
        const projects = Array.isArray(data.projects) ? data.projects : [];
        const project = projects.find((item) => item.slug === currentSlug);

        if (!project || !Array.isArray(project.media)) return;

        const mediaItems = project.media
          .map((item) => ({
            item,
            src: safeHttpUrl(item.image_url),
          }))
          .filter(({ src }) => src);

        if (!mediaItems.length) return;

        const gallery = el('section', 'case-study__gallery');
        gallery.id = 'project-gallery';

        const heading = el('h2', '', 'Project Gallery');
        const grid = el('div', 'gallery-grid');

        mediaItems.forEach(({ item, src }) => {
          const title = typeof item.title === 'string' ? item.title.trim() : '';
          const caption = typeof item.caption === 'string' ? item.caption.trim() : '';
          const imageAlt = caption || title || `${project.name} project image`;
          const mediaType = typeof item.media_type === 'string'
            && /^[a-z0-9_-]+$/i.test(item.media_type)
              ? item.media_type
              : '';

          const card = el(
            'figure',
            `gallery-card${mediaType ? ` gallery-card--${mediaType}` : ''}`,
          );
          const frame = el('div', 'gallery-card__frame');
          const trigger = el('button', 'gallery-card__trigger');
          trigger.type = 'button';
          trigger.classList.add('lightbox-trigger');
          trigger.dataset.lightboxSrc = src;
          trigger.dataset.lightboxCaption = caption || title || imageAlt;
          trigger.setAttribute('aria-label', `View image: ${imageAlt}`);

          const img = document.createElement('img');
          img.src = src;
          img.alt = imageAlt;
          img.loading = 'lazy';
          img.decoding = 'async';

          trigger.appendChild(img);
          frame.appendChild(trigger);
          card.appendChild(frame);

          if (title || caption) {
            const figcaption = document.createElement('figcaption');
            if (title) figcaption.appendChild(el('strong', '', title));
            if (caption) figcaption.appendChild(el('span', '', caption));
            card.appendChild(figcaption);
          }

          grid.appendChild(card);
        });

        gallery.append(heading, grid);

        const related = caseStudy.querySelector('.case-study__related');
        if (related) {
          related.parentNode.insertBefore(gallery, related);
        } else {
          caseStudy.appendChild(gallery);
        }
      })
      .catch((error) => {
        console.warn('Project gallery could not be loaded; keeping the existing case study:', error);
      });
  }


  // Load Skills from the Django CMS
  const skillsGrid = document.querySelector('.skills-grid');
  if (skillsGrid) {

    fetchSiteContent()
      .then(response => {
        if (!response.ok) throw new Error('Could not load skills');
        return response.json();
      })
      .then(data => {
        if (!Array.isArray(data.skill_categories) || !data.skill_categories.length) return;

        // Local brand logos. Unknown skills use their CMS-selected Lucide icon.
        const skillLogos = {
          html5: 'html5.svg',
          html: 'html5.svg',
          css3: 'css3.svg',
          css: 'css3.svg',
          javascript: 'javascript.svg',
          js: 'javascript.svg',
          python: 'python.svg',
          django: 'django.svg',
          nodejs: 'nodejs.svg',
          node: 'nodejs.svg',
          expressjs: 'express.svg',
          express: 'express.svg',
          postgresql: 'postgresql.svg',
          postgres: 'postgresql.svg',
          mongodb: 'mongodb.svg',
          redis: 'redis.svg',
          git: 'git.svg',
          github: 'github.svg',
          docker: 'docker.svg',
          figma: 'figma.svg',
          linux: 'linux.svg',
          vscode: 'vscode.png',
          visualstudiocode: 'vscode.png',
          pytest: 'pytest.svg',
          netlify: 'netlify.svg',
          render: 'render.svg',
          neon: 'neon.svg',
          responsivewebdevelopment: 'monitor-smartphone.svg',
          djangorestframework: 'webhook.svg',
          uiuxdesign: 'panels-top-left.svg',
          mobileappdesign: 'smartphone.svg',
          graphicdesign: 'pen-tool.svg',
          branding: 'tags.svg',
          visualcommunication: 'messages-square.svg'
        };

        const normalizedName = name =>
          String(name || '').toLowerCase().replace(/[^a-z0-9]/g, '');

        const findSkillLogo = name => {
          return skillLogos[normalizedName(name)] || null;
        };

        const makeIcon = (name, fallback) => {
          const icon = document.createElement('i');
          icon.setAttribute(
            'data-lucide',
            /^[a-z0-9-]+$/i.test(name || '') ? name : fallback
          );
          icon.setAttribute('aria-hidden', 'true');
          return icon;
        };

        const makeSkillIcon = skill => {
          const wrapper = document.createElement('span');
          wrapper.className = 'skill-pill__icon';
          wrapper.setAttribute('aria-hidden', 'true');

          const logo = findSkillLogo(skill.name);

          if (logo) {
            const img = document.createElement('img');
            img.src = `/static/img/skills/${logo}`;
            img.alt = '';
            img.loading = 'lazy';
            img.decoding = 'async';

            img.addEventListener('error', () => {
              wrapper.replaceChildren(
                makeIcon(skill.icon_name, 'code-2')
              );
              if (window.lucide) window.lucide.createIcons();
            }, { once: true });

            wrapper.appendChild(img);
          } else {
            wrapper.appendChild(makeIcon(skill.icon_name, 'code-2'));
          }

          return wrapper;
        };

        const fragment = document.createDocumentFragment();

        data.skill_categories.forEach(category => {
          const card = document.createElement('article');
          card.className = 'skill-group';

          const header = document.createElement('div');
          header.className = 'skill-group__header';

          const iconWrap = document.createElement('span');
          iconWrap.className = 'skill-group__icon';
          iconWrap.setAttribute('aria-hidden', 'true');
          iconWrap.appendChild(makeIcon(category.icon_name, 'layers'));

          const headingWrap = document.createElement('div');
          headingWrap.className = 'skill-group__heading';

          const title = document.createElement('h3');
          title.className = 'skill-group__title';
          title.textContent = category.name || '';

          headingWrap.appendChild(title);

          if (category.description) {
            const description = document.createElement('p');
            description.className = 'skill-group__desc';
            description.textContent = category.description;
            headingWrap.appendChild(description);
          }

          header.append(iconWrap, headingWrap);

          const list = document.createElement('ul');
          list.className = 'skill-list';

          (Array.isArray(category.skills) ? category.skills : []).forEach(skill => {
            const item = document.createElement('li');
            item.className = 'skill-pill';
            item.setAttribute('data-skill-name', skill.name || '');

            item.appendChild(makeSkillIcon(skill));

            const name = document.createElement('span');
            name.className = 'skill-pill__name';
            name.textContent = skill.name || '';

            item.appendChild(name);
            list.appendChild(item);
          });

          card.append(header, list);
          fragment.appendChild(card);
        });

        skillsGrid.replaceChildren(fragment);

        if (window.lucide) window.lucide.createIcons();
      })
      .catch(error => console.warn('CMS skills could not be loaded:', error));
  }


  // Load Education and Training from Django CMS
  const educationGrid = document.querySelector('.education-grid');
  if (educationGrid) {

    fetchSiteContent()
      .then(response => {
        if (!response.ok) throw new Error('Could not load education');
        return response.json();
      })
      .then(data => {
        const columns = educationGrid.querySelectorAll('.education-col');

        const renderCards = (stack, entries, ongoing) => {
          if (!stack || !Array.isArray(entries) || !entries.length) return;
          stack.replaceChildren();

          entries.forEach(entry => {
            const card = document.createElement('article');
            card.className = ongoing ? 'edu-card edu-card--ongoing' : 'edu-card';

            const top = document.createElement('div');
            top.className = 'edu-card__top';

            const type = document.createElement('span');
            type.className = ongoing ? 'badge badge--outline' : 'badge badge--primary';
            type.textContent = entry.entry_type_display || (ongoing ? 'Professional Training' : 'Qualification');

            const status = document.createElement('span');
            status.className = ongoing ? 'badge badge--neutral' : 'badge badge--success';
            status.textContent = ongoing ? 'Ongoing / Training' : 'Completed';
            top.append(type, status);

            const addText = (tag, className, value) => {
              if (!value) return;
              const el = document.createElement(tag);
              el.className = className;
              el.textContent = value;
              card.appendChild(el);
            };

            card.appendChild(top);
            addText('h4', 'edu-card__qual', entry.qualification);
            addText('p', 'edu-card__inst', entry.institution);
            addText('p', 'edu-card__course', entry.course);
            addText('p', 'edu-card__date', entry.date_label);
            addText('p', 'edu-card__desc', entry.description);

            const certificateHref = safeHttpUrl(entry.certificate_url);
            if (certificateHref) {
              const link = document.createElement('a');
              link.className = 'edu-card__date';
              link.href = certificateHref;
              link.target = '_blank';
              link.rel = 'noopener noreferrer';
              link.textContent = 'View certificate';
              card.appendChild(link);
            }

            stack.appendChild(card);
          });
        };

        renderCards(columns[0]?.querySelector('.edu-stack'), data.completed_education, false);
        renderCards(columns[1]?.querySelector('.edu-stack'), data.ongoing_education, true);
      })
      .catch(error => console.warn('Education could not be loaded:', error));
  }


  // Load work experience and professional development from Django CMS
  const experienceSection = document.querySelector('#experience');
  if (experienceSection) {

    fetchSiteContent()
      .then(response => {
        if (!response.ok) throw new Error('Could not load experience');
        return response.json();
      })
      .then(data => {
        const addText = (parent, tag, className, value) => {
          if (!value) return null;
          const el = document.createElement(tag);
          el.className = className;
          el.textContent = value;
          parent.appendChild(el);
          return el;
        };

        const addLogo = (parent, url, name) => {
          if (!url) return;
          try {
            const parsed = new URL(url, window.location.href);
            if (!['http:', 'https:'].includes(parsed.protocol)) return;
            const img = document.createElement('img');
            img.src = parsed.href;
            img.alt = name ? `${name} logo` : 'Organization logo';
            img.loading = 'lazy';
            img.className = 'experience-logo';
            parent.appendChild(img);
          } catch (_) {}
        };

        const timeline = experienceSection.querySelector('.timeline');
        if (timeline && Array.isArray(data.work_experiences) && data.work_experiences.length) {
          timeline.replaceChildren();

          data.work_experiences.forEach(entry => {
            const item = document.createElement('article');
            item.className = 'timeline-item';

            const marker = document.createElement('div');
            marker.className = 'timeline-item__marker';
            marker.setAttribute('aria-hidden', 'true');

            const card = document.createElement('div');
            card.className = 'timeline-card';

            const top = document.createElement('div');
            top.className = 'timeline-card__top';

            const details = document.createElement('div');
            addLogo(details, entry.company_logo_url, entry.company);
            addText(details, 'h4', 'timeline-card__role', entry.job_title);

            const company = document.createElement('p');
            company.className = 'timeline-card__company';
            company.append(document.createTextNode(entry.company || ''));
            if (entry.location) {
              const loc = document.createElement('span');
              loc.className = 'timeline-card__loc';
              loc.textContent = ` · ${entry.location}`;
              company.appendChild(loc);
            }
            details.appendChild(company);

            const badges = document.createElement('div');
            badges.className = 'timeline-card__badges';
            addText(badges, 'span', 'badge badge--neutral', entry.date_range);
            addText(badges, 'span', 'badge badge--outline', entry.employment_type_display);
            top.append(details, badges);
            card.appendChild(top);

            addText(card, 'p', 'timeline-card__summary', entry.summary);

            const points = [
              ...(Array.isArray(entry.responsibilities) ? entry.responsibilities : []),
              ...(Array.isArray(entry.achievements) ? entry.achievements : [])
            ];
            if (points.length) {
              const list = document.createElement('ul');
              list.className = 'timeline-card__list';
              points.forEach(value => addText(list, 'li', '', value));
              card.appendChild(list);
            }

            if (Array.isArray(entry.technologies) && entry.technologies.length) {
              const tags = document.createElement('div');
              tags.className = 'tag-row';
              entry.technologies.forEach(value => addText(tags, 'span', 'tech-tag', value));
              card.appendChild(tags);
            }

            item.append(marker, card);
            timeline.appendChild(item);
          });
        }

        const devStack = experienceSection.querySelector('.dev-stack');
        if (devStack && Array.isArray(data.dev_experiences) && data.dev_experiences.length) {
          devStack.replaceChildren();

          data.dev_experiences.forEach(entry => {
            const card = document.createElement('article');
            card.className = 'dev-card';

            const header = document.createElement('div');
            header.className = 'dev-card__header';
            addLogo(header, entry.company_logo_url, entry.company);
            addText(header, 'h4', 'dev-card__title', entry.job_title);
            card.appendChild(header);

            addText(card, 'p', 'dev-card__org', entry.company);
            addText(card, 'p', 'dev-card__summary', entry.summary);
            addText(card, 'p', 'dev-card__org', entry.date_range);

            if (Array.isArray(entry.technologies) && entry.technologies.length) {
              const tags = document.createElement('div');
              tags.className = 'tag-row';
              entry.technologies.forEach(value => addText(tags, 'span', 'tech-tag', value));
              card.appendChild(tags);
            }

            devStack.appendChild(card);
          });
        }
      })
      .catch(error => console.warn('Experience could not be loaded:', error));
  }

  // Load CMS social links into the footer
  const socialFooter = document.querySelector('.site-footer__social');

  if (socialFooter) {

    fetchSiteContent()
      .then((response) => {
        if (!response.ok) throw new Error('Could not load site content');
        return response.json();
      })
      .then((data) => {
        if (!Array.isArray(data.social_links) || !data.social_links.length) return;

        const linksContainer = document.createElement('div');
        linksContainer.className = 'site-footer__social-links';

        data.social_links.forEach((social) => {
          const href = safeSocialHref(social.url);
          if (!href || !social.label) return;

          const link = document.createElement('a');
          link.href = href;
          link.textContent = social.label;
          link.insertAdjacentHTML("afterbegin", '<i data-lucide="link"></i>');
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          linksContainer.appendChild(link);
        });

        if (!linksContainer.children.length) return;

        const placeholder = socialFooter.querySelector('.site-footer__muted');
        if (placeholder) placeholder.remove();

        socialFooter.appendChild(linksContainer);
        if (window.lucide) window.lucide.createIcons();
      })
      .catch((error) => {
        console.warn('Footer social links could not be loaded:', error);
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
