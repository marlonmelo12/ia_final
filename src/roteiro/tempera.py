"""Têmpera simulada com critério de aceitação de Metropolis."""

from math import exp

from roteiro.busca_local import BuscaLocal
from roteiro.vizinhanca import vizinho_aleatorio


def tempera_simulada(avaliador, rng, max_avaliacoes: int, t_inicial: float, resfriamento: float, t_minima: float):
    """Retorna o melhor roteiro viável e a melhor utilidade após cada avaliação."""
    busca = BuscaLocal(avaliador, max_avaliacoes)
    atual, utilidade, _ = busca.inicial(rng)
    temperatura = t_inicial
    while busca.locais and busca.tem_orcamento and temperatura >= t_minima:
        vizinho = vizinho_aleatorio(atual, busca.locais, rng)
        ganho, _, viavel = busca.avaliar(vizinho)
        delta = ganho - utilidade
        if viavel and (delta >= 0 or rng.random() < exp(delta / temperatura)):
            atual, utilidade = vizinho, ganho
        temperatura *= resfriamento
    return busca.melhor, busca.historico
