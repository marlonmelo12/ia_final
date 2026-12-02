"""A5: mesmo cenário nos pontos de entrada reais do lote e da tela."""
import ast
import runpy
from inspect import signature

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from roteiro import contratos, dados, otimizar

RAIZ = contratos.RAIZ
POIS = pd.DataFrame([
    {"osm_id": "A", "nome": "Museu A", "categoria": "museum", "lat": -3.73, "lon": -38.52},
    {"osm_id": "B", "nome": "Parque B", "categoria": "park", "lat": -3.74, "lon": -38.53},
])


def _roteiro_da_tela(metodo):
    tela = AppTest.from_file(str(RAIZ / "app/app.py")).run()
    assert not tela.exception
    botoes = [b for b in tela.button if b.label == "Montar roteiro"]
    if not botoes:
        pytest.skip("I3 ainda não integrou o botão Montar roteiro")
    seletor = next(s for s in tela.selectbox if s.label == "Método (aba Montar roteiro)")
    seletor.select(metodo)
    botoes[0].click().run()
    assert not tela.exception
    resultado, *_ = tela.session_state["ultimo_roteiro"]
    return resultado["visitas"]


@pytest.mark.parametrize("metodo", ["guloso", "subida_reinicios", "tempera"])
def test_script_e_interface(metodo, tmp_path, monkeypatch):
    # Usa a primeira partida do seletor de locais e os mesmos valores dos controles de I3.
    arquivo_pois = tmp_path / "pois.csv"
    POIS.to_csv(arquivo_pois, index=False)
    arquivo_cenarios = tmp_path / "cenarios.csv"
    pd.DataFrame([{"cenario": 1, "descricao": "A5 com locais fictícios",
                   "lat_partida": -3.73, "lon_partida": -38.52, "orcamento_min": 180,
                   **{f"pref_{cat}": 3 for cat in contratos.CATEGORIAS}}]).to_csv(arquivo_cenarios, index=False)
    for nome, valor in {"ARQ_POIS": arquivo_pois, "ARQ_CENARIOS": arquivo_cenarios,
                        "DIR_RESULTADOS": tmp_path, "ARQ_BANCO": tmp_path / "a5.db",
                        "SEMENTES_EXPERIMENTO": (100,), "METODOS": (metodo,)}.items():
        monkeypatch.setattr(contratos, nome, valor)
    monkeypatch.setattr(dados, "carregar_pois", lambda: POIS.copy())
    monkeypatch.chdir(tmp_path)
    script = RAIZ / "scripts/experimentos.py"
    if all(isinstance(no, ast.Expr) and isinstance(no.value, ast.Constant)
           for no in ast.parse(script.read_text(encoding="utf-8")).body):
        pytest.skip("B5 ainda contém apenas a descrição do experimento")
    visitas_tela = _roteiro_da_tela(metodo)
    assert visitas_tela
    executar = otimizar.otimizar
    visitas_lote = []

    class CasoExecutado(Exception):
        pass

    metodo_esperado = metodo

    def capturar(*args, **kwargs):
        chamada = signature(executar).bind(*args, **kwargs)
        if chamada.arguments["metodo"] != metodo_esperado:
            raise AssertionError("O lote não respeitou o método selecionado para A5")
        if metodo_esperado != "guloso":
            assert chamada.arguments["semente"] == 100
        visitas_lote.extend(executar(*args, **kwargs)["visitas"])
        raise CasoExecutado

    monkeypatch.setattr(otimizar, "otimizar", capturar)
    # Para ao obter a primeira resposta real. Não produz tabelas do experimento final.
    with pytest.raises(CasoExecutado):
        runpy.run_path(str(script), run_name="__main__")
    assert visitas_tela == visitas_lote
