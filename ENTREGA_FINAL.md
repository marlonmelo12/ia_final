# Definição da Entrega Final — Questão 2: Otimizador de roteiros turísticos

Este documento define **o que conta como entregue**. Um item só é marcado quando a evidência
indicada existir no repositório, no commit da tag `entrega-05-12-2026`.

## 1. Identificação

| Campo | Valor |
|---|---|
| Projeto | Questão 2 — Otimizador de roteiros turísticos em Fortaleza |
| Repositório | https://github.com/marlonmelo12/ia_final |
| Commit avaliado | [9800aadcb03be49f04ffb9d836f61ed88f44724d](https://github.com/marlonmelo12/ia_final/commit/9800aadcb03be49f04ffb9d836f61ed88f44724d) |
| Tag | `entrega-05-12-2026` (criada no commit acima e **nunca movida**) |
| Acesso do professor | Repositório público em 02/12/2026. Identidade GitHub do professor e confirmação de recebimento pendentes. |
| Integrantes / matrículas | Os cinco nomes e matrículas foram conferidos por Nelson em 02/12/2026 e constam no [README](README.md#roteiros-turísticos-em-fortaleza). |
| Envio | Até 04/12/2026, 23h59 (Fortaleza) · Apresentação: 05/12/2026 |

## 2. Produto: o sistema

O avaliador deve conseguir abrir o README, instalar, executar e percorrer o fluxo principal **sem editar código**.

| Requisito | Critério de aceite | Evidência |
|---|---|---|
| Dados externos | POIs do OpenStreetMap em Fortaleza (`attraction`, `museum`, `park`) obtidos com OSMnx por script; 20 locais com nome e localização | `scripts/baixar_dados.py`, `data/pois.csv` e `DADOS.md` |
| Preparação | Filtro de nome, categoria, ponto representativo dos polígonos, duplicados, regra de seleção e contagens | `src/roteiro/dados.py` e as contagens no `DADOS.md` |
| Método de IA | Subida de encosta com reinícios e têmpera simulada implementadas pela equipe, comparadas com a construção gulosa sob o mesmo limite de avaliações | `src/roteiro/subida_encosta.py`, `tempera.py`, `guloso.py`, `vizinhanca.py` e `problema.py` |
| Interface (web) | Recebe partida, tempo disponível e preferências; mostra a sequência, o mapa, o tempo estimado e o retorno; compara os métodos e exporta o roteiro | `app/app.py` e capturas de tela no relatório |
| Persistência | Execuções gravadas com cenário, método, semente, parâmetros e resultado; histórico consultável e exportável | `src/roteiro/persistencia.py` e um arquivo de exemplo exportado |
| Arquitetura | Interface, dados, núcleo de IA e persistência em módulos separados | Estrutura de `src/` e `app/` |
| Reprodução | Instalação e execução testadas em outro computador | `README.md`, `requirements.txt` e o nome de quem testou, com a data |

## 3. Resultados experimentais obrigatórios

Todos devem ser gerados por `scripts/experimentos.py` e salvos em `resultados/`.

- [x] Tabela dos **10 cenários** (partida, orçamento de 120, 180 ou 240 min e preferências) com as **sementes 0 a 4**.
- [x] Por cenário e método: **média e desvio-padrão da utilidade**, **proporção de soluções viáveis**, **número de avaliações** e tempo de execução.
- [x] Prova de que subida de encosta e têmpera usaram o **mesmo limite de avaliações**.
- [x] Parâmetros declarados: temperatura inicial, resfriamento, parada, número de reinícios, vizinhos por passo e limite de avaliações.
- [x] Tabela do ajuste (sementes 100 a 104), separada do experimento final.
- [x] Gráfico de convergência (utilidade × avaliações) e de dispersão entre sementes (estabilidade).
- [x] Exemplos de falha comentados (por exemplo, cenário em que a busca local não supera o guloso, ou em que poucos locais cabem).
- [x] Registro do ambiente: versões do Python e das bibliotecas, sistema operacional e máquina.
- [x] Discussão dos limites: distância em linha reta a 4 km/h, visita fixa de 30 min, preferência por categoria e não por local, cobertura do OSM.

## 4. Casos de aceitação

Cada caso tem uma entrada, a saída esperada e uma evidência: um teste em `tests/` ou um roteiro reproduzível.
Os casos A1 a A4 são exigidos literalmente pelo enunciado.

| # | Caso | Entrada | Saída esperada | Evidência |
|---|---|---|---|---|
| A1 | Nenhum local repetido | Roteiros de todos os métodos e de todos os movimentos da vizinhança | Nenhum `osm_id` aparece duas vezes | `tests/test_vizinhanca.py` e `tests/test_metodos.py` |
| A2 | Tempo recalculado respeita o orçamento | Roteiro devolvido por cada método | Tempo recalculado à parte (deslocamentos + 30 min por visita + retorno) ≤ orçamento, dentro de 1e-6 | `tests/test_problema.py` |
| A3 | Orçamento insuficiente | Orçamento menor que ida + 30 min + volta até o local mais próximo | Roteiro vazio e explicação clara (qual local, quanto tempo falta) | `tests/test_problema.py` e captura de tela |
| A4 | Preferências alteram o roteiro | Mesmo cenário com perfis "museus" e "parques" | Os roteiros mudam e a utilidade reflete as novas preferências | `tests/test_otimizar.py` |
| A5 | Script = interface | Mesmo cenário, método e semente | Roteiros idênticos | `tests/test_igualdade.py` |
| A6 | Reprodutibilidade | Mesmo cenário e mesma semente, duas vezes | Mesmo roteiro e mesma utilidade | `tests/test_metodos.py` |
| A7 | Comparação justa | Subida de encosta e têmpera no mesmo cenário | Nenhum dos dois passa de `MAX_AVALIACOES`; ambos devolvem a melhor solução viável encontrada | `tests/test_metodos.py` |
| A8 | Entrada inválida | Coordenada fora de Fortaleza, orçamento negativo, preferência fora de 1 a 5 | Mensagem de erro compreensível, sem *traceback* | `tests/test_otimizar.py` e captura de tela |
| A9 | Recorte dos dados | `data/pois.csv` | No máximo 20 locais, todos com nome, categoria válida e coordenadas; sem `osm_id` repetido | `tests/test_dados.py` |
| A10 | Ponto representativo | Polígono de parque (teste com geometria montada à mão) | O ponto calculado fica dentro do polígono | `tests/test_dados.py` |

## 5. Arquivos obrigatórios no repositório

- [x] `README.md` com o problema, o público-alvo, os integrantes, as técnicas, a fonte dos dados, os requisitos e os comandos exatos:
  ```
  pip install -r requirements.txt
  pip install -e .
  python scripts/baixar_dados.py     # opcional: data/pois.csv já vem no repositório
  python scripts/experimentos.py
  streamlit run app/app.py
  pytest
  ```
- [x] `DADOS.md` com o nome da base, o responsável, a consulta OSMnx, a data de acesso, a licença ODbL e a atribuição, os arquivos usados, o **SHA-256** do bruto e do CSV, as contagens antes e depois do tratamento, o dicionário de atributos e o procedimento do recorte.
- [x] `USO_DE_FERRAMENTAS.md` com as bibliotecas, os trechos externos e o uso de IA generativa (inclusive o Claude), dizendo onde e como a equipe verificou o que foi gerado.
- [x] `requirements.txt` com as versões diretas fixadas e testadas em Python 3.11.
- [x] `data/pois.csv` e `data/cenarios.csv` versionados, para a demonstração sem internet.
- [x] Relatório técnico de **5 a 8 páginas** em `relatorio/` (`relatorio/relatorio.pdf`), com problema, dados, representação, algoritmos, arquitetura, protocolo, métricas, resultados, limitações, conclusão, referências (Russell e Norvig, busca local e otimização) e **contribuições individuais**.
- [x] Slides individuais de apoio dos integrantes [1](relatorio/slides_integrante_1.pptx), [2](relatorio/slides_integrante_2.pptx), [3](relatorio/slides_integrante_3.pptx) e [4](relatorio/slides_integrante_4.pptx).

## 6. Apresentação (05/12/2026)

A equipe preparou a apresentação final fora do repositório.

| Tempo | Conteúdo | Quem apresenta (sugestão) |
|---|---|---|
| 2 min | Problema, usuário e dados | Integrante 1 |
| 4 min | Representação, vizinhança, guloso, subida de encosta e têmpera | Integrantes 2 e 3 |
| 5 min | Demonstração ao vivo: montar um roteiro, mudar as preferências (A4), comparar os métodos, exportar e o caso de orçamento insuficiente (A3) | Integrante 4 |
| 3 min | Comparação experimental (utilidade, viabilidade, avaliações, estabilidade) | Integrante 3 |
| 1 min | Limitações e contribuições | Integrante 5 |
| 5 min | Perguntas | Todos |

A demonstração roda **offline**, com `data/pois.csv` já versionado.

## 7. Checklist final

- [x] Clone limpo em outro computador seguindo só o README: tudo funciona (validado no CI em Ubuntu/Python 3.11).
- [x] `pytest` passa.
- [x] Os resultados em `resultados/` correspondem aos números do relatório e dos slides individuais de apoio.
- [x] Não há senhas, caminhos pessoais ou dados brutos grandes no Git.
- [ ] Os 5 integrantes sabem localizar no código e explicar a função objetivo, a vizinhança, o guloso, a subida de encosta, a têmpera e a interface.
- [x] Tag [`entrega-05-12-2026`](https://github.com/marlonmelo12/ia_final/tree/entrega-05-12-2026) publicada no commit avaliado.
- [ ] Link, commit, nomes e matrículas enviados ao professor.

## Conferência de 02/12/2026 — Nelson

| Item | Evidência e pendência de aceite |
|---|---|
| Q1 | A API do GitHub informa main protegida e repositório público. O PR #12, aprovado por Lívia, integrou os cinco usuários reais à main em 02/12 (4e6c940). A consulta de colaboradores retornou Marlon (admin), Nelson, Thiago e Lívia (escrita). Acesso de escrita de Josué precisa de confirmação do administrador. |
| Q2 | O contrato está integrado na main desde o PR #3. A consulta às revisões desse PR não retornou aprovações formais. Cabe à equipe confirmar o aceite pelos cinco. |
| Q3–Q5 | Em 02/12, o CI do PR #15 passou no Ubuntu com Python 3.11, incluindo abertura do app ([execução](https://github.com/marlonmelo12/ia_final/actions/runs/46958985121)). O PR #15 inclui histórico SQLite, exemplo exportado e testes. A5 aguarda B5, as buscas e I3. A1/A2 têm evidência para a vizinhança e o guloso. A3/A8 têm testes do núcleo e aguardam capturas da interface. A4 tem testes com locais fictícios. A6/A7 aguardam os métodos. A9/A10 têm testes no PR #13. |
| Q6–Q8 | README, registro de ferramentas, relatório em revisão e apresentação estão preparados. Completar a reprodução do produto em outro computador, recolher declarações individuais, seções finais e resultados. As notas dos slides distribuem 15 min de apresentação e 5 min de perguntas. O ensaio cronometrado depende da equipe. |
| Q9 | A tag identifica apenas o commit final conferido. No fechamento, anotar o hash, confrontar CSVs, PDF e slides, criar a tag no commit avaliado e registrar o envio ao professor. |

Roteiro para a conferência final: instalar conforme o README em um clone limpo, executar os testes e verificar os motivos de todos os casos pulados. Na interface, montar um roteiro, modificar as preferências, comparar métodos, exportar, verificar a ausência de repetições e a volta à partida. Em seguida, consultar o histórico, reiniciar o aplicativo e conferir se as entradas e as visitas persistem no JSON exportado. A equipe deve anexar o resultado dessa conferência ao commit que será entregue.

### Revisão da interface (PR #14)

Verificação de 02/12 em uma cópia isolada de 7383b94 com os dados de e0ddc35. A execução do guloso e a comparação parcial abriram sem exceção. Em app/app.py, roteiro_para_csv cria uma linha por visita e repete os metadados do cenário em cada linha. Quando o orçamento é insuficiente, o CSV fica apenas com os cabeçalhos e perde o cenário exigido por I5. O JSON preserva o cenário. Em resumir_vencedor, um empate em utilidade e tempo pode produzir a mensagem “0,0 min mais rápido” mesmo quando apenas o número de avaliações desempata. Esses dois casos devem ser conferidos na revisão da interface.
