"""Frente de Pareto verdadeira do P1, por força bruta.

- inteiro: enumera os 8⁸ ≈ 16,7 milhões de tabuleiros (em blocos, com NumPy; leva alguns segundos);
- permutação: enumera os 8! = 40.320 tabuleiros. Random keys decodificam sempre em permutação,
  então usam esta mesma frente.

O resultado fica em ``rainhas/dados/frente_verdadeira.json`` e é carregado com ``carregar()``.

Uso: ``uv run python -m rainhas.frente_verdadeira``
"""

import itertools
import json
from pathlib import Path

import numpy as np

from rainhas.problema import N, conflitos, distancia_ao_centro

ARQUIVO = Path(__file__).parent / "dados" / "frente_verdadeira.json"
TOL = 1e-9

# Qual frente cada representação deve alcançar.
FRENTE_DA_REPRESENTACAO = {"inteiro": "inteiro", "permutacao": "permutacao", "random_keys": "permutacao"}


def _filtrar_pareto(melhor_por_f1):
    """Recebe {f1: (f2, tabuleiro)} e devolve os não dominados, ordenados por f1."""
    frente, menor_f2 = [], np.inf
    for f1 in sorted(melhor_por_f1):
        f2, tabuleiro = melhor_por_f1[f1]
        if f2 < menor_f2 - TOL:
            frente.append({"f1": int(f1), "f2": float(f2), "tabuleiro": [int(v) for v in tabuleiro]})
            menor_f2 = f2
    return frente


def _acumular(melhor_por_f1, linhas):
    f1 = conflitos(linhas)
    f2 = distancia_ao_centro(linhas)
    for valor in np.unique(f1):
        idx = np.flatnonzero(f1 == valor)
        k = idx[np.argmin(f2[idx])]
        if valor not in melhor_por_f1 or f2[k] < melhor_por_f1[valor][0] - TOL:
            melhor_por_f1[int(valor)] = (float(f2[k]), linhas[k].copy())


def frente_inteiro():
    """Força bruta em 8⁸ tabuleiros, em 64 blocos (as duas primeiras colunas fixas em cada bloco)."""
    resto = np.array(list(itertools.product(range(N), repeat=N - 2)), dtype=np.int8)  # 8⁶ linhas
    melhor = {}
    for a in range(N):
        for b in range(N):
            prefixo = np.tile(np.array([a, b], dtype=np.int8), (len(resto), 1))
            _acumular(melhor, np.hstack([prefixo, resto]).astype(np.int16))
    return _filtrar_pareto(melhor)


def frente_permutacao():
    linhas = np.array(list(itertools.permutations(range(N))), dtype=np.int16)
    melhor = {}
    _acumular(melhor, linhas)
    return _filtrar_pareto(melhor)


def calcular_e_salvar():
    dados = {"inteiro": frente_inteiro(), "permutacao": frente_permutacao()}
    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    ARQUIVO.write_text(json.dumps(dados, indent=1, ensure_ascii=False))
    return dados


def carregar():
    """Devolve {"inteiro": [...], "permutacao": [...]}, cada ponto com f1, f2 e um tabuleiro exemplo."""
    if not ARQUIVO.exists():
        return calcular_e_salvar()
    return json.loads(ARQUIVO.read_text())


def como_matriz(frente):
    """Lista de pontos → matriz (n, 2) com (f1, f2)."""
    return np.array([[p["f1"], p["f2"]] for p in frente], dtype=float)


def pontos_encontrados(F, frente):
    """Quantos pontos da frente verdadeira aparecem em F (mesmo f1 e o mesmo f2, com tolerância)."""
    F = np.atleast_2d(F)
    achados = 0
    for p in frente:
        mesmo_f1 = F[:, 0] == p["f1"]
        if np.any(np.abs(F[mesmo_f1, 1] - p["f2"]) < 1e-6):
            achados += 1
    return achados


if __name__ == "__main__":
    dados = calcular_e_salvar()
    for nome, frente in dados.items():
        print(f"\nFrente com {nome}: {len(frente)} pontos")
        for p in frente:
            print(f"  f1 = {p['f1']:2d}   f2 = {p['f2']:.3f}   tabuleiro = {p['tabuleiro']}")
    print(f"\nSalvo em {ARQUIVO}")
