"""
Regras de visita e ocupacao do cocho, independentes do modelo e do video.

- Uma VISITA comeca quando uma vaca rastreada entra no cocho (cabeca alem da
  barra) e termina quando ela fica mais de `tolerancia` segundos fora.
- Se o rastreador trocar o ID da mesma vaca, o ID novo que aparece na mesma
  posicao (ate `raio_x` px) de uma visita que "sumiu" continua essa visita.
- A OCUPACAO e agregada por minuto: vacas no cocho (media, maximo) e no quadro.
"""
import numpy as np


class Visitas:
    """Abre, estende e fecha visitas a partir das vacas rastreadas no cocho."""

    def __init__(self, tolerancia, raio_x, min_duracao, ao_fechar):
        self.tolerancia = tolerancia    # s fora do cocho ate encerrar a visita
        self.raio_x = raio_x            # px: mesma posicao = mesma vaca com ID novo
        self.min_duracao = min_duracao  # s: visitas mais curtas sao descartadas
        self.ao_fechar = ao_fechar
        self.abertas = {}               # id de rastreio -> visita
        self.total = 0
        self.descartadas = 0

    def _unicas(self):
        return list({id(v): v for v in self.abertas.values()}.values())

    def atualizar(self, quando, vacas_no_cocho):
        """vacas_no_cocho: [(id de rastreio, x do centro), ...] deste frame."""
        atualizadas, novas = set(), []
        for tid, cx in vacas_no_cocho:
            if tid in self.abertas:
                v = self.abertas[tid]
                v["fim"], v["xs"] = quando, v["xs"] + [cx]
                atualizadas.add(id(v))
            else:
                novas.append((tid, cx))

        for tid, cx in novas:
            # ID novo no lugar de uma visita que "sumiu" neste frame:
            # e a mesma vaca (o rastreador trocou o ID) e a visita continua
            candidatas = [v for v in self._unicas() if id(v) not in atualizadas
                          and abs(np.median(v["xs"][-5:]) - cx) < self.raio_x]
            if candidatas:
                v = min(candidatas, key=lambda v: abs(np.median(v["xs"][-5:]) - cx))
            else:
                self.total += 1
                v = {"visita": self.total, "inicio": quando, "xs": [], "ids": set()}
            v["fim"], v["xs"] = quando, v["xs"] + [cx]
            v["ids"].add(tid)
            self.abertas[tid] = v
            atualizadas.add(id(v))

        self._fechar(lambda v: (quando - v["fim"]).total_seconds() > self.tolerancia)

    def fechar_todas(self):
        self._fechar(lambda v: True)

    def _fechar(self, deve_fechar):
        for v in self._unicas():
            if not deve_fechar(v):
                continue
            for tid in [t for t, w in self.abertas.items() if w is v]:
                del self.abertas[tid]
            if (v["fim"] - v["inicio"]).total_seconds() >= self.min_duracao:
                self.ao_fechar(v)
            else:
                self.descartadas += 1


class Ocupacao:
    """Agrega, por minuto, quantas vacas estao no cocho e no quadro."""

    def __init__(self, ao_fechar_minuto):
        self.ao_fechar_minuto = ao_fechar_minuto
        self.minuto, self.cocho, self.quadro = None, [], []

    def adicionar(self, quando, n_cocho, n_quadro):
        minuto = quando.replace(second=0, microsecond=0)
        if self.minuto is not None and minuto != self.minuto:
            self.fechar()
        self.minuto = minuto
        self.cocho.append(n_cocho)
        self.quadro.append(n_quadro)

    def fechar(self):
        if self.minuto is not None and self.cocho:
            self.ao_fechar_minuto(self.minuto, self.cocho, self.quadro)
        self.minuto, self.cocho, self.quadro = None, [], []
