(() => {
  const E = window.EchoTokExtension;
  if (!E) return;
  const productUrl = location.href;
  const title = document.querySelector('#productTitle')?.textContent?.trim() || document.title;
  const price = E.parseBRL(document.querySelector('.a-price .a-offscreen')?.textContent);
  const imageUrl = document.querySelector('#landingImage')?.src || document.querySelector('meta[property="og:image"]')?.content || '';
  let button;
  const mount = () => {
    const target = document.querySelector('#corePrice_feature_div') || document.querySelector('#buybox');
    if (!target || button?.isConnected) return;
    button = E.button('EchoTok · Simular margem', () => E.sourcingDrawer(title, price, productUrl, imageUrl));
    target.append(button);
  };
  mount();
  new MutationObserver(mount).observe(document.body, { childList: true, subtree: true });
})();
