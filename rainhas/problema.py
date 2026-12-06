"""O problema P1: conflitos × centralidade, nas três representações do estudo.

Fenótipo (o que é avaliado): um vetor ``linhas`` de tamanho 8, em que ``linhas[i]`` é a linha da
rainha da coluna ``i``. As três representações só diferem no genótipo e na decodificação:

- ``inteiro``: o genótipo já é o vetor de linhas (0 a 7), e pode repetir;
- ``permutacao``: igual ao inteiro, mas sem repetir (o pymoo garante isso com operadores próprios);
- ``random_keys``: um vetor real em [0, 1]; a posição de cada valor na ordenação vira a linha.
"""

import numpy as np
from pymoo.core.problem import Problem

N = 8
CENTRO = (N - 1) / 2  # 3,5: o centro do tabuleiro fica entre as casas 3 e 4

REPRESENTACOES = ("inteiro", "permutacao", "random_keys")

# Todos os pares de colunas (i, j) com i < j: 28 pares.
_I, _J = np.triu_indices(N, k=1)


def conflitos(linhas):
    """f₁: número de pares de rainhas na mesma linha ou na mesma diagonal.

    Conta pares, sem considerar bloqueio (uma rainha entre outras duas não "protege").
    A mesma coluna nunca acontece, porque cada coluna tem exatamente uma rainha.
    """
    linhas = np.atleast_2d(linhas)
    a, b = linhas[:, _I], linhas[:, _J]
    mesma_linha = a == b
    mesma_diagonal = np.abs(a - b) == (_J - _I)
    return (mesma_linha | mesma_diagonal).sum(axis=1)


def distancia_ao_centro(linhas):
    """f₂: soma das distâncias euclidianas de cada rainha ao centro (3,5; 3,5)."""
    linhas = np.atleast_2d(linhas)
    colunas = np.arange(N)
    return np.sqrt((linhas - CENTRO) ** 2 + (colunas - CENTRO) ** 2).sum(axis=1)


def objetivos(linhas):
    """Matriz (n, 2) com f₁ e f₂ de cada tabuleiro."""
    return np.column_stack([conflitos(linhas), distancia_ao_centro(linhas)])


def decodificar(X, representacao):
    """Genótipo → tabuleiro (vetor de linhas inteiras), para cada linha de ``X``."""
    X = np.atleast_2d(X)
    if representacao in ("inteiro", "permutacao"):
        return np.clip(np.rint(X.astype(float)), 0, N - 1).astype(int)
    if representacao == "random_keys":
        # argsort(argsort(x)) dá a posição de cada valor na ordenação: a menor chave vai
        # para a linha 0, a segunda menor para a linha 1, e assim por diante.
        return np.argsort(np.argsort(X, axis=1, kind="stable"), axis=1, kind="stable")
    raise ValueError(f"representação desconhecida: {representacao}")


class OitoRainhas(Problem):
    """P1 no pymoo: minimizar (conflitos, distância ao centro)."""

    def __init__(self, representacao):
        if representacao not in REPRESENTACOES:
            raise ValueError(f"representação desconhecida: {representacao}")
        self.representacao = representacao

        if representacao == "random_keys":
            super().__init__(n_var=N, n_obj=2, xl=0.0, xu=1.0, vtype=float)
        else:
            super().__init__(n_var=N, n_obj=2, xl=0, xu=N - 1, vtype=int)

    def decodificar(self, X):
        return decodificar(X, self.representacao)

    def _evaluate(self, X, out, *args, **kwargs):
        out["F"] = objetivos(self.decodificar(X)).astype(float)
