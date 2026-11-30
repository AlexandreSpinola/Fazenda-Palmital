from datetime import datetime

from vacas_cocho.video import info_video, ocultar_senha


def test_camera_e_inicio_vem_do_nome_do_arquivo_do_nvr():
    camera, inicio = info_video("dados/gravacoes/192.168.10.66-Ch.1-VIP Intelbras-2026-10-01-00-14-59.dav")
    assert camera == "ch01"
    assert inicio == datetime(2026, 10, 1, 0, 14, 59)


def test_camera_do_rtsp_vem_de_configs_cameras():
    camera, inicio = info_video("rtsp://admin:x@192.168.10.66:554/cam/realmonitor?channel=2&subtype=1")
    assert camera == "ch01"
    assert inicio is None


def test_log_do_ffmpeg_desligado_sem_callback():
    # set_level(PANIC/ERROR...) instala um callback em Python que trava o
    # processo ao fechar um video no meio (deadlock com as threads do decodificador)
    import importlib

    import av.logging
    importlib.import_module("vacas_cocho.video")  # o import configura o log
    assert av.logging.get_level() is None


def test_senha_nunca_aparece():
    url = "rtsp://admin:segredo@192.168.10.66:554/cam/realmonitor?channel=1"
    assert "segredo" not in ocultar_senha(url)
    erro = f"Connection failed: '{url}'; last error"
    assert "segredo" not in ocultar_senha(erro)
