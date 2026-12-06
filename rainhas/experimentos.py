"""Configurações E1–E6 do plano e a execução em várias sementes.

Uso:
    uv run python -m rainhas.experimentos                      # tudo, 30 sementes
    uv run python -m rainhas.experimentos --configs E1 E2 --sementes 5
    uv run python -m rainhas.experimentos --base-e6 E2b        # muda a base do E6

Saída: ``resultados/execucoes.json`` (uma entrada por configuração × semente).
"""

import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.core.callback import Callback
from pymoo.indicators.hv import HV
from pymoo.indicators.igd import IGD
from pymoo.operators.crossover.ox import OrderCrossover
from pymoo.operators.crossover.sbx import SBX
from pymoo.operators.crossover.ux import UX
from pymoo.operators.mutation.gauss import GM
from pymoo.operators.mutation.pm import PM
from pymoo.operators.repair.rounding import RoundingRepair
from pymoo.operators.sampling.rnd import FloatRandomSampling, IntegerRandomSampling, PermutationRandomSampling
from pymoo.operators.survival.rank_and_crowding import RankAndCrowding
from pymoo.optimize import minimize
from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting

from rainhas.frente_verdadeira import FRENTE_DA_REPRESENTACAO, carregar, como_matriz, pontos_encontrados
from rainhas.operadores import BLX, ResetAleatorio, Swap, eliminacao_de_tabuleiros_repetidos
from rainhas.problema import OitoRainhas

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "resultados"
ARQUIVO = RESULTADOS / "execucoes.json"

# Parâmetros do plano (seção 5).
POP = 100
GERACOES = 200
P_CRUZAMENTO = 0.9
# p_m = 1/8 por gene: é o padrão do pymoo (prob_var = 1/n_var) e dos operadores de rainhas/operadores.py.

# Gerações guardadas por inteiro (F de toda a população) para os gráficos de evolução.
GERACOES_FOTO = (0, 5, 10, 20, 50, 100, 200)

# Ponto de referência do hipervolume: um pouco pior que o pior valor possível de cada objetivo
# (28 pares em conflito; 8 rainhas nos cantos dão ≈ 39,6 de distância).
REF_HV = np.array([29.0, 40.0])


@dataclass
class Config:
    nome: str
    representacao: str
    cruzamento: str
    mutacao: str
    descricao: str
    eliminar_duplicatas: bool = True
    crowding: str = "cd"
    _fabrica: dict = field(default=None, repr=False)


def _operadores(nome):
    """Amostragem, cruzamento e mutação de cada configuração base (criados novos a cada execução)."""
    if nome == "E1":
        return IntegerRandomSampling(), UX(prob=P_CRUZAMENTO), ResetAleatorio()
    if nome == "E2":
        return (
            IntegerRandomSampling(),
            SBX(prob=P_CRUZAMENTO, eta=15, vtype=float, repair=RoundingRepair()),
            PM(prob=1.0, eta=20, vtype=float, repair=RoundingRepair()),
        )
    if nome == "E2b":
        return (
            IntegerRandomSampling(),
            BLX(alpha=0.5, prob=P_CRUZAMENTO, vtype=float, repair=RoundingRepair()),
            GM(sigma=0.15, prob=1.0, vtype=float, repair=RoundingRepair()),
        )
    if nome == "E3":
        return PermutationRandomSampling(), OrderCrossover(prob=P_CRUZAMENTO), Swap()
    if nome == "E4":
        return FloatRandomSampling(), SBX(prob=P_CRUZAMENTO, eta=15), PM(prob=1.0, eta=20)
    if nome == "E5":
        return FloatRandomSampling(), BLX(alpha=0.5, prob=P_CRUZAMENTO), GM(sigma=0.1, prob=1.0)
    raise ValueError(nome)


BASES = {
    "E1": Config("E1", "inteiro", "uniforme", "reset aleatório", "inteiro + operadores discretos"),
    "E2": Config("E2", "inteiro", "SBX + arred.", "PM + arred.", "inteiro + operadores do artigo (SBX/PM)"),
    "E2b": Config("E2b", "inteiro", "BLX-α + arred.", "gaussiana + arred.", "inteiro + BLX-α"),
    "E3": Config("E3", "permutacao", "OX", "swap", "permutação + operadores próprios"),
    "E4": Config("E4", "random_keys", "SBX", "PM", "random keys + SBX/PM"),
    "E5": Config("E5", "random_keys", "BLX-α", "gaussiana", "random keys + BLX-α"),
}


def configuracoes(base_e6="E2"):
    """E1–E5 e as duas variantes do E6 sobre a base escolhida.

    A própria base já é o caso "com eliminação de duplicatas + crowding cd", então o E6 só precisa
    das duas mudanças.
    """
    configs = dict(BASES)
    b = BASES[base_e6]
    configs["E6-dup"] = Config(
        "E6-dup", b.representacao, b.cruzamento, b.mutacao,
        f"{base_e6} sem eliminar tabuleiros repetidos", eliminar_duplicatas=False,
    )
    configs["E6-pcd"] = Config(
        "E6-pcd", b.representacao, b.cruzamento, b.mutacao,
        f"{base_e6} com crowding pcd", crowding="pcd",
    )
    for c in ("E6-dup", "E6-pcd"):
        configs[c]._fabrica = base_e6
    return configs


class Registro(Callback):
    """Guarda, a cada geração, os pontos da frente achados; e F inteiro nas gerações de foto."""

    def __init__(self, frente):
        super().__init__()
        self.frente = frente
        self.achados_por_geracao = []
        self.fotos = {}
        self.primeira_solucao = None  # primeira geração com um tabuleiro sem conflitos

    def notify(self, algorithm):
        geracao = algorithm.n_gen - 1  # n_gen = 1 é a população inicial: geração 0
        F = algorithm.pop.get("F")
        self.achados_por_geracao.append(pontos_encontrados(F, self.frente))
        if self.primeira_solucao is None and np.any(F[:, 0] == 0):
            self.primeira_solucao = geracao
        if geracao in GERACOES_FOTO:
            self.fotos[geracao] = F.round(6).tolist()


def rodar(config, semente, geracoes=GERACOES, base_e6="E2"):
    """Uma execução do NSGA-II. Devolve um dicionário só com tipos simples (vai para JSON)."""
    problema = OitoRainhas(config.representacao)
    amostragem, cruzamento, mutacao = _operadores(config._fabrica or config.nome)

    algoritmo = NSGA2(
        pop_size=POP,
        sampling=amostragem,
        crossover=cruzamento,
        mutation=mutacao,
        survival=RankAndCrowding(crowding_func=config.crowding),
        eliminate_duplicates=eliminacao_de_tabuleiros_repetidos(problema) if config.eliminar_duplicatas else False,
    )

    nome_frente = FRENTE_DA_REPRESENTACAO[config.representacao]
    frente = carregar()[nome_frente]
    registro = Registro(frente)

    inicio = time.perf_counter()
    res = minimize(problema, algoritmo, ("n_gen", geracoes + 1), seed=semente, callback=registro, verbose=False)
    segundos = time.perf_counter() - inicio

    pop = res.algorithm.pop
    F = pop.get("F")
    tabuleiros = problema.decodificar(pop.get("X"))
    nd = NonDominatedSorting().do(F, only_non_dominated_front=True)
    F_nd = F[nd]

    pf = como_matriz(frente)
    return {
        "config": config.nome,
        "semente": semente,
        "representacao": config.representacao,
        "frente": nome_frente,
        "tamanho_frente": len(frente),
        "pontos_encontrados": pontos_encontrados(F, frente),
        "igd": float(IGD(pf).do(F_nd)),
        "hv": float(HV(ref_point=REF_HV).do(F_nd)),
        "hv_verdadeiro": float(HV(ref_point=REF_HV).do(pf)),
        "primeira_solucao": registro.primeira_solucao,
        "tabuleiros_distintos": int(len(np.unique(tabuleiros, axis=0))),
        "achados_por_geracao": registro.achados_por_geracao,
        "fotos": registro.fotos,
        "frente_final": [
            {"f1": int(F[i, 0]), "f2": float(F[i, 1]), "tabuleiro": tabuleiros[i].tolist()} for i in nd
        ],
        "segundos": segundos,
    }


def _tarefa(args):
    nome, semente, geracoes, base_e6 = args
    return rodar(configuracoes(base_e6)[nome], semente, geracoes, base_e6)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--configs", nargs="+", help="padrão: todas")
    parser.add_argument("--sementes", type=int, default=30)
    parser.add_argument("--geracoes", type=int, default=GERACOES)
    parser.add_argument("--base-e6", default="E2", choices=list(BASES))
    parser.add_argument("--processos", type=int, default=os.cpu_count())
    args = parser.parse_args()

    configs = configuracoes(args.base_e6)
    nomes = args.configs or list(configs)
    tarefas = [(n, s, args.geracoes, args.base_e6) for n in nomes for s in range(1, args.sementes + 1)]
    print(f"{len(tarefas)} execuções ({len(nomes)} configurações × {args.sementes} sementes)...")

    inicio = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.processos) as pool:
        execucoes = list(pool.map(_tarefa, tarefas))
    print(f"pronto em {time.perf_counter() - inicio:.0f} s")

    RESULTADOS.mkdir(exist_ok=True)
    anteriores = json.loads(ARQUIVO.read_text())["execucoes"] if ARQUIVO.exists() else []
    novas = {(e["config"], e["semente"]) for e in execucoes}
    mantidas = [e for e in anteriores if (e["config"], e["semente"]) not in novas]
    ARQUIVO.write_text(json.dumps(
        {"base_e6": args.base_e6, "geracoes": args.geracoes, "execucoes": mantidas + execucoes},
        ensure_ascii=False,
    ))
    print(f"salvo em {ARQUIVO}")


if __name__ == "__main__":
    main()
