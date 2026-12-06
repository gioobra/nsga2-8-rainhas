import numpy as np
import pytest
from pymoo.core.problem import Problem

from rainhas.experimentos import configuracoes, rodar
from rainhas.frente_verdadeira import carregar, pontos_encontrados
from rainhas.operadores import BLX, ResetAleatorio, Swap
from rainhas.problema import conflitos, decodificar, distancia_ao_centro

EXEMPLO = np.array([2, 4, 6, 0, 3, 1, 7, 5])  # uma das 92 soluções (seção 1.2 do plano)
CHAVES = np.array([0.31, 0.55, 0.80, 0.02, 0.47, 0.19, 0.93, 0.66])


# ---------------------------------------------------------------------------------- objetivos

def test_solucao_das_8_rainhas_nao_tem_conflitos():
    assert conflitos(EXEMPLO)[0] == 0


def test_todas_na_mesma_linha_dao_28_conflitos():
    assert conflitos(np.zeros(8, dtype=int))[0] == 28  # C(8, 2)


def test_conflito_na_diagonal():
    linhas = EXEMPLO.copy()
    linhas[1] = 1  # coluna 1 linha 1 ataca a coluna 0 linha 2 na diagonal e a coluna 5 na mesma linha
    assert conflitos(linhas)[0] >= 2


def test_distancia_euclidiana_nao_e_constante_na_permutacao():
    # Com Manhattan ela seria constante; com a euclidiana, permutações diferentes dão valores diferentes.
    a = distancia_ao_centro(np.arange(8))[0]
    b = distancia_ao_centro(EXEMPLO)[0]
    assert not np.isclose(a, b)


# ------------------------------------------------------------------------------ decodificação

def test_random_keys_decodificam_o_tabuleiro_do_exemplo():
    np.testing.assert_array_equal(decodificar(CHAVES, "random_keys")[0], EXEMPLO)


def test_random_keys_passo_pequeno_nao_muda_nada():
    chaves = CHAVES.copy()
    chaves[4] = 0.50
    np.testing.assert_array_equal(decodificar(chaves, "random_keys")[0], EXEMPLO)


def test_random_keys_passo_maior_troca_duas_rainhas():
    chaves = CHAVES.copy()
    chaves[4] = 0.58
    esperado = EXEMPLO.copy()
    esperado[[1, 4]] = esperado[[4, 1]]
    np.testing.assert_array_equal(decodificar(chaves, "random_keys")[0], esperado)


def test_random_keys_sempre_dao_permutacao():
    X = np.random.default_rng(0).random((200, 8))
    for linhas in decodificar(X, "random_keys"):
        assert sorted(linhas) == list(range(8))


# ---------------------------------------------------------------------------- frente verdadeira

def test_frentes_batem_com_o_plano():
    frentes = carregar()
    assert len(frentes["inteiro"]) == 12
    assert len(frentes["permutacao"]) == 7
    assert frentes["inteiro"][0]["f1"] == 0
    assert frentes["inteiro"][0]["f2"] == pytest.approx(24.456, abs=1e-3)
    assert frentes["inteiro"][-1]["f2"] == pytest.approx(16.747, abs=1e-3)
    assert frentes["permutacao"][-1]["f2"] == pytest.approx(22.627, abs=1e-3)


def test_tabuleiros_da_frente_tem_os_valores_anotados():
    for frente in carregar().values():
        for p in frente:
            assert conflitos(np.array(p["tabuleiro"]))[0] == p["f1"]
            assert distancia_ao_centro(np.array(p["tabuleiro"]))[0] == pytest.approx(p["f2"])


def test_pontos_encontrados():
    frente = carregar()["permutacao"]
    F = np.array([[p["f1"], p["f2"]] for p in frente[:3]] + [[5.0, 30.0]])
    assert pontos_encontrados(F, frente) == 3


# ---------------------------------------------------------------------------------- operadores

class _Inteiro(Problem):
    def __init__(self):
        super().__init__(n_var=8, n_obj=1, xl=0, xu=7, vtype=int)


class _Real(Problem):
    def __init__(self):
        super().__init__(n_var=8, n_obj=1, xl=0.0, xu=1.0)


def test_blx_fica_nos_limites_e_no_intervalo_estendido():
    rng = np.random.default_rng(1)
    X = rng.random((2, 50, 8))
    Y = BLX(alpha=0.5)._do(_Real(), X, random_state=rng)
    assert Y.shape == (2, 50, 8)
    assert Y.min() >= 0.0 and Y.max() <= 1.0
    d = np.abs(X[0] - X[1])
    assert np.all(Y >= np.minimum(X[0], X[1]) - 0.5 * d - 1e-12)
    assert np.all(Y <= np.maximum(X[0], X[1]) + 0.5 * d + 1e-12)


def test_swap_mantem_permutacao():
    rng = np.random.default_rng(2)
    X = np.array([rng.permutation(8) for _ in range(100)])
    Y = Swap()._do(_Inteiro(), X, random_state=rng)
    for linha in Y:
        assert sorted(linha) == list(range(8))


def test_reset_aleatorio_fica_nos_limites():
    rng = np.random.default_rng(3)
    X = rng.integers(0, 8, size=(100, 8))
    Y = ResetAleatorio()._do(_Inteiro(), X, random_state=rng)
    assert Y.min() >= 0 and Y.max() <= 7
    assert 0 < (Y != X).mean() < 0.25  # em média 1/8 dos genes sorteados (alguns caem no mesmo valor)


# ------------------------------------------------------------------------------- execução curta

@pytest.mark.parametrize("nome", list(configuracoes()))
def test_cada_configuracao_roda(nome):
    r = rodar(configuracoes()[nome], semente=1, geracoes=5)
    assert len(r["achados_por_geracao"]) == 6  # gerações 0 a 5
    assert 0 <= r["pontos_encontrados"] <= r["tamanho_frente"]
    for p in r["frente_final"]:
        assert conflitos(np.array(p["tabuleiro"]))[0] == p["f1"]
