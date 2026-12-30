#!/usr/bin/env python3
"""gerar.py — a bancada que constrói os sítios do Ateliê.

    python <caminho>/gerar.py --sitio C:/Claude/ateliedeotica
    python <caminho>/gerar.py                 # --sitio é a pasta atual
    python <caminho>/gerar.py --publicar      # FALHA se houver pendência

UMA ferramenta, VÁRIOS canteiros. Esta pasta não sabe nada de ótica nem de
livros: tudo o que é de um sítio mora no sítio.

O sítio entrega:
  conteudo/*.md      uma página por arquivo (front matter + Markdown)
  negocio.toml       dados do negócio + a tabela [marca]
  pecas/*.html       blocos próprios, chamados por {{nome_da_peca}} no .md
  pecas/icone.svg    o ícone da aba (opcional)
  pecas/marca.svg    o desenho da marca, ao lado do nome (opcional)
  imagens/           fotos e figuras, copiadas como estão (opcional)
  casca/local.css    CSS só daquele sítio (opcional)
  casca/local.js     JavaScript só daquele sítio (opcional)

A ferramenta entrega:
  casca/base.css     a aparência comum
  casca/casca.js     o conforto comum (tema, A−/A+, Φ, Ξ)
  e lê os nove temas e as fontes do app-leitura, que é a referência.

O site/ do sítio é DERIVADO. Nunca editar à mão.
Sem dependência: biblioteca padrão do Python 3.11+.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import sys
import tomllib
from datetime import date
from pathlib import Path
from urllib.parse import quote

FERRAMENTA = Path(__file__).resolve().parent
CASCA = FERRAMENTA / "casca"
APP_LEITURA = FERRAMENTA.parent / "app-leitura"

# Definidos em main(), a partir de --sitio.
SITIO = CONTEUDO = PECAS = SAIDA = LOCAL_CSS = LOCAL_JS = IMAGENS = Path()
MARCA_SVG = ""   # pecas/marca.svg do sítio, inline ao lado do nome
# O <html> nasce com os padrões escritos: é deles que o casca.js parte.
ATRIBUTOS_LEITURA = ""
TEMA_PADRAO = ""  # o tema com que o sítio abre; decidido em main()
STYLES = APP_LEITURA / "src" / "styles.css"
FONTES_ORIGEM = APP_LEITURA / "public" / "fonts"

# Prefixo do localStorage. É da FAMÍLIA, não de um sítio: quem já mexeu no
# tema num ateliê reconhece o mesmo comportamento no outro.
GUARDA = "atelie"

# Espelha o que casca/base.css declara. Se mudar lá, muda aqui — é o que a
# página /acessibilidade afirma, e ela não pode mentir.
ESPEC = {
    "corpo_base": "18 pixels (112,5% da letra do aparelho)",
    "entrelinha": "1,7",
    "medida": "cerca de 70 caracteres",
}


# --------------------------------------------------------------------------
# Os nove temas — lidos, nunca redigitados (mesmo método do Pórtico)
# --------------------------------------------------------------------------

# A lista e a ORDEM são as do app-leitura (ThemeDialog.tsx): primeiro os pares
# clássicos de baixa visão, depois os de conforto, por último o decorativo.
# Quem precisa de contraste pega os primeiros, sem ler rótulo nenhum.
# QUAL deles é o padrão não mora aqui: no app-leitura é o que está em :root;
# em cada sítio é o que o sítio escolher em [marca] tema_padrao.
TEMAS = [
    ("claro", "Preto sobre branco", None),
    ("escuro", "Branco sobre preto", None),
    ("amarelo", "Amarelo sobre preto", None),
    ("verde", "Verde sobre preto", None),
    ("amarelo-azul", "Amarelo sobre azul", None),
    ("sepia", "Sépia", None),
    ("azul-noite", "Azul-noite", None),
    ("azul-petroleo", "Azul-petróleo", None),
    ("pergaminho", "Pergaminho", None),
]

# As escolhas de leitura — as mesmas do Pedra Angular, com os mesmos nomes,
# os mesmos valores e as mesmas explicações (app-leitura/src/lib/i18n.ts).
# Os VALORES moram no casca/base.css ([data-entrelinha=…] etc.) e no
# casca/casca.js (o peso, que depende da tela); aqui só os rótulos.
# Quem lê num sítio do Ateliê reconhece o painel do app, e vice-versa.
FONTES_LEITURA = [
    ("atkinson", "Atkinson Hyperlegible", "Traço uniforme e letras bem diferentes entre si. "
     "Ajuda quando as letras parecem colar ou embaralhar.", "'Atkinson Hyperlegible'"),
    ("cardo", "Serifada", "Desenho clássico de livro, com traço fino e grosso.", "'Cardo'"),
    ("opendyslexic", "OpenDyslexic", "Base das letras mais pesada, contra a troca de b/d e p/q.",
     "'OpenDyslexic'"),
]
FONTE_PADRAO = "atkinson"
PESOS = [
    ("fino", "Fina", "O traço da letra como ela foi desenhada."),
    ("medio", "Média", "Um pouco mais de tinta, para quem acha a Fina leve."),
    ("grosso", "Grossa", "Devolve o traço fino que some quando a vista borra."),
]
ESPACOS = [
    ("normal", "Normal", "Como a fonte foi desenhada."),
    ("amplo", "Amplo", "Descola as letras umas das outras."),
    ("muito-amplo", "Muito amplo", "Para quando cada letra invade a vizinha."),
]
ENTRELINHAS = [
    ("minima", "Mínima", "Mais texto por tela. Para quem lê de perto, com letra pequena."),
    ("compacta", "Compacta", "Um pouco mais junto que o padrão."),
    ("normal", "Normal", "O padrão."),
    ("ampla", "Ampla", "Separa bem, quando uma linha parece cair sobre a outra."),
]
# grupo → (atributo no <html>, valor padrão)
PADROES_LEITURA = {"fonte": FONTE_PADRAO, "peso": "fino", "espaco": "normal", "entrelinha": "normal"}

TOKEN = re.compile(
    r"^\s*(--color-[\w-]+|--hl-[\w-]+|--shadow-color|--ui-foco|color-scheme)\s*:\s*([^;]+);"
)


def extrair_bloco(css: str, seletor: str) -> str:
    idx = css.find(seletor)
    if idx == -1:
        return ""
    ini = css.find("{", idx)
    return css[ini + 1:css.find("}", ini)]


def tokens(bloco: str) -> dict[str, str]:
    saida = {}
    for linha in bloco.split("\n"):
        m = TOKEN.match(linha)
        if m:
            saida[m.group(1)] = m.group(2).strip()
    return saida


def ler_temas() -> dict[str, dict[str, str]]:
    """Lê os temas do styles.css do app-leitura, sem supor qual é o padrão.

    Lá, o tema padrão não tem bloco [data-theme]: mora no :root. Já foi o
    sépia, virou o claro em outubro de 2026 — e ler "o :root é o sépia" pela
    posição teria publicado o sítio com as cores trocadas. Então a regra é
    medida, não suposta: o tema SEM bloco próprio é o que está no :root. Se
    não houver exatamente um, a geração para.
    """
    if not STYLES.exists():
        sys.exit(f"ERRO: não achei {STYLES} — os temas vêm de lá.")
    css = STYLES.read_text(encoding="utf-8")
    raiz = tokens(extrair_bloco(css, ":root {"))
    if "--color-bg" not in raiz:
        sys.exit("ERRO: o :root do styles.css não tem --color-bg; o formato mudou.")
    temas, sem_bloco = {}, []
    for chave, _, _ in TEMAS:
        t = tokens(extrair_bloco(css, f"[data-theme='{chave}'] {{"))
        if t:
            temas[chave] = {**raiz, **t}
        else:
            sem_bloco.append(chave)
    if len(sem_bloco) != 1:
        sys.exit("ERRO: esperava exatamente um tema sem bloco [data-theme] no styles.css "
                 f"(o padrão do app, que mora no :root); achei {sem_bloco or 'nenhum'}. "
                 "A lista TEMAS ou o styles.css mudou — conferir antes de gerar.")
    temas[sem_bloco[0]] = raiz
    temas["_padrao_do_app"] = sem_bloco[0]
    temas["_manchas"] = extrair_bloco(css, "[data-theme='pergaminho'] body {")
    return temas


def css_dos_temas(temas, padrao: str) -> str:
    def decl(d):
        return "\n".join(f"  {k}: {v};" for k, v in d.items())
    partes = ["/* Os nove temas, lidos de app-leitura/src/styles.css pelo gerar.py. Não editar aqui. */",
              f"/* Padrão deste sítio: {padrao} */\n:root {{\n" + decl(temas[padrao]) + "\n}"]
    for chave, _, _ in TEMAS:
        partes.append(f"[data-theme='{chave}'] {{\n" + decl(temas[chave]) + "\n}")
    if temas["_manchas"].strip():
        partes.append("[data-theme='pergaminho'] body {" + temas["_manchas"] + "}")
    return "\n\n".join(partes)


# --------------------------------------------------------------------------
# Contraste — medido na geração, publicado em /acessibilidade
# --------------------------------------------------------------------------

def hex_rgb(valor: str):
    v = valor.strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{3}|[0-9a-fA-F]{6}", v):
        return None
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    return tuple(int(v[i:i + 2], 16) / 255 for i in (0, 2, 4))


def linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def srgb(c):
    c = min(1.0, max(0.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


# Machado, Oliveira & Fernandes (2009), severidade 1,0, em RGB linear.
SIMULACOES = {
    "protanopia": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deuteranopia": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "tritanopia": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}


def simular(rgb, matriz):
    lin = [linear(c) for c in rgb]
    return tuple(srgb(sum(m * c for m, c in zip(linha, lin))) for linha in matriz)


def luminancia(rgb):
    r, g, b = (linear(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def razao(a, b):
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def pior_razao(frente: str, fundos: list[str]):
    """Menor razão entre a cor e cada fundo, na visão típica e nas três simulações."""
    f = hex_rgb(frente)
    fs = [hex_rgb(x) for x in fundos]
    if f is None or any(x is None for x in fs):
        return None
    valores = []
    for fundo in fs:
        valores.append(razao(f, fundo))
        for m in SIMULACOES.values():
            valores.append(razao(simular(f, m), simular(fundo, m)))
    return min(valores)


PARES = [
    # rótulo, token de frente, fundos onde aparece, meta
    ("Texto", "--color-text", ["--color-bg", "--color-surface"], 7.0),
    ("Destaque", "--color-accent", ["--color-bg", "--color-surface"], 7.0),
    ("Contorno", "--color-borda-ui", ["--color-bg", "--color-surface"], 3.0),
]


def medir_temas(temas):
    linhas = []
    for chave, nome, _ in TEMAS:
        t = temas.get(chave)
        if not t:
            continue
        medidas = []
        for rotulo, frente, fundos, meta in PARES:
            r = pior_razao(t.get(frente, ""), [t.get(f, "") for f in fundos])
            medidas.append((rotulo, r, meta))
        linhas.append((chave, nome, medidas))
    return linhas


def fmt_razao(r):
    return "—" if r is None else f"{r:.1f}:1".replace(".", ",")


def tabela_contraste(medicoes) -> str:
    cab = "".join(f"<th scope=\"col\">{p[0]} <span class=\"opcao-dica\">meta {fmt_razao(p[3])}</span></th>" for p in PARES)
    corpo = []
    for chave, nome, medidas in medicoes:
        celulas = []
        for _, r, meta in medidas:
            ok = r is not None and r >= meta
            selo = "atinge" if ok else '<span class="selo-abaixo">abaixo</span>'
            celulas.append(f'<td class="num">{fmt_razao(r)} · {selo}</td>')
        corpo.append(
            f'<tr><th scope="row"><span class="amostra-tema" data-theme="{chave}" aria-hidden="true">'
            f'A<b>a</b></span>{html.escape(nome)}</th>{"".join(celulas)}</tr>'
        )
    return (
        '<div class="rolagem-tabela"><table>'
        '<caption class="chapeu" style="text-align:left;padding:.8rem .8rem 0">'
        'Pior contraste de cada par, na visão típica e sob as três simulações</caption>'
        f'<thead><tr><th scope="col">Tema</th>{cab}</tr></thead>'
        f'<tbody>{"".join(corpo)}</tbody></table></div>'
    )


# --------------------------------------------------------------------------
# Fontes — LEI 3: nenhuma vem da rede
# --------------------------------------------------------------------------

FONTES = [
    ("Atkinson Hyperlegible", "normal", 400, "atkinson-hyperlegible-400.woff2"),
    ("Atkinson Hyperlegible", "italic", 400, "atkinson-hyperlegible-400i.woff2"),
    ("Atkinson Hyperlegible", "normal", 700, "atkinson-hyperlegible-700.woff2"),
    ("Atkinson Hyperlegible", "italic", 700, "atkinson-hyperlegible-700i.woff2"),
    ("Cardo", "normal", 400, "cardo-regular.woff2"),
    ("Cardo", "italic", 400, "cardo-italic.woff2"),
    ("Cardo", "normal", 700, "cardo-bold.woff2"),
    ("OpenDyslexic", "normal", 400, "opendyslexic-400.woff"),
    ("OpenDyslexic", "normal", 700, "opendyslexic-700.woff"),
    ("OpenDyslexic", "italic", 400, "opendyslexic-400i.woff"),
    ("Marca Angular", "normal", 400, "marca-angular.woff2"),
]
LICENCAS = ["Atkinson-OFL.txt", "Cardo-OFL.txt", "OpenDyslexic-OFL.txt", "MarcaAngular-GFSDidot-OFL.txt"]


def css_das_fontes() -> str:
    regras = []
    for familia, estilo, peso, arquivo in FONTES:
        formato = "woff2" if arquivo.endswith(".woff2") else "woff"
        exibicao = "block" if familia == "Marca Angular" else "swap"
        regras.append(
            f"@font-face{{font-family:'{familia}';font-style:{estilo};font-weight:{peso};"
            f"font-display:{exibicao};src:url('fontes/{arquivo}') format('{formato}')}}"
        )
    return "\n".join(regras)


def copiar_fontes(destino: Path):
    destino.mkdir(parents=True, exist_ok=True)
    for _, _, _, arquivo in FONTES:
        origem = FONTES_ORIGEM / arquivo
        if origem.exists():
            shutil.copy2(origem, destino / arquivo)
        else:
            print(f"AVISO: fonte ausente: {arquivo}", file=sys.stderr)
    for lic in LICENCAS:
        if (FONTES_ORIGEM / lic).exists():
            shutil.copy2(FONTES_ORIGEM / lic, destino / lic)


# --------------------------------------------------------------------------
# Páginas: front matter + Markdown
# --------------------------------------------------------------------------

def ler_pagina(caminho: Path) -> dict:
    return interpretar_pagina(caminho.read_text(encoding="utf-8"), caminho.name)


def interpretar_pagina(texto: str, nome: str) -> dict:
    meta = {}
    if texto.startswith("---"):
        fim = texto.find("\n---", 3)
        for linha in texto[3:fim].strip().splitlines():
            if ":" in linha:
                k, v = linha.split(":", 1)
                meta[k.strip()] = v.strip()
        texto = texto[fim + 4:]
    meta["corpo_md"] = texto
    meta["arquivo"] = nome
    meta["ordem"] = int(meta.get("ordem", 99))
    return meta


def caminho_de_saida(rota: str) -> Path:
    if rota == "/":
        return SAIDA / "index.html"
    if rota == "/404":   # o servidor procura este arquivo, não uma pasta
        return SAIDA / "404.html"
    return SAIDA / rota.strip("/") / "index.html"


def prefixo(rota: str) -> str:
    """Caminho relativo da página até a raiz do site."""
    if rota == "/404":
        return "/"
    profundidade = 0 if rota == "/" else rota.strip("/").count("/") + 1
    return "../" * profundidade or "./"


def slug(texto: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", texto)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def rua(endereco: str) -> str:
    """Só a rua e o número: o bairro atrapalha busca de mapa e campo de endereço."""
    return re.split(r"\s+[—–-]\s+", endereco)[0].strip()


class Contexto:
    def __init__(self, negocio, pagina, blocos, pendencias):
        self.negocio = negocio
        self.pagina = pagina
        self.pre = prefixo(pagina["rota"])
        self.blocos = blocos
        self.pendencias = pendencias
        self.ids = set()

    def pendente(self, campo):
        self.pendencias.setdefault(campo, set()).add(self.pagina["arquivo"])
        return f'<mark class="pendente">[a preencher: {html.escape(campo)}]</mark>'

    def campo(self, nome):
        if nome == "raiz":   # caminho relativo até a raiz, para peças com <img>
            return self.pre
        if nome == "mapa" and self.negocio.get("mapa_link"):
            return (f'<a href="{html.escape(self.negocio["mapa_link"])}" rel="noopener">'
                    "Abrir no mapa</a>")
        if nome == "mapa":
            end = self.negocio.get("endereco", "")
            if not end:
                return ""
            q = quote(f"{rua(end)}, {self.negocio['cidade']} - {self.negocio['uf']}, "
                      f"{self.negocio.get('cep', '')}".strip(", "))
            return f'<a href="https://www.google.com/maps/search/?api=1&amp;query={q}">Abrir no mapa</a>'
        if nome == "whatsapp_legivel" and self.negocio.get("whatsapp_legivel"):
            return self.link_whatsapp_simples(self.negocio["whatsapp_legivel"])
        if nome == "instagram" and self.negocio.get("instagram"):
            u = html.escape(self.negocio["instagram"].lstrip("@"))
            return f'<a href="https://www.instagram.com/{u}/" rel="noopener">@{u}</a>'
        if nome == "email" and self.negocio.get("email"):
            e = html.escape(self.negocio["email"])
            return f'<a href="mailto:{e}">{e}</a>'
        valor = self.negocio.get(nome)
        if valor is None:
            valor = ESPEC.get(nome)
        if valor is None:
            print(f"AVISO: {self.pagina['arquivo']}: marcador desconhecido {{{{{nome}}}}}", file=sys.stderr)
            return f"{{{{{html.escape(nome)}}}}}"
        if valor == "":
            return self.pendente(nome)
        return html.escape(str(valor))

    def link_whatsapp_simples(self, rotulo):
        return f'<a href="{self.href_whatsapp("agendar")}">{html.escape(rotulo)}</a>'

    def href_whatsapp(self, chave):
        numero = self.negocio.get("whatsapp", "")
        if not numero:
            self.pendente("whatsapp")
            return f"{self.pre}contato/"
        # A página pode ter a sua própria frase (front matter `mensagem:`).
        # É a única medição do sítio: quem chega já diz de onde veio.
        msg = self.pagina.get("mensagem") or self.negocio.get(f"mensagem_{chave}", chave)
        return f"https://wa.me/{numero}?text={quote(msg)}"

    def href(self, destino):
        if destino.startswith("whatsapp:"):
            return self.href_whatsapp(destino.split(":", 1)[1])
        if destino.startswith("/"):
            caminho, _, ancora = destino.partition("#")
            rel = "" if caminho == "/" else caminho.strip("/") + "/"
            if "." in caminho.rsplit("/", 1)[-1]:   # é arquivo (imagem), não rota
                rel = caminho.strip("/")
            alvo = (self.pre + rel) if rel or self.pre != "./" else "./"
            return alvo + (f"#{ancora}" if ancora else "")
        return destino


ICONE_CONVERSA = (
    '<svg class="icone-conversa" viewBox="0 0 24 24" aria-hidden="true" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 8.6 8.6 0 0 1-3.9-.9L3 20.5l1.5-4.6A8.4 8.4 0 1 1 21 11.5z"/></svg>'
)


def inline(texto: str, ctx: Contexto) -> str:
    codigos = []

    def guardar(m):
        codigos.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codigos) - 1}\x00"

    t = re.sub(r"`([^`]+)`", guardar, texto)
    t = html.escape(t, quote=False).replace("&lt;br&gt;", "<br>")
    t = re.sub(r"\{\{(\w+)\}\}", lambda m: ctx.campo(m.group(1)), t)

    def link(m):
        rotulo, destino, classe = m.group(1), html.unescape(m.group(2)), m.group(3)
        href = html.escape(ctx.href(destino))
        attrs = f' class="{classe}"' if classe else ""
        if destino.startswith("whatsapp:") and classe == "botao":
            rotulo = ICONE_CONVERSA + rotulo
        if href.startswith("http"):
            attrs += ' rel="noopener"'
        return f'<a href="{href}"{attrs}>{rotulo}</a>'

    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)(?:\{\.([\w-]+)\})?", link, t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", t)
    return re.sub(r"\x00(\d+)\x00", lambda m: codigos[int(m.group(1))], t)


ITEM = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")
# ![texto alternativo](/imagens/arquivo.jpg "legenda opcional"), sozinha na linha
FIGURA = re.compile(r'^!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)$')
TITULO = re.compile(r"^(#{1,4})\s+(.*?)(?:\s+\{#([\w-]+)\})?\s*$")


def md_para_html(texto: str, ctx: Contexto) -> str:
    linhas = texto.split("\n")
    saida, i, n = [], 0, len(linhas)

    def comeca_bloco(s):
        return (not s or s.startswith(":::") or s.startswith("#") or s.startswith("<")
                or s.startswith(">") or s.startswith("![") or ITEM.match(s) is not None)

    while i < n:
        s = linhas[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith(":::"):
            nome = s[3:].strip()
            saida.append(f'<div class="{html.escape(nome)}">' if nome else "</div>")
            i += 1
            continue
        m = TITULO.match(s)
        if m:
            nivel = len(m.group(1))
            titulo = m.group(2)
            ident = m.group(3) or slug(re.sub(r"[*`]", "", titulo))
            base, k = ident, 2
            while ident in ctx.ids:
                ident, k = f"{base}-{k}", k + 1
            ctx.ids.add(ident)
            saida.append(f'<h{nivel} id="{ident}">{inline(titulo, ctx)}</h{nivel}>')
            i += 1
            continue
        mb = re.fullmatch(r"\{\{(\w+)\}\}", s)
        if mb and mb.group(1) in ctx.blocos:
            # A peça pode usar os mesmos marcadores do .md ({{raiz}}, {{whatsapp}}…)
            saida.append(re.sub(r"\{\{(\w+)\}\}", lambda m: ctx.campo(m.group(1)),
                                ctx.blocos[mb.group(1)]))
            i += 1
            continue
        mf = FIGURA.match(s)
        if mf:
            alt, src, legenda = mf.groups()
            cap = f"<figcaption>{inline(legenda, ctx)}</figcaption>" if legenda else ""
            saida.append(f'<figure><img src="{html.escape(ctx.href(src))}" '
                         f'alt="{html.escape(alt)}" loading="lazy" decoding="async">{cap}</figure>')
            i += 1
            continue
        if s.startswith("<"):
            bloco = []
            while i < n and linhas[i].strip():
                bloco.append(linhas[i])
                i += 1
            html_cru = "\n".join(bloco)
            html_cru = re.sub(r"\{\{(\w+)\}\}", lambda m: ctx.campo(m.group(1)), html_cru)
            saida.append(html_cru)
            continue
        if s.startswith(">"):
            bloco = []
            while i < n and linhas[i].strip().startswith(">"):
                bloco.append(linhas[i].strip()[1:].strip())
                i += 1
            saida.append(f"<blockquote><p>{inline(' '.join(bloco), ctx)}</p></blockquote>")
            continue
        mi = ITEM.match(linhas[i])
        if mi:
            ordenada = mi.group(2)[0].isdigit()
            itens = []
            while i < n:
                l = linhas[i]
                mi = ITEM.match(l)
                if mi and len(mi.group(1)) < 2:
                    itens.append([mi.group(3)])
                    i += 1
                elif l.strip() and itens and l.startswith((" ", "\t")):
                    itens[-1].append(l.strip())
                    i += 1
                elif not l.strip():
                    j = i
                    while j < n and not linhas[j].strip():
                        j += 1
                    if j < n and ITEM.match(linhas[j]) and len(ITEM.match(linhas[j]).group(1)) < 2:
                        i = j
                    else:
                        break
                else:
                    break
            tag = "ol" if ordenada else "ul"
            lis = "".join(f"<li>{inline(' '.join(it), ctx)}</li>" for it in itens)
            saida.append(f"<{tag}>{lis}</{tag}>")
            continue
        bloco = []
        while i < n and not comeca_bloco(linhas[i].strip()):
            bloco.append(linhas[i].strip())
            i += 1
        if not bloco:  # linha que parecia bloco mas não casou com nenhum
            bloco.append(linhas[i].strip())
            i += 1
        saida.append(f"<p>{inline(' '.join(bloco), ctx)}</p>")
    return "\n".join(saida)


def marca_html(ctx) -> str:
    """O nome do sítio como ele se escreve: a primeira palavra em destaque."""
    m = ctx.negocio.get("marca", {})
    destaque = html.escape(m.get("palavra_destaque", ctx.negocio["nome"]))
    resto = html.escape(m.get("palavra_resto", ""))
    return (f'<a class="marca" href="{ctx.href("/")}">{MARCA_SVG}<span><em>{destaque}</em>'
            + (f" {resto}" if resto else "") + "</span></a>")


def sem_acento(t: str) -> str:
    """Chave de ordem alfabética do português: sem acento, sem caixa."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t.casefold())
                   if unicodedata.category(c) != "Mn")


def barra_e_cabecalho(pagina, paginas, ctx) -> str:
    m = ctx.negocio.get("marca", {})
    nav = "".join(
        f'<a href="{ctx.href(p["rota"])}"{" aria-current=\"page\"" if p["rota"] == pagina["rota"] else ""}>'
        f'{html.escape(p["menu"])}</a>'
        for p in paginas if p.get("nav", "sim") != "nao"
    )
    cta = ""
    if m.get("cta_rotulo"):
        cta = (f'<a class="botao" href="{html.escape(ctx.href(m.get("cta_destino", "/")))}">'
               f'{html.escape(m["cta_rotulo"])}</a>')
    return f"""<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<header class="barra">
  <div class="fila">
    <a id="btn-phi" class="ui-botao-barra ui-botao-barra--grego" href="#mapa"
       aria-label="Mapa do site" aria-haspopup="dialog" aria-expanded="false">Φ</a>
    {marca_html(ctx)}
    <span class="espaco"></span>
    <nav class="nav-principal" aria-label="Principal">{nav}</nav>
    <span class="leitura-botoes">
    <button id="btn-menos" class="ui-botao-barra so-com-js" type="button" aria-label="Diminuir letra">A&minus;</button>
    <button id="btn-mais" class="ui-botao-barra so-com-js" type="button" aria-label="Aumentar letra">A+</button>
    <button id="btn-tema" class="ui-botao-barra so-com-js" type="button" aria-label="Aparência: cores, fonte e espaçamento"
            aria-haspopup="dialog" aria-expanded="false"><span aria-hidden="true">◐</span><span class="rotulo">Tema</span></button>
    </span>
    {cta}
    <button id="btn-xi" class="ui-botao-barra ui-botao-barra--grego so-com-js" type="button"
            aria-label="Sumário desta página" aria-haspopup="dialog" aria-expanded="false">Ξ</button>
  </div>
</header>
<p id="aviso-corpo" class="pular" role="status" aria-live="polite" style="left:-999rem"></p>"""


def rodape(paginas, pagina, ctx, hoje, tem_acessibilidade) -> str:
    tagline = "<br>".join(
        html.escape(l) for l in ctx.negocio.get("marca", {}).get("tagline", []))
    itens = "".join(
        f'<li><a href="{ctx.href(p["rota"])}"{" aria-current=\"page\"" if p["rota"] == pagina["rota"] else ""}>'
        f'{html.escape(p["menu"])}</a></li>' for p in paginas
    )
    neg = ctx.negocio
    horario = f"<p>{html.escape(neg['horarios'])}</p>" if neg.get("horarios") else ""
    # Sem endereço no negocio.toml (atendimento só com hora marcada ou a
    # domicílio), o rodapé mostra só a cidade, e não marca pendência.
    local = f"{ctx.campo('endereco')}<br>" if "endereco" in neg else ""
    colofao_link = (f' · <a href="{ctx.href("/acessibilidade")}">como este site foi feito</a>'
                    if tem_acessibilidade else "")
    return f"""<footer class="rodape">
  <div class="rodape-grade">
    <div>
      {marca_html(ctx)}
      <p>{tagline}</p>
    </div>
    <nav id="mapa" aria-label="Mapa do site">
      <h2 class="rodape-tit">O site</h2>
      <ul>{itens}</ul>
    </nav>
    <div>
      <h2 class="rodape-tit">Contato</h2>
      <p>{ctx.campo('whatsapp_legivel')}</p>
      <p>{ctx.campo('email')}</p>
      <p>{local}{html.escape(neg['cidade'])}/{html.escape(neg['uf'])}</p>
      <p>{ctx.campo('instagram')}</p>
      {horario}
    </div>
  </div>
  <p class="colofao">Composto em Atkinson Hyperlegible e Cardo · nove temas de alto contraste ·
    letra ajustável em A− / A+{colofao_link} ·
    gerado em {hoje}</p>
</footer>"""


def paineis(paginas, pagina, ctx) -> str:
    mapa = "".join(
        f'<li><a href="{ctx.href(p["rota"])}"{" aria-current=\"page\"" if p["rota"] == pagina["rota"] else ""}>'
        f'{html.escape(p["menu"])}</a></li>'
        # Mapa em ordem alfabética (Bruno, 2026-11-14); o início fica em cima.
        for p in sorted(paginas, key=lambda p: (p["rota"] != "/", sem_acento(p["menu"])))
    )
    temas = "".join(
        f'<button class="opcao" type="button" data-escolha-tema="{c}" aria-pressed="false">'
        f'<span class="amostra" data-theme="{c}" aria-hidden="true">Φ</span>'
        f'<span>{html.escape(nome)}' + (f'<span class="opcao-dica">{html.escape(d)}</span>' if d else "")
        + "</span></button>"
        for c, nome, d in ((c, n, "padrão" if c == TEMA_PADRAO else d) for c, n, d in TEMAS)
    )
    def grupo(nome, opcoes, padrao, amostra=None):
        botoes = []
        for item in opcoes:
            chave, rotulo, dica = item[0], item[1], item[2]
            if chave == padrao:
                dica = "Padrão. " + dica if dica != "O padrão." else dica
            desenho = amostra(item) if amostra else ""
            botoes.append(
                f'<button class="opcao" type="button" data-escolha-{nome}="{chave}" aria-pressed="false">'
                f'{desenho}<span>{html.escape(rotulo)}'
                f'<span class="opcao-dica">{html.escape(dica)}</span></span></button>')
        return f'<div class="opcoes">{"".join(botoes)}</div>'

    fontes = grupo("fonte", FONTES_LEITURA, FONTE_PADRAO, lambda it: (
        f'<span class="amostra" style="font-family:{it[3]}" aria-hidden="true">Aa</span>'))
    pesos = grupo("peso", PESOS, "fino", lambda it: (
        f'<span class="amostra amostra-peso" data-amostra-peso="{it[0]}" aria-hidden="true">Aa</span>'))
    espacos = grupo("espaco", ESPACOS, "normal")
    entrelinhas = grupo("entrelinha", ENTRELINHAS, "normal")

    def painel(ident, titulo, corpo):
        return (f'<dialog class="painel" id="{ident}" aria-labelledby="tit-{ident}">'
                f'<div class="painel-topo"><h2 id="tit-{ident}">{titulo}</h2>'
                f'<button class="ui-botao-barra" type="button" data-fechar aria-label="Fechar">✕</button></div>'
                f'<div class="painel-corpo">{corpo}</div></dialog>')

    return "\n".join([
        painel("painel-mapa", "Φ · Mapa do site", f'<ul class="painel-lista">{mapa}</ul>'),
        painel("painel-sumario", "Ξ · Nesta página", '<ul class="painel-lista" id="lista-sumario"></ul>'),
        painel("painel-tema", "Aparência",
               f'<p class="painel-grupo">Cores</p><div class="opcoes">{temas}</div>'
               '<p class="painel-nota">Esquemas de alto contraste para baixa visão. Os primeiros '
               'são os de contraste máximo; depois, os de conforto para leitura longa.</p>'
               f'<p class="painel-grupo">Fonte de leitura</p>{fontes}'
               f'<p class="painel-grupo">Peso da letra</p>{pesos}'
               '<p class="painel-nota">Mais grossa costuma ler melhor em tela; mais fina cansa '
               'menos no fundo branco.</p>'
               f'<p class="painel-grupo">Espaço entre letras</p>{espacos}'
               '<p class="painel-nota">Afastar as letras ajuda quando elas parecem coladas ou '
               'invadindo umas às outras — comum no astigmatismo. O espaço entre palavras '
               'acompanha, para a palavra não se desmanchar.</p>'
               f'<p class="painel-grupo">Espaço entre linhas</p>{entrelinhas}'
               '<p class="painel-nota">Linhas mais afastadas ajudam quando a linha de cima parece '
               'cair sobre a de baixo, ou quando o texto embaralha ao mudar de linha.</p>'
               '<button class="botao-2" type="button" id="btn-restaurar">Restaurar o padrão</button>'),
    ])


def dados_estruturados(neg) -> str:
    d = {
        "@context": "https://schema.org",
        "@type": neg.get("marca", {}).get("schema_tipo", "LocalBusiness"),
        "name": neg["nome"],
        "url": f"https://{neg['dominio']}/",
        "areaServed": f"{neg['cidade']}, {neg['uf']}",
        "description": neg.get("marca", {}).get("schema_descricao", ""),
    }
    if neg.get("whatsapp"):
        d["telephone"] = "+" + neg["whatsapp"]
    if neg.get("email"):
        d["email"] = neg["email"]
    if neg.get("instagram"):
        d["sameAs"] = [f"https://www.instagram.com/{neg['instagram'].lstrip('@')}/"]
    marca = neg.get("marca", {})
    if marca.get("schema_horario"):
        d["openingHours"] = marca["schema_horario"]
    if neg.get("mapa_link"):
        d["hasMap"] = neg["mapa_link"]
    if marca.get("imagem_social"):
        d["image"] = f"https://{neg['dominio']}/{marca['imagem_social']}"
    if neg.get("endereco"):
        d["address"] = {"@type": "PostalAddress", "streetAddress": rua(neg["endereco"]),
                        "addressLocality": neg["cidade"], "addressRegion": neg["uf"],
                        "postalCode": neg.get("cep", ""), "addressCountry": "BR"}
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"


# Roda no <head>, antes da primeira pintura: sem isto a página piscaria no
# padrão e só depois pularia para a escolha de quem lê.
CABECA_JS = (
    "(function(){var r=document.documentElement;r.classList.add('js');try{"
    f"var g=function(k){{return localStorage.getItem('{GUARDA}:'+k)}};"
    "var t=g('tema');if(t)r.setAttribute('data-theme',t);"
    "['fonte','peso','espaco','entrelinha'].forEach(function(k){var v=g(k);if(v)r.setAttribute('data-'+k,v)});"
    "var e=g('escala');if(e)r.style.setProperty('--escala',e);"
    "}catch(x){}"
    "var p={fino:.02,medio:1,grosso:2}[r.getAttribute('data-peso')];"
    "if(p)r.style.setProperty('--traco',(p/(window.devicePixelRatio||1))+'px');"
    "})();")


def montar_pagina(pagina, paginas, negocio, blocos, pendencias, hoje, extras) -> str:
    ctx = Contexto(negocio, pagina, blocos, pendencias)
    corpo = md_para_html(pagina["corpo_md"], ctx)
    pre = ctx.pre
    titulo_aba = pagina.get("titulo_aba") or f'{pagina["titulo"]} · {negocio["nome"]}'
    canonica = f"https://{negocio['dominio']}{'/' if pagina['rota'] == '/' else pagina['rota'] + '/'}"
    desc = html.escape(pagina.get("descricao", ""))
    ld = dados_estruturados(negocio) if pagina["rota"] in ("/", "/contato") else ""
    icone = (f'<link rel="icon" href="{pre}icone.svg" type="image/svg+xml">'
             if extras["tem_icone"] else "")
    classe_main = ' class="leitura"' if pagina.get("largura") == "leitura" else ""
    # A imagem que aparece quando alguém cola o link no WhatsApp. Precisa de
    # endereço absoluto: quem busca é o servidor do WhatsApp, não a página.
    social = ""
    img = negocio.get("marca", {}).get("imagem_social")
    if img:
        url_img = f"https://{negocio['dominio']}/{img}"
        social = (f'<meta property="og:image" content="{url_img}">\n'
                  '<meta name="twitter:card" content="summary_large_image">')
    local_js = (f'<script src="{pre}local.js?v={extras["versao"].get("local.js", "")}" defer></script>' if extras["tem_local_js"] else "")
    return f"""<!doctype html>
<html lang="pt-BR" data-theme="{extras['tema_padrao']}" data-tema-padrao="{extras['tema_padrao']}" {ATRIBUTOS_LEITURA}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo_aba)}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonica}">
<meta property="og:type" content="website">
<meta property="og:locale" content="pt_BR">
<meta property="og:site_name" content="{html.escape(negocio['nome'])}">
<meta property="og:title" content="{html.escape(titulo_aba)}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canonica}">
{social}
<meta name="theme-color" content="{extras['cor_fundo']}">
{icone}
<link rel="preload" href="{pre}fontes/atkinson-hyperlegible-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{pre}fontes/cardo-regular.woff2" as="font" type="font/woff2" crossorigin>
<script>{CABECA_JS}</script>
<link rel="stylesheet" href="{pre}estilo.css?v={extras['versao']['estilo.css']}">
{ld}
</head>
<body>
{barra_e_cabecalho(pagina, paginas, ctx)}
<main id="conteudo"{classe_main}>
{corpo}
</main>
{rodape(paginas, pagina, ctx, hoje, extras["tem_acessibilidade"])}
{paineis(paginas, pagina, ctx)}
<script src="{pre}casca.js?v={extras['versao']['casca.js']}" defer></script>
{local_js}
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--publicar", action="store_true",
                    help="falha se houver pendência em negocio.toml")
    ap.add_argument("--app-leitura", type=Path, default=APP_LEITURA,
                    help="onde está o app-leitura (de lá vêm os temas e as fontes)")
    ap.add_argument("--sitio", type=Path, default=Path.cwd(),
                    help="a pasta do sítio a construir (padrão: a pasta atual)")
    args = ap.parse_args()

    global STYLES, FONTES_ORIGEM, SITIO, CONTEUDO, PECAS, SAIDA, LOCAL_CSS
    global LOCAL_JS, IMAGENS, MARCA_SVG, TEMA_PADRAO
    STYLES = args.app_leitura / "src" / "styles.css"
    FONTES_ORIGEM = args.app_leitura / "public" / "fonts"
    SITIO = args.sitio.resolve()
    CONTEUDO, PECAS, SAIDA = SITIO / "conteudo", SITIO / "pecas", SITIO / "site"
    LOCAL_CSS = SITIO / "casca" / "local.css"
    LOCAL_JS = SITIO / "casca" / "local.js"
    IMAGENS = SITIO / "imagens"
    if (PECAS / "marca.svg").exists():
        MARCA_SVG = (PECAS / "marca.svg").read_text(encoding="utf-8").strip()
    if not CONTEUDO.is_dir():
        sys.exit(f"ERRO: {SITIO} não parece um sítio — não achei conteudo/.")

    negocio = tomllib.loads((SITIO / "negocio.toml").read_text(encoding="utf-8"))
    todas = sorted((ler_pagina(p) for p in CONTEUDO.glob("*.md")), key=lambda p: p["ordem"])
    for p in todas:
        for campo in ("titulo", "rota", "menu"):
            if campo not in p:
                sys.exit(f"ERRO: {p['arquivo']} sem '{campo}' no front matter.")
    # Página oculta (a 404) existe, mas não entra em menu, mapa nem sitemap.
    paginas = [p for p in todas if p.get("oculta", "nao") != "sim"]

    temas = ler_temas()
    # O padrão é escolha do sítio; sem escolha, vale o do app-leitura.
    tema_padrao = negocio.get("marca", {}).get("tema_padrao", temas["_padrao_do_app"])
    if tema_padrao not in {c for c, _, _ in TEMAS}:
        sys.exit(f"ERRO: [marca] tema_padrao = '{tema_padrao}' não é um dos nove temas.")
    TEMA_PADRAO = tema_padrao
    global ATRIBUTOS_LEITURA
    ATRIBUTOS_LEITURA = " ".join(
        f'data-{k}="{v}" data-{k}-padrao="{v}"' for k, v in PADROES_LEITURA.items())
    medicoes = medir_temas(temas)
    hoje = date.today().strftime("%d/%m/%Y")
    # As peças do sítio viram marcadores: pecas/figura-lente.html → {{figura_lente}}
    blocos = {"tabela_contraste": tabela_contraste(medicoes)}
    for peca in sorted(PECAS.glob("*.html")) if PECAS.is_dir() else []:
        blocos[peca.stem.replace("-", "_")] = peca.read_text(encoding="utf-8").rstrip()

    # Limpa o CONTEÚDO, não a pasta: no Windows um servidor de preview segurando
    # site/ faz o rmtree da própria pasta falhar, e gerar durante o preview é o
    # caso normal de trabalho.
    SAIDA.mkdir(exist_ok=True)
    for item in SAIDA.iterdir():
        shutil.rmtree(item) if item.is_dir() else item.unlink()
    copiar_fontes(SAIDA / "fontes")
    estilo = (css_das_fontes() + "\n\n" + css_dos_temas(temas, tema_padrao) + "\n\n"
              + (CASCA / "base.css").read_text(encoding="utf-8"))
    if LOCAL_CSS.exists():
        estilo += ("\n\n/* ===== casca/local.css — só deste sítio ===== */\n"
                   + LOCAL_CSS.read_text(encoding="utf-8"))
    (SAIDA / "estilo.css").write_text(estilo, encoding="utf-8")
    shutil.copy2(CASCA / "casca.js", SAIDA / "casca.js")
    if LOCAL_JS.exists():
        shutil.copy2(LOCAL_JS, SAIDA / "local.js")
    if IMAGENS.is_dir():
        shutil.copytree(IMAGENS, SAIDA / "imagens")
    icone = PECAS / "icone.svg"
    if icone.exists():
        shutil.copy2(icone, SAIDA / "icone.svg")
    else:
        print("AVISO: sem pecas/icone.svg — o site fica sem ícone de aba.", file=sys.stderr)

    pendencias: dict[str, set] = {}
    ESPEC["data_geracao"] = hoje
    extras = {
        "tem_icone": icone.exists(),
        "tem_local_js": LOCAL_JS.exists(),
        # Marca de versão no endereço do CSS e do JS: muda quando o conteúdo
        # muda. Sem ela o navegador servia o estilo.css e o local.js ANTIGOS
        # com o HTML novo (2026-11-15: o prisma ganhou a 7ª cor e ela abria
        # fora de hora, porque o CSS guardado só conhecia seis).
        "versao": {n: hashlib.sha1((SAIDA / n).read_bytes()).hexdigest()[:10]
                   for n in ("estilo.css", "casca.js", "local.js") if (SAIDA / n).exists()},
        "tem_acessibilidade": any(p["rota"] == "/acessibilidade" for p in paginas),
        "cor_fundo": temas[tema_padrao].get("--color-bg", "#ffffff"),
        "tema_padrao": tema_padrao,
    }
    for p in todas:
        destino = caminho_de_saida(p["rota"])
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(
            montar_pagina(p, paginas, negocio, blocos, pendencias, hoje, extras), encoding="utf-8")

    dom = negocio["dominio"]
    (SAIDA / "CNAME").write_text(dom + "\n", encoding="utf-8")
    (SAIDA / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: https://{dom}/sitemap.xml\n", encoding="utf-8")
    urls = "".join(
        f"<url><loc>https://{dom}{'/' if p['rota'] == '/' else p['rota'] + '/'}</loc></url>" for p in paginas)
    (SAIDA / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n',
        encoding="utf-8")

    # ---- relatório ----
    print(f"Sítio: {SITIO}")
    print(f"Gerado: {len(todas)} páginas em {SAIDA}")
    print("\nContraste (pior caso: visão típica + protanopia, deuteranopia, tritanopia):")
    print(f"  {'tema':<16}" + "".join(f"{r:>18}" for r, *_ in PARES))
    abaixo = 0
    for chave, _, medidas in medicoes:
        cel = []
        for _, r, meta in medidas:
            ok = r is not None and r >= meta
            abaixo += not ok
            cel.append(f"{fmt_razao(r):>12} {'ok' if ok else 'ABAIXO':>5}")
        print(f"  {chave:<16}" + "".join(cel))
    if abaixo:
        print(f"  → {abaixo} par(es) abaixo da meta — declarados em /acessibilidade.")

    if pendencias:
        print("\nPENDÊNCIAS (campos vazios em negocio.toml):")
        for campo, onde in sorted(pendencias.items()):
            print(f"  - {campo:<18} usado em: {', '.join(sorted(onde))}")
        if args.publicar:
            sys.exit("\n--publicar recusado: preencha o negocio.toml primeiro.")
    else:
        print("\nSem pendências.")


if __name__ == "__main__":
    main()
