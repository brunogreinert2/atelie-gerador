/* Ateliê — o conforto, comum aos sítios da família. Sem este arquivo o site
   continua inteiro: texto, links e botões funcionam; somem só A−/A+, Ξ e o
   painel de aparência (e Φ volta a ser um link para o mapa no rodapé).

   As escolhas de leitura são as do Pedra Angular — mesmos nomes, mesmos
   valores (app-leitura/src/components/ThemeDialog.tsx). Os valores moram no
   base.css, por atributo no <html>; aqui só se troca o atributo. */
(function () {
  'use strict';
  var raiz = document.documentElement;
  raiz.classList.add('js');

  var GUARDA = 'atelie:';
  function ler(k) { try { return localStorage.getItem(GUARDA + k); } catch (e) { return null; } }
  function gravar(k, v) { try { localStorage.setItem(GUARDA + k, v); } catch (e) {} }
  function esquecer(k) { try { localStorage.removeItem(GUARDA + k); } catch (e) {} }

  /* ---- os grupos de escolha: tema, fonte, peso, espaço, entrelinha ----
     Cada um é um atributo no <html>. O PADRÃO vem escrito no próprio <html>
     pelo gerar.py (data-<grupo>-padrao), porque é decisão de cada sítio.

     GRAVA SÓ NA ESCOLHA. Aplicar o padrão ao abrir não é escolher: se o
     padrão fosse gravado na primeira visita, um padrão novo nunca alcançaria
     quem já abriu o site uma vez. (O Pedra Angular pagou por isso com o peso
     da letra, em outubro de 2026.) */
  var GRUPOS = {
    tema: 'data-theme',
    fonte: 'data-fonte',
    peso: 'data-peso',
    espaco: 'data-espaco',
    entrelinha: 'data-entrelinha'
  };
  function padrao(grupo) {
    return raiz.getAttribute('data-' + grupo + '-padrao') || '';
  }
  function marcar(grupo, valor) {
    document.querySelectorAll('[data-escolha-' + grupo + ']').forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-escolha-' + grupo) === valor));
    });
  }

  /* O peso é contorno em pixels FÍSICOS do aparelho: 0,02 (um fio invisível,
     que só existe para a letra ser desenhada sempre pelo mesmo caminho), 1 ou
     2. Em em, o mesmo traço arredondava ora para 1, ora para 2 pixels, e o
     texto saía em faixas. Ver PESOS no ThemeDialog.tsx. */
  var PIXELS_DO_PESO = { fino: 0.02, medio: 1, grosso: 2 };
  function aplicarPeso() {
    var px = PIXELS_DO_PESO[raiz.getAttribute('data-peso')];
    if (px === undefined) px = PIXELS_DO_PESO.fino;
    raiz.style.setProperty('--traco', (px / (window.devicePixelRatio || 1)) + 'px');
  }
  // Trocar de monitor ou dar zoom muda quantos pixels físicos cabem num ponto.
  window.addEventListener('resize', aplicarPeso);

  function aplicar(grupo, valor) {
    raiz.setAttribute(GRUPOS[grupo], valor);
    if (grupo === 'peso') aplicarPeso();
    marcar(grupo, valor);
  }
  function escolher(grupo, valor) { gravar(grupo, valor); aplicar(grupo, valor); }

  Object.keys(GRUPOS).forEach(function (grupo) {
    // O <head> já aplicou a escolha antes da pintura; aqui só se sincroniza.
    aplicar(grupo, ler(grupo) || padrao(grupo));
    document.querySelectorAll('[data-escolha-' + grupo + ']').forEach(function (b) {
      b.addEventListener('click', function () { escolher(grupo, b.getAttribute('data-escolha-' + grupo)); });
    });
  });

  /* ---- A− e A+: multiplicador sobre a letra do aparelho, nunca px fixo ----
     Os limites são os do Pedra Angular: de 12 a 256 px, sobre a base de 18.
     Só o texto cresce. A barra, o cabeçalho e os painéis ficam do tamanho
     que têm (unidade --u no base.css): a barra não engrossa. */
  var BASE_PX = 18, MIN = 12 / BASE_PX, MAX = 256 / BASE_PX, PASSO = 1.125;
  var escala = parseFloat(ler('escala') || '1');
  if (!isFinite(escala)) escala = 1;
  var aviso = document.getElementById('aviso-corpo');
  function aplicarEscala(v, anunciar) {
    escala = Math.min(MAX, Math.max(MIN, Math.round(v * 1000) / 1000));
    raiz.style.setProperty('--escala', String(escala));
    if (anunciar && aviso) aviso.textContent = 'Letra em ' + Math.round(escala * 100) + ' por cento';
  }
  function escolherEscala(v) { aplicarEscala(v, true); gravar('escala', String(escala)); }
  aplicarEscala(escala, false);
  document.getElementById('btn-menos').addEventListener('click', function () { escolherEscala(escala / PASSO); });
  document.getElementById('btn-mais').addEventListener('click', function () { escolherEscala(escala * PASSO); });

  /* ---- painéis ---- */
  function abrir(d, botao) {
    if (typeof d.showModal === 'function') d.showModal(); else d.setAttribute('open', '');
    if (botao) botao.setAttribute('aria-expanded', 'true');
    d._botao = botao;
  }
  function fechar(d) { if (typeof d.close === 'function') d.close(); else d.removeAttribute('open'); }
  var dlgMapa = document.getElementById('painel-mapa');
  var dlgSumario = document.getElementById('painel-sumario');
  var dlgTema = document.getElementById('painel-tema');
  [dlgMapa, dlgSumario, dlgTema].forEach(function (d) {
    d.addEventListener('close', function () {
      if (d._botao) { d._botao.setAttribute('aria-expanded', 'false'); d._botao.focus(); }
    });
    d.addEventListener('click', function (e) { if (e.target === d) fechar(d); });
    d.querySelector('[data-fechar]').addEventListener('click', function () { fechar(d); });
  });

  /* Φ é um <a href="#mapa"> — sem JS leva ao mapa no rodapé; com JS abre o painel. */
  document.getElementById('btn-phi').addEventListener('click', function (e) { e.preventDefault(); abrir(dlgMapa, this); });
  document.getElementById('btn-tema').addEventListener('click', function () { abrir(dlgTema, this); });

  /* ---- Ξ: o sumário do que está aberto, lido dos h2 da página ---- */
  document.getElementById('btn-xi').addEventListener('click', function () {
    var alvo = document.getElementById('lista-sumario');
    alvo.innerHTML = '';
    var h1 = document.querySelector('main h1');
    var tits = [];
    if (h1) { if (!h1.id) h1.id = 'topo-da-pagina'; tits.push(h1); }
    document.querySelectorAll('main h2[id]').forEach(function (h) { tits.push(h); });
    tits.forEach(function (h) {
      var li = document.createElement('li');
      if (h.tagName === 'H2' && h1) li.className = 'n3';
      var a = document.createElement('a');
      a.href = '#' + h.id;
      a.textContent = h.textContent;
      a.addEventListener('click', function () { fechar(dlgSumario); });
      li.appendChild(a);
      alvo.appendChild(li);
    });
    abrir(dlgSumario, this);
  });

  /* Restaurar ESQUECE as escolhas, em vez de gravar o padrão por cima: quem
     restaurou volta a acompanhar o padrão do sítio, se ele mudar um dia. */
  document.getElementById('btn-restaurar').addEventListener('click', function () {
    Object.keys(GRUPOS).forEach(function (grupo) { esquecer(grupo); aplicar(grupo, padrao(grupo)); });
    esquecer('escala');
    aplicarEscala(1, true);
  });
})();
