"""Tabela de métricas por configuração e testes de Mann-Whitney entre os pares do plano.

Uso: ``uv run python -m rainhas.analise``  →  imprime e salva ``resultados/tabela.md``.
"""

import json
from collections import defaultdict

import numpy as np
from scipy.stats import mannwhitneyu

from rainhas.experimentos import ARQUIVO, RESULTADOS, configuracoes

# Perguntas da seção 6 do plano: (a, b, o que a comparação responde).
COMPARACOES = [
    ("E1", "E2", "operador discreto × SBX/PM no inteiro"),
    ("E2", "E2b", "SBX × BLX-α no inteiro"),
    ("E1", "E2b", "operador discreto × BLX-α no inteiro"),
    ("E3", "E4", "permutação (OX) × random keys (SBX)"),
    ("E4", "E5", "SBX × BLX-α nas random keys"),
    ("BASE", "E6-dup", "eliminar tabuleiros repetidos × não eliminar"),
    ("BASE", "E6-pcd", "crowding cd × pcd"),
]


def carregar_execucoes():
    dados = json.loads(ARQUIVO.read_text())
    por_config = defaultdict(list)
    for e in dados["execucoes"]:
        por_config[e["config"]].append(e)
    return dados, por_config


def _media_dp(valores, fmt):
    v = np.asarray(valores, dtype=float)
    return f"{fmt.format(v.mean())} ± {fmt.format(v.std(ddof=1) if len(v) > 1 else 0)}"


def resumo(por_config, base_e6):
    configs = configuracoes(base_e6)
    linhas = [
        "| Config | Descrição | Frente | Pontos achados | % da frente | IGD | HV / HV verdadeiro | Achou solução das 8 rainhas | Geração da 1ª solução (mediana) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for nome, c in configs.items():
        ex = por_config.get(nome)
        if not ex:
            continue
        achados = [e["pontos_encontrados"] for e in ex]
        tam = ex[0]["tamanho_frente"]
        hv_rel = [e["hv"] / e["hv_verdadeiro"] for e in ex]
        sol = [e["primeira_solucao"] for e in ex if e["primeira_solucao"] is not None]
        linhas.append(
            f"| {nome} | {c.descricao} | {ex[0]['frente']} ({tam} pts) | {_media_dp(achados, '{:.1f}')} "
            f"| {100 * np.mean(achados) / tam:.0f}% | {_media_dp([e['igd'] for e in ex], '{:.3f}')} "
            f"| {_media_dp(hv_rel, '{:.3f}')} | {len(sol)}/{len(ex)} "
            f"| {np.median(sol) if sol else '—'} |"
        )
    return "\n".join(linhas)


def testes(por_config, base_e6):
    linhas = [
        "| Comparação | Pergunta | Métrica | Mediana A | Mediana B | p (Mann-Whitney, bilateral) |",
        "|---|---|---|---|---|---|",
    ]
    for a, b, pergunta in COMPARACOES:
        a = base_e6 if a == "BASE" else a
        if a not in por_config or b not in por_config:
            continue
        # Frentes de tamanhos diferentes (inteiro × permutação) → compara a fração da frente achada.
        va = [e["pontos_encontrados"] / e["tamanho_frente"] for e in por_config[a]]
        vb = [e["pontos_encontrados"] / e["tamanho_frente"] for e in por_config[b]]
        p = mannwhitneyu(va, vb, alternative="two-sided").pvalue if va != vb else 1.0
        linhas.append(
            f"| {a} × {b} | {pergunta} | % da frente | {100 * np.median(va):.0f}% | {100 * np.median(vb):.0f}% | {p:.3g} |"
        )
    return "\n".join(linhas)


def main():
    dados, por_config = carregar_execucoes()
    base = dados["base_e6"]
    n = len(next(iter(por_config.values())))
    texto = (
        f"# Resultados ({n} sementes, {dados['geracoes']} gerações, N = 100; E6 sobre {base})\n\n"
        "## Métricas (média ± desvio-padrão)\n\n"
        "- **Pontos achados**: pontos da frente verdadeira presentes na população final.\n"
        "- **IGD**: distância média da frente verdadeira até a frente achada (0 = achou tudo).\n"
        "- **HV / HV verdadeiro**: hipervolume da frente achada dividido pelo da frente verdadeira (1 = perfeito).\n"
        "- IGD e HV só são comparáveis entre configurações com a **mesma** frente (inteiro × permutação/random keys).\n\n"
        f"{resumo(por_config, base)}\n\n"
        "## Testes\n\n"
        f"{testes(por_config, base)}\n"
    )
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "tabela.md").write_text(texto)
    print(texto)


if __name__ == "__main__":
    main()
