// H&M-specific extractor.
// H&M product pages include JSON-LD; DOM selectors as fallback.

function extractHM() {
  const jsonld = saverExtractJsonLd();
  if (jsonld && jsonld.price) {
    jsonld.brand = 'H&M';
    return jsonld;
  }

  const title =
    document.querySelector('h1.pdp-name, h1[class*="product-name"], h1')?.textContent?.trim();
  if (!title) return null;

  const priceEl = document.querySelector(
    '.product-item-price, [class*="price-value"], [class*="pdp-price"]'
  );
  const price = saverParsePrice(priceEl?.textContent || '');
  if (!price) return null;

  const img = document.querySelector('.product-detail-main-image-container img, [class*="product-image"] img')?.src || '';
  const category = saverInferCategory(title);

  return {
    title,
    brand: 'H&M',
    price,
    category,
    image_url: img,
    tags: saverTagsFromTitle(title, category),
  };
}
