# Fonte e qualidade dos dados

<!-- Autoria: Integrante 1 -->

## Fonte

Os locais vêm do OpenStreetMap (OSM), consultado com o OSMnx 2.2.0 em 26/11/2026 às 16:14 (horário de Fortaleza). A consulta `features_from_place("Fortaleza, Ceará, Brazil", tags)` pediu as tags `tourism=museum`, `tourism=attraction` e `leisure=park`. Os dados seguem a licença Open Database License (ODbL) 1.0, com a atribuição "© OpenStreetMap contributors". O arquivo bruto não entra no Git e tem SHA-256 `45079035…a6c1e2`. O recorte usado pelo sistema, `data/pois.csv`, é versionado e tem SHA-256 `2b01436b…732dab`. Os hashes completos estão no `DADOS.md`. O OSM é editado continuamente, então uma consulta em outra data pode devolver outros elementos.

## Tratamento e seleção

A consulta devolveu 651 elementos: 19 museus, 11 atrações e 621 parques. A maioria vem como polígono (616), seguida de pontos (18), multipolígonos (16) e uma linha. O script `scripts/baixar_dados.py` aplica cinco passos, todos determinísticos:

1. **Categoria.** Quando um elemento tem mais de uma tag, vale a primeira na ordem museu, atração, parque.
2. **Nome.** Elementos sem a tag `name` são descartados. Restaram 313 dos 651.
3. **Ponto representativo.** Polígonos viram um ponto com `representative_point()`, que fica sempre dentro da forma, ao contrário do centroide em áreas côncavas.
4. **Duplicados.** O mesmo nome a menos de 200 m conta como um só local. Saíram 9, restando 304.
5. **Seleção dos 20.** Os locais são ordenados pela distância até a Praça do Ferreira. Entram os 4 mais próximos de cada categoria e as vagas restantes vão aos mais próximos em geral. O resultado tem 7 museus, 4 atrações e 9 parques.

A cota de 4 por categoria garante que qualquer perfil de preferência encontre opções. Sem ela, os parques, que são 95% dos elementos, ocupariam quase todas as vagas. A proximidade ao centro mantém os locais alcançáveis a pé dentro dos orçamentos de 120 a 240 minutos.

## Conferência e qualidade

Os 20 locais foram conferidos num mapa. Ficam no Centro e na Praia de Iracema, a no máximo cerca de 2,6 km da Praça do Ferreira, e os nomes e posições correspondem aos lugares reais. Nenhum local foi excluído à mão.

A qualidade da base tem limites que afetam o resultado:

- **Nomes ausentes.** Mais da metade dos elementos (338) não tinha nome. A regra elimina elementos sem utilidade para um roteiro, mas também pode descartar um local relevante que só não foi nomeado no OSM.
- **Cobertura desigual.** As categorias dependem de como os voluntários marcaram cada lugar. Há só 11 atrações em toda a cidade, então o perfil "atrações" tem poucas alternativas.
- **Duplicado não detectado.** A Fortaleza de Nossa Senhora da Assunção e o Forte Schoonenborch estão a cerca de 40 m um do outro e marcam o mesmo sítio histórico. Como os nomes diferem, a regra de duplicados não os une, e um roteiro pode incluir os dois.
- **Sem horários nem preços.** A base não informa quando cada local abre, e o modelo trata todos como sempre disponíveis.

As premissas de visita de 30 minutos, caminhada a 4 km/h em linha reta e preferência por categoria vêm do enunciado e não são dados observados. A distância em linha reta subestima o trajeto real pelas ruas.
