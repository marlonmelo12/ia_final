# Modelo do problema, vizinhança e guloso

<!-- Autoria: Integrante 2 (Thiago Sales Macedo) -->

## Representação e função objetivo

Um cenário de otimização (`Cenario`, em `src/roteiro/problema.py`) reúne as coordenadas do ponto de partida `(lat_partida, lon_partida)`, o orçamento de tempo `orcamento_min` (em minutos) e um dicionário de preferências inteiras de 1 a 5 para cada categoria (`museum`, `attraction`, `park`). Uma solução é representada por uma lista ordenada `r = [l_1, l_2, ..., l_k]` de identificadores OSM (`osm_id`) distintos; o ponto de partida `p_0` fica implícito no início e no retorno do percurso.

As distâncias entre pares de coordenadas são calculadas pela fórmula de haversine sobre a esfera de raio médio `6.371,0088 km` (`RAIO_TERRA_KM`) e convertidas para minutos de caminhada à velocidade fixa de `4 km/h` (`VELOCIDADE_KMH`), ou seja, `deslocamento_min = km / 4 * 60`. Na criação do `Avaliador`, pré-calcula-se uma matriz simétrica `(n + 1) x (n + 1)` de tempos de deslocamento entre a partida (índice `0`) e os `n` pontos de interesse na ordem de `data/pois.csv`. Para um roteiro não vazio com `k` visitas (e `0,0 min` para o roteiro vazio), o tempo total e a utilidade são:

- **Tempo total:** `T(r) = d(p_0, l_1) + soma_{i=1..k-1} d(l_i, l_{i+1}) + d(l_k, p_0) + 30 * k`, em que cada visita consome `30 min` (`DURACAO_VISITA_MIN`) e o último termo de deslocamento contabiliza o retorno à partida.
- **Utilidade (função objetivo a maximizar):** `U(r) = soma_{l em r} preferencia[categoria(l)]`.

Um roteiro é considerado **viável** quando todos os seus `osm_id` existem na base carregada, não há repetição de locais (`len(set(r)) == len(r)`, caso A1) e `T(r) <= orcamento_min + 1e-9` (folga numérica `TOLERANCIA_MIN` contra arredondamento de ponto flutuante, caso A2).

O `Avaliador` centraliza o cálculo e mantém um contador único (`avaliacoes`). Apenas `avaliar(roteiro)` incrementa o contador — inclusive quando o candidato é inviável, preservando utilidade e tempo reais para que cada método aplique a política de rejeição (decisão 4 do `PLANEJAMENTO.md`). Consultas auxiliares (`tempo()`, `utilidade()`, `deslocamento_min()`, `tempo_minimo_min()` e `diagnosticar_orcamento()`) não consomem avaliações, assegurando que subida de encosta e têmpera simulada compartilhem exatamente o mesmo limite `MAX_AVALIACOES = 5.000` (caso A7).

Antes da execução dos métodos, `diagnosticar_orcamento()` verifica o caso A3 (orçamento insuficiente): se nenhum local cabe individualmente (`ida + 30 min + volta > orcamento_min`), devolve um diagnóstico com o local mais próximo — desempatado pela ordem de `data/pois.csv` —, o tempo mínimo necessário e quantos minutos faltam, permitindo retornar roteiro vazio com explicação clara e sem exceção.

## Vizinhança

O módulo `src/roteiro/vizinhanca.py` define três operadores imutáveis, que sempre devolvem uma nova lista sem alterar o roteiro recebido:

1. **Inserção (`inserir`):** inclui um local ainda ausente do roteiro em qualquer posição `0..k`, preservando por construção a ausência de duplicatas (caso A1).
2. **Remoção (`remover`):** retira o local de uma posição `0..k-1`, liberando orçamento para alternativas de maior interesse ou menor desvio.
3. **Troca (`trocar`):** permuta os locais em duas posições distintas `i != j`, alterando a ordem de visitação sem mudar o conjunto de locais e podendo reduzir o tempo de deslocamento.

A função `movimentos_aplicaveis()` determina os movimentos válidos conforme o estado corrente: apenas `inserir` no roteiro vazio; `inserir` e `remover` quando há um único local; os três movimentos entre `2` e `n - 1` locais; e `remover` e `trocar` quando todos os `n` locais já estão incluídos. `sortear_movimento()` e `vizinho_aleatorio()` escolhem uniformemente um movimento aplicável e seus parâmetros usando apenas sorteios de inteiros, aceitando tanto `random.Random` quanto `numpy.random.Generator` de forma reprodutível para a mesma semente (base do caso A6). A vizinhança não filtra viabilidade de tempo: todo vizinho gerado é submetido a `Avaliador.avaliar()` para contabilização justa.

## Construção gulosa

A referência determinística (`src/roteiro/guloso.py`) inicia com o roteiro vazio e, a cada passo, testa todos os locais ainda não visitados em todas as `k + 1` posições possíveis de inserção. Cada candidato passa por `avaliador.avaliar()`, de modo que o número de avaliações do guloso também fica registrado. Entre os candidatos viáveis, seleciona-se o de maior razão de eficiência:

`razao = preferencia[local] / (tempo_candidato - tempo_atual)`

Como o acréscimo de tempo inclui os `30 min` da visita mais o desvio no trajeto, o denominador é sempre positivo. Empates (dentro de uma margem `_EPS = 1e-12` contra ruído numérico) mantêm o primeiro candidato encontrado, seguindo a ordem de `data/pois.csv` e a menor posição de inserção, o que torna a saída completamente determinística. O algoritmo termina quando nenhum local restante cabe em nenhuma posição (solução maximal por inserção).

Nos dez cenários fixados em `data/cenarios.csv` — quatro de `120 min`, três de `180 min` e três de `240 min`, cobrindo perfis voltados a museus, parques, atrações e equilibrado —, a construção gulosa gerou `10/10` roteiros viáveis (entre `2` e `7` visitas), com utilidade média de `18,70` pontos (mínimo `9,0` no C04 e máximo `30,0` nos C08 e C09), gastando em média `298,0` avaliações (`112` a `552`) e mediana de `0,90 ms` por cenário. Por ser construtiva e míope, porém, não remove nem reordena escolhas anteriores: no cenário C07 (Ponte dos Pescadores, `180 min`, foco em atrações), o guloso estaciona em `15` pontos com `3` visitas, enquanto a têmpera simulada atinge `17` pontos com `4` visitas em três das cinco sementes.

## Verificação automatizada

Os testes unitários em `tests/test_problema.py` e `tests/test_vizinhanca.py` cobrem os casos de aceitação do núcleo do modelo sem acesso à internet: distância de haversine conferida analiticamente com erro inferior a `1 m`, tempo total com retorno e sensibilidade à ordem (A2), fronteira exata do orçamento, rejeição de duplicatas e de locais desconhecidos, contagem e zeragem de avaliações, diagnóstico de orçamento insuficiente (A3), imutabilidade e passeios aleatórios de `2.000` passos sem repetição na vizinhança (A1), reprodutibilidade por semente e maximalidade/determinismo da construção gulosa.
