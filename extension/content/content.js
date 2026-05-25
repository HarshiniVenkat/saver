(() => {
  // Guard: only install the observers once per page session
  if (window.__saverInstalled) return;
  window.__saverInstalled = true;

  // ── Site registry ──────────────────────────────────────────────────────────
  const SITE_EXTRACTORS = {
    'www.anthropologie.com': extractAnthropologie,
    'www2.hm.com':           extractHM,
    'www.uniqlo.com':        extractUniqlo,
  };

  const PRODUCT_URL_PATTERNS = {
    'www.anthropologie.com':  /\/shop\//,
    'www2.hm.com':            /\/productpage\./,
    'www.uniqlo.com':         /\/products\//,
    'www.zara.com':           /-p\d{7,9}\.html/,
    'www.freepeople.com':     /\/shop\//,
    'www.madewell.com':       /\/p\/[a-z]+\//,
    'www.urbanoutfitters.com':/\/shop\//,
    'www.asos.com':           /\/prd\//,
    'www.thereformation.com': /\/products\//,
    'www.nordstrom.com':      /\/s\//,
  };

  const BACKEND = 'http://127.0.0.1:8000';
  const RETRY_DELAYS = [800, 2200, 4500];
  let cachedResults = null;

  // ── Storage helpers ────────────────────────────────────────────────────────
  const STORAGE_KEY = 'saverBuyLater';
  const TTL_MS = 24 * 60 * 60 * 1000;

  async function getSaved() {
    return new Promise(resolve => {
      chrome.storage.local.get(STORAGE_KEY, data => {
        let items = data[STORAGE_KEY] || [];
        const now = Date.now();
        items = items.filter(i => now - i.savedAt < TTL_MS);
        resolve(items);
      });
    });
  }

  async function setSaved(items) {
    return new Promise(resolve => {
      chrome.storage.local.set({ [STORAGE_KEY]: items }, resolve);
    });
  }

  async function toggleSaved(product) {
    const items = await getSaved();
    const idx = items.findIndex(i => i.product_url === product.product_url);
    if (idx >= 0) {
      items.splice(idx, 1);
      await setSaved(items);
      return false;
    } else {
      items.push({ ...product, savedAt: Date.now() });
      await setSaved(items);
      return true;
    }
  }

  // ── URL helpers ────────────────────────────────────────────────────────────
  function isProductPage() {
    const pattern = PRODUCT_URL_PATTERNS[window.location.hostname];
    return pattern ? pattern.test(window.location.href) : false;
  }

  function extractProduct() {
    const host = window.location.hostname;
    const siteExtractor = SITE_EXTRACTORS[host];
    try {
      if (siteExtractor) {
        const r = siteExtractor();
        if (r?.title && r?.price) return r;
      }
    } catch (_) {}
    try {
      const r = extractGeneric();
      if (r?.title && r?.price) return r;
    } catch (_) {}
    return null;
  }

  // ── SPA navigation watcher ─────────────────────────────────────────────────
  let lastUrl = location.href;

  function onUrlChange() {
    const currentUrl = location.href;
    if (currentUrl === lastUrl) return;
    lastUrl = currentUrl;
    teardown();
    if (isProductPage()) scheduleExtraction();
  }

  const _push = history.pushState.bind(history);
  const _replace = history.replaceState.bind(history);
  history.pushState = (...args) => { _push(...args); onUrlChange(); };
  history.replaceState = (...args) => { _replace(...args); onUrlChange(); };
  window.addEventListener('popstate', onUrlChange);

  const navObserver = new MutationObserver(() => {
    if (location.href !== lastUrl) onUrlChange();
  });
  navObserver.observe(document.documentElement, { childList: true, subtree: true });

  // ── Lifecycle ──────────────────────────────────────────────────────────────
  function teardown() {
    document.getElementById('saver-root')?.remove();
    cachedResults = null;
  }

  function scheduleExtraction() {
    let injected = false;
    RETRY_DELAYS.forEach(delay => {
      setTimeout(() => {
        if (injected || document.getElementById('saver-root')) return;
        const product = extractProduct();
        if (product) { injected = true; injectUI(product); }
      }, delay);
    });
  }

  // ── UI injection ───────────────────────────────────────────────────────────
  function injectUI(product) {
    if (document.getElementById('saver-root')) return;

    const root = document.createElement('div');
    root.id = 'saver-root';
    root.innerHTML = `
      <button id="saver-btn" title="Find cheaper alternatives with Saver">
        <em>S</em>
      </button>
      <div id="saver-panel" class="saver-panel--closed">
        <div class="saver-header">
          <span class="saver-logo"><em>Saver</em></span>
          <button class="saver-close" id="saver-close">✕</button>
        </div>
        <div class="saver-tabs">
          <button class="saver-tab saver-tab--active" data-tab="alternatives">Alternatives</button>
          <button class="saver-tab" data-tab="buylater">Buy Later</button>
        </div>
        <div id="saver-body" class="saver-body">
          ${skeletonHTML()}
        </div>
      </div>
    `;
    document.body.appendChild(root);

    let isOpen = false;
    let hasFetched = false;
    let activeTab = 'alternatives';

    const btn     = document.getElementById('saver-btn');
    const panel   = document.getElementById('saver-panel');
    const closeBtn = document.getElementById('saver-close');
    const body    = document.getElementById('saver-body');
    const tabs    = root.querySelectorAll('.saver-tab');

    function openPanel() {
      isOpen = true;
      panel.classList.replace('saver-panel--closed', 'saver-panel--open');
      btn.classList.add('saver-btn--active');
      if (activeTab === 'alternatives' && !hasFetched) {
        hasFetched = true;
        fetchAlternatives(product);
      } else if (activeTab === 'buylater') {
        renderBuyLater();
      }
    }

    function closePanel() {
      isOpen = false;
      panel.classList.replace('saver-panel--open', 'saver-panel--closed');
      btn.classList.remove('saver-btn--active');
    }

    tabs.forEach(tab => {
      tab.addEventListener('click', () => {
        if (tab.dataset.tab === activeTab) return;
        activeTab = tab.dataset.tab;
        tabs.forEach(t => t.classList.toggle('saver-tab--active', t === tab));

        if (activeTab === 'alternatives') {
          if (!hasFetched) {
            hasFetched = true;
            fetchAlternatives(product);
          } else {
            renderAlternativesFromCache(product);
          }
        } else {
          renderBuyLater();
        }
      });
    });

    btn.addEventListener('click', () => (isOpen ? closePanel() : openPanel()));
    closeBtn.addEventListener('click', closePanel);

    // Event delegation for star buttons (both tabs)
    body.addEventListener('click', async e => {
      const starBtn = e.target.closest('.saver-star-btn');
      if (!starBtn) return;
      const productData = JSON.parse(starBtn.dataset.product);

      if (activeTab === 'buylater') {
        await toggleSaved(productData);
        renderBuyLater();
      } else {
        const nowSaved = await toggleSaved(productData);
        starBtn.textContent = nowSaved ? '★' : '☆';
        starBtn.classList.toggle('saver-star-btn--saved', nowSaved);
        starBtn.title = nowSaved ? 'Remove from Buy Later' : 'Save for later';
      }
    });
  }

  // ── Fetch alternatives ─────────────────────────────────────────────────────
  async function fetchAlternatives(product) {
    const body = document.getElementById('saver-body');
    if (!body) return;
    body.innerHTML = skeletonHTML();

    try {
      const res = await fetch(`${BACKEND}/search`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(product),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      cachedResults = data.results || [];
      await renderAlternativesFromCache(product);
    } catch (err) {
      const body2 = document.getElementById('saver-body');
      if (body2) body2.innerHTML = currentProductHTML(product) + errorHTML();
    }
  }

  async function renderAlternativesFromCache(product) {
    const body = document.getElementById('saver-body');
    if (!body) return;
    const saved = await getSaved();
    const savedUrls = new Set(saved.map(i => i.product_url));
    const hero    = currentProductHTML(product);
    const divider = `<div class="saver-section-label">Cheaper alternatives</div>`;

    if (!cachedResults?.length) {
      body.innerHTML = hero + divider + emptyHTML();
      return;
    }
    body.innerHTML = hero + divider +
      `<div class="saver-grid">${cachedResults.map(r => cardHTML(r, savedUrls)).join('')}</div>`;
  }

  // ── Render Buy Later tab ───────────────────────────────────────────────────
  async function renderBuyLater() {
    const body = document.getElementById('saver-body');
    if (!body) return;
    const saved = await getSaved();

    if (!saved.length) {
      body.innerHTML = `
        <div class="saver-state-msg">
          <p>No saved items yet.</p>
          <p class="saver-state-sub">Tap ☆ on any alternative to save it here.</p>
        </div>`;
      return;
    }

    body.innerHTML = `
      <div class="saver-section-label">Saved for later</div>
      <div class="saver-grid">${saved.map(r => buyLaterCardHTML(r)).join('')}</div>`;
  }

  // ── HTML templates ─────────────────────────────────────────────────────────
  function skeletonHTML() {
    const hero = `
      <div class="saver-skeleton-hero">
        <div class="saver-skeleton" style="width:72px;height:72px;border-radius:10px;flex-shrink:0"></div>
        <div style="flex:1;display:flex;flex-direction:column;gap:8px;padding-top:4px">
          <div class="saver-skeleton" style="height:10px;width:40%;border-radius:4px"></div>
          <div class="saver-skeleton" style="height:12px;width:80%;border-radius:4px"></div>
          <div class="saver-skeleton" style="height:16px;width:30%;border-radius:4px"></div>
        </div>
      </div>`;
    const card = `
      <div class="saver-skeleton-card">
        <div class="saver-skeleton" style="width:100%;aspect-ratio:3/4;border-radius:0"></div>
        <div style="padding:10px;display:flex;flex-direction:column;gap:7px">
          <div class="saver-skeleton" style="height:10px;width:50%;border-radius:4px"></div>
          <div class="saver-skeleton" style="height:12px;width:85%;border-radius:4px"></div>
          <div class="saver-skeleton" style="height:14px;width:40%;border-radius:4px"></div>
        </div>
      </div>`;
    return `
      ${hero}
      <div class="saver-section-label">Cheaper alternatives</div>
      <div class="saver-grid">${card.repeat(4)}</div>`;
  }

  function currentProductHTML(product) {
    const title = product.title.length > 50
      ? product.title.slice(0, 50) + '…'
      : product.title;
    const img = product.image_url
      ? `<img class="saver-current-img" src="${escHtml(product.image_url)}" alt=""
             onerror="this.style.background='#e2e8f0'" />`
      : `<div class="saver-current-img"></div>`;
    return `
      <div class="saver-current-card">
        ${img}
        <div class="saver-current-info">
          <span class="saver-current-label">You're viewing</span>
          <span class="saver-current-brand">${escHtml(product.brand || '')}</span>
          <p class="saver-current-title">${escHtml(title)}</p>
          <span class="saver-current-price">$${product.price.toFixed(2)}</span>
        </div>
      </div>`;
  }

  function cardHTML(r, savedUrls) {
    const savings = r.savings > 0 ? `🔥 Save $${r.savings.toFixed(0)}` : '';
    const img = r.image_url || '';
    const isSaved = savedUrls.has(r.product_url);
    const productJson = escHtml(JSON.stringify(r));
    return `
      <div class="saver-card">
        <div class="saver-card-img-wrap">
          <img class="saver-card-img" src="${escHtml(img)}" alt="${escHtml(r.title)}"
               onerror="this.src=''" />
          ${savings ? `<span class="saver-savings-badge">${escHtml(savings)}</span>` : ''}
        </div>
        <div class="saver-card-body">
          <span class="saver-card-brand">${escHtml(r.brand)}</span>
          <p class="saver-card-title">${escHtml(r.title)}</p>
          <span class="saver-card-price">$${r.price.toFixed(2)}</span>
          <div class="saver-card-actions">
            <a class="saver-card-link" href="${escHtml(r.product_url)}" target="_blank" rel="noopener">
              View →
            </a>
            <button class="saver-star-btn${isSaved ? ' saver-star-btn--saved' : ''}"
                    data-product="${productJson}"
                    title="${isSaved ? 'Remove from Buy Later' : 'Save for later'}">
              ${isSaved ? '★' : '☆'}
            </button>
          </div>
        </div>
      </div>`;
  }

  function buyLaterCardHTML(r) {
    const productJson = escHtml(JSON.stringify(r));
    const img = r.image_url || '';
    return `
      <div class="saver-card">
        <div class="saver-card-img-wrap">
          <img class="saver-card-img" src="${escHtml(img)}" alt="${escHtml(r.title)}"
               onerror="this.src=''" />
        </div>
        <div class="saver-card-body">
          <span class="saver-card-brand">${escHtml(r.brand)}</span>
          <p class="saver-card-title">${escHtml(r.title)}</p>
          <span class="saver-card-price">$${r.price.toFixed(2)}</span>
          <div class="saver-card-actions">
            <a class="saver-card-link" href="${escHtml(r.product_url)}" target="_blank" rel="noopener">
              View →
            </a>
            <button class="saver-star-btn saver-star-btn--saved"
                    data-product="${productJson}"
                    title="Remove from Buy Later">
              ★
            </button>
          </div>
        </div>
      </div>`;
  }

  function emptyHTML() {
    return `
      <div class="saver-state-msg">
        <p>No cheaper alternatives found.</p>
        <p class="saver-state-sub">Try a different product or check back later.</p>
      </div>`;
  }

  function errorHTML() {
    return `
      <div class="saver-state-msg">
        <p>⚠️ Couldn't reach the Saver server.</p>
        <p class="saver-state-sub">Start it with:<br/><code>cd backend && python3 main.py</code></p>
      </div>`;
  }

  function escHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  // ── Boot ───────────────────────────────────────────────────────────────────
  if (isProductPage()) scheduleExtraction();
})();
