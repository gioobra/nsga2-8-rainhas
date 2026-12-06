# Resultados (30 sementes, 200 gerações, N = 100; E6 sobre E2)

## Métricas (média ± desvio-padrão)

- **Pontos achados**: pontos da frente verdadeira presentes na população final.
- **IGD**: distância média da frente verdadeira até a frente achada (0 = achou tudo).
- **HV / HV verdadeiro**: hipervolume da frente achada dividido pelo da frente verdadeira (1 = perfeito).
- IGD e HV só são comparáveis entre configurações com a **mesma** frente (inteiro × permutação/random keys).

| Config | Descrição | Frente | Pontos achados | % da frente | IGD | HV / HV verdadeiro | Achou solução das 8 rainhas | Geração da 1ª solução (mediana) |
|---|---|---|---|---|---|---|---|---|
| E1 | inteiro + operadores discretos | inteiro (12 pts) | 8.1 ± 1.1 | 68% | 0.184 ± 0.076 | 0.981 ± 0.011 | 8/30 | 49.5 |
| E2 | inteiro + operadores do artigo (SBX/PM) | inteiro (12 pts) | 7.9 ± 0.9 | 66% | 0.232 ± 0.134 | 0.979 ± 0.016 | 10/30 | 15.0 |
| E2b | inteiro + BLX-α | inteiro (12 pts) | 7.2 ± 1.0 | 60% | 0.332 ± 0.107 | 0.967 ± 0.012 | 0/30 | — |
| E3 | permutação + operadores próprios | permutacao (7 pts) | 7.0 ± 0.0 | 100% | 0.000 ± 0.000 | 1.000 ± 0.000 | 30/30 | 2.0 |
| E4 | random keys + SBX/PM | permutacao (7 pts) | 6.6 ± 0.6 | 94% | 0.006 ± 0.010 | 1.000 ± 0.000 | 30/30 | 2.5 |
| E5 | random keys + BLX-α | permutacao (7 pts) | 7.0 ± 0.0 | 100% | 0.000 ± 0.000 | 1.000 ± 0.000 | 30/30 | 3.0 |
| E6-dup | E2 sem eliminar tabuleiros repetidos | inteiro (12 pts) | 6.4 ± 1.3 | 53% | 0.370 ± 0.134 | 0.966 ± 0.017 | 3/30 | 41.0 |
| E6-pcd | E2 com crowding pcd | inteiro (12 pts) | 7.8 ± 0.9 | 65% | 0.273 ± 0.131 | 0.974 ± 0.016 | 6/30 | 24.5 |

## Testes

| Comparação | Pergunta | Métrica | Mediana A | Mediana B | p (Mann-Whitney, bilateral) |
|---|---|---|---|---|---|
| E1 × E2 | operador discreto × SBX/PM no inteiro | % da frente | 67% | 67% | 0.807 |
| E2 × E2b | SBX × BLX-α no inteiro | % da frente | 67% | 58% | 0.00343 |
| E1 × E2b | operador discreto × BLX-α no inteiro | % da frente | 67% | 58% | 0.00178 |
| E3 × E4 | permutação (OX) × random keys (SBX) | % da frente | 100% | 100% | 0.000298 |
| E4 × E5 | SBX × BLX-α nas random keys | % da frente | 100% | 100% | 0.000298 |
| E2 × E6-dup | eliminar tabuleiros repetidos × não eliminar | % da frente | 67% | 50% | 5.55e-06 |
| E2 × E6-pcd | crowding cd × pcd | % da frente | 67% | 67% | 0.32 |
