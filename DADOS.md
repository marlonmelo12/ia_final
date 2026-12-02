# Registro dos dados

> Dono: Integrante 1 (itens D1, D4 e D6 do `BACKLOG.md`).

| Campo | Valor |
|---|---|
| Base | Pontos de interesse do OpenStreetMap, município de Fortaleza |
| Responsável | OpenStreetMap Foundation e colaboradores do OpenStreetMap |
| URL / acesso | `osmnx.features_from_place("Fortaleza, Ceará, Brazil", tags)` — https://osmnx.readthedocs.io/en/stable/user-reference.html (seção *features*) |
| Tags consultadas | `tourism=attraction`, `tourism=museum`, `leisure=park` |
| Data de acesso | 26/11/2026 16:14 (horário de Fortaleza, UTC-3) |
| Licença / condições de uso | Open Database License (ODbL) 1.0 — atribuição: "© OpenStreetMap contributors", https://www.openstreetmap.org/copyright |
| Versão do OSMnx | 2.2.0 (Python 3.15.2, geopandas 1.2.0, shapely 2.2.0) |
| Arquivo bruto | `data/raw/pois_osm.geojson` (fora do Git), SHA-256 `45079035c73ea1c4dcc1000c4a8f4871829a73f9e60cdbbc41abc502a5a6c1e2`. O OSM muda com o tempo, então uma consulta em outra data pode gerar outro hash. |
| Arquivo utilizado | `data/pois.csv` (versionado), SHA-256 `2b01436b39d59edfa3eebc6375b75ea50aec38078174097753e04238f4732dab`, gerado a partir do bruto acima |
| Elementos retornados (total e por categoria e tipo de geometria) | 651 no total. Por categoria (após a regra de prioridade): 19 `museum`, 11 `attraction` e 621 `park`. Por geometria: 616 Polygon, 18 Point, 16 MultiPolygon e 1 LineString. |
| Após filtro de nome | 313 (338 sem a tag `name` removidos) |
| Após remoção de duplicados | 304 (9 removidos) |
| Selecionados | 20: 7 `museum`, 4 `attraction` e 9 `park` |

## Dicionário de atributos (`data/pois.csv`)

| Coluna | Tipo | Descrição |
|---|---|---|
| `osm_id` | texto | Tipo e identificador OSM, por exemplo `node/123` ou `way/456` |
| `nome` | texto | Tag `name` |
| `categoria` | texto | `museum`, `attraction` ou `park` (ordem de prioridade se houver mais de uma tag) |
| `lat`, `lon` | float | Ponto representativo (WGS84); para polígonos, ver o procedimento |

## Procedimento de reprodução do recorte

Comando: `python scripts/baixar_dados.py`. Se `data/raw/pois_osm.geojson` já existir, o script o reutiliza
(mesmo hash); `--baixar` força uma nova consulta ao OSM. O script imprime as contagens acima e o SHA-256
dos dois arquivos. Duas execuções sobre o mesmo bruto geram o mesmo `pois.csv`. O código fica em
`roteiro.dados.preparar_pois`.

1. **Categoria** (decisão 2): a primeira de `museum`, `attraction`, `park` presente nas tags consultadas.
   Cada valor só vale na sua chave (`tourism=museum`, `tourism=attraction`, `leisure=park`); valores com
   `;` contam todos. Um elemento com `tourism=attraction` e `leisure=park` vira `attraction`.
2. **Nome**: descarta elementos sem `name` (ou só com espaços).
3. **Ponto representativo** (decisão 3): `representative_point()` do Shapely, que fica sempre dentro do
   polígono, ao contrário do centroide em formas côncavas. Para pontos é o próprio ponto.
4. **Duplicados** (decisão 2): mesmo nome (sem diferenciar maiúsculas) a menos de 200 m contam como um só.
   Fica o primeiro na ordem (prioridade da categoria, `osm_id`).
5. **Seleção** (decisão 1): distância de haversine até a Praça do Ferreira (−3.7275, −38.5275). Entram os
   4 mais próximos de cada categoria e as vagas restantes vão para os mais próximos em geral, até 20.
   Empates são desfeitos pelo `osm_id`. O arquivo sai ordenado do mais próximo ao mais distante.

### Conferência no mapa (D7)

Os 20 locais ficam no Centro e na Praia de Iracema, a no máximo cerca de 2,6 km da Praça do Ferreira
(o mais distante é o Píer Ideal). Nomes e posições conferem com os locais conhecidos. Nenhuma exclusão
manual foi feita. Ponto em aberto: `relation/8778623` (Fortaleza de Nossa Senhora da Assunção) e
`node/3874529581` (Forte Schoonenborch) estão a cerca de 40 m um do outro e marcam o mesmo sítio
histórico, mas têm nomes diferentes e por isso não caem na regra de duplicados.

## Hipóteses do modelo (não são dados observados)

Visita de 30 minutos, deslocamento pela distância geodésica a 4 km/h e preferências inteiras de 1 a 5
por categoria. São hipóteses acadêmicas do enunciado, e não tempos reais de caminhada pelas ruas.
