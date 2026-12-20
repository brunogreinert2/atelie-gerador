# atelie-gerador

A bancada que constrói os sítios do Ateliê. **Uma ferramenta, vários
canteiros:** hoje o `ateliedeotica`, amanhã o `ateliedelivros`.

Decisões que mandam aqui: `C:\Claude\negocio\PROPOSTA-duas-frentes.md`
(seção 4) e `C:\Claude\portico\NORMAS.md`.

Ferramentas do ecossistema: `C:\Claude\portico\ECOSSISTEMA.md`. Antes de
escrever script novo, ver ali qual ferramenta já faz a tarefa (seção 2.2).

## Uso

```
python C:/Claude/atelie-gerador/gerar.py --sitio C:/Claude/ateliedeotica
python C:/Claude/atelie-gerador/gerar.py --sitio . --publicar
```

`--publicar` recusa gerar enquanto houver campo vazio no `negocio.toml` do
sítio. É o que roda no GitHub Actions de cada site.
`--app-leitura <caminho>` diz onde está o Pedra Angular (padrão: a pasta
irmã) — de lá vêm os nove temas e as fontes, lidos, nunca redigitados.

## A regra que não se rediscute

**A ferramenta não sabe de que sítio se trata.** Não existe `if livros:` aqui
dentro. Se um sítio precisa de algo que o outro não tem, isso mora no sítio:

| Mora na ferramenta | Mora no sítio |
| --- | --- |
| `gerar.py` | `conteudo/*.md` — as páginas |
| `casca/base.css` — a aparência comum | `negocio.toml` — dados + `[marca]` |
| `casca/casca.js` — tema, A−/A+, Φ, Ξ | `pecas/*.html` — blocos próprios |
| a medição de contraste | `pecas/icone.svg` — o ícone da aba |
| a Barra Angular (LEI 8) | `pecas/marca.svg` — o desenho ao lado do nome |
| | `imagens/` — fotos e figuras, copiadas como estão |
| | `casca/local.css` e `casca/local.js` — só dele |

Se você for escrever uma exceção aqui, pare: o lugar dela é `pecas/` ou
`casca/local.*` do sítio.

## O contrato de um sítio

**`negocio.toml`** — campos do negócio (nome, dominio, cidade, uf, whatsapp,
whatsapp_legivel, email, endereco, cep, horarios, instagram, mensagem_*) e a
tabela `[marca]`:

```toml
[marca]
palavra_destaque = "Ateliê"      # sai em itálico, na cor de destaque
palavra_resto    = "de Ótica"
tagline          = ["primeira linha do rodapé", "segunda linha"]
cta_rotulo       = "Agendar"      # botão do cabeçalho; vazio = sem botão
cta_destino      = "whatsapp:agendar"
schema_tipo      = "Optician"     # schema.org: Optician, BookStore, …
schema_descricao = "…"
schema_horario   = ["Mo-Fr 09:00-11:45", "Mo-Fr 13:30-18:00"]
tema_padrao      = "sepia"        # com que tema o sítio abre (ver abaixo)
imagem_social    = "imagens/cartao.png"   # 1200×630, para link colado no WhatsApp
```

Fora da tabela, dois campos opcionais: `mapa_link` (o link do próprio perfil
no Google Maps; sem ele o `{{mapa}}` vira uma busca pelo endereço) e qualquer
campo novo que o sítio quiser usar como `{{campo}}` (ex.: `credencial`,
`avaliacoes_total`).

Campo vazio é **pendência**: o site sai com "[a preencher]" em destaque e o
`--publicar` falha.

**`conteudo/*.md`** — front matter: `titulo`, `rota`, `menu` (obrigatórios),
`descricao`, `titulo_aba`, `ordem`, `nav: nao` (fica fora da barra de
navegação), `oculta: sim` (fora de menu, mapa e sitemap — é o caso da 404),
`mensagem:` (frase própria do WhatsApp daquela página — é assim que se mede
qual página converte, sem rastreador nenhum), `largura: leitura` (página de
texto corrido: uma coluna só, centrada, na medida da leitura).

Markdown além do básico: `::: classe` … `:::` abre e fecha div;
`[rótulo](/rota){.botao}` ou `{.botao-2}`; `[…](whatsapp:agendar)`;
`{{campo}}` lê do `negocio.toml`; `{{nome_da_peca}}` insere
`pecas/nome-da-peca.html`; `{{tabela_contraste}}` é gerado na hora;
`## Título {#ancora}` fixa o id; uma linha só com
`![texto alternativo](/imagens/arquivo.jpg "legenda")` vira `<figure>`.
As peças aceitam os mesmos `{{campo}}` do `.md`, mais `{{raiz}}` (o caminho
relativo até a raiz, para `<img>` dentro de peça).

Classes prontas no `base.css`, para usar com `:::` —
`faixa-tinta` (seção com o par texto/fundo invertido, sangrando até as
bordas; com `heroi` é a capa, com `fecho` é o encerramento), `prova` +
`prova-item` + `prova-num` (o número que fala pelo negócio), `servicos` +
`servico` (lista numerada com fio), `galeria` + `par` (pares de figuras:
antes e depois), `cartoes`/`cartao`, `fichas`/`ficha`, `passos`, `citacao`,
`chamada`, `nota`, `botoes`, e `formulario` (só aparece com JavaScript).

**Rotas especiais:** `rota: /` vira `index.html`; `rota: /404` vira
`404.html`; o resto vira `<rota>/index.html` (URL limpa).

## Os temas: lidos, nunca supostos

Os nove temas vêm do `styles.css` do app-leitura. Lá, o tema padrão não tem
bloco `[data-theme]`: mora no `:root`. Em outubro de 2026 o padrão de lá
mudou de sépia para claro, e a versão antiga desta ferramenta — que lia "o
`:root` é o sépia" pela posição — teria publicado o sítio com as cores
trocadas, sem aviso. Por isso hoje:

- o tema sem bloco próprio é reconhecido como o do `:root`, seja qual for;
- se não houver **exatamente um** tema sem bloco, a geração **para** com erro
  (cor errada em silêncio é pior que não gerar);
- o padrão do sítio é escolha do sítio (`[marca] tema_padrao`), e viaja no
  `<html data-tema-padrao>` para o `casca.js`.

Conferir sempre o relatório de contraste que o `gerar.py` imprime: se os
números de um tema mudarem de um dia para o outro, foi o app-leitura que
mudou.

## Três unidades, três papéis

O `base.css` mede cada coisa na unidade do papel dela. Não misturar:

| Unidade | O que é | Para quê |
| --- | --- | --- |
| `rem` | a letra do aparelho × o A−/A+ | o TEXTO: tamanho de letra e o que precisa caber um número desenhado nela |
| `--u` | a letra do aparelho, SEM o A+ | a MOLDURA: barra, cabeçalho, painéis |
| `--m` | acompanha a letra até o dobro, depois para | o RESPIRO: margem, recuo, vão entre blocos |

**A barra não engrossa** — regra do Pedra Angular (2026-10-11) e do
Historinhas (2026-11-13), trazida para cá em 2026-11-14. Com a letra grande,
a barra tomava o campo de leitura que a pessoa aumentou a letra para ter.
Medido em 375 px de largura, com a letra em 18, 36, 74 e 256 px: a barra tem
61 px nas quatro, e nenhuma página rola de lado.

**Uma barra só** (2026-11-14, pedido do Bruno): a Barra Angular e o
cabeçalho viraram uma linha — Φ · marca · caminho · A− A+ Tema · ação · Ξ.
Φ e Ξ ficam nas pontas (LEI 8); o que é do sítio mora entre eles. O que não
cabe sai em ordem, nunca quebrando linha: abaixo de 86rem o caminho (fica no
Φ); abaixo de 58rem o nome (fica o desenho) e a ação; abaixo de 22rem o
desenho.

As medidas são as do `.reader-header` do app-leitura, em `--u`: barra
4,875 (celular 4,5), A−/A+/Tema 3,375 × 4 com borda na cor do texto, Φ e Ξ
sem moldura em 2,375. A fila da barra ocupa a tela inteira — antes tinha
`max-width` em `rem` e Φ e Ξ andavam com o A+. Conferido com a letra a 1× e
4×, em 320, 375, 920, 930, 1440 px: barra idêntica nas duas escalas.

Em tela larga a barra CRESCE com a tela (nunca com o A+): `--k` no
`:root` multiplica o `--u` da `.barra` — 1,2 a partir de 104rem, 1,35 a partir de 118rem. No
monitor de 1920 a medida do celular ficava tímida. Conferido em 1370, 1380,
1660 e 1920 px.

**As listas do Φ e do Ξ são texto, não moldura:** seguem o A+ (`1.05rem`, um
pouco acima do corpo), e o painel alarga com a letra até a largura da tela. Antes
mediam em `--u` e ficavam menores que a barra, sem zoom. O topo do painel
continua moldura; a Aparência inteira também, de propósito — é ela que muda
a letra, e precisa continuar alcançável com a letra em 256 px.
O `--k` NÃO vale nos painéis: depende da largura em px CSS, e o zoom do
navegador encolhe essa largura — o fator caía e anulava o zoom (Bruno,
2026-11-14: "não obedecem nem pinça nem A+").

O que sustenta o "nenhuma página rola de lado": `overflow-wrap:anywhere` no
texto; filho de grade e de fila com `min-width:0`; título com teto pela
largura da tela (`min(…, max(1.15rem, 13vw))`); e, na lista de serviços e nos
passos, uma consulta de CONTÊINER em `rem` — que, ao contrário da consulta de
mídia, enxerga a letra escolhida — sobe o número para cima do texto quando a
letra é grande. Peça nova de sítio deve seguir a mesma tabela: se medir
margem em `rem`, a letra de 256 px vira 900 px de vazio.

## As escolhas de leitura — iguais às do Pedra Angular

O painel **Aparência** tem os cinco grupos do `ThemeDialog.tsx` do
app-leitura, na mesma ordem, com os mesmos nomes, valores e explicações:

| Grupo | Opções | Onde mora o valor |
| --- | --- | --- |
| Cores | os nove temas, na ordem do app (contraste máximo primeiro) | lidos do `styles.css` |
| Fonte de leitura | Atkinson · Serifada (Cardo) · OpenDyslexic | `[data-fonte]` no `base.css` |
| Peso da letra | Fina 0,02 · Média 1 · Grossa 2 (pixels FÍSICOS) | `casca.js` divide pelo `devicePixelRatio` |
| Espaço entre letras | 0 · 0,06em · 0,12em (palavra: o triplo) | `[data-espaco]` |
| Espaço entre linhas | 1,2 · 1,4 · 1,7 · 2,2 | `[data-entrelinha]` |

Mais o A−/A+: de 12 a 256 px, passo 1,125, sobre a base de 18.

Cada escolha é um atributo no `<html>`; o padrão de cada grupo vem escrito lá
pelo `gerar.py` (`data-<grupo>-padrao`). As escolhas valem para `main` e para
o rodapé — nunca para a moldura.

**Grava só na escolha.** Abrir o sítio não grava nada no navegador; "Restaurar
o padrão" APAGA as chaves em vez de gravar o padrão por cima. Assim um padrão
novo alcança quem nunca mexeu — o app-leitura pagou por fazer o contrário com
o peso da letra. Se o app-leitura ganhar uma escolha nova ou mudar um valor,
trazer para cá: é para um leitor reconhecer o painel de um no outro.

## O que a ferramenta garante em todo sítio

Barra Angular Φ · A− · A+ · Ξ na mesma ordem; nove temas lidos do
app-leitura; A−/A+ como multiplicador sobre a letra do aparelho; texto todo
no `<body>` e site inteiro sem JavaScript; fontes locais (LEI 3); contraste
medido na geração, inclusive sob protanopia, deuteranopia e tritanopia;
`CNAME`, `robots.txt`, `sitemap.xml` e dados estruturados.

**CSS e JS levam marca de versão** (`estilo.css?v=<hash>`, idem `casca.js` e
`local.js`): o hash muda quando o conteúdo muda. Sem isso o navegador
juntava HTML novo com CSS/JS antigos do cache — em 2026-11-15 o prisma
ganhou a 7ª cor e ela abria fora de hora, e o toque para repetir "não
funcionava", porque o celular ainda usava o `local.js` de antes.

O `ESPEC` no topo do `gerar.py` espelha o `casca/base.css` — é o que a página
`/acessibilidade` afirma. Mudou um, muda o outro: ela não pode mentir.
