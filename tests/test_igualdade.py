"""A5: o CSV do experimento e a tela devem produzir o mesmo roteiro em C07."""
import json
import runpy
import sys

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from roteiro import contratos


@pytest.fixture(scope="module")
def lote(tmp_path_factory):
    destino = tmp_path_factory.mktemp("experimento_a5")
    script = contratos.RAIZ / "scripts" / "experimentos.py"
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(contratos, "DIR_RESULTADOS", destino)
        patch.setattr(contratos, "SEMENTES_EXPERIMENTO", (100,))
        patch.setattr(sys, "argv", [str(script)])
        patch.setenv("MPLBACKEND", "Agg")
        runpy.run_path(str(script), run_name="__main__")
    return pd.read_csv(destino / "experimento.csv")


@pytest.mark.parametrize("metodo", contratos.METODOS)
def test_script_e_interface(lote, metodo, tmp_path, monkeypatch):
    linha, = lote[(lote.cenario == "C07") & (lote.metodo == metodo)].to_dict("records")
    if metodo != "guloso":
        assert linha["semente"] == 100
    monkeypatch.setattr(contratos, "ARQ_BANCO", tmp_path / "historico.db")
    tela = AppTest.from_file(str(contratos.RAIZ / "app/app.py"), default_timeout=30).run()
    assert not tela.exception
    tela.radio[0].set_value("Latitude / longitude").run()
    numeros = {campo.label: campo for campo in tela.number_input}
    numeros["Latitude"].set_value(linha["lat_partida"])
    numeros["Longitude"].set_value(linha["lon_partida"])
    numeros["Tempo disponível (min)"].set_value(float(linha["orcamento_min"]))
    numeros["Semente aleatória"].set_value(100)
    for controle in tela.slider:
        categoria = {"Museu": "museum", "Atração": "attraction", "Parque": "park"}[controle.label]
        controle.set_value(int(linha[f"pref_{categoria}"]))
    next(s for s in tela.selectbox if s.label.startswith("Método")).select(metodo)
    next(b for b in tela.button if b.label == "Montar roteiro").click().run()
    assert not tela.exception
    resposta, _, metodo_tela, semente_tela = tela.session_state["ultimo_roteiro"]
    assert (metodo_tela, semente_tela) == (metodo, 100)
    assert resposta["visitas"]
    assert [v["osm_id"] for v in resposta["visitas"]] == json.loads(linha["roteiro"])
    assert tela.dataframe[0].value["Local"].tolist() == [v["nome"] for v in resposta["visitas"]]
    assert resposta["utilidade"] == linha["utilidade"]
    assert resposta["tempo_total_min"] == pytest.approx(linha["tempo_total_min"])
