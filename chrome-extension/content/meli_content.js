(() => {
  const E = window.EchoTokExtension;
  if (!E) return;
  const productUrl = location.href;
  const title = document.querySelector('h1.ui-pdp-title')?.textContent?.trim() || document.title;
  const price = E.parseBRL(document.querySelector('.andes-money-amount__fraction')?.textContent);
  const imageUrl = document.querySelector('.ui-pdp-gallery__figure img')?.src || document.querySelector('meta[property="og:image"]')?.content || '';
  let button;
  const mount = () => {
    const priceNode = document.querySelector('.ui-pdp-price');
    if (!priceNode || button?.isConnected) return;
    button = E.button('EchoTok · Simular margem', () => E.sourcingDrawer(title, price, productUrl, imageUrl));
    priceNode.append(button);
  };
  mount();
  new MutationObserver(mount).observe(document.body, { childList: true, subtree: true });
})();
