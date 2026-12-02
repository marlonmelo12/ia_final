"""Avaliação e inicialização compartilhadas pelas buscas locais."""


class BuscaLocal:
    def __init__(self, avaliador, limite):
        self.avaliador = avaliador
        self.limite = limite
        self.locais = list(avaliador.locais)
        self.melhor = []
        self.utilidade = 0
        self.historico = []

    @property
    def tem_orcamento(self):
        return self.avaliador.avaliacoes < self.limite

    def avaliar(self, roteiro):
        utilidade, tempo, viavel = self.avaliador.avaliar(roteiro)
        if viavel and utilidade > self.utilidade:
            self.melhor = roteiro
            self.utilidade = utilidade
        self.historico.append(self.utilidade)
        return utilidade, tempo, viavel

    def inicial(self, rng):
        """Sorteia um roteiro viável, reservando a busca para explorar a vizinhança."""
        locais = self.locais.copy()
        rng.shuffle(locais)
        roteiro = []
        utilidade, tempo = 0, 0.0
        for local in locais:
            if not self.tem_orcamento:
                break
            candidato = roteiro + [local]
            ganho, duracao, viavel = self.avaliar(candidato)
            if viavel:
                roteiro, utilidade, tempo = candidato, ganho, duracao
        return roteiro, utilidade, tempo
