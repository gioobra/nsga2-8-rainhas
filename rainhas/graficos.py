"""Figuras para os slides (PNG 16:9, fundo branco, texto grande, linguagem leiga).

Uso: ``uv run python -m rainhas.graficos``  →  ``resultados/figuras/*.png``

Slides de representação (seção 8.1 do plano), não dependem dos experimentos:
    slide_r1_representacoes.png   o mesmo tabuleiro guardado de três jeitos
    slide_r2_mexer_pouco.png      a mesma mudança pequena em cada representação
    slide_r3_frentes.png          a representação muda o problema (frentes verdadeiras)

Slides de resultados (precisam de ``resultados/execucoes.json``):
    frente_com_tabuleiros.png     cada ponto da frente é um tabuleiro
    evolucao_<config>.png         a população se aproximando da frente (gerações 0, 10, 50, 200)
    pontos_achados_inteiro.png    quais pontos da frente o inteiro acha (e quais não)
    comparacao_configs.png        fração da frente achada, por configuração
    convergencia.png              fração da frente achada ao longo das gerações
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from rainhas.experimentos import ARQUIVO, RESULTADOS, configuracoes  # noqa: E402
from rainhas.frente_verdadeira import carregar, como_matriz  # noqa: E402
from rainhas.problema import N, decodificar  # noqa: E402

PASTA = RESULTADOS / "figuras"

# Paleta categórica validada (light), em ordem fixa. A cor segue a REPRESENTAÇÃO em todas as figuras.
AZUL, LARANJA, VERDE_AGUA = "#257de0", "#f47230", "#00b894"
COR_REPR = {"inteiro": AZUL, "permutacao": LARANJA, "random_keys": VERDE_AGUA}
NOME_REPR = {"inteiro": "inteiro", "permutacao": "permutação", "random_keys": "random keys"}
ESTILO_CONFIG = {"E1": "-", "E2": "--", "E2b": ":", "E3": "-", "E4": "-", "E5": "--", "E6-dup": "-.", "E6-pcd": (0, (1, 3))}
VERMELHO_ATAQUE = "#ec4647"
CINZA_FRENTE = "#9c9c9c"
TEXTO, TEXTO_2 = "#1f1f1f", "#5c5c5c"
CASA_CLARA, CASA_ESCURA = "#f4f4f4", "#d9d9d9"

ROTULO_X = "pares de rainhas que se atacam  (menos é melhor →)"
ROTULO_Y = "distância das rainhas ao centro\n(menos é melhor →)"

EXEMPLO = np.array([2, 4, 6, 0, 3, 1, 7, 5])
CHAVES = np.array([0.31, 0.55, 0.80, 0.02, 0.47, 0.19, 0.93, 0.66])

plt.rcParams.update({
    "font.size": 15,
    "axes.titlesize": 17,
    "axes.labelsize": 15,
    "axes.edgecolor": "#bdbdbd",
    "axes.labelcolor": TEXTO,
    "xtick.color": TEXTO_2,
    "ytick.color": TEXTO_2,
    "text.color": TEXTO,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#e7e7e7",
    "grid.linewidth": 0.8,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.dpi": 150,
    "legend.frameon": False,
})
TAMANHO_SLIDE = (13.33, 7.5)


# ----------------------------------------------------------------------------------------- tabuleiro

def _pares_em_ataque(linhas):
    pares = []
    for i in range(N):
        for j in range(i + 1, N):
            if linhas[i] == linhas[j] or abs(linhas[i] - linhas[j]) == j - i:
                pares.append((i, j))
    return pares


def desenhar_tabuleiro(ax, linhas, titulo=None, destaque=(), fantasmas=None, ataques=True, indices=False):
    """Tabuleiro 8×8 com a rainha da coluna i na linha linhas[i] (linha 0 em cima).

    destaque: colunas cujas rainhas ficam em laranja (as que mudaram);
    fantasmas: {coluna: linha antiga}, desenhada em cinza claro;
    ataques: linhas vermelhas ligando os pares de rainhas que se atacam.
    """
    linhas = np.asarray(linhas)
    for c in range(N):
        for r in range(N):
            cor = CASA_CLARA if (c + r) % 2 == 0 else CASA_ESCURA
            ax.add_patch(plt.Rectangle((c - 0.5, r - 0.5), 1, 1, color=cor, zorder=0))
    if ataques:
        for i, j in _pares_em_ataque(linhas):
            ax.plot([i, j], [linhas[i], linhas[j]], color=VERMELHO_ATAQUE, lw=2, alpha=0.55, zorder=1)
    for c, r in (fantasmas or {}).items():
        ax.text(c, r, "♛", ha="center", va="center", fontsize=24, color="#c4c4c4", zorder=2)
    for c, r in enumerate(linhas):
        cor = LARANJA if c in destaque else TEXTO
        ax.text(c, r, "♛", ha="center", va="center", fontsize=26, color=cor, zorder=3)
    ax.set_xlim(-0.5, N - 0.5)
    ax.set_ylim(N - 0.5, -0.5)
    ax.set_aspect("equal")
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color("#9c9c9c")
    if indices:
        ax.set_xticks(range(N))
        ax.set_yticks(range(N))
        ax.tick_params(length=0, labelsize=12, labeltop=True, labelbottom=False)
    else:
        ax.set_xticks([])
        ax.set_yticks([])
    if titulo:
        ax.set_title(titulo, fontsize=14, color=TEXTO)


def _br(x, casas=1):
    """Número com vírgula decimal."""
    return f"{x:.{casas}f}".replace(".", ",")


def _salvar(fig, nome):
    PASTA.mkdir(parents=True, exist_ok=True)
    caminho = PASTA / nome
    fig.savefig(caminho, bbox_inches="tight")
    plt.close(fig)
    print(f"  {caminho.relative_to(RESULTADOS.parent)}")


# --------------------------------------------------------------------- slides de representação

def slide_r1():
    fig = plt.figure(figsize=TAMANHO_SLIDE)
    ax = fig.add_axes([0.03, 0.12, 0.36, 0.72])
    desenhar_tabuleiro(ax, EXEMPLO, ataques=False, indices=True)
    ax.set_title("coluna →", fontsize=13, color=TEXTO_2, loc="left", pad=28)
    ax.set_ylabel("linha ↓", fontsize=13, color=TEXTO_2)

    fig.text(0.45, 0.88, "Como o computador guarda este tabuleiro?", fontsize=24, weight="bold")
    blocos = [
        ("Inteiro", COR_REPR["inteiro"], "[2, 4, 6, 0, 3, 1, 7, 5]",
         "Cada coluna diz em que linha está a sua rainha.\nPode repetir: duas colunas podem escolher a mesma linha."),
        ("Permutação", COR_REPR["permutacao"], "[2, 4, 6, 0, 3, 1, 7, 5]",
         "Igual, mas é proibido repetir: como 8 cadeiras\nnumeradas para 8 pessoas."),
        ("Random keys", COR_REPR["random_keys"], "[0.31, 0.55, 0.80, 0.02, 0.47, 0.19, 0.93, 0.66]",
         "Cada coluna recebe uma nota de 0 a 1. A menor nota vai\npara a linha 0, a segunda menor para a linha 1..."),
    ]
    y = 0.74
    for nome, cor, genotipo, frase in blocos:
        fig.patches.append(plt.Rectangle((0.45, y - 0.155), 0.008, 0.165, color=cor, transform=fig.transFigure))
        fig.text(0.47, y, nome, fontsize=19, weight="bold", va="top")
        fig.text(0.47, y - 0.05, genotipo, fontsize=16, family="monospace", va="top")
        fig.text(0.47, y - 0.09, frase, fontsize=14, color=TEXTO_2, va="top")
        y -= 0.24
    fig.text(0.45, 0.04, "O tabuleiro é o mesmo. O que muda é a \"ficha\" que o algoritmo preenche.",
             fontsize=16, style="italic")
    _salvar(fig, "slide_r1_representacoes.png")


def slide_r2():
    chaves_050, chaves_058 = CHAVES.copy(), CHAVES.copy()
    chaves_050[4], chaves_058[4] = 0.50, 0.58
    rk_050 = decodificar(chaves_050, "random_keys")[0]
    rk_058 = decodificar(chaves_058, "random_keys")[0]

    inteiro = EXEMPLO.copy()
    inteiro[4] = 4
    permut = EXEMPLO.copy()
    permut[[1, 4]] = permut[[4, 1]]

    def mudou(novo):
        cols = [c for c in range(N) if novo[c] != EXEMPLO[c]]
        return cols, {c: EXEMPLO[c] for c in cols}

    casos = [
        ("Inteiro", "coluna 4: 3 → 4", inteiro, "uma rainha\nanda uma casa"),
        ("Permutação", "troca colunas 1 e 4", permut, "duas rainhas\ntrocam de linha"),
        ("Random keys", "coluna 4: 0.47 → 0.50", rk_050, "nada muda\n"),
        ("Random keys", "coluna 4: 0.47 → 0.58", rk_058, "duas rainhas\ntrocam de linha"),
    ]
    cores = [COR_REPR["inteiro"], COR_REPR["permutacao"], COR_REPR["random_keys"], COR_REPR["random_keys"]]

    fig, axs = plt.subplots(1, 4, figsize=(TAMANHO_SLIDE[0], 5.6))
    fig.subplots_adjust(top=0.78, bottom=0.2, wspace=0.15)
    fig.suptitle("O que acontece quando o algoritmo mexe um pouquinho?", fontsize=24, weight="bold", y=0.97)
    for ax, (nome, mudanca, novo, efeito), cor in zip(axs, casos, cores):
        cols, fantasmas = mudou(novo)
        desenhar_tabuleiro(ax, novo, destaque=cols, fantasmas=fantasmas, ataques=False)
        ax.set_title(f"{nome}\n{mudanca}", fontsize=15, color=TEXTO, pad=10)
        ax.text(0.5, -0.08, efeito, transform=ax.transAxes, ha="center", va="top", fontsize=15, weight="bold")
        ax.add_patch(plt.Rectangle((0, 1.0), 1, 0.025, transform=ax.transAxes, color=cor, clip_on=False))
    fig.text(0.5, 0.01, "laranja = rainha que se moveu     cinza = onde ela estava",
             ha="center", fontsize=13, color=TEXTO_2)
    _salvar(fig, "slide_r2_mexer_pouco.png")


def slide_r3():
    frentes = carregar()
    fig = plt.figure(figsize=TAMANHO_SLIDE)
    ax = fig.add_axes([0.07, 0.13, 0.52, 0.72])
    for nome, cor, marca in (("inteiro", COR_REPR["inteiro"], "o"), ("permutacao", COR_REPR["permutacao"], "s")):
        F = como_matriz(frentes[nome])
        ax.plot(F[:, 0], F[:, 1], color=cor, lw=1.5, alpha=0.5, zorder=1)
        ax.scatter(F[:, 0], F[:, 1], s=110, color=cor, marker=marca, edgecolor="white", linewidth=2, zorder=2,
                   label=f"{NOME_REPR[nome]}: {len(F)} escolhas")
    ax.annotate("sem ataques\n(igual nas duas)", (0, 24.456), (1.5, 25.6), fontsize=13,
                arrowprops=dict(arrowstyle="-", color=TEXTO_2))
    ax.annotate("mais compacto\ncom inteiro", (13, 16.747), (9.8, 18.6), fontsize=13,
                arrowprops=dict(arrowstyle="-", color=TEXTO_2))
    ax.annotate("mais compacto\ncom permutação", (12, 22.627), (8.6, 21.2), fontsize=13,
                arrowprops=dict(arrowstyle="-", color=TEXTO_2))
    ax.set_xlabel(ROTULO_X.replace("→", "←"))
    ax.set_ylabel(ROTULO_Y.replace("→", "↓"))
    ax.set_xlim(-0.8, 14)
    ax.set_ylim(16, 26.3)
    ax.legend(loc="upper right", fontsize=14)
    ax.set_title("As melhores escolhas possíveis em cada representação", loc="left")

    compacto_int = frentes["inteiro"][-1]
    compacto_perm = frentes["permutacao"][-1]
    a1 = fig.add_axes([0.64, 0.50, 0.33, 0.36])
    desenhar_tabuleiro(a1, compacto_int["tabuleiro"])
    a1.set_title(f"inteiro: empilha no centro\n{compacto_int['f1']} ataques, distância {_br(compacto_int['f2'])}", fontsize=13)
    a2 = fig.add_axes([0.64, 0.06, 0.33, 0.36])
    desenhar_tabuleiro(a2, compacto_perm["tabuleiro"])
    a2.set_title(f"permutação: não pode empilhar\n{compacto_perm['f1']} ataques, distância {_br(compacto_perm['f2'])}", fontsize=13)
    fig.suptitle("A representação muda o problema", fontsize=24, weight="bold", x=0.07, ha="left", y=0.98)
    _salvar(fig, "slide_r3_frentes.png")


# ---------------------------------------------------------------------------- slides de resultado

def frente_com_tabuleiros():
    frente = carregar()["inteiro"]
    F = como_matriz(frente)
    escolhidos = [0, 5, len(frente) - 1]  # extremo sem ataques, um do meio, extremo compacto
    fig = plt.figure(figsize=TAMANHO_SLIDE)
    ax = fig.add_axes([0.07, 0.50, 0.88, 0.40])
    ax.plot(F[:, 0], F[:, 1], color=AZUL, lw=1.5, alpha=0.5)
    ax.scatter(F[:, 0], F[:, 1], s=90, color=AZUL, edgecolor="white", linewidth=2, zorder=2)
    for k, idx in enumerate(escolhidos):
        ax.scatter(*F[idx], s=260, facecolor="none", edgecolor=TEXTO, linewidth=2, zorder=3)
        ax.annotate(chr(ord("A") + k), F[idx], (8, 8), textcoords="offset points", fontsize=16, weight="bold")
    ax.set_xlabel(ROTULO_X.replace("→", "←"))
    ax.set_ylabel("distância ao centro")
    ax.set_title("Não existe um tabuleiro melhor em tudo: existem escolhas", loc="left", fontsize=20, weight="bold")
    for k, idx in enumerate(escolhidos):
        a = fig.add_axes([0.07 + k * 0.31, 0.02, 0.26, 0.36])
        p = frente[idx]
        desenhar_tabuleiro(a, p["tabuleiro"])
        a.set_title(f"{chr(ord('A') + k)}: {p['f1']} ataques, distância {_br(p['f2'])}", fontsize=14)
    _salvar(fig, "frente_com_tabuleiros.png")


def _carregar_execucoes():
    if not ARQUIVO.exists():
        return None
    return json.loads(ARQUIVO.read_text())


def _semente_tipica(execs):
    """A semente cujo resultado final está na mediana (para não escolher o melhor caso)."""
    achados = np.array([e["pontos_encontrados"] for e in execs])
    mediana = np.median(achados)
    return execs[int(np.argmin(np.abs(achados - mediana)))]


def evolucao(execucao, configs, geracoes=(0, 10, 50, 200)):
    nome = execucao["config"]
    repr_ = execucao["representacao"]
    frente = carregar()[execucao["frente"]]
    pf = como_matriz(frente)
    fotos = {int(g): np.array(F) for g, F in execucao["fotos"].items()}
    geracoes = [g for g in geracoes if g in fotos]

    todos = np.vstack([fotos[g] for g in geracoes] + [pf])
    xlim = (-0.8, todos[:, 0].max() + 1)
    ylim = (todos[:, 1].min() - 0.6, todos[:, 1].max() + 0.6)

    fig, axs = plt.subplots(1, len(geracoes), figsize=TAMANHO_SLIDE, sharex=True, sharey=True)
    c = configs[nome]
    fig.suptitle(f"{nome}: {NOME_REPR[repr_]}, {c.cruzamento} / {c.mutacao}  (semente {execucao['semente']})",
                 fontsize=20, weight="bold", x=0.06, ha="left", y=0.99)
    for ax, g in zip(axs, geracoes):
        F = fotos[g]
        acerto = np.array([np.any((pf[:, 0] == f[0]) & (np.abs(pf[:, 1] - f[1]) < 1e-6)) for f in F])
        ax.scatter(pf[:, 0], pf[:, 1], s=150, facecolor="none", edgecolor=CINZA_FRENTE, linewidth=2, zorder=1)
        ax.scatter(F[~acerto, 0], F[~acerto, 1], s=22, color=COR_REPR[repr_], alpha=0.55, linewidth=0, zorder=2)
        ax.scatter(F[acerto, 0], F[acerto, 1], s=90, color=LARANJA if repr_ != "permutacao" else TEXTO,
                   edgecolor="white", linewidth=1.5, zorder=3)
        n_achados = len({(f[0], round(f[1], 6)) for f in F[acerto]})
        ax.set_title(f"geração {g}\nachou {n_achados} de {len(pf)}", fontsize=16)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_xlabel("ataques")
    axs[0].set_ylabel("distância ao centro")
    cor_acerto = LARANJA if repr_ != "permutacao" else TEXTO
    fig.legend(handles=[
        Line2D([], [], ls="", marker="o", ms=11, mfc="none", mec=CINZA_FRENTE, mew=2, label="resposta certa (frente verdadeira)"),
        Line2D([], [], ls="", marker="o", ms=6, color=COR_REPR[repr_], alpha=0.7, label="tabuleiros da população"),
        Line2D([], [], ls="", marker="o", ms=10, color=cor_acerto, label="achou um ponto da resposta"),
    ], loc="lower center", ncol=3, fontsize=14, bbox_to_anchor=(0.5, -0.01))
    fig.subplots_adjust(bottom=0.2, top=0.82, wspace=0.08)
    _salvar(fig, f"evolucao_{nome}.png")


def pontos_achados_inteiro(por_config):
    frente = carregar()["inteiro"]
    nomes = [n for n in ("E1", "E2", "E2b") if n in por_config]
    fig, axs = plt.subplots(1, len(nomes), figsize=TAMANHO_SLIDE, sharey=True)
    axs = np.atleast_1d(axs)
    configs = configuracoes()
    for ax, nome in zip(axs, nomes):
        execs = por_config[nome]
        freq = []
        for p in frente:
            vezes = sum(
                any(q["f1"] == p["f1"] and abs(q["f2"] - p["f2"]) < 1e-6 for q in e["frente_final"]) for e in execs
            )
            freq.append(100 * vezes / len(execs))
        x = np.arange(len(frente))
        ax.bar(x, freq, color=AZUL, width=0.8)
        ax.set_xticks(x, [str(p["f1"]) for p in frente], fontsize=12)
        ax.set_xlabel("ataques no ponto da frente")
        ax.set_title(f"{nome}\n{configs[nome].cruzamento} / {configs[nome].mutacao}", fontsize=14)
        ax.set_ylim(0, 122)
        ax.set_yticks(range(0, 101, 20))
        ax.grid(axis="x", visible=False)
        ax.axvspan(-0.5, 4.5, color="#eef4fc", zorder=0)
    axs[0].set_ylabel(f"% das {len(por_config[nomes[0]])} execuções que acharam")
    for ax in axs:
        ax.text(2, 119, "lado espalhado\n(perto das 8 rainhas)", ha="center", va="top", fontsize=11, color=TEXTO_2)
        ax.text(8, 119, "lado compacto", ha="center", va="top", fontsize=11, color=TEXTO_2)
    fig.suptitle("Inteiro: o lado compacto é fácil, o lado sem ataques é difícil", fontsize=22, weight="bold",
                 x=0.06, ha="left", y=0.99)
    fig.subplots_adjust(top=0.82, wspace=0.08)
    _salvar(fig, "pontos_achados_inteiro.png")


def comparacao_configs(por_config):
    configs = configuracoes()
    nomes = [n for n in configs if n in por_config]
    fig, ax = plt.subplots(figsize=TAMANHO_SLIDE)
    rng = np.random.default_rng(0)
    for k, nome in enumerate(nomes):
        execs = por_config[nome]
        v = np.array([100 * e["pontos_encontrados"] / e["tamanho_frente"] for e in execs])
        cor = COR_REPR[execs[0]["representacao"]]
        ax.scatter(k + rng.uniform(-0.2, 0.2, len(v)), v,
                   s=26, color=cor, alpha=0.6, linewidth=0)
        ax.plot([k - 0.3, k + 0.3], [np.median(v)] * 2, color=TEXTO, lw=2.5)
    rotulos = [f"{n}\n{configs[n].cruzamento}\n{configs[n].mutacao}" for n in nomes]
    ax.set_xticks(range(len(nomes)), rotulos, fontsize=11)
    ax.set_ylabel("% da frente verdadeira achada")
    ax.set_ylim(0, 105)
    ax.grid(axis="x", visible=False)
    ax.legend(handles=[Line2D([], [], ls="", marker="o", ms=9, color=COR_REPR[r], label=NOME_REPR[r]) for r in COR_REPR]
              + [Line2D([], [], color=TEXTO, lw=2.5, label="mediana")], loc="lower left", ncol=4, fontsize=13)
    ax.set_title(f"Quanto da resposta certa cada configuração acha ({len(por_config[nomes[0]])} execuções cada, "
                 "200 gerações)", loc="left", fontsize=17)
    _salvar(fig, "comparacao_configs.png")


def convergencia(por_config):
    configs = configuracoes()
    nomes = [n for n in ("E1", "E2", "E2b", "E3", "E4", "E5") if n in por_config]
    fig, ax = plt.subplots(figsize=TAMANHO_SLIDE)
    finais = []
    for nome in nomes:
        execs = por_config[nome]
        curvas = np.array([e["achados_por_geracao"] for e in execs], dtype=float) / execs[0]["tamanho_frente"]
        media = 100 * curvas.mean(axis=0)
        cor = COR_REPR[execs[0]["representacao"]]
        ax.plot(media, color=cor, lw=2, ls=ESTILO_CONFIG[nome],
                label=f"{nome}: {NOME_REPR[execs[0]['representacao']]}, {configs[nome].cruzamento}")
        finais.append([nome, media[-1]])
    # Afasta os rótulos do fim das linhas para não se sobreporem (mínimo de 3,5 pontos percentuais).
    finais.sort(key=lambda t: t[1])
    for k in range(1, len(finais)):
        finais[k].append(max(finais[k][1], finais[k - 1][-1] + 3.5))
    finais[0].append(finais[0][1])
    x_fim = len(por_config[nomes[0]][0]["achados_por_geracao"]) - 1
    for nome, y, y_rotulo in finais:
        ax.annotate(nome, (x_fim, y), (x_fim + 4, y_rotulo), va="center", fontsize=12, color=TEXTO,
                    annotation_clip=False)
    ax.set_xlabel("geração")
    ax.set_ylabel("% da frente verdadeira achada (média)")
    ax.set_ylim(0, 105)
    ax.legend(loc="lower right", fontsize=12)
    ax.set_title("Velocidade: quanto da resposta certa a população já tem em cada geração", loc="left", fontsize=17)
    _salvar(fig, "convergencia.png")


def main():
    print("Figuras:")
    slide_r1()
    slide_r2()
    slide_r3()
    frente_com_tabuleiros()

    dados = _carregar_execucoes()
    if dados is None:
        print("  (sem resultados/execucoes.json: rode antes `uv run python -m rainhas.experimentos`)")
        return
    por_config = {}
    for e in dados["execucoes"]:
        por_config.setdefault(e["config"], []).append(e)
    configs = configuracoes(dados["base_e6"])
    for nome in ("E1", "E2", "E2b", "E3", "E4", "E5"):
        if nome in por_config:
            evolucao(_semente_tipica(por_config[nome]), configs)
    pontos_achados_inteiro(por_config)
    comparacao_configs(por_config)
    convergencia(por_config)


if __name__ == "__main__":
    main()
