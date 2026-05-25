// Generic product extractor — works on any site with JSON-LD or Open Graph markup.
// Used as fallback when no site-specific extractor matches.

function saverInferCategory(text) {
  const t = (text || '').toLowerCase();
  if (/\bjeans?\b/.test(t)) return 'jeans';
  if (/\bdress(es)?\b/.test(t)) return 'dress';
  if (/\bskirts?\b/.test(t)) return 'skirt';
  if (/\bshorts?\b/.test(t)) return 'shorts';
  if (/\b(blazers?|jackets?|coats?|parkas?)\b/.test(t)) return 'jacket';
  if (/\bcardigans?\b/.test(t)) return 'cardigan';
  if (/\b(sweaters?|knitwear|pullover|hoodie)\b/.test(t)) return 'sweater';
  if (/\b(trousers?|pants?|leggings?|chinos?)\b/.test(t)) return 'pants';
  if (/\b(tops?|blouses?|shirts?|tees?|t-shirts?|tanks?|cami)\b/.test(t)) return 'top';
  return null;
}

function saverTagsFromTitle(title, category) {
  const t = (title || '').toLowerCase();
  const tags = category ? [category, 'women'] : ['women'];
  const keywords = {
    'high-waist': /high.?(waist|rise)/,
    'wide-leg': /wide.?leg/,
    'flare': /\bflare\b/,
    'cropped': /\bcrop(ped)?\b/,
    'oversized': /oversized/,
    'midi': /\bmidi\b/,
    'mini': /\bmini\b/,
    'maxi': /\bmaxi\b/,
    'floral': /floral/,
    'printed': /print(ed)?/,
    'linen': /\blinen\b/,
    'denim': /\bdenim\b/,
    'knit': /\bknit\b/,
    'satin': /\bsatin\b/,
    'wrap': /\bwrap\b/,
    'slim-fit': /\bslim\b/,
    'straight-fit': /\bstraight\b/,
    'skinny': /\bskinny\b/,
    'embroidered': /embroider/,
    'tiered': /\btiered\b/,
    'smocked': /\bsmocked\b/,
  };
  for (const [tag, re] of Object.entries(keywords)) {
    if (re.test(t) && !tags.includes(tag)) tags.push(tag);
  }
  return tags;
}

function saverParsePrice(raw) {
  if (!raw) return 0;
  const cleaned = String(raw).replace(/[^0-9.]/g, '');
  return parseFloat(cleaned) || 0;
}

function saverIsProductType(type) {
  if (!type) return false;
  if (Array.isArray(type)) return type.some(t => String(t).includes('Product'));
  return String(type).includes('Product');
}

function saverExtractJsonLd() {
  const scripts = document.querySelectorAll('script[type="application/ld+json"]');
  for (const script of scripts) {
    try {
      let data = JSON.parse(script.textContent);

      // Unwrap @graph
      if (data && data['@graph']) {
        data = data['@graph'].find(n => saverIsProductType(n['@type'])) || data;
      }
      // Unwrap top-level array
      if (Array.isArray(data)) {
        data = data.find(n => saverIsProductType(n['@type'])) || data[0];
      }

      if (!saverIsProductType(data['@type'])) continue;

      const name = data.name || '';
      if (!name) continue;

      // Offers can be object, array, or AggregateOffer
      let offers = data.offers;
      if (Array.isArray(offers)) offers = offers[0];
      const price = saverParsePrice(
        offers?.price || offers?.lowPrice || offers?.highPrice || 0
      );
      if (!price) continue;

      const imageRaw = Array.isArray(data.image) ? data.image[0] : data.image;
      const imageUrl = typeof imageRaw === 'string' ? imageRaw : (imageRaw?.url || imageRaw?.contentUrl || '');
      const brand = data.brand?.name || offers?.seller?.name || document.title.split('|').pop().trim() || '';
      const category = saverInferCategory(name) || saverInferCategory(data.category || '');

      return { title: name, brand, price, category, image_url: imageUrl, tags: saverTagsFromTitle(name, category) };
    } catch (_) {}
  }
  return null;
}

function saverExtractOpenGraph() {
  const get = (prop) =>
    document.querySelector(`meta[property="${prop}"]`)?.content ||
    document.querySelector(`meta[name="${prop}"]`)?.content || '';

  const title = get('og:title') || get('twitter:title') || document.title;
  const price = saverParsePrice(get('og:price:amount') || get('product:price:amount'));
  const image_url = get('og:image') || get('twitter:image');
  const brand = get('og:site_name') || '';
  if (!title || !price) return null;

  const category = saverInferCategory(title);
  return { title, brand, price, category, image_url, tags: saverTagsFromTitle(title, category) };
}

function extractGeneric() {
  return saverExtractJsonLd() || saverExtractOpenGraph();
}
