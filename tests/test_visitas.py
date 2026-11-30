from datetime import datetime, timedelta

import pytest

from vacas_cocho.visitas import Ocupacao, Visitas

T0 = datetime(2026, 10, 1, 6, 0, 0)


def seg(s):
    return T0 + timedelta(seconds=s)


@pytest.fixture
def fechadas():
    return []


def nova(fechadas, tolerancia=60, raio_x=100, min_duracao=20):
    return Visitas(tolerancia, raio_x, min_duracao, fechadas.append)


def test_visita_simples_dura_do_primeiro_ao_ultimo_frame_no_cocho(fechadas):
    v = nova(fechadas)
    for s in range(0, 121):
        v.atualizar(seg(s), [("1-1", 300)])
    v.atualizar(seg(200), [])  # 80 s fora > tolerancia de 60 s: fecha
    assert len(fechadas) == 1
    assert fechadas[0]["inicio"] == seg(0)
    assert fechadas[0]["fim"] == seg(120)


def test_saida_curta_menor_que_a_tolerancia_nao_quebra_a_visita(fechadas):
    v = nova(fechadas)
    for s in range(0, 60):
        v.atualizar(seg(s), [("1-1", 300)])
    for s in range(60, 90):  # 30 s com a cabeca fora
        v.atualizar(seg(s), [])
    for s in range(90, 150):
        v.atualizar(seg(s), [("1-1", 300)])
    v.fechar_todas()
    assert len(fechadas) == 1
    assert (fechadas[0]["fim"] - fechadas[0]["inicio"]).total_seconds() == 149


def test_saida_maior_que_a_tolerancia_vira_duas_visitas(fechadas):
    v = nova(fechadas)
    for s in range(0, 60):
        v.atualizar(seg(s), [("1-1", 300)])
    for s in range(60, 200):
        v.atualizar(seg(s), [])
    for s in range(200, 260):
        v.atualizar(seg(s), [("1-1", 300)])
    v.fechar_todas()
    assert len(fechadas) == 2


def test_troca_de_id_na_mesma_posicao_continua_a_mesma_visita(fechadas):
    v = nova(fechadas)
    for s in range(0, 60):
        v.atualizar(seg(s), [("1-1", 300)])
    for s in range(60, 120):  # o rastreador perdeu a vaca e deu outro ID
        v.atualizar(seg(s), [("1-7", 320)])
    v.fechar_todas()
    assert len(fechadas) == 1
    assert fechadas[0]["ids"] == {"1-1", "1-7"}


def test_vaca_vizinha_em_outra_posicao_e_outra_visita(fechadas):
    v = nova(fechadas)
    for s in range(0, 60):
        v.atualizar(seg(s), [("1-1", 300)])
    for s in range(60, 120):
        v.atualizar(seg(s), [("1-2", 700)])  # longe demais (raio 100 px)
    v.fechar_todas()
    assert len(fechadas) == 2


def test_duas_vacas_lado_a_lado_ao_mesmo_tempo(fechadas):
    v = nova(fechadas)
    for s in range(0, 100):
        v.atualizar(seg(s), [("1-1", 300), ("1-2", 360)])  # perto, mas ambas presentes
    v.fechar_todas()
    assert len(fechadas) == 2


def test_visita_curta_e_descartada(fechadas):
    v = nova(fechadas, min_duracao=20)
    for s in range(0, 10):
        v.atualizar(seg(s), [("1-1", 300)])
    v.fechar_todas()
    assert fechadas == []
    assert v.descartadas == 1


def test_ocupacao_agrega_por_minuto():
    minutos = []
    o = Ocupacao(lambda m, cocho, quadro: minutos.append((m, max(cocho), sum(quadro) / len(quadro))))
    for s in range(0, 120):
        o.adicionar(seg(s), n_cocho=2 if s < 60 else 3, n_quadro=4)
    o.fechar()
    assert [m for m, _, _ in minutos] == [seg(0), seg(60)]
    assert [pico for _, pico, _ in minutos] == [2, 3]
