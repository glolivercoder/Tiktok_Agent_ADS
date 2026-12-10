const DEFAULT_BASE = 'http://127.0.0.1:5077';
const ALLOWED_PATHS = new Set(['/sourcing/analyze-margin', '/sourcing/aisa-quote', '/creatives/clean-url', '/creatives/prepare-download']);

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (!['ECHOTOK_API', 'ECHOTOK_DOWNLOAD'].includes(message?.type)) return;
  if (message.type === 'ECHOTOK_API' && !ALLOWED_PATHS.has(message.path)) return;
  (async () => {
    try {
      const { echotokToken, echotokBaseUrl } = await chrome.storage.local.get(['echotokToken', 'echotokBaseUrl']);
      const baseUrl = (echotokBaseUrl || DEFAULT_BASE).replace(/\/+$/, '');
      const parsed = new URL(baseUrl);
      if (parsed.protocol !== 'http:' || parsed.hostname !== '127.0.0.1' || parsed.port !== '5077') {
        throw new Error('Por segurança, o sidecar deve estar em localhost.');
      }
      let token = echotokToken;
      if (!token) {
        const bootstrap = await fetch(baseUrl + '/session/token');
        const session = await bootstrap.json().catch(() => ({}));
        if (!bootstrap.ok || !session.token) throw new Error('Não foi possível obter a chave local do Hub. Verifique se o sidecar está rodando em 127.0.0.1:5077.');
        token = session.token;
        await chrome.storage.local.set({ echotokToken: token, echotokBaseUrl: session.url || baseUrl });
      }
      if (message.type === 'ECHOTOK_DOWNLOAD') {
        const downloadUrl = new URL(baseUrl + '/creatives/download');
        if (message.downloadId) downloadUrl.searchParams.set('download_id', message.downloadId);
        else downloadUrl.searchParams.set('url', message.videoUrl);
        downloadUrl.searchParams.set('filename', message.filename || 'criativo_tiktok.mp4');
        downloadUrl.searchParams.set('token', token);
        const downloadId = await chrome.downloads.download({ url: downloadUrl.href, filename: message.filename || 'criativo_tiktok.mp4', saveAs: true });
        sendResponse({ ok: true, downloadId });
        return;
      }
      const response = await fetch(baseUrl + message.path, {
        method: message.method || 'GET',
        headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: message.body || undefined,
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail?.message || data.detail || `HTTP ${response.status}`);
      sendResponse({ ok: true, data });
    } catch (error) {
      sendResponse({ ok: false, error: error.message });
    }
  })();
  return true;
});
