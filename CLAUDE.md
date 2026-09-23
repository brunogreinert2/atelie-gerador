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
| a Barra Angular (LEI 8) | `casca/local.css` — CSS só dele |

Se você for escrever uma exceção aqui, pare: o lugar dela é `pecas/` ou
`casca/local.css` do sítio.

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
```

Campo vazio é **pendência**: o site sai com "[a preencher]" em destaque e o
`--publicar` falha.

**`conteudo/*.md`** — front matter: `titulo`, `rota`, `menu` (obrigatórios),
`descricao`, `titulo_aba`, `ordem`, `nav: nao` (fica fora da barra de
navegação), `oculta: sim` (fora de menu, mapa e sitemap — é o caso da 404),
`mensagem:` (frase própria do WhatsApp daquela página — é assim que se mede
qual página converte, sem rastreador nenhum).

Markdown além do básico: `::: classe` … `:::` abre e fecha div;
`[rótulo](/rota){.botao}` ou `{.botao-2}`; `[…](whatsapp:agendar)`;
`{{campo}}` lê do `negocio.toml`; `{{nome_da_peca}}` insere
`pecas/nome-da-peca.html`; `{{tabela_contraste}}` é gerado na hora;
`## Título {#ancora}` fixa o id.

**Rotas especiais:** `rota: /` vira `index.html`; `rota: /404` vira
`404.html`; o resto vira `<rota>/index.html` (URL limpa).

## O que a ferramenta garante em todo sítio

Barra Angular Φ · A− · A+ · Ξ na mesma ordem; nove temas lidos do
app-leitura; A−/A+ como multiplicador sobre a letra do aparelho; texto todo
no `<body>` e site inteiro sem JavaScript; fontes locais (LEI 3); contraste
medido na geração, inclusive sob protanopia, deuteranopia e tritanopia;
`CNAME`, `robots.txt`, `sitemap.xml` e dados estruturados.

O `ESPEC` no topo do `gerar.py` espelha o `casca/base.css` — é o que a página
`/acessibilidade` afirma. Mudou um, muda o outro: ela não pode mentir.
