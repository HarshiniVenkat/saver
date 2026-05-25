// Uniqlo-specific extractor.
// Uniqlo's product pages have JSON-LD and structured DOM.

function extractUniqlo() {
  const jsonld = saverExtractJsonLd();
  if (jsonld && jsonld.price) {
    jsonld.brand = 'Uniqlo';
    return jsonld;
  }

  const title =
    document.querySelector('h1[class*="product-name"], h1.pdp-information__product-name, h1')?.textContent?.trim();
  if (!title) return null;

  const priceEl = document.querySelector(
    '[class*="price-box__price"], [class*="product-price"], [itemprop="price"]'
  );
  const price = saverParsePrice(priceEl?.textContent || priceEl?.getAttribute('content') || '');
  if (!price) return null;

  const img = document.querySelector('[class*="product-image"] img, .pdp-image img')?.src || '';
  const category = saverInferCategory(title);

  return {
    title,
    brand: 'Uniqlo',
    price,
    category,
    image_url: img,
    tags: saverTagsFromTitle(title, category),
  };
}
