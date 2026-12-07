# Otimizador de Roteiros Turísticos em Fortaleza

**Relatório Técnico — Trabalho Final de Inteligência Artificial**  
Universidade Federal do Ceará (UFC) — Campus Crateús · Prof. Wellington Franco · Dezembro de 2026

**Equipe (Questão 2):**  
- Marlon Melo Moura (553245) — Dados e integração final  
- Thiago Sales Macedo (558550) — Modelo do problema, vizinhança e guloso  
- Josué Alexandre de Araújo (553277) — Busca local e experimentos  
- Lívia Coelho Muniz (553230) — Interface web e validação  
- Nelson Aguiar Sales (538602) — Persistência, qualidade e reprodução  

---

## 1. Problema e Critérios de Decisão

O problema consiste em montar uma sequência ordenada de visitas turísticas em Fortaleza a partir de um ponto de partida escolhido pelo usuário, respeitando um orçamento total de tempo e maximizando o interesse total do visitante. A tarefa exige busca e otimização combinatória: escolher um subconjunto de locais distintos e sua ordem de visitação envolve compromisso entre o ganho de preferência de cada parada e o tempo gasto no deslocamento (incluindo o retorno ao ponto inicial). Um local distante com alta preferência pode inviabilizar duas visitas próximas que, somadas, gerariam maior utilidade.

Cada estado (solução candidata) é representado por uma lista ordenada $r = [l_1, l_2, \dots, l_k]$ de identificadores OSM (`osm_id`) distintos, ficando o ponto de partida $p_0$ implícito nas duas extremidades. O critério que orienta a decisão é a maximização da soma das preferências das categorias visitadas (utilidade $U(r)$), sujeita à restrição de tempo total $T(r) \le \text{orçamento}$ (com visitas de 30 minutos e deslocamento geodésico a 4 km/h) e à ausência de repetições. A qualidade da solução é medida pela utilidade alcançada, viabilidade, número de avaliações da função objetivo consumidas (orçamento comum de 5.000 avaliações), estabilidade entre sementes (média e desvio-padrão) e tempo computacional.

---

## 2. Fonte e Qualidade dos Dados

Os pontos de interesse vêm do **OpenStreetMap (OSM)**, consultado com `osmnx.features_from_place("Fortaleza, Ceará, Brazil", tags)` (OSMnx 2.2.0) em **26/11/2026 às 16:14 (UTC-3)**, utilizando as tags `tourism=museum`, `tourism=attraction` e `leisure=park`. Os dados seguem a licença **Open Database License (ODbL) 1.0**, com atribuição "© OpenStreetMap contributors". O arquivo bruto (`data/raw/pois_osm.geojson`, fora do Git) possui SHA-256 `45079035c73ea1c4dcc1000c4a8f4871829a73f9e60cdbbc41abc502a5a6c1e2`, e o recorte versionado `data/pois.csv` possui SHA-256 `2b01436b39d59edfa3eebc6375b75ea50aec38078174097753e04238f4732dab`.

A consulta retornou **651 elementos** (19 museus, 11 atrações e 621 parques; 616 polígonos, 18 pontos, 16 multipolígonos e 1 linha). O script `scripts/baixar_dados.py` aplica cinco passos determinísticos:

1. **Prioridade de categoria:** quando um elemento possui múltiplas tags válidas, prevalece a ordem `museum` > `attraction` > `park`.
2. **Filtro de nome:** descarta elementos sem a tag `name`, restando **313** de 651.
3. **Ponto representativo:** polígonos são convertidos para um ponto interno garantido via `representative_point()` do Shapely.
4. **Remoção de duplicados:** ocorrências com o mesmo nome (sem distinção de caixa) a menos de 200 m são unificadas, restando **304** locais.
5. **Seleção dos 20 locais:** ordenação pela distância de haversine até a Praça do Ferreira $(-3{,}7275, -38{,}5275)$, reservando até 4 locais por categoria e completando as 20 vagas com os mais próximos em geral. O recorte final contém **7 museus, 4 atrações e 9 parques**, todos no Centro e na Praia de Iracema (até ~2,6 km da Praça do Ferreira).

**Limites de qualidade da base:** mais da metade dos elementos brutos (338) não possuía nome no OSM; há baixa cobertura de atrações (11 no município); dois registros distintos a cerca de 40 m (*Fortaleza de Nossa Senhora da Assunção* e *Forte Schoonenborch*) marcam o mesmo sítio histórico com nomes diferentes e permanecem separados; e a base não informa horários de funcionamento ou ingressos.

---

## 3. Representação, Vizinhança e Construção Gulosa

Um cenário (`Cenario`, em `src/roteiro/problema.py`) define `(lat_partida, lon_partida)`, `orcamento_min` e preferências inteiras de 1 a 5 por categoria. As distâncias são calculadas pela fórmula de haversine ($R = 6.371,0088\text{ km}$) e convertidas em minutos a $4\text{ km/h}$ ($\text{km}/4 \times 60$). O `Avaliador` pré-computa uma matriz simétrica $(n+1)\times(n+1)$ entre a partida e os $n=20$ POIs. Para um roteiro não vazio com $k$ visitas:

$$T(r) = d(p_0, l_1) + \sum_{i=1}^{k-1} d(l_i, l_{i+1}) + d(l_k, p_0) + 30k, \qquad U(r) = \sum_{l \in r} \text{preferencia}[\text{categoria}(l)]$$

O roteiro é **viável** se todos os `osm_id` existem, não há repetições (caso A1) e $T(r) \le \text{orcamento\_min} + 10^{-9}$ (caso A2). Apenas `Avaliador.avaliar()` incrementa o contador único `avaliacoes` (inclusive para candidatos inviáveis), garantindo igualdade de esforço entre os métodos estocásticos até o limite `MAX_AVALIACOES = 5000` (caso A7). Antes da busca, `diagnosticar_orcamento()` verifica se ao menos um local cabe individualmente (ida + 30 min + volta); caso contrário, retorna roteiro vazio com explicação clara do local mais próximo e dos minutos faltantes (caso A3).

A vizinhança (`src/roteiro/vizinhanca.py`) implementa três operadores imutáveis: **inserção** de local ausente em qualquer posição $0 \dots k$; **remoção** de uma posição $0 \dots k-1$; e **troca** entre duas posições distintas $i \ne j$. Os operadores garantem ausência de duplicatas por construção e usam sorteios inteiros reprodutíveis por semente.

A **construção gulosa** (`src/roteiro/guloso.py`) serve como referência determinística: parte do roteiro vazio e, a cada passo, avalia todas as inserções viáveis disponíveis, escolhendo a de maior razão $\text{preferência} / \Delta T$. Empates preservam a ordem de `data/pois.csv` e a menor posição. Nos 10 cenários de `data/cenarios.csv`, o guloso gerou 10/10 soluções viáveis, com utilidade média de **18,70**, gastando em média **298,0 avaliações** em **0,90 ms**.

---

## 4. Busca Local, Arquitetura e Interface

### Algoritmos de Busca Local

Ambos os métodos estocásticos partem de uma solução inicial aleatória viável (embaralhando os locais e inserindo sequencialmente enquanto houver tempo) e preservam a melhor solução viável visitada dentro do teto de **5.000 avaliações**:

- **Subida de encosta com reinícios (`src/roteiro/subida_encosta.py`):** em cada passo, amostra `15` vizinhos e seleciona o melhor viável (desempatando pelo menor tempo total). Se não houver melhora, reinicia com outro roteiro aleatório viável, até `60` reinícios ou `5.000` avaliações.
- **Têmpera simulada (`src/roteiro/tempera.py`):** aceita todo vizinho viável com $\Delta U \ge 0$ e aceita pioras ($\Delta U < 0$) com probabilidade $\exp(\Delta U / T)$. Parte de $T_0 = 4{,}0$, com resfriamento $T \leftarrow 0{,}998 \cdot T$ por tentativa e parada em $T_{\min} = 0{,}001$ ou `5.000` avaliações.

### Arquitetura e Interface Web

A arquitetura separa claramente obtenção de dados (`dados.py`), contratos (`contratos.py`), núcleo de IA (`problema.py`, `vizinhanca.py`, `guloso.py`, `subida_encosta.py`, `tempera.py`), orquestração única (`otimizar.py`), persistência em SQLite (`persistencia.py`, gravando `execucoes.db`) e interface web em Streamlit + `pydeck` (`app/app.py`). Como o script experimental e a interface passam por `otimizar()`, ambos produzem saídas idênticas para o mesmo cenário e semente (caso A5).

A interface oferece: (1) configuração lateral da partida, orçamento, preferências, método, semente e modo de mapa offline; (2) aba *Montar roteiro* com métricas, explicação, tabela de horários e mapa do circuito; (3) aba *Comparar métodos* executando os três algoritmos lado a lado; (4) exportação em CSV e JSON preservando o cenário mesmo em roteiros vazios; e (5) aba *Histórico* integrada ao SQLite com exportação em JSON. Erros de entrada (como coordenadas fora de Fortaleza ou orçamento negativo) são tratados por `EntradaInvalida` e exibidos sem *traceback* (caso A8).

---

## 5. Protocolo Experimental e Resultados

O arquivo `data/cenarios.csv` fixa **10 cenários** (quatro de 120 min, três de 180 min e três de 240 min) cobrindo perfis focados em museus, atrações, parques e perfil equilibrado. Primeiro, realizou-se o **ajuste de hiperparâmetros** (`resultados/ajuste.csv`) com as **sementes 100 a 104** (3 configurações por método), fixando os parâmetros em `contratos.py` antes da rodada final. O experimento final (`scripts/experimentos.py`) executou as **sementes 0 a 4** nos 10 cenários (110 execuções: 10 do guloso + 50 da subida + 50 da têmpera), medindo o tempo pela mediana de 3 execuções em Python 3.12.3 (Windows 11, AMD64).

| Método | Utilidade média | Roteiros viáveis | Avaliações médias | Mediana do tempo |
|---|---:|---:|---:|---:|
| Guloso | 18,70 | 10/10 (100%) | 298,0 | 0,90 ms |
| Subida de encosta com reinícios | 16,48 | 50/50 (100%) | 2.894,3 | 15,64 ms |
| Têmpera simulada | 17,50 | 50/50 (100%) | 4.163,0 | 25,08 ms |

**Análise e exemplos de falha:** O guloso obteve a maior média geral e, no cenário C09 (Praça da Bandeira, 240 min, foco em parques), atingiu 30 pontos contra médias de 23,8 (subida) e 26,4 (têmpera), mostrando que em instâncias com muitos pontos próximos a heurística razão-benefício/tempo já constrói soluções muito fortes e a busca puramente aleatória na vizinhança tem dificuldade de superá-la em 5.000 avaliações. Por outro lado, no cenário C07 (Ponte dos Pescadores, 180 min, foco em atrações), o guloso estaciona em 15 pontos (3 visitas), enquanto a têmpera alcança média de 16,2 (dp = 1,10) e chega a **17 pontos com 4 visitas** em 3 das 5 sementes, demonstrando o valor da busca local para escapar de ótimos locais miópicos. No cenário C03, todos os métodos empataram em 10 pontos (2 visitas), mas as buscas encontraram duas sequências distintas com mesma utilidade.

---

## 6. Limitações, Verificação e Conclusão

**Limitações:** (1) distância geodésica em linha reta e velocidade fixa de 4 km/h subestimam o tempo real pelas ruas; (2) duração fixa de 30 min por visita e preferência por categoria simplificam o comportamento turístico; (3) cobertura desigual no OSM (poucas atrações) e concentração geográfica no Centro/Praia de Iracema; (4) os resultados avaliam heurísticas em 10 cenários e 5 sementes, sem garantia de otimalidade global.

**Verificação e reprodução:** Os casos de aceitação A1 a A10 foram automatizados em `tests/`. A suíte unitária e de integração (`test_contratos.py`, `test_dados.py`, `test_metodos.py`, `test_otimizar.py`, `test_persistencia.py`, `test_problema.py` e `test_vizinhanca.py`) contabilizou **96 testes aprovados**, além da verificação de igualdade script–interface (A5) no cenário C07 e execução validada no GitHub Actions em Ubuntu com Python 3.11.

**Conclusão:** O sistema atende integralmente aos requisitos da Questão 2, funcionando de ponta a ponta (coleta determinística offline, núcleo de busca implementado pela equipe, interface web interativa com comparação e exportação, persistência em SQLite e protocolo experimental reproduzível).

---

## 7. Contribuições Individuais e Referências

- **Marlon Melo Moura (553245):** obtenção e preparação dos dados OSM (`dados.py`, `baixar_dados.py`, `data/pois.csv`), documentação `DADOS.md`, seção `01_dados.md`, revisão e integração final do repositório.
- **Thiago Sales Macedo (558550):** modelagem do problema (`problema.py`), operadores de vizinhança (`vizinhanca.py`), construção gulosa (`guloso.py`), cenários (`data/cenarios.csv`), testes e seção `02_modelo.md`.
- **Josué Alexandre de Araújo (553277):** implementação da subida de encosta com reinícios (`subida_encosta.py`) e têmpera simulada (`tempera.py`), script e gráficos experimentais (`experimentos.py`, `resultados/`) e seção `03_metodos_resultados.md`.
- **Lívia Coelho Muniz (553230):** validação e fachada `otimizar.py`, interface web Streamlit + `pydeck` (`app/app.py`), capturas de tela e seção `04_interface.md`.
- **Nelson Aguiar Sales (538602):** camada de persistência SQLite (`persistencia.py`), contratos e qualidade (`contratos.py`, `ENTREGA_FINAL.md`, `README.md`), testes de igualdade/persistência e seção `05_reproducao.md`.

**Referências:**
1. RUSSELL, S.; NORVIG, P. *Artificial Intelligence: A Modern Approach*. 4. ed. Pearson, 2020 (Cap. 4: Busca em ambientes complexos / busca local e otimização). Disponível em: https://aima.cs.berkeley.edu/. Acesso em: 02 dez. 2026.
2. OPENSTREETMAP CONTRIBUTORS. *OpenStreetMap Data (Fortaleza, Ceará, Brazil)* — ODbL 1.0. Disponível em: https://www.openstreetmap.org/copyright. Acesso em: 26 nov. 2026.
3. BOEING, G. *OSMnx User Reference* (v. 2.2.0). Disponível em: https://osmnx.readthedocs.io/en/stable/user-reference.html. Acesso em: 26 nov. 2026.
