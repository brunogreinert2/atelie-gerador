# atelie-gerador

A bancada que constrói os sítios do Ateliê. **Uma ferramenta, vários
canteiros:** hoje o `ateliedeotica`, amanhã o `ateliedelivros`.

Decisões que mandam aqui: `C:\Claude\negocio\PROPOSTA-duas-frentes.md`
(seção 4) e `C:\Claude\NORMAS.md`.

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

## O que a ferramenta garante em todo sítio

Barra Angular Φ · A− · A+ · Ξ na mesma ordem; nove temas lidos do
app-leitura; A−/A+ como multiplicador sobre a letra do aparelho; texto todo
no `<body>` e site inteiro sem JavaScript; fontes locais (LEI 3); contraste
medido na geração, inclusive sob protanopia, deuteranopia e tritanopia;
`CNAME`, `robots.txt`, `sitemap.xml` e dados estruturados.

O `ESPEC` no topo do `gerar.py` espelha o `casca/base.css` — é o que a página
`/acessibilidade` afirma. Mudou um, muda o outro: ela não pode mentir.
