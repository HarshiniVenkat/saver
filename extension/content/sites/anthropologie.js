// Anthropologie-specific extractor.
// Tries JSON-LD first (they include it), falls back to DOM.

function extractAnthropologie() {
  // JSON-LD is present on product pages
  const jsonld = saverExtractJsonLd();
  if (jsonld && jsonld.price) {
    jsonld.brand = 'Anthropologie';
    return jsonld;
  }

  // DOM fallback
  const title =
    document.querySelector('h1[class*="product-title"], h1[class*="pdp-title"], h1')?.textContent?.trim();
  if (!title) return null;

  const priceEl = document.querySelector(
    '[class*="price-amount"], [class*="product-price"], [itemprop="price"]'
  );
  const price = saverParsePrice(priceEl?.textContent || priceEl?.getAttribute('content') || '');
  if (!price) return null;

  const img = document.querySelector('.pdp-image img, [class*="product-image"] img')?.src || '';
  const category = saverInferCategory(title);

  return {
    title,
    brand: 'Anthropologie',
    price,
    category,
    image_url: img,
    tags: saverTagsFromTitle(title, category),
  };
}
