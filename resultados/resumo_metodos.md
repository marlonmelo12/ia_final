# Resumo geral dos métodos

Gerado automaticamente por `scripts/experimentos.py` a partir de `experimento.csv`.

| Método | Utilidade média | Roteiros viáveis | Avaliações médias | Mediana do tempo por execução |
|---|---:|---:|---:|---:|
| Guloso | 18.70 (DP 7.32) | 10/10 | 298.0 | 0.79 ms |
| Subida de encosta | 16.46 (DP 5.25) | 50/50 | 2,899.7 | 13.17 ms |
| Têmpera simulada | 17.50 (DP 6.19) | 50/50 | 4,163.0 | 23.53 ms |

Parâmetros e limite por método:

- **Guloso**: referência gulosa; limite de avaliações: não se aplica.
- **Subida de encosta**: {"n_reinicios": 60, "vizinhos_por_passo": 15}; limite de avaliações: 5000.
- **Têmpera simulada**: {"resfriamento": 0.998, "t_inicial": 4.0, "t_minima": 0.001}; limite de avaliações: 5000.
