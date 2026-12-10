(() => {
  const escapeHtml = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const parseBRL = (text) => {
    const n = Number(String(text || '').replace(/[^\d,.-]/g, '').replace(/\./g, '').replace(',', '.'));
    return Number.isFinite(n) ? n : 0;
  };

  function api(path, method = 'GET', body) {
    return new Promise((resolve, reject) => chrome.runtime.sendMessage(
      { type: 'ECHOTOK_API', path, method, body: body ? JSON.stringify(body) : undefined },
      (response) => {
        if (chrome.runtime.lastError) return reject(new Error(chrome.runtime.lastError.message));
        if (!response?.ok) return reject(new Error(response?.error || 'Falha ao chamar o EchoTok Hub.'));
        resolve(response.data);
      },
    ));
  }

  function openDrawer(title, content) {
    document.querySelector('.echotok-drawer-backdrop')?.remove();
    document.querySelector('.echotok-drawer')?.remove();
    const backdrop = document.createElement('div');
    backdrop.className = 'echotok-drawer-backdrop';
    const drawer = document.createElement('aside');
    drawer.className = 'echotok-drawer';
    drawer.innerHTML = `<header><h3>${escapeHtml(title)}</h3><button class="close" aria-label="Fechar">&times;</button></header><div class="body">${content}</div>`;
    document.documentElement.append(backdrop, drawer);
    requestAnimationFrame(() => drawer.classList.add('open'));
    const close = () => { drawer.classList.remove('open'); backdrop.remove(); setTimeout(() => drawer.remove(), 250); };
    backdrop.addEventListener('click', close);
    drawer.querySelector('.close').addEventListener('click', close);
    return drawer;
  }

  function sourcingDrawer(title, price, productUrl, imageUrl = '') {
    const drawer = openDrawer('EchoTok · ' + title, `
      <p style="color:#8E9BAE;margin:0 0 12px">Preço de venda lido da página. Busque ofertas nacionais e cotação AIsa antes de simular; sem cotação, o custo será estimado.</p>
      <h4 class="sec-title">1. Produto</h4>
      <div class="field"><label>Preço de venda (R$)</label><input id="echo-price" type="number" min="0" step="0.01" value="${price || ''}"></div>
      <h4 class="sec-title">2. Cotações de compra</h4>
      <button class="btn" id="echo-quote">Buscar ofertas nacionais + cotação AIsa</button>
      <div id="echo-quotes" style="margin:8px 0;max-height:220px;overflow-y:auto;padding-right:4px"></div>
      <div id="echo-quote-status" style="display:none;color:#25F4EE;margin:6px 0"></div>
      <div class="field"><label>Menor preço nacional (R$)</label><input id="echo-national" type="number" min="0" step="0.01" placeholder="Selecione uma oferta ou informe"></div>
      <div class="field"><label>Menor preço fornecedor 1688 (CNY)</label><input id="echo-import" type="number" min="0" step="0.01" placeholder="Selecione uma cotação ou informe"></div>
      <h4 class="sec-title">3. Parâmetros</h4>
      <div class="field"><label>Canal</label><select id="echo-channel"><option value="mercadolivre">Mercado Livre</option><option value="amazon">Amazon</option><option value="tiktok">TikTok Shop</option><option value="shopee">Shopee</option></select></div>
      <div class="field"><label>MOQ</label><input id="echo-moq" type="number" min="1" value="50"></div>
      <button class="btn" id="echo-calc">Simular importação</button>
      <div id="echo-result" class="result" style="display:none"></div>
      <p style="margin-top:14px"><a target="_blank" rel="noopener" href="${escapeHtml(productUrl)}" style="color:#25F4EE">Abrir produto de origem</a></p>`);
    drawer.querySelector('#echo-quote').addEventListener('click', async (event) => {
      const button = event.currentTarget;
      const output = drawer.querySelector('#echo-quotes');
      button.disabled = true;
      button.textContent = 'Consultando AIsa...';
      output.textContent = '';
      try {
        const result = await api('/sourcing/aisa-quote', 'POST', { image_url: imageUrl, title });
        const national = result.national || [];
        const imported = result.import || [];
        const errorLabels = { national_api: 'Mercado Livre', national: 'Mercado Livre', aisa_1688: 'AIsa / 1688' };
        const errorMarkup = Object.entries(result.errors || {}).map(([source, error]) => `<p style="color:#e7a35b"><strong>${escapeHtml(errorLabels[source] || source)}:</strong> ${escapeHtml(error)}</p>`).join('');
        if (!national.length && !imported.length) {
          output.innerHTML = errorMarkup || 'Nenhuma oferta retornada.';
          return;
        }
        const section = (label, items, currency, indexOffset) => `<p style="color:#25F4EE;margin:12px 0 4px"><strong>${label}</strong></p>${items.map((quote, index) => `<div class="result" style="margin-top:6px"><strong>${escapeHtml(quote.name || quote.title)}</strong>${index === 0 ? ' <span class="badge" style="background:#25F4EE;color:#000">MENOR PREÇO</span>' : ''}<br>${escapeHtml(quote.price)} ${currency}${quote.moq ? ` · MOQ ${escapeHtml(quote.moq)}` : ''}${quote.seller ? ` · ${escapeHtml(quote.seller)}` : ''}<br>${quote.url || quote.product_url ? `<a href="${escapeHtml(quote.url || quote.product_url)}" target="_blank" rel="noopener" style="color:#25F4EE">Abrir anúncio</a>` : ''} <button class="btn" data-kind="${currency === 'BRL' ? 'national' : 'import'}" data-index="${index}" style="margin-top:6px">Usar este preço</button></div>`).join('')}`;
        output.innerHTML = `${section('Ofertas nacionais · Mercado Livre (ordenadas por preço)', national, 'BRL', 0)}${section('Fornecedores de importação · AIsa / 1688', imported, 'CNY', national.length)}${errorMarkup}`;
        const status = drawer.querySelector('#echo-quote-status');
        if (national[0]) drawer.querySelector('#echo-national').value = national[0].price;
        if (imported[0]) {
          drawer.querySelector('#echo-import').value = imported[0].price;
          drawer.querySelector('#echo-moq').value = imported[0].moq || 50;
        }
        if (status) {
          status.style.display = 'block';
          status.textContent = `Menores preços preenchidos: nacional ${national[0] ? 'R$ ' + national[0].price : 'sem oferta'} · 1688 ${imported[0] ? imported[0].price + ' CNY' : 'sem cotação'}.`;
        }
        output.querySelectorAll('[data-kind]').forEach((useButton) => useButton.addEventListener('click', () => {
          const quotes = useButton.dataset.kind === 'national' ? national : imported;
          const quote = quotes[Number(useButton.dataset.index)];
          if (useButton.dataset.kind === 'national') drawer.querySelector('#echo-national').value = quote.price;
          else {
            drawer.querySelector('#echo-import').value = quote.price;
            drawer.querySelector('#echo-moq').value = quote.moq || 50;
          }
          const status = drawer.querySelector('#echo-quote-status'); if (status) { status.textContent = 'Preço selecionado para a simulação.'; status.style.display = 'block'; }
        }));
      } catch (error) {
        output.textContent = `Cotação AIsa indisponível: ${error.message}`;
      } finally {
        button.disabled = false;
        button.textContent = 'Buscar ofertas nacionais + cotação AIsa';
      }
    });
    drawer.querySelector('#echo-calc').addEventListener('click', async (event) => {
      const button = event.currentTarget;
      const output = drawer.querySelector('#echo-result');
      button.disabled = true;
      button.textContent = 'Calculando...';
      try {
        const data = await api('/sourcing/analyze-margin', 'POST', {
          selling_price: Number(drawer.querySelector('#echo-price').value),
          national_cost: Number(drawer.querySelector('#echo-national').value) || null,
          import_cost_cny: Number(drawer.querySelector('#echo-import').value) || null,
          channel: drawer.querySelector('#echo-channel').value,
          moq: Number(drawer.querySelector('#echo-moq').value) || 50,
        });
        const brl = (value) => `R$ ${Number(value || 0).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
        const row = (label, value) => `<div style="display:flex;justify-content:space-between;gap:8px;padding:3px 0"><span style="color:#8E9BAE">${label}</span><span>${value}</span></div>`;
        output.style.display = 'block';
        output.innerHTML = `
          <strong style="font-size:14px">${escapeHtml(data.verdict?.badge || data.verdict?.choice || 'Análise concluída')}</strong>
          <p style="margin:6px 0 10px">${escapeHtml(data.verdict?.recommendation || '')}</p>
          <div class="badge" style="background:#25F4EE;color:#000">Nacional</div>
          ${row('Custo total/un', brl(data.national?.total_cost))}
          ${row('Lucro/un', brl(data.national?.net_profit))}
          ${row('Margem', (data.national?.margin_pct || 0) + '%')}
          <div class="badge" style="background:#FF9900;color:#000;margin-top:8px">Importação 1688</div>
          ${row('Custo desembarcado/un', brl(data.import?.landed_cost))}
          ${row('Lucro/un', brl(data.import?.net_profit))}
          ${row('Margem', (data.import?.margin_pct || 0) + '%')}
          ${row('Capital mínimo do lote', brl(data.import?.min_capital_required))}
          <details style="margin-top:8px"><summary style="cursor:pointer;color:#8E9BAE">Detalhes técnicos</summary><pre style="white-space:pre-wrap;font:11px inherit;color:#8E9BAE">${escapeHtml(JSON.stringify(data, null, 2))}</pre></details>`;
      } catch (error) {
        output.style.display = 'block';
        output.textContent = error.message;
      } finally {
        button.disabled = false;
        button.textContent = 'Simular importação';
      }
    });
  }

  function button(label, onClick) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'echotok-btn';
    b.textContent = label;
    b.addEventListener('click', onClick);
    return b;
  }

  window.EchoTokExtension = { api, button, escapeHtml, openDrawer, parseBRL, sourcingDrawer };
})();
