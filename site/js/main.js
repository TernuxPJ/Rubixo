'use strict';

(() => {
  if (window.location.pathname.endsWith('/index.html')) {
    const clean = window.location.pathname.replace(/\/index\.html$/, '/') + window.location.search + window.location.hash;
    window.history.replaceState(null, '', clean);
  }

  let toastEl = null;
  let toastTimer = null;
  window.vxToast = function (msg) {
    if (!toastEl) {
      toastEl = document.createElement('div');
      toastEl.className = 'vx-toast';
      toastEl.setAttribute('role', 'status');
      toastEl.setAttribute('aria-live', 'polite');
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2200);
  };

  // Scroll progress bar & Back-to-Top button
  const bar = document.querySelector('.scroll-progress');
  const topBtn = document.createElement('button');
  topBtn.type = 'button';
  topBtn.className = 'back-to-top';
  topBtn.setAttribute('aria-label', 'Back to top');
  topBtn.textContent = '↑';
  topBtn.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
  document.body.appendChild(topBtn);

  let ticking = false;
  const updateScrollUI = () => {
    if (bar) {
      const h = document.documentElement.scrollHeight - window.innerHeight;
      const ratio = h > 0 ? Math.min(1, Math.max(0, window.scrollY / h)) : 0;
      bar.style.transform = `scaleX(${ratio})`;
    }
    topBtn.classList.toggle('show', window.scrollY > 420);
    ticking = false;
  };
  window.addEventListener('scroll', () => {
    if (!ticking) {
      ticking = true;
      requestAnimationFrame(updateScrollUI);
    }
  }, { passive: true });
  updateScrollUI();

  // Mobile Menu Drawer (toggle, Escape, outside click, link click)
  const menuBtn = document.querySelector('.menu-toggle');
  const drawer = document.querySelector('.mobile-drawer');
  if (menuBtn && drawer) {
    const closeDrawer = () => {
      drawer.classList.remove('open');
      menuBtn.setAttribute('aria-expanded', 'false');
    };
    menuBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      const open = drawer.classList.toggle('open');
      menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    drawer.addEventListener('click', (e) => {
      if (e.target.closest('a')) closeDrawer();
    });
    document.addEventListener('click', (e) => {
      if (drawer.classList.contains('open') && !drawer.contains(e.target) && !menuBtn.contains(e.target)) {
        closeDrawer();
      }
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && drawer.classList.contains('open')) {
        closeDrawer();
        menuBtn.focus();
      }
    });
  }

  // Viewport reveal (respects prefers-reduced-motion)
  const reveals = document.querySelectorAll('.reveal');
  const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!reducedMotion && 'IntersectionObserver' in window && reveals.length) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) entry.target.classList.add('in');
      });
    }, { threshold: 0.05 });
    reveals.forEach((el) => io.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add('in'));
  }

  // Copy buttons with non-HTTPS fallback + visual feedback
  async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    ta.remove();
  }

  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-copy]');
    if (!btn) return;
    let text = btn.getAttribute('data-copy');
    if (!text) {
      const box = btn.closest('.code-box, .ex-card, .mod-card');
      const codeEl = box && box.querySelector('pre code');
      text = (codeEl && (codeEl.dataset.raw || codeEl.textContent)) || '';
    }
    if (!text) return;
    try {
      await copyText(text);
      const label = btn.querySelector('span');
      if (label && !btn.dataset.origLabel) btn.dataset.origLabel = label.textContent;
      if (label) {
        label.textContent = 'Copied!';
        setTimeout(() => {
          if (btn.dataset.origLabel) label.textContent = btn.dataset.origLabel;
        }, 1500);
      }
      window.vxToast('Copied to clipboard');
    } catch {
      window.vxToast('Copy failed');
    }
  });

  // Live search filter on Modules / Examples pages
  document.querySelectorAll('[data-filter-input]').forEach((input) => {
    const selector = input.getAttribute('data-filter-input');
    const items = Array.from(document.querySelectorAll(selector));
    const countEl = input.parentElement && input.parentElement.querySelector('[data-filter-count]');
    const updateFilter = () => {
      const q = (input.value || '').trim().toLowerCase();
      let shown = 0;
      items.forEach((el) => {
        const match = !q || el.textContent.toLowerCase().includes(q);
        el.style.display = match ? '' : 'none';
        if (match) shown += 1;
      });
      if (countEl) {
        countEl.textContent = q ? `${shown} / ${items.length} shown` : `${items.length} total`;
      }
    };
    input.addEventListener('input', updateFilter);
    updateFilter();
  });

  // Docs pill active state on scroll
  const docNavLinks = document.querySelectorAll('.docs-nav-pills a[href^="#"]');
  if (docNavLinks.length && 'IntersectionObserver' in window) {
    const sections = Array.from(docNavLinks)
      .map((a) => document.querySelector(a.getAttribute('href')))
      .filter(Boolean);
    const spy = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const id = '#' + entry.target.id;
          docNavLinks.forEach((a) => a.classList.toggle('active', a.getAttribute('href') === id));
        }
      });
    }, { rootMargin: '-18% 0px -65% 0px' });
    sections.forEach((s) => spy.observe(s));
  }

  // Live GitHub count for demos/ (.py files) & repo stars (cached 10 min in sessionStorage)
  const demoCountEls = document.querySelectorAll('[data-gh-demo-count]');
  const starCountEls = document.querySelectorAll('[data-gh-stars]');
  if (demoCountEls.length || starCountEls.length) {
    const CACHE_KEY = 'rubixo_gh_live_v2';
    const fmtCount = (n) => (n >= 1000 ? `${(n / 1000).toFixed(1).replace(/\.0$/, '')}k` : String(n));
    const applyLive = (data) => {
      if (data && typeof data.demos === 'number' && data.demos > 0) {
        demoCountEls.forEach((el) => {
          el.textContent = `${data.demos} Demo Bots`;
        });
      }
      if (data && typeof data.stars === 'number' && data.stars > 0) {
        starCountEls.forEach((el) => {
          el.textContent = `★ ${fmtCount(data.stars)}`;
          el.style.display = '';
        });
      } else {
        starCountEls.forEach((el) => {
          el.textContent = '';
          el.style.display = 'none';
        });
      }
    };
    try {
      const cached = JSON.parse(sessionStorage.getItem(CACHE_KEY) || 'null');
      if (cached && (Date.now() - cached.ts) < 600000) {
        applyLive(cached);
      } else {
        Promise.all([
          fetch('https://api.github.com/repos/TernuxPJ/Rubixo/contents/demos').then((r) => (r.ok ? r.json() : null)).catch(() => null),
          fetch('https://api.github.com/repos/TernuxPJ/Rubixo').then((r) => (r.ok ? r.json() : null)).catch(() => null),
        ]).then(([contents, repoInfo]) => {
          const demoFiles = Array.isArray(contents)
            ? contents.filter((item) => item && item.type === 'file' && typeof item.name === 'string' && item.name.endsWith('.py')).length
            : null;
          const stars = repoInfo && typeof repoInfo.stargazers_count === 'number' ? repoInfo.stargazers_count : null;
          const payload = { demos: demoFiles, stars, ts: Date.now() };
          try { sessionStorage.setItem(CACHE_KEY, JSON.stringify(payload)); } catch {}
          applyLive(payload);
        });
      }
    } catch {}
  }

})();
