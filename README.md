# NSGA-II nas 8 rainhas

Estudo de **como modelar** um problema para o NSGA-II, usando as 8 rainhas como exemplo e o
[pymoo](https://pymoo.org) como implementação do algoritmo.

> Status: em planejamento. Nada implementado ainda.

## O problema

Sozinhas, as 8 rainhas não são um problema multiobjetivo: ou o tabuleiro tem ataques, ou não tem.
Para haver uma frente de Pareto, o estudo usa dois objetivos que brigam entre si:

- **f₁**: número de pares de rainhas que se atacam (mesma linha ou diagonal). Minimizar.
- **f₂**: soma das distâncias euclidianas de cada rainha ao centro do tabuleiro (3,5; 3,5). Minimizar.

Para chegar perto do centro, as rainhas se amontoam e se atacam. Para não se atacarem, elas precisam
se espalhar. A frente verdadeira foi calculada por força bruta, então dá para medir exatamente quanto
dela o NSGA-II encontra.

## O que é comparado

| Representação | Papel | Frente verdadeira |
|---|---|---|
| **Inteiro** (`x[i]` = linha da rainha na coluna `i`, pode repetir) | principal | 12 pontos |
| **Permutação** (igual, sem repetir) | contraste | 7 pontos |
| **Random keys** (vetor real, decodificado pela ordem dos valores) | contraste | 7 pontos |

A representação **muda o próprio problema**: a permutação proíbe empilhar rainhas na mesma linha, e
por isso a frente dela é diferente da frente do inteiro.

| Experimento | Representação | Cruzamento | Mutação |
|---|---|---|---|
| E1 | inteiro | uniforme | reset aleatório |
| E2 | inteiro | SBX + arredondamento | polinomial + arredondamento |
| E2b | inteiro | BLX-α + arredondamento | gaussiana + arredondamento |
| E3 | permutação | OX | swap |
| E4 | random keys | SBX | polinomial |
| E5 | random keys | BLX-α | gaussiana |
| E6 | melhor das anteriores | | com/sem eliminar duplicatas; crowding `cd` × `pcd` |

Parâmetros: N = 100, 200 gerações, p_c = 0,9, p_m = 1/8 por gene, 30 sementes por configuração.
Métricas: pontos da frente encontrados, IGD, hipervolume e taxa de sucesso no extremo f₁ = 0.

## Estrutura

```
rainhas/      código do estudo (problema, representações, operadores, experimentos, gráficos)
resultados/   figuras e tabelas geradas (não versionadas)
```

## Como rodar

Requer Python 3.12+.

```bash
uv sync                  # ou: python -m venv .venv && .venv/bin/pip install -e .
```

## Referências

- Deb, K. et al. (2002). *A fast and elitist multiobjective genetic algorithm: NSGA-II.* IEEE TEC 6(2).
- Blank, J. & Deb, K. (2020). *pymoo: Multi-Objective Optimization in Python.* IEEE Access 8.
- Bean, J. C. (1994). *Genetics and random keys for sequencing and optimization.* ORSA J. on Computing 6(2).
- Eiben, A. E. & Smith, J. E. *Introduction to Evolutionary Computing*, cap. 4.

## Licença

[MIT](LICENSE)
