(() => {
  const E = window.EchoTokExtension;
  if (!E) return;

  const VIDEO_PATH = /\/video\/\d+/;

  // No feed ("Para você") location.href não é a URL de um vídeo:
  // resolve pelo link do post que contém o <video> em reprodução.
  function resolveVideoUrl() {
    if (VIDEO_PATH.test(location.pathname)) return location.href;
    const video = document.querySelector('video');
    if (!video) return '';
    const container = video.closest('[data-e2e="recommend-list-item-container"], article, [class*="DivItemContainer"]');
    const link = container?.querySelector('a[href*="/video/"]') || document.querySelector('a[href*="/video/"]');
    if (!link) return '';
    return new URL(link.getAttribute('href'), location.origin).href;
  }

  let button = null;
  let scheduled = false;

  const mount = () => {
    scheduled = false;
    const video = document.querySelector('video');
    if (!video) return;
    if (button && button.isConnected) return;

    button = document.createElement('button');
    button.className = 'echotok-tiktok-btn echotok-btn';
    button.textContent = 'Baixar sem marca d\'água';
    button.style.position = 'fixed';
    button.style.right = '16px';
    button.style.bottom = '16px';
    button.style.zIndex = '2147483647';
    button.addEventListener('click', async () => {
      const url = resolveVideoUrl();
      if (!url) {
        alert('Abra um vídeo do TikTok antes de baixar.');
        return;
      }
      button.disabled = true;
      button.textContent = 'Extraindo...';
      try {
        const data = await E.api('/creatives/prepare-download', 'POST', { url });
        if (!data.ok || !data.download_id) throw new Error(data.error || 'O yt-dlp não conseguiu baixar o vídeo limpo.');
        const result = await new Promise((resolve) => chrome.runtime.sendMessage({
          type: 'ECHOTOK_DOWNLOAD',
          downloadId: data.download_id,
          filename: `criativo_${data.video_id || 'tiktok'}.mp4`,
        }, resolve));
        if (!result?.ok) throw new Error(result?.error || 'Falha ao iniciar o download.');
      } catch (error) {
        alert(error.message);
      } finally {
        button.disabled = false;
        button.textContent = 'Baixar sem marca d\'água';
      }
    });
    document.body.append(button);
  };

  const scheduleMount = () => {
    if (scheduled) return;
    scheduled = true;
    setTimeout(mount, 500);
  };

  scheduleMount();
  new MutationObserver(scheduleMount).observe(document.body, { childList: true, subtree: true });
})();
