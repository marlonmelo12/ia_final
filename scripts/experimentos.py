"""Ajuste e comparação reprodutível dos métodos de roteiro."""
import argparse
from importlib.metadata import version
import json
import platform
from random import Random
from statistics import median
import sys

import pandas as pd

from roteiro.contratos import (
    ARQ_CENARIOS, CATEGORIAS, COLUNAS_CENARIOS, DIR_RESULTADOS, MAX_AVALIACOES,
    METODOS, N_CENARIOS, ORCAMENTOS_MIN, PARAMS_SUBIDA, PARAMS_TEMPERA,
    SEMENTES_AJUSTE, SEMENTES_EXPERIMENTO,
)
from roteiro.dados import carregar_pois
from roteiro.otimizar import otimizar
from roteiro.problema import Avaliador, Cenario
from roteiro.subida_encosta import subida_com_reinicios
from roteiro.tempera import tempera_simulada


def carregar_cenarios():
    tabela = pd.read_csv(ARQ_CENARIOS)
    if (list(tabela.columns) != COLUNAS_CENARIOS or len(tabela) != N_CENARIOS
            or not tabela["cenario"].is_unique):
        raise ValueError("cenarios.csv deve conter 10 cenários distintos no formato do contrato.")
    contagens = tabela["orcamento_min"].value_counts()
    if set(contagens.index) != set(ORCAMENTOS_MIN) or contagens.min() < 3:
        raise ValueError("Cada orçamento deve aparecer em pelo menos três cenários.")
    return [
        (linha, Cenario(linha["lat_partida"], linha["lon_partida"], linha["orcamento_min"],
                       {cat: linha[f"pref_{cat}"] for cat in CATEGORIAS}))
        for linha in tabela.to_dict("records")
    ]


def ajustar(cenarios, pois):
    configuracoes = {
        "subida_reinicios": (subida_com_reinicios, [
            {"n_reinicios": 20, "vizinhos_por_passo": 50},
            {"n_reinicios": 40, "vizinhos_por_passo": 25},
            {"n_reinicios": 60, "vizinhos_por_passo": 15},
        ]),
        "tempera": (tempera_simulada, [
            {"t_inicial": 2.0, "resfriamento": 0.995, "t_minima": 0.001},
            {"t_inicial": 3.0, "resfriamento": 0.997, "t_minima": 0.001},
            {"t_inicial": 4.0, "resfriamento": 0.998, "t_minima": 0.001},
        ]),
    }
    linhas = []
    for metodo, (algoritmo, alternativas) in configuracoes.items():
        tentativas = []
        for parametros in alternativas:
            resultados = []
            for _, cenario in cenarios:
                avaliador = Avaliador(pois, cenario)
                for semente in SEMENTES_AJUSTE:
                    avaliador.zerar_contador()
                    roteiro, _ = algoritmo(avaliador, Random(semente), MAX_AVALIACOES, **parametros)
                    resultados.append((avaliador.utilidade(roteiro), avaliador.avaliacoes))
            utilidades, avaliacoes = zip(*resultados)
            tentativas.append({
                "metodo": metodo, "parametros": json.dumps(parametros),
                "sementes": json.dumps(SEMENTES_AJUSTE), "execucoes": len(resultados),
                "utilidade_media": sum(utilidades) / len(resultados),
                "avaliacoes_medias": sum(avaliacoes) / len(resultados),
                "escolhida": False,
            })
        melhor = max(tentativas, key=lambda x: (x["utilidade_media"], -x["avaliacoes_medias"]))
        melhor["escolhida"] = True
        linhas.extend(tentativas)
    pd.DataFrame(linhas).to_csv(DIR_RESULTADOS / "ajuste.csv", index=False)


def experimentar(cenarios, pois):
    from matplotlib import pyplot as plt

    linhas, historicos = [], []
    for entrada, cenario in cenarios:
        for metodo in METODOS:
            sementes = (None,) if metodo == "guloso" else SEMENTES_EXPERIMENTO
            for semente in sementes:
                resultados = [otimizar(cenario, metodo, semente, pois=pois, incluir_historico=True)
                              for _ in range(3)]
                resultado = resultados[0]
                roteiro = [visita["osm_id"] for visita in resultado["visitas"]]
                linhas.append({
                    **entrada, "metodo": metodo, "semente": semente,
                    "limite_avaliacoes": MAX_AVALIACOES if semente is not None else None,
                    "utilidade": resultado["utilidade"], "viavel": resultado["viavel"],
                    "avaliacoes": resultado["avaliacoes"], "tempo_total_min": resultado["tempo_total_min"],
                    "tempo_execucao_s": median(r["tempo_execucao_s"] for r in resultados),
                    "roteiro": json.dumps(roteiro), "visitas": len(roteiro),
                })
                if semente is not None:
                    historicos.append((entrada["cenario"], metodo, resultado["historico"]))

    execucoes = pd.DataFrame(linhas)
    for coluna in ("semente", "limite_avaliacoes"):
        execucoes[coluna] = execucoes[coluna].astype("Int64")
    resumo = execucoes.groupby(["cenario", "metodo"], sort=False).agg(
        execucoes=("utilidade", "size"), utilidade_media=("utilidade", "mean"),
        utilidade_dp=("utilidade", "std"), proporcao_viavel=("viavel", "mean"),
        avaliacoes_medias=("avaliacoes", "mean"), tempo_mediano_s=("tempo_execucao_s", "median"),
        roteiros_distintos=("roteiro", "nunique"),
    )
    resumo["utilidade_dp"] = resumo["utilidade_dp"].fillna(0)
    execucoes.to_csv(DIR_RESULTADOS / "experimento.csv", index=False)
    resumo.to_csv(DIR_RESULTADOS / "resumo.csv")
    gerar_resumo_geral(execucoes)
    gerar_graficos(plt, execucoes, resumo, historicos)
    ambiente = [
        f"Python {sys.version}", platform.platform(), platform.machine(), platform.processor(),
        *(f"{pkg} {version(pkg)}" for pkg in ("numpy", "pandas", "matplotlib")),
        f"Limite de avaliações: {MAX_AVALIACOES}",
        f"Subida de encosta: {PARAMS_SUBIDA}", f"Têmpera simulada: {PARAMS_TEMPERA}",
    ]
    (DIR_RESULTADOS / "ambiente.txt").write_text("\n".join(ambiente) + "\n", encoding="utf-8")


def gerar_resumo_geral(execucoes):
    resumo = execucoes.groupby("metodo", sort=False).agg(
        execucoes=("utilidade", "size"),
        utilidade_media=("utilidade", "mean"),
        utilidade_dp=("utilidade", "std"),
        roteiros_viaveis=("viavel", "sum"),
        proporcao_viavel=("viavel", "mean"),
        avaliacoes_medias=("avaliacoes", "mean"),
        tempo_mediano_s=("tempo_execucao_s", "median"),
    ).reindex(METODOS)
    resumo["utilidade_dp"] = resumo["utilidade_dp"].fillna(0)
    resumo["parametros"] = [
        "referência gulosa" if metodo == "guloso" else
        json.dumps(PARAMS_SUBIDA if metodo == "subida_reinicios" else PARAMS_TEMPERA, sort_keys=True)
        for metodo in resumo.index
    ]
    resumo["limite_avaliacoes"] = [None if metodo == "guloso" else MAX_AVALIACOES for metodo in resumo.index]
    resumo.to_csv(DIR_RESULTADOS / "resumo_metodos.csv")

    nomes = {"guloso": "Guloso", "subida_reinicios": "Subida de encosta", "tempera": "Têmpera simulada"}
    linhas = [
        "# Resumo geral dos métodos",
        "",
        "Gerado automaticamente por `scripts/experimentos.py` a partir de `experimento.csv`.",
        "",
        "| Método | Utilidade média | Roteiros viáveis | Avaliações médias | Mediana do tempo por execução |",
        "|---|---:|---:|---:|---:|",
    ]
    for metodo, valores in resumo.iterrows():
        tempo_ms = valores["tempo_mediano_s"] * 1000
        linhas.append(
            f"| {nomes[metodo]} | {valores['utilidade_media']:.2f} "
            f"(DP {valores['utilidade_dp']:.2f}) | {int(valores['roteiros_viaveis'])}/{int(valores['execucoes'])} "
            f"| {valores['avaliacoes_medias']:,.1f} | {tempo_ms:.2f} ms |"
        )
    linhas.extend([
        "",
        "Parâmetros e limite por método:",
        "",
    ])
    for metodo, valores in resumo.iterrows():
        limite = valores["limite_avaliacoes"]
        limite_texto = "não se aplica" if pd.isna(limite) else f"{int(limite)}"
        linhas.append(f"- **{nomes[metodo]}**: {valores['parametros']}; limite de avaliações: {limite_texto}.")
    (DIR_RESULTADOS / "resumo_metodos.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")


def gerar_graficos(plt, execucoes, resumo, historicos):
    nomes = {"guloso": "Guloso", "subida_reinicios": "Subida de encosta", "tempera": "Têmpera simulada"}
    medias = resumo["utilidade_media"].unstack("metodo")[list(METODOS)].rename(columns=nomes)
    eixo = medias.plot.bar(figsize=(10, 4), rot=0, ylabel="Utilidade média", xlabel="Cenário")
    eixo.figure.savefig(DIR_RESULTADOS / "utilidade.png", dpi=160, bbox_inches="tight")
    plt.close(eixo.figure)

    figura, eixos = plt.subplots(2, 5, figsize=(14, 6), sharex=True, layout="constrained")
    for eixo, (id_cenario, _) in zip(eixos.flat, medias.iterrows()):
        eixo.set_title(id_cenario)
        for metodo, cor in zip(METODOS[1:], ["tab:blue", "tab:orange"]):
            curvas = [h for c, m, h in historicos if c == id_cenario and m == metodo and h]
            for indice, curva in enumerate(curvas):
                eixo.plot(range(1, len(curva) + 1), curva, color=cor, alpha=0.45,
                          label=nomes[metodo] if indice == 0 else None)
    eixos.flat[0].legend(fontsize="small")
    figura.supxlabel("Avaliações da função objetivo")
    figura.supylabel("Melhor utilidade viável encontrada")
    figura.savefig(DIR_RESULTADOS / "convergencia.png", dpi=160)
    plt.close(figura)

    figura, eixo = plt.subplots(figsize=(10, 4), layout="constrained")
    for metodo, deslocamento in zip(METODOS[1:], [-0.12, 0.12]):
        linhas = execucoes[execucoes["metodo"] == metodo]
        posicoes = [medias.index.get_loc(c) + deslocamento + 0.035 * (int(s) - 2)
                    for c, s in zip(linhas["cenario"], linhas["semente"])]
        eixo.scatter(posicoes, linhas["utilidade"], label=nomes[metodo], alpha=0.75)
    eixo.set_xticks(range(len(medias)), medias.index)
    eixo.set(xlabel="Cenário", ylabel="Utilidade por semente")
    eixo.legend()
    figura.savefig(DIR_RESULTADOS / "dispersao.png", dpi=160)
    plt.close(figura)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ajuste", action="store_true", help="Usa apenas as sementes 100 a 104.")
    args = parser.parse_args()
    DIR_RESULTADOS.mkdir(exist_ok=True)
    cenarios, pois = carregar_cenarios(), carregar_pois()
    if args.ajuste:
        ajustar(cenarios, pois)
    else:
        experimentar(cenarios, pois)


if __name__ == "__main__":
    main()
