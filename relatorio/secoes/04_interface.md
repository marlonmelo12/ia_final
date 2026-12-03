# Arquitetura e interface

<!-- Autoria: Integrante 4 (I7 e I8) -->

## Arquitetura em camadas

O sistema separa obtenção de dados, modelagem, núcleo de busca, persistência e interface web em módulos independentes sob `src/roteiro/`, `scripts/` e `app/`:

- **Contratos compartilhados (`src/roteiro/contratos.py`):** define caminhos (`ARQ_POIS`, `ARQ_CENARIOS`, `ARQ_BANCO`), parâmetros fixados do enunciado (`DURACAO_VISITA_MIN = 30.0`, `VELOCIDADE_KMH = 4.0`, `ORCAMENTOS_MIN = (120, 180, 240)`), protocolo experimental (`MAX_AVALIACOES = 5000`, `SEMENTES_EXPERIMENTO`, `SEMENTES_AJUSTE`, parâmetros declarados em `PARAMS_SUBIDA` e `PARAMS_TEMPERA`), esquemas tabulares (`COLUNAS_POIS`, `COLUNAS_CENARIOS`, `COLUNAS_ROTEIRO`) e exceções (`EntradaInvalida`, `SemSolucaoViavel`).
- **Dados (`src/roteiro/dados.py` e `scripts/baixar_dados.py`):** prepara e valida os 20 pontos de interesse em `data/pois.csv` para execução totalmente offline na apresentação.
- **Modelagem e algoritmos (`problema.py`, `vizinhanca.py`, `guloso.py`, `subida_encosta.py`, `tempera.py`):** cálculo geodésico (Haversine a 4 km/h), contagem única de avaliações (`Avaliador.avaliar()`), operadores de inserção, remoção e troca, construção gulosa e as duas buscas locais.
- **Caminho único (`src/roteiro/otimizar.py`):** `otimizar(cenario, metodo, semente, max_avaliacoes)` centraliza validação de entrada, verificação prévia de orçamento insuficiente, chamada ao algoritmo escolhido e montagem da resposta estruturada (`visitas`, `utilidade`, `tempo_total_min`, `retorno_min`, `viavel`, `avaliacoes`, `tempo_execucao_s`, `explicacao`). Como o script experimental e a interface passam pela mesma função, os resultados coincidem sob o mesmo cenário e semente (caso A5, verificado em `tests/test_igualdade.py`).
- **Persistência (`src/roteiro/persistencia.py`):** armazenamento em SQLite (`execucoes.db`) com `salvar_execucao()`, `listar_execucoes()` e `exportar_execucoes()`.
- **Interface web (`app/app.py`):** aplicação Streamlit com mapa interativo em `pydeck`, organizada em três abas (*Montar roteiro*, *Comparar métodos* e *Histórico*).

## Validação de entrada e casos-limite (A3 e A8)

Antes de iniciar qualquer método de busca, `otimizar()` normaliza o cenário e valida todos os parâmetros, levantando `EntradaInvalida` com mensagem clara quando há erro:

- **Coordenadas de partida:** aceita apenas números finitos dentro da faixa geográfica do município de Fortaleza (latitude entre `-3.92` e `-3.65`; longitude entre `-38.66` e `-38.36`).
- **Orçamento e preferências:** exige orçamento estritamente positivo e preferências inteiras de `1` a `5` para todas as categorias (`museum`, `attraction`, `park`).
- **Método, semente e avaliações:** garante que o método pertence a `METODOS` e que `semente` e `max_avaliacoes` são inteiros válidos.

Na interface (`app/app.py`), erros de `EntradaInvalida` são capturados e apresentados com `st.error()`, sem exibir *traceback* (caso A8). Para **orçamento insuficiente** (caso A3), `Avaliador.diagnosticar_orcamento()` verifica antes da busca se ao menos um ponto cabe sozinho (ida + 30 min de visita + retorno). Quando nenhum cabe, `otimizar()` retorna `visitas = []`, zero avaliações consumidas e uma explicação indicando o local mais próximo, o tempo mínimo necessário e quantos minutos faltam.

![Caso A8: entrada inválida com mensagem clara sem traceback](../capturas/caso_a8_entrada_invalida.png)

![Caso A3: orçamento insuficiente exibindo o local mais próximo e minutos faltantes](../capturas/caso_a3_orcamento_insuficiente.png)

## Funcionalidades da interface (`app/app.py`)

1. **Configuração do cenário na barra lateral:** seleção da partida (escolha de um dos 20 POIs da lista ou entrada manual de latitude/longitude), tempo disponível em minutos, preferências de `1` a `5` por categoria, método, semente aleatória e alternância do fundo de mapa (*online* vs *offline* com `map_style=None` para uso sem rede).
2. **Aba *Montar roteiro* (I3):** apresenta métricas resumidas (visitas, utilidade total, tempo estimado e retorno à partida), explicação textual, tabela ordenada com deslocamento, chegada e saída de cada parada, além do mapa `pydeck` (`ScatterplotLayer` para partida e POIs coloridos por categoria, e `PathLayer` fechando o circuito até o retorno).
3. **Aba *Comparar métodos* (I4):** executa `guloso`, `subida_reinicios` e `tempera` sobre o mesmo cenário e semente, destaca qual método venceu e por qual margem (em utilidade, com desempate por menor tempo ou menor número de avaliações, e aviso de empate completo quando as três métricas coincidem), mostra tabela comparativa e sobrepõe os três trajetos no mesmo mapa com cores distintas.
4. **Exportação do roteiro (I5):** botões de download em **CSV** (`COLUNAS_ROTEIRO` acrescidas das colunas de cenário, preservando uma linha com os parâmetros do cenário mesmo em roteiro vazio) e **JSON** (cenário, método, semente, resumo e visitas).
5. **Aba *Histórico* (I6):** registra automaticamente cada execução concluída em SQLite via `persistencia.salvar_execucao()`, lista as execuções recentes com `persistencia.listar_execucoes()`, permite inspecionar cenário, parâmetros e visitas de qualquer registro e exporta o histórico completo em JSON via `persistencia.exportar_execucoes()`.

![Aba Montar roteiro no cenário C07 com têmpera simulada](../capturas/tela_montar_roteiro.png)

![Aba Comparar métodos no cenário C07 com os três trajetos no mapa](../capturas/tela_comparar_metodos.png)

![Aba Histórico listando execuções persistidas no SQLite e exportação JSON](../capturas/tela_historico.png)

---

## Roteiro da demonstração ao vivo (até 5 min — apresentação de 05/12)

*(Bloco do Integrante 4 em `ENTREGA_FINAL.md`: 5 minutos ao vivo, operando offline com `data/pois.csv` versionado e fundo de mapa opcional.)*

1. **[0:00 – 0:45] Apresentação da tela e configuração:** mostrar a nota das hipóteses acadêmicas (30 min por visita, 4 km/h em linha reta, atribuição OSM), os 20 locais reais carregados offline e selecionar ponto de partida e orçamento de `180` min.
2. **[0:45 – 1:45] Montar roteiro e sensibilidade às preferências (caso A4):**
   - Executar com perfil *"Museus"* (`museum=5, attraction=1, park=1`), destacando utilidade, tabela de chegada/saída, retorno e trajeto no mapa.
   - Alterar para *"Parques"* (`museum=1, attraction=1, park=5`) no mesmo ponto e orçamento e executar novamente, evidenciando a troca dos locais visitados e da utilidade.
3. **[1:45 – 3:15] Comparar os três métodos (I4):** abrir a aba *Comparar métodos* no cenário **C07** (Ponte dos Pescadores, `180` min, `Atração=5`, semente `100`), executar os três métodos, mostrar a tabela (utilidade, tempo, viabilidade e avaliações dentro de `MAX_AVALIACOES = 5000`), destacar que a têmpera atingiu `17` pontos contra `15` do guloso e mostrar os três trajetos sobrepostos no mapa.
4. **[3:15 – 4:00] Exportação (I5) e Histórico (I6):** baixar o roteiro vencedor em CSV/JSON (mostrando o cenário incluído no arquivo) e abrir a aba *Histórico* para consultar as execuções salvas em SQLite e o botão de exportação JSON.
5. **[4:00 – 5:00] Orçamento insuficiente (caso A3) e entrada inválida (caso A8):** reduzir o tempo para `20` min (exibindo roteiro vazio com o local mais próximo e quanto tempo falta) e testar latitude `0.0` (exibindo validação clara sem *traceback*).

### Sugestão de 2 slides de apoio (fala do Integrante 4)

- **Slide 1 — Arquitetura da interface e caminho único (`otimizar.py`):** diagrama `app/app.py` / `scripts/experimentos.py` → `otimizar()` → `Avaliador` + métodos (`guloso`, `subida_reinicios`, `tempera`) + `persistencia.py` (`execucoes.db`), destacando validação A8, diagnóstico A3 e igualdade A5.
- **Slide 2 — Demonstração ao vivo e evidências:** prints de *Montar roteiro*, *Comparar métodos* (C07 com os 3 trajetos no mapa), *Histórico* SQLite e casos A3/A8 sem *traceback*.
