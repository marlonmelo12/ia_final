"""Q3: verifica a gravação em disco e a exportação da resposta real de otimizar()."""
import json
from datetime import datetime

import pytest

from roteiro import contratos, persistencia
from roteiro.otimizar import otimizar


def test_historico_e_exportacao(tmp_path, monkeypatch):
    banco = tmp_path / "historico.db"
    monkeypatch.setattr(contratos, "ARQ_BANCO", banco)
    assert persistencia.listar_execucoes() == []
    assert banco.is_file()
    cenario = {"lat_partida": -3.73, "lon_partida": -38.52, "orcamento_min": 60,
               "preferencias": {"museum": 5, "park": 2, "attraction": 1}}
    entrada = {"cenario": cenario, "metodo": "guloso", "semente": None}
    pois = [{"osm_id": "node/1", "categoria": "museum", "nome": "Museu d'Água",
             "lat": -3.73, "lon": -38.52}]
    resultado = otimizar(cenario, "guloso", pois=pois)
    primeiro = persistencia.salvar_execucao(entrada, {}, resultado)
    cenario_vazio = dict(cenario, orcamento_min=5)
    vazio = otimizar(cenario_vazio, "tempera", semente=100, pois=pois)
    segunda_entrada = dict(entrada, cenario=cenario_vazio, metodo="tempera", semente=100)
    parametros = dict(contratos.PARAMS_TEMPERA, max_avaliacoes=contratos.MAX_AVALIACOES)
    segundo = persistencia.salvar_execucao(segunda_entrada, parametros, vazio)

    recentes = persistencia.listar_execucoes()
    assert [r["id"] for r in recentes] == [segundo, primeiro]
    for registro, e, p, r in zip(recentes, [segunda_entrada, entrada], [parametros, {}], [vazio, resultado]):
        assert (registro["entrada"], registro["parametros"], registro["resultado"]) == (e, p, r)
        assert datetime.fromisoformat(registro["data_hora"]).tzinfo is not None
    destino = tmp_path / "histórico.json"
    persistencia.exportar_execucoes(destino)
    assert json.loads(destino.read_text(encoding="utf-8")) == recentes
    with pytest.raises(ValueError, match="banco"):
        persistencia.exportar_execucoes(banco)
    assert persistencia.listar_execucoes() == recentes
