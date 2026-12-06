# NSGA-II nas 8 rainhas

Estudo de **como modelar** um problema para o NSGA-II, usando as 8 rainhas como exemplo e o
[pymoo](https://pymoo.org) como implementação do algoritmo. O NSGA-II em si não muda: o que se compara
são as **representações** (como o tabuleiro é guardado) e os **operadores** (como ele é modificado).

## O problema

Sozinhas, as 8 rainhas não são um problema multiobjetivo: ou o tabuleiro tem ataques, ou não tem.
Para haver uma frente de Pareto, o estudo usa dois objetivos que brigam entre si:

- **f₁**: número de pares de rainhas que se atacam (mesma linha ou diagonal). Minimizar.
- **f₂**: soma das distâncias euclidianas de cada rainha ao centro do tabuleiro (3,5; 3,5). Minimizar.

Para chegar perto do centro, as rainhas se amontoam e se atacam. Para não se atacarem, elas precisam
se espalhar. A frente verdadeira é calculada por força bruta (`rainhas/frente_verdadeira.py`), então dá
para medir exatamente quanto dela o NSGA-II encontra.

![A representação muda o problema](resultados/figuras/slide_r3_frentes.png)

## O que é comparado

| Representação | Papel | Frente verdadeira |
|---|---|---|
| **Inteiro** (`x[i]` = linha da rainha na coluna `i`, pode repetir) | principal | 12 pontos |
| **Permutação** (igual, sem repetir) | contraste | 7 pontos |
| **Random keys** (vetor real, decodificado pela ordem dos valores) | contraste | 7 pontos |

A representação **muda o próprio problema**: a permutação proíbe empilhar rainhas na mesma linha, e
por isso a frente dela é diferente da frente do inteiro. Random keys sempre decodificam numa
permutação, então têm a mesma frente que ela.

| Experimento | Representação | Cruzamento | Mutação |
|---|---|---|---|
| E1 | inteiro | uniforme | reset aleatório |
| E2 | inteiro | SBX + arredondamento | polinomial + arredondamento |
| E2b | inteiro | BLX-α + arredondamento | gaussiana + arredondamento |
| E3 | permutação | OX | swap |
| E4 | random keys | SBX | polinomial |
| E5 | random keys | BLX-α | gaussiana |
| E6-dup | E2 sem eliminar tabuleiros repetidos | | |
| E6-pcd | E2 com crowding `pcd` | | |

Parâmetros: N = 100, 200 gerações, p_c = 0,9, p_m = 1/8 por gene, 30 sementes por configuração.
Duplicatas são eliminadas comparando o **tabuleiro** (e não o genótipo), o que importa nas random keys.

## Resultados (30 sementes)

| Config | % da frente achada | Achou uma solução das 8 rainhas |
|---|---|---|
| E1 inteiro, uniforme / reset | 68% | 8/30 |
| E2 inteiro, SBX / PM | 66% | 10/30 |
| E2b inteiro, BLX-α / gaussiana | 60% | 0/30 |
| E3 permutação, OX / swap | 100% | 30/30 |
| E4 random keys, SBX / PM | 94% | 30/30 |
| E5 random keys, BLX-α / gaussiana | 100% | 30/30 |
| E6-dup (E2 sem eliminar repetidos) | 53% | 3/30 |
| E6-pcd (E2 com crowding pcd) | 65% | 6/30 |

Tabela completa, com IGD, hipervolume e testes de Mann-Whitney: [`resultados/tabela.md`](resultados/tabela.md).

O que dá para tirar disso:

- **Permutação e random keys acham a frente delas quase sempre e rápido.** Elas já começam com "uma
  rainha por linha" garantido, e o espaço de busca é pequeno (8! = 40.320 tabuleiros).
- **O inteiro vê a frente completa, mas acha só cerca de 2/3 dela em 200 gerações.** O lado compacto
  sai sempre. O lado espalhado, perto da solução das 8 rainhas, é raro, porque o inteiro precisa
  descobrir sozinho o "uma por linha" que a permutação ganha de graça (8⁸ ≈ 16,7 milhões de
  tabuleiros). Com 1.000 gerações o E1 chega a ~83% e acha uma solução das 8 rainhas em 9 de 10 sementes:
  ele é mais **lento**, não incapaz.
- **No inteiro, SBX não ganha do operador discreto** (E1 × E2: p = 0,81), e o **BLX-α é o pior** (E2 ×
  E2b: p = 0,003).
- **Eliminar tabuleiros repetidos é essencial** (E2 × E6-dup: p < 0,001). Sem isso a população se
  enche de cópias. O crowding `pcd` não muda o resultado (p = 0,32).

![Comparação das configurações](resultados/figuras/comparacao_configs.png)

## Como rodar

Requer [uv](https://docs.astral.sh/uv/) (ou Python 3.12+ com `pip install -e .`).

```bash
uv sync                                       # cria o ambiente
uv run python -m rainhas.frente_verdadeira    # frente verdadeira por força bruta (~3 s; já vem pronta em rainhas/dados/)
uv run python -m rainhas.experimentos         # E1–E6, 30 sementes (~1 min em paralelo)
uv run python -m rainhas.analise              # resultados/tabela.md
uv run python -m rainhas.graficos             # resultados/figuras/*.png
uv run pytest                                 # testes
```

Opções úteis: `--configs E1 E2`, `--sementes 5`, `--geracoes 1000`, `--base-e6 E1`
(veja `uv run python -m rainhas.experimentos --help`).

## Estrutura

```
rainhas/
  problema.py            objetivos, decodificação das três representações, classe Problem do pymoo
  frente_verdadeira.py   força bruta (8⁸ e 8!) e a comparação "quantos pontos achou"
  operadores.py          BLX-α, reset aleatório, swap e eliminação de tabuleiros repetidos
  experimentos.py        configurações E1–E6 e execução paralela
  analise.py             tabela de métricas e testes de Mann-Whitney
  graficos.py            figuras para slides
  dados/                 frente verdadeira pré-calculada
resultados/
  tabela.md, figuras/    gerados (execucoes.json não é versionado)
tests/
```

## Figuras para slides

| Arquivo | O que mostra |
|---|---|
| `slide_r1_representacoes.png` | o mesmo tabuleiro guardado de três jeitos |
| `slide_r2_mexer_pouco.png` | a mesma mudança pequena em cada representação |
| `slide_r3_frentes.png` | a representação muda o problema |
| `frente_com_tabuleiros.png` | cada ponto da frente é um tabuleiro |
| `evolucao_E*.png` | a população se aproximando da frente (gerações 0, 10, 50, 200; semente mediana) |
| `pontos_achados_inteiro.png` | quais pontos da frente o inteiro acha, e quais não |
| `comparacao_configs.png` | fração da frente achada por configuração |
| `convergencia.png` | fração da frente achada ao longo das gerações |

## Referências

- Deb, K. et al. (2002). *A fast and elitist multiobjective genetic algorithm: NSGA-II.* IEEE TEC 6(2).
- Blank, J. & Deb, K. (2020). *pymoo: Multi-Objective Optimization in Python.* IEEE Access 8.
- Bean, J. C. (1994). *Genetics and random keys for sequencing and optimization.* ORSA J. on Computing 6(2).
- Eshelman, L. J. & Schaffer, J. D. (1993). *Real-coded genetic algorithms and interval-schemata.* FOGA 2. (BLX-α)
- Kukkonen, S. & Deb, K. (2006). *Improved pruning of non-dominated solutions based on crowding distance for bi-objective optimization problems.* CEC 2006. (`pcd`)
- Eiben, A. E. & Smith, J. E. *Introduction to Evolutionary Computing*, cap. 4.

## Licença

[MIT](LICENSE)
