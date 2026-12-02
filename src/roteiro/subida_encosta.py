"""Subida de encosta com reinícios aleatórios."""

from roteiro.busca_local import BuscaLocal
from roteiro.vizinhanca import vizinho_aleatorio


def subida_com_reinicios(avaliador, rng, max_avaliacoes: int, n_reinicios: int, vizinhos_por_passo: int):
    """Retorna o melhor roteiro viável e a melhor utilidade após cada avaliação."""
    busca = BuscaLocal(avaliador, max_avaliacoes)
    for _ in range(1 + n_reinicios):
        if not busca.tem_orcamento or not busca.locais:
            break
        atual, utilidade, tempo = busca.inicial(rng)
        while busca.tem_orcamento:
            melhor_passo = atual
            melhor_pontuacao = (utilidade, -tempo)
            for _ in range(vizinhos_por_passo):
                if not busca.tem_orcamento:
                    break
                vizinho = vizinho_aleatorio(atual, busca.locais, rng)
                ganho, duracao, viavel = busca.avaliar(vizinho)
                if viavel and (ganho, -duracao) > melhor_pontuacao:
                    melhor_passo = vizinho
                    melhor_pontuacao = (ganho, -duracao)
            if melhor_passo is atual:
                break
            atual = melhor_passo
            utilidade, tempo_negativo = melhor_pontuacao
            tempo = -tempo_negativo
    return busca.melhor, busca.historico
