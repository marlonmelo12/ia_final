"""Caminho ÚNICO de execução, usado igualmente pelo script de experimentos e pela interface (I2).

Dono: Integrante 4. Ver BACKLOG.md.
"""
import math
import random
import time

from roteiro import dados, guloso, subida_encosta, tempera
from roteiro.contratos import (
    CATEGORIAS,
    DURACAO_VISITA_MIN,
    MAX_AVALIACOES,
    METODOS,
    PARAMS_SUBIDA,
    PARAMS_TEMPERA,
    PREFERENCIA_MAX,
    PREFERENCIA_MIN,
    VELOCIDADE_KMH,
    EntradaInvalida,
    SemSolucaoViavel,  # noqa: F401
)
from roteiro.problema import TOLERANCIA_MIN, Avaliador, Cenario

# Caixa aproximada do município de Fortaleza (latitude e longitude em graus).
LAT_FORTALEZA_MIN, LAT_FORTALEZA_MAX = -3.92, -3.65
LON_FORTALEZA_MIN, LON_FORTALEZA_MAX = -38.66, -38.36


def _eh_numero_finito(valor) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor)


def _eh_inteiro(valor) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool)


def _normalizar_cenario(cenario) -> Cenario:
    if isinstance(cenario, Cenario):
        return cenario
    if isinstance(cenario, dict):
        obrigatorios = ("lat_partida", "lon_partida", "orcamento_min", "preferencias")
        faltando = [campo for campo in obrigatorios if campo not in cenario]
        if faltando:
            raise EntradaInvalida(f"Faltam campos obrigatórios no cenário: {', '.join(faltando)}.")
        return Cenario(
            lat_partida=cenario["lat_partida"],
            lon_partida=cenario["lon_partida"],
            orcamento_min=cenario["orcamento_min"],
            preferencias=cenario["preferencias"],
        )
    raise EntradaInvalida("O cenário deve ser uma instância de Cenario ou um dicionário.")


def _validar_entrada(cenario: Cenario, metodo: str, semente, max_avaliacoes) -> int:
    if not (_eh_numero_finito(cenario.lat_partida) and _eh_numero_finito(cenario.lon_partida)):
        raise EntradaInvalida("As coordenadas de partida devem ser números finitos.")
    if not (
        LAT_FORTALEZA_MIN <= cenario.lat_partida <= LAT_FORTALEZA_MAX
        and LON_FORTALEZA_MIN <= cenario.lon_partida <= LON_FORTALEZA_MAX
    ):
        raise EntradaInvalida(
            "O ponto de partida está fora da área de Fortaleza "
            f"(lat entre {LAT_FORTALEZA_MIN} e {LAT_FORTALEZA_MAX}, "
            f"lon entre {LON_FORTALEZA_MIN} e {LON_FORTALEZA_MAX})."
        )

    if not _eh_numero_finito(cenario.orcamento_min) or cenario.orcamento_min <= 0:
        raise EntradaInvalida("O orçamento de tempo deve ser maior que zero minutos.")

    if not isinstance(cenario.preferencias, dict):
        raise EntradaInvalida("As preferências devem ser um dicionário por categoria.")
    for cat in CATEGORIAS:
        if cat not in cenario.preferencias:
            raise EntradaInvalida(f"Falta preferência para a categoria '{cat}'.")
        pref = cenario.preferencias[cat]
        if not _eh_inteiro(pref) or not (PREFERENCIA_MIN <= pref <= PREFERENCIA_MAX):
            raise EntradaInvalida(
                f"A preferência da categoria '{cat}' deve ser um inteiro entre "
                f"{PREFERENCIA_MIN} e {PREFERENCIA_MAX}."
            )

    if not isinstance(metodo, str) or metodo not in METODOS:
        raise EntradaInvalida(f"Método inválido '{metodo}'. Opções válidas: {', '.join(METODOS)}.")

    if semente is not None and not _eh_inteiro(semente):
        raise EntradaInvalida("A semente deve ser um número inteiro ou None.")

    limite = MAX_AVALIACOES if max_avaliacoes is None else max_avaliacoes
    if not _eh_inteiro(limite) or limite <= 0:
        raise EntradaInvalida("max_avaliacoes deve ser um número inteiro positivo.")
    return limite


def _diagnosticar_orcamento(avaliador: Avaliador) -> dict | None:
    """Usa `avaliador.diagnosticar_orcamento()` (PR #6 / P4) quando disponível,
    ou aplica diagnóstico equivalente com o mesmo contrato enquanto P4 não entra na main.
    """
    if hasattr(avaliador, "diagnosticar_orcamento"):
        return avaliador.diagnosticar_orcamento()

    if not avaliador.locais:
        raise EntradaInvalida("Não há locais cadastrados para montar o roteiro.")
    orcamento = avaliador.cenario.orcamento_min
    mais_proximo = min(avaliador.locais, key=lambda oid: avaliador.tempo([oid]))
    tempo_minimo = avaliador.tempo([mais_proximo])
    if tempo_minimo <= orcamento + TOLERANCIA_MIN:
        return None
    falta = tempo_minimo - orcamento
    mensagem = (
        f"Nenhum local cabe em {orcamento:.0f} min. O mais próximo é "
        f"{avaliador.nome[mais_proximo]}, que exige {tempo_minimo:.1f} min "
        f"(ida e volta a {VELOCIDADE_KMH:g} km/h mais {DURACAO_VISITA_MIN:.0f} min de visita). "
        f"Faltam {falta:.1f} min."
    )
    return {
        "osm_id": mais_proximo,
        "nome": avaliador.nome[mais_proximo],
        "tempo_minimo_min": tempo_minimo,
        "orcamento_min": orcamento,
        "falta_min": falta,
        "mensagem": mensagem,
    }


def _executar_metodo(avaliador: Avaliador, metodo: str, semente: int | None, limite: int) -> tuple[list, list]:
    if metodo == "guloso":
        return guloso.construir(avaliador), []

    rng = random.Random(semente)
    if metodo == "subida_reinicios":
        resultado = subida_encosta.subida_com_reinicios(avaliador, rng, limite, **PARAMS_SUBIDA)
    else:
        resultado = tempera.tempera_simulada(avaliador, rng, limite, **PARAMS_TEMPERA)
    return resultado if isinstance(resultado, tuple) else (resultado, [])


def _montar_visitas(avaliador: Avaliador, roteiro: list) -> tuple[list[dict], float]:
    visitas = []
    tempo_atual = 0.0
    anterior = None
    for ordem, oid in enumerate(roteiro, start=1):
        deslocamento = avaliador.deslocamento_min(anterior, oid)
        chegada = tempo_atual + deslocamento
        saida = chegada + DURACAO_VISITA_MIN
        visitas.append(
            {
                "ordem": ordem,
                "osm_id": oid,
                "nome": avaliador.nome[oid],
                "categoria": avaliador.categoria[oid],
                "preferencia": avaliador.preferencia[oid],
                "chegada_min": chegada,
                "saida_min": saida,
                "deslocamento_min": deslocamento,
            }
        )
        tempo_atual = saida
        anterior = oid
    retorno = avaliador.deslocamento_min(anterior, None) if roteiro else 0.0
    return visitas, retorno


def _montar_explicacao(
    metodo: str,
    n_visitas: int,
    utilidade: float,
    tempo_total: float,
    orcamento: float,
    retorno: float,
    avaliacoes: int,
    viavel: bool,
) -> str:
    if not viavel:
        return (
            f"Método '{metodo}' não encontrou roteiro viável dentro de {orcamento:.1f} min "
            f"após {avaliacoes} avaliações."
        )
    if n_visitas == 0:
        return f"Método '{metodo}': nenhuma visita selecionada em {avaliacoes} avaliações."
    return (
        f"Método '{metodo}': {n_visitas} visita(s), utilidade total {utilidade:.0f}, "
        f"tempo estimado {tempo_total:.1f} de {orcamento:.1f} min "
        f"(retorno à partida: {retorno:.1f} min), em {avaliacoes} avaliações."
    )


def otimizar(
    cenario,
    metodo: str,
    semente: int | None = None,
    max_avaliacoes: int | None = None,
    pois=None,
    *,
    incluir_historico: bool = False,
) -> dict:
    """Valida a entrada (EntradaInvalida com mensagem clara), roda o método e devolve:

    {"visitas": [...], "utilidade": float, "tempo_total_min": float, "retorno_min": float,
     "viavel": bool, "avaliacoes": int, "tempo_execucao_s": float, "explicacao": str}

    Orçamento insuficiente NÃO é erro: devolve visitas = [] e a explicação (caso A3).
    """
    cen = _normalizar_cenario(cenario)
    limite = _validar_entrada(cen, metodo, semente, max_avaliacoes)
    locais = dados.carregar_pois() if pois is None else pois
    try:
        avaliador = Avaliador(locais, cen)
    except KeyError as exc:
        raise EntradaInvalida(f"Dados de locais inválidos: campo ou categoria ausente ({exc}).") from exc

    inicio = time.perf_counter()
    diagnostico = _diagnosticar_orcamento(avaliador)
    if diagnostico is not None:
        return {
            "visitas": [],
            "utilidade": 0.0,
            "tempo_total_min": 0.0,
            "retorno_min": 0.0,
            "viavel": True,
            "avaliacoes": 0,
            **({"historico": []} if incluir_historico else {}),
            "tempo_execucao_s": time.perf_counter() - inicio,
            "explicacao": diagnostico["mensagem"],
        }

    avaliador.zerar_contador()
    roteiro, historico = _executar_metodo(avaliador, metodo, semente, limite)
    duracao_s = time.perf_counter() - inicio

    visitas, retorno_min = _montar_visitas(avaliador, roteiro)
    tempo_total = avaliador.tempo(roteiro)
    utilidade = avaliador.utilidade(roteiro)
    sem_repeticao = len(set(roteiro)) == len(roteiro)
    viavel = sem_repeticao and tempo_total <= cen.orcamento_min + TOLERANCIA_MIN

    return {
        "visitas": visitas,
        "utilidade": utilidade,
        "tempo_total_min": tempo_total,
        "retorno_min": retorno_min,
        "viavel": viavel,
        "avaliacoes": avaliador.avaliacoes,
        **({"historico": historico} if incluir_historico else {}),
        "tempo_execucao_s": duracao_s,
        "explicacao": _montar_explicacao(
            metodo,
            len(visitas),
            utilidade,
            tempo_total,
            cen.orcamento_min,
            retorno_min,
            avaliador.avaliacoes,
            viavel,
        ),
    }
