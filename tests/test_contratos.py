"""Sanidade do contrato que os cinco módulos compartilham."""
from roteiro import contratos as c


def test_parametros_do_enunciado():
    assert (c.DURACAO_VISITA_MIN, c.VELOCIDADE_KMH, c.N_LOCAIS) == (30, 4, 20)
    assert c.ORCAMENTOS_MIN == (120, 180, 240)
    assert (c.PREFERENCIA_MIN, c.PREFERENCIA_MAX) == (1, 5)


def test_protocolo_experimental():
    assert c.SEMENTES_EXPERIMENTO == tuple(range(5))
    assert c.SEMENTES_AJUSTE == tuple(range(100, 105))
    assert c.N_CENARIOS == 10
    assert c.MAX_AVALIACOES > 0
    assert c.METODOS == ("guloso", "subida_reinicios", "tempera")


def test_colunas_compartilhadas():
    assert c.CATEGORIAS == ("museum", "attraction", "park")
    assert c.COLUNAS_POIS == ["osm_id", "nome", "categoria", "lat", "lon"]
    assert c.COLUNAS_CENARIOS == [
        "cenario", "descricao", "lat_partida", "lon_partida", "orcamento_min",
        "pref_museum", "pref_attraction", "pref_park",
    ]
    assert c.COLUNAS_ROTEIRO == [
        "ordem", "osm_id", "nome", "categoria", "preferencia",
        "chegada_min", "saida_min", "deslocamento_min",
    ]
