"""Operadores que o pymoo 0.6.2 não traz prontos.

- ``BLX``: cruzamento BLX-α (Eshelman & Schaffer, 1993), usado no E2b (inteiro) e no E5 (random keys);
- ``ResetAleatorio``: mutação *random reset* para inteiros (E1);
- ``Swap``: mutação que troca duas posições de uma permutação (E3);
- ``eliminacao_de_tabuleiros_repetidos``: elimina duplicatas comparando o **tabuleiro**, e não o genótipo.

Convenções do pymoo: no cruzamento, ``X`` chega com forma (n_pais, n_cruzamentos, n_var) e a saída
tem forma (n_filhos, n_cruzamentos, n_var). Na mutação, ``X`` tem forma (n_indivíduos, n_var).
"""

import numpy as np
from pymoo.core.crossover import Crossover
from pymoo.core.duplicate import DefaultDuplicateElimination
from pymoo.core.mutation import Mutation


class BLX(Crossover):
    """BLX-α: cada filho é sorteado uniformemente no intervalo dos pais, estendido α·d para cada lado.

    Para cada variável, com pais p₁ e p₂ e d = |p₁ − p₂|:
        filho ~ Uniforme[min(p₁, p₂) − α·d, max(p₁, p₂) + α·d]
    O resultado é cortado nos limites do problema (o BLX-α pode sair deles).
    """

    def __init__(self, alpha=0.5, **kwargs):
        super().__init__(n_parents=2, n_offsprings=2, **kwargs)
        self.alpha = alpha

    def _do(self, problem, X, *args, random_state=None, **kwargs):
        p1, p2 = X[0].astype(float), X[1].astype(float)
        menor, maior = np.minimum(p1, p2), np.maximum(p1, p2)
        d = maior - menor
        baixo, alto = menor - self.alpha * d, maior + self.alpha * d
        filhos = random_state.uniform(baixo, alto, size=(2, *p1.shape))
        return np.clip(filhos, problem.xl, problem.xu)


class ResetAleatorio(Mutation):
    """Random reset: cada gene, com probabilidade ``prob_var`` (padrão 1/n), recebe um inteiro novo."""

    def _do(self, problem, X, random_state=None, **kwargs):
        X = X.copy()
        prob_var = self.get_prob_var(problem, size=len(X))
        sorteio = random_state.random(X.shape) < prob_var[:, None]
        novos = random_state.integers(problem.xl, problem.xu + 1, size=X.shape)
        X[sorteio] = novos[sorteio]
        return X


class Swap(Mutation):
    """Swap: cada posição, com probabilidade ``prob_var`` (padrão 1/n), troca de lugar com outra
    posição sorteada. Nas rainhas, duas colunas trocam as linhas das suas rainhas."""

    def _do(self, problem, X, random_state=None, **kwargs):
        X = X.copy()
        n = X.shape[1]
        prob_var = self.get_prob_var(problem, size=len(X))
        for k in range(len(X)):
            for i in np.flatnonzero(random_state.random(n) < prob_var[k]):
                j = random_state.integers(n)
                X[k, i], X[k, j] = X[k, j], X[k, i]
        return X


def eliminacao_de_tabuleiros_repetidos(problema):
    """Duas soluções são repetidas se viram o **mesmo tabuleiro**.

    O padrão do pymoo compara o genótipo. Para inteiro e permutação dá no mesmo, mas nas random keys
    dois vetores reais diferentes quase nunca são iguais, mesmo quando dão o mesmo tabuleiro.
    """
    return DefaultDuplicateElimination(func=lambda pop: problema.decodificar(pop.get("X")).astype(float))
