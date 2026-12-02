"""Verifica viabilidade, melhor solução, limite e reprodutibilidade."""
from random import Random

import pytest

from roteiro.contratos import PARAMS_SUBIDA, PARAMS_TEMPERA
from roteiro.problema import Avaliador, Cenario
from roteiro.subida_encosta import subida_com_reinicios
from roteiro.tempera import tempera_simulada


class AvaliadorComRegistro(Avaliador):
    def __init__(self, pois, cenario):
        super().__init__(pois, cenario)
        self.melhor_por_avaliacao = []

    def avaliar(self, roteiro):
        utilidade, tempo, viavel = super().avaliar(roteiro)
        anterior = self.melhor_por_avaliacao[-1] if self.melhor_por_avaliacao else 0
        self.melhor_por_avaliacao.append(max(anterior, utilidade) if viavel else anterior)
        return utilidade, tempo, viavel


@pytest.mark.parametrize("metodo,parametros", [
    (subida_com_reinicios, PARAMS_SUBIDA), (tempera_simulada, PARAMS_TEMPERA),
])
@pytest.mark.parametrize("limite,orcamento", [(1, 105), (200, 105), (200, 20)])
def test_busca_reproduzivel_e_dentro_do_limite(metodo, parametros, limite, orcamento):
    pois = [
        {"osm_id": str(i), "nome": f"Local {i}", "categoria": categoria, "lat": -3.73, "lon": -38.52 + i / 1000}
        for i, categoria in enumerate(("museum", "park", "attraction", "museum", "park"))
    ]
    cenario = Cenario(-3.73, -38.52, orcamento, {"museum": 5, "park": 3, "attraction": 1})
    avaliador = AvaliadorComRegistro(pois, cenario)
    roteiro, historico = metodo(avaliador, Random(100), limite, **parametros)
    assert len(historico) == avaliador.avaliacoes <= limite
    assert historico == avaliador.melhor_por_avaliacao
    assert avaliador.utilidade(roteiro) == historico[-1]
    assert len(roteiro) == len(set(roteiro))
    assert avaliador.tempo(roteiro) <= orcamento
    if orcamento < 30:
        assert roteiro == []
    outro = Avaliador(pois, cenario)
    assert metodo(outro, Random(100), limite, **parametros) == (roteiro, historico)
