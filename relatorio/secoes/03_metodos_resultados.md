# Busca local, experimento e limitações

## Métodos

Os dois métodos começam com um roteiro aleatório viável. A inicialização embaralha os locais e tenta acrescentá-los ao fim da sequência. Cada tentativa, inclusive uma rejeição por excesso de tempo, conta como uma avaliação. Ao explorar a vizinhança, os algoritmos sorteiam movimentos de inserção, remoção ou troca de posições. Ambos preservam o melhor roteiro viável visitado e registram a melhor utilidade acumulada após cada avaliação.

Na subida de encosta, cada passo sorteia 15 vizinhos e escolhe o melhor viável. Para utilidades iguais, prefere o roteiro de menor duração, o que pode liberar tempo para uma inserção posterior. Se a amostra não contiver uma melhora, a busca reinicia com outro roteiro aleatório. São permitidos até 60 reinícios após a partida inicial ou até atingir 5.000 avaliações.

Na têmpera simulada, todo vizinho viável com ganho `Δ ≥ 0` é aceito. Para `Δ < 0`, a probabilidade de aceitação é `exp(Δ/T)`. Aceitar uma piora temporária pode abrir espaço para uma combinação de visitas de maior utilidade. A temperatura começa em 4,0 e é multiplicada por 0,998 depois de cada tentativa. A busca termina quando a temperatura cai abaixo de 0,001 ou quando alcança 5.000 avaliações.

## Protocolo

O arquivo `data/cenarios.csv` fixa dez combinações de partida, orçamento e preferências. Há quatro cenários de 120 minutos, três de 180 e três de 240. Os perfis dão prioridade a museus, atrações ou parques, ou atribuem a mesma preferência às três categorias.

O ajuste avaliou três configurações por método nas sementes 100 a 104, em todos os dez cenários. A maior utilidade média determinou a configuração escolhida, com desempate pela menor média de avaliações. A subida selecionada obteve média de 16,56 no ajuste e a têmpera, 17,42. Os parâmetros selecionados foram fixados em `contratos.py` antes da rodada com as sementes 0 a 4.

A comparação registrou 110 resultados. Foram 50 por método estocástico e 10 do guloso, cuja saída é determinística. Cada linha usa a mediana de três cronometragens com a mesma entrada e semente. O tempo mede a etapa de otimização e exclui carregamento dos dados, construção da matriz de distâncias e geração de gráficos. Os dois métodos estocásticos estão sujeitos ao mesmo teto de avaliações. Suas regras de parada determinam quantas avaliações efetivamente realizam.

## Resultados

| Método | Utilidade média | Roteiros viáveis | Avaliações médias | Mediana do tempo por execução |
|---|---:|---:|---:|---:|
| Guloso | 18,70 | 10/10 | 298,0 | 0,90 ms |
| Subida de encosta | 16,48 | 50/50 | 2.894,3 | 15,64 ms |
| Têmpera simulada | 17,50 | 50/50 | 4.163,0 | 25,08 ms |

O guloso teve a maior média geral. No cenário C07, com partida na Ponte dos Pescadores, 180 minutos e preferência por atrações, a têmpera obteve média de 16,2 e desvio-padrão de 1,10. Em três das cinco sementes, chegou a 17 pontos com quatro visitas. O guloso fez 15 pontos com três visitas. No C09, com partida na Praça da Bandeira, 240 minutos e preferência por parques, o guloso alcançou 30 pontos, contra médias de 23,8 na subida e 26,4 na têmpera.

O C03 teve o mesmo resultado de 10 pontos e duas visitas em todas as execuções, embora cada busca estocástica tenha produzido duas sequências distintas entre as cinco sementes. A estabilidade da utilidade pode coexistir com variação na ordem ou na escolha das visitas. O gráfico de convergência acompanha a melhor utilidade acumulada e termina na avaliação em que cada busca parou. O gráfico de dispersão mostra os cinco resultados por cenário e método estocástico.

- [Utilidade por cenário](../../resultados/utilidade.png)
- [Convergência das buscas](../../resultados/convergencia.png)
- [Dispersão entre sementes](../../resultados/dispersao.png)
- [Resumo por cenário e método](../../resultados/resumo.csv)

## Limitações

A distância geodésica a 4 km/h estima o deslocamento em linha reta e ignora a malha de ruas, travessias e barreiras. Cada visita dura 30 minutos e a preferência é atribuída por categoria. Os resultados dependem da cobertura do OpenStreetMap e do recorte de 20 pontos, concentrado em torno do centro de Fortaleza. O desempenho observado se refere a esses dez cenários e cinco sementes. O experimento compara heurísticas e não calcula o ótimo global.
