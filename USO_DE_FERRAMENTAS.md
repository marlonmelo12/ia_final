# Uso de ferramentas

| Uso | Biblioteca ou ferramenta |
|---|---|
| Consulta e tratamento de pontos do OpenStreetMap | OSMnx, GeoPandas, Shapely e pandas no módulo de dados do PR #13 |
| Cálculo e representação | Python (`math`, `random`, `dataclasses`). A distância de haversine usa `osmnx.distance.great_circle`, com o raio de `contratos.py`. O avaliador, os movimentos e o guloso são implementações do projeto. Os testes da vizinhança também usam NumPy. |
| Interface e visualização | Streamlit e pydeck no PR #14. Matplotlib gera os gráficos do experimento. |
| Histórico | `sqlite3` e `json` da biblioteca padrão do Python |
| Verificação | pytest, Streamlit AppTest e GitHub Actions |
| Preparação do relatório e dos slides desta revisão | ReportLab e python-pptx como ferramentas editoriais. A aplicação dispensa essas duas bibliotecas. |

O registro inicial atribui ao Claude Code o apoio ao planejamento, backlog, estrutura inicial e migração da Questão 6 para a 2, com revisão da equipe. A autoria individual dessa declaração não consta no histórico.

| Integrante | IA generativa e trechos externos | Verificação registrada |
|---|---|---|
| Nelson Aguiar Sales | Usou Codex para analisar o repositório, preparar a persistência, testes, documentação e material de apresentação. | Testes com banco temporário, releitura do JSON, execução da interface com AppTest e conferência dos artefatos. |
| Marlon Melo Moura | Usou Antigravity (Gemini) e Claude Code no apoio à estruturação de `dados.py`, `baixar_dados.py`, revisão da seção `01_dados.md` e integração final da entrega (sem trechos externos copiados). | `pytest tests/test_dados.py`, conferência dos hashes SHA-256 e inspeção dos 20 locais no mapa. |
| Thiago Sales Macedo | Usou Antigravity como ferramenta de apoio na implementação do modelo do problema, vizinhança, guloso, testes, seção do relatório e slides. Sem trechos externos copiados. | Testes unitários em `tests/test_problema.py` e `tests/test_vizinhanca.py`, conferência analítica de haversine/tempo e verificação dos números do relatório contra o código e `resultados/experimento.csv`. |
| Josué Alexandre de Araújo | Usou Codex na implementação das buscas locais, cenários, testes, experimentos e materiais de apresentação. | Testes automatizados e conferência dos CSVs e gráficos gerados. |
| Lívia Coelho Muniz | Usou Antigravity (Gemini) para estruturar e implementar `otimizar.py`, `app/app.py`, testes de interface e a seção `04_interface.md` (sem trechos externos copiados). | `pytest` (`test_otimizar.py` e `test_igualdade.py`), `AppTest` do Streamlit e validação interativa no navegador. |

## Trechos externos

O repositório não identifica trechos externos específicos. Cada autor deve identificar arquivo, origem, licença e adaptação quando aplicável, ou confirmar ausência de trechos copiados. Os registros pendentes não constituem uma declaração de ausência de uso.
