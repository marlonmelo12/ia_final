# Roteiros turísticos em Fortaleza

Relatório técnico em revisão • Inteligência Artificial • UFC Campus Crateús • 02/12/2026

## Problema e critérios de decisão

O visitante informa um ponto de partida em Fortaleza, a duração disponível e o interesse por museus, atrações e parques. A decisão combina seleção e ordenação. Um lugar de interesse alto pode exigir um desvio que impeça duas visitas mais próximas. O sistema procura maximizar a soma das preferências das categorias visitadas, respeitando a volta ao ponto inicial.

Cada cenário guarda latitude e longitude de partida, orçamento em minutos e três preferências inteiras de 1 a 5. Uma solução é uma sequência de identificadores OSM distintos. A partida fica implícita nas duas extremidades. O avaliador devolve utilidade, tempo e viabilidade. Uma tentativa com repetição é inviável, mesmo quando sobra tempo.

O trabalho compara uma referência determinística com duas buscas locais. A questão experimental é quanto cada busca consegue melhorar o valor do roteiro dentro de um limite comum de avaliações. A equipe planejou dez cenários com 120, 180 e 240 minutos. Alterar as preferências mantendo a partida e o orçamento permite observar se o algoritmo efetivamente responde ao perfil do visitante.

Esta versão de trabalho reúne a implementação disponível em 02/12/2026, o recorte do PR #13 e as verificações da interface do PR #14. Os resultados finais das buscas dependem da execução de B5 pelo Integrante 3.

## Fonte e recorte dos dados

O PR #13 de Marlon registra a consulta ao OpenStreetMap por OSMnx em 26/11/2026. As tags escolhidas são tourism=museum, tourism=attraction e leisure=park. Quando o elemento tem mais de uma categoria válida, a prioridade segue essa ordem. Objetos sem nome são retirados. Para representar um parque poligonal por uma coordenada, o processamento escolhe um ponto interno com representative_point().

O registro da coleta informa 651 elementos brutos, 313 após o filtro de nome e 304 após a remoção de duplicados. Duas ocorrências com o mesmo nome, ignorando diferenças de caixa, a menos de 200 metros contam como um só local. Essa regra conserva dois registros próximos quando têm nomes distintos. O registro de dados chama atenção para o Forte Schoonenborch e a Fortaleza de Nossa Senhora da Assunção, situados a cerca de 40 metros um do outro.

A seleção ordena por distância à Praça do Ferreira e desempata pelo identificador OSM. Reserva até quatro lugares de cada categoria e completa as vagas com os mais próximos. O CSV contém sete museus, quatro atrações e nove parques. A concentração no Centro e na Praia de Iracema aumenta a chance de haver várias visitas viáveis em uma caminhada curta e limita a cobertura geográfica da demonstração.

A reprodução deve usar o CSV versionado ou regenerá-lo a partir do mesmo bruto. O OSM muda ao longo do tempo. O PR #13 registra os hashes SHA-256 do bruto e do CSV em DADOS.md. Atribuição dos dados: © OpenStreetMap contributors, licença ODbL 1.0.

## Modelo e métodos de otimização

O avaliador pré-calcula uma matriz de deslocamentos. Para cada trecho, converte a distância de haversine em minutos multiplicando os quilômetros por 60/4. Para uma sequência com n locais, o tempo total é a soma dos trechos da ida ao retorno mais 30n minutos de visita. A utilidade soma uma preferência por visita. O contador aumenta em cada chamada a avaliar(), inclusive para candidatos inviáveis. Consultar o tempo para exibir o resultado não consome avaliações adicionais.

O guloso testa cada local ainda disponível em cada posição da sequência. Descarta inserções inviáveis e escolhe a melhor razão entre a preferência acrescentada e os minutos adicionais. Empates preservam a ordem dos locais no CSV e depois a primeira posição testada. Ao terminar, nenhum local restante cabe por inserção direta. Mudar a sequência ou trocar locais ainda pode produzir uma solução melhor.

A vizinhança permite inserir, remover e trocar duas posições sem alterar o roteiro original. Na subida de encosta planejada, a busca amostra vizinhos e reinicia para explorar outras regiões. A têmpera deve admitir algumas pioras com probabilidade dependente da temperatura, resfriar progressivamente e guardar a melhor solução viável visitada. As implementações e o histórico de convergência dessas duas buscas ainda aguardam a entrega de Josué.

O contrato declara inicialmente 5.000 avaliações por busca, 20 reinícios e 50 vizinhos por passo para subida. Para têmpera, a temperatura inicial é 2,0, o fator de resfriamento é 0,995 e a temperatura mínima é 0,001. O ajuste documentado com sementes 100 a 104 deve identificar os valores definitivos antes de qualquer medição final.

## Arquitetura, comparação e evidência

A entrada comum otimizar() valida as coordenadas, as preferências e o orçamento antes de selecionar um método. A resposta lista chegada, saída e deslocamento de cada visita, utilidade total, retorno, viabilidade, avaliações, duração da execução e explicação. Quando nenhum local cabe, a lista fica vazia e a explicação identifica o mais próximo e os minutos que faltam. O roteiro vazio é viável no modelo. Por isso, uma taxa alta de viabilidade precisa ser interpretada junto com utilidade e número de visitas.

A interface em revisão permite configurar um cenário, montar o roteiro, comparar métodos e exportar o resultado. A camada de persistência oferece gravação em SQLite e exportação de todo o histórico em JSON. Cada registro preserva em conjunto o cenário, o método, a semente, os parâmetros e o resultado. A integração da aba de histórico cabe ao item I6.

O protocolo final reserva as sementes 0 a 4. Para cada cenário e método, B5 deve registrar utilidade, viabilidade, avaliações e tempo de execução, com mediana de três medições de duração. O resumo deve mostrar média e desvio-padrão da utilidade, proporção de soluções viáveis, convergência por avaliação e dispersão entre sementes. O limite comum de avaliações controla o esforço das duas buscas. A quantidade de minutos do roteiro mede o passeio, enquanto os segundos de execução medem o custo computacional.

Os dados disponíveis permitem demonstrar uma execução do guloso e verificar a estrutura do protocolo. A ausência dos dez cenários integrados e dos resultados por semente impede estimar estabilidade ou apontar o melhor método. A versão de entrega deve incorporar os números do experimento, as figuras, falhas observadas e a interpretação dos autores das seções.

## Reprodução, contribuições e referências

A verificação local de 02/12/2026 usou Windows e Python 3.11.16. Em um ambiente virtual isolado foram instaladas as versões diretas registradas em requirements.txt e o pacote roteiro em modo editável. O pytest contou 82 testes aprovados e cinco pulados. Dois são os espaços reservados dos módulos de dados e busca na main. Os outros três correspondem aos métodos do caso A5, que aguardam o script B5. O teste de A5 foi preparado para comparar as visitas da tela Streamlit com a resposta do otimizador chamado pelo lote, usando uma instância pequena e semente 100 nos métodos estocásticos.

O teste de Q3 abre um SQLite temporário, grava dois resultados calculados por otimizar(), relê o histórico em ordem decrescente de ID e compara o JSON exportado com os dados lidos. A primeira execução produz uma visita. A segunda tem orçamento insuficiente e preserva a explicação no histórico. O arquivo historico_exemplo.json também ilustra os dois casos com um museu fictício no ponto de partida. Aos 60 minutos disponíveis, a visita consome 30 minutos e rende cinco pontos. Aos 20, faltam dez minutos até para a menor visita possível.

Em uma cópia isolada da tela do PR #14 (7383b94) com o carregador e os dados do PR #13 (e0ddc35), o AppTest acionou “Montar roteiro” com a configuração inicial. Com 180 minutos e preferência 3 em todas as categorias, o guloso escolheu cinco visitas, totalizou 15 pontos e retornou em 170,83 minutos desde a partida. Na comparação, a tela identificou subida e têmpera como pendentes. Esse exemplo verifica a ligação entre entrada, resposta e interface. A classificação entre algoritmos depende dos dez cenários e das cinco sementes finais.

Em 02/12/2026, o GitHub Actions repetiu a instalação em Ubuntu com Python 3.11 e abriu a interface do commit 644a5e2 (execução 46958985121). A reprodução completa exige integrar os dados, o experimento, a tela e o histórico, executar o roteiro do README em outro computador e registrar versão, data e responsável. A evidência atual sustenta a avaliação de viabilidade do guloso e a conservação dos resultados no banco. Distância geodésica, velocidade constante, visita fixa e preferência por categoria limitam a interpretação turística do resultado.

Marlon preparou o recorte OSM. Thiago implementou o avaliador, a vizinhança e o guloso. Lívia implementou otimizar() e a interface em revisão. Josué é responsável pelas buscas e pelo experimento, ainda pendentes nesta revisão. Nelson preparou o histórico SQLite, testes de qualidade, documentação de reprodução e montagem desta versão.

Referências: Russell, S. e Norvig, P. Artificial Intelligence: A Modern Approach, 4ª ed., capítulo 4. OpenStreetMap contributors, openstreetmap.org/copyright. Documentação OSMnx, osmnx.readthedocs.io. Código e critérios do projeto: PLANEJAMENTO.md, ENTREGA_FINAL.md e PRs #13 e #14.
