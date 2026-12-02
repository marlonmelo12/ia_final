# Roteiros turísticos em Fortaleza

Trabalho final de Inteligência Artificial da UFC, Campus Crateús, Prof. Wellington Franco. Um visitante escolhe a partida, o tempo disponível e as preferências por museus, atrações e parques (1 a 5). O objetivo é visitar locais distintos e voltar ao ponto inicial dentro do orçamento, maximizando a soma das preferências. Cada visita dura 30 minutos e o deslocamento usa distância geodésica a 4 km/h.

| Papel | Integrante | Matrícula |
|---|---|---|
| Dados | Marlon Melo Moura | 553245 |
| Modelo do problema | Thiago Sales Macedo | 558550 |
| Busca local e experimento | Josué Alexandre de Araújo | 553277 |
| Interface | Lívia Coelho Muniz | 553230 |
| Persistência, qualidade e entrega | Nelson Aguiar Sales | 538602 |

## Instalação

Use Python 3.11 em um clone do repositório. Na raiz, crie o ambiente com `python -m venv .venv`. Ative-o com `.\.venv\Scripts\Activate.ps1` no PowerShell ou `source .venv/bin/activate` em Linux/macOS. Em seguida execute:

```sh
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pytest -q -rs
python -m streamlit run app/app.py
```

Abra o endereço local mostrado pelo Streamlit. Na base `c600d38`, a tela contém as abas de roteiro, comparação e histórico. O PR #14 acrescenta os controles, o mapa e a exportação. Nessa versão, para uma demonstração offline, desmarque **Fundo de mapa** e use o CSV do PR #13. Sem esse arquivo a tela do PR #14 identifica os locais fictícios.

## Dados e experimento

A coleta usa OSMnx para consultar pontos de interesse em Fortaleza. A fonte é © OpenStreetMap contributors, sob a ODbL. O PR #13 inclui o recorte de 20 locais e o procedimento para reproduzi-lo. O bruto fica fora do Git. [Registro dos dados](DADOS.md)

```sh
python scripts/baixar_dados.py
python scripts/experimentos.py
```

O primeiro comando regenera o CSV após a integração do módulo de dados e requer rede para a primeira coleta. O segundo é o comando previsto para o experimento de Josué. O script da base atual contém apenas a descrição. A comparação final depende dos 10 cenários, da subida de encosta com reinícios, da têmpera simulada e do ajuste com sementes 100 a 104. As sementes 0 a 4 ficam reservadas ao experimento final. O guloso já implementado escolhe a inserção viável de maior preferência por minuto adicional.

## Histórico de execuções

O módulo `roteiro.persistencia` cria `execucoes.db` na raiz na primeira chamada. A interface I6 deve chamar `salvar_execucao(entrada, parametros, resultado)` uma vez por execução concluída. Em `entrada`, informe `cenario` (partida, orçamento, preferências), `metodo` e `semente`. Passe os parâmetros efetivos e o dicionário completo devolvido por `otimizar()`. A função devolve o ID. `listar_execucoes()` devolve uma lista do registro mais recente ao mais antigo. Cada registro preserva ID, data/hora UTC e os três dicionários, inclusive a sequência de visitas e sua explicação.

Para exportar o banco local, execute `python -c "from roteiro.persistencia import exportar_execucoes; exportar_execucoes('historico.json')"`. Um histórico vazio gera `[]`. [Exemplo exportado com dados fictícios](relatorio/historico_exemplo.json)

## Verificação e entrega

O teste de persistência usa um banco temporário. A5 usa uma semente de ajuste e depende das entradas reais do script e da tela. Consulte os motivos dos testes pulados com `pytest -rs`. Em 02/12/2026, o GitHub Actions instalou as dependências em Ubuntu com Python 3.11, rodou a suíte e abriu a interface do commit 644a5e2. [Execução 46958985121](https://github.com/marlonmelo12/ia_final/actions/runs/46958985121). A reprodução da entrega completa em outro computador ainda depende da integração do experimento e da interface. [Verificações registradas](relatorio/secoes/05_reproducao.md)

[Planejamento](PLANEJAMENTO.md) · [Backlog](BACKLOG.md) · [Fluxo Git](CONTRIBUTING.md) · [Critérios de entrega](ENTREGA_FINAL.md) · [Uso de ferramentas](USO_DE_FERRAMENTAS.md)
