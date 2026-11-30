"""
Leitura de video (.dav do NVR Intelbras e RTSP ao vivo), horario e camera a
partir do nome do arquivo, e gravacao de MP4.
"""
import re
import time
from datetime import datetime
from pathlib import Path

import av
import av.error
import av.logging
from tqdm import tqdm

from .config import camera_do_canal

# O HEVC do NVR gera milhares de avisos ('CABAC_MAX_BIN', 'Two slices...')
# que nao afetam a imagem. set_level(None) desliga o log do ffmpeg sem
# callback. NAO use set_level(PANIC/ERROR/...): isso instala um callback em
# Python, as threads do decodificador passam a disputar o GIL para registrar
# cada aviso, e fechar o video no meio da leitura trava o processo
# (deadlock; reproduzido em 30/11/2026 com PyAV 19.0.1 e 19.0.2).
av.logging.set_level(None)

RE_CANAL = re.compile(r"Ch\.(\d+)", re.IGNORECASE)
RE_INICIO = re.compile(r"(\d{4}-\d{2}-\d{2}-\d{2}-\d{2}-\d{2})")
RE_CANAL_RTSP = re.compile(r"channel=(\d+)", re.IGNORECASE)


def eh_rtsp(fonte):
    return str(fonte).lower().startswith("rtsp://")


def ocultar_senha(texto):
    """Esconde usuario:senha de URLs (inclusive dentro de mensagens de erro)."""
    return re.sub(r"//[^@/\s]+@", "//***@", str(texto))


def info_video(fonte):
    """(camera, horario de inicio) de uma fonte de video.

    Arquivo: tirados do nome que o NVR da ao arquivo,
    '192.168.10.66-Ch.0-VIP Intelbras-2026-10-01-00-00-53.dav' -> ('ch00', 2026-10-01 00:00:53).
    RTSP: a camera vem do 'channel=N' da URL (configs/cameras.yaml) e o inicio e None.
    """
    if eh_rtsp(fonte):
        m = RE_CANAL_RTSP.search(str(fonte))
        if not m:
            return "rtsp", None
        canal = int(m.group(1))
        return camera_do_canal(canal) or f"ch{canal - 1:02d}", None
    nome = Path(fonte).stem
    m = RE_CANAL.search(nome)
    camera = f"ch{int(m.group(1)):02d}" if m else re.sub(r"\W+", "_", nome)[:30]
    m = RE_INICIO.search(nome)
    inicio = datetime.strptime(m.group(1), "%Y-%m-%d-%H-%M-%S") if m else None
    return camera, inicio


def ler_video(caminho, intervalo, barra_desc="  video"):
    """Gera (segundos desde o inicio do video, frame BGR) a cada `intervalo`
    segundos de video. O NVR grava por MOVIMENTO: o tempo vem do timestamp
    (pts) de cada frame, nunca da contagem de frames, e pode dar saltos."""
    with av.open(str(caminho)) as conteiner:
        stream = conteiner.streams.video[0]
        stream.thread_type = "AUTO"
        duracao = conteiner.duration / av.time_base if conteiner.duration else 0
        barra = tqdm(total=round(duracao), unit="s", desc=barra_desc, leave=False)
        decodificador = conteiner.decode(stream)
        t_inicial, proximo = None, 0.0
        try:
            for frame in decodificador:
                if frame.time is None:
                    continue
                if t_inicial is None:
                    t_inicial = frame.time
                t = frame.time - t_inicial
                if t < proximo:
                    continue
                barra.update(max(0, min(round(t), barra.total) - barra.n))
                yield t, frame.to_ndarray(format="bgr24")
                proximo = t + intervalo
        finally:
            # fechar o decodificador ANTES do conteiner: com o PyAV 19.0.2,
            # fechar o conteiner com a decodificacao pela metade trava o
            # processo (ex. --fim antes do fim do video)
            decodificador.close()
            barra.close()


def ler_rtsp(url, intervalo, espera_reconexao=10):
    """Gera (horario atual, frame BGR) da camera ao vivo a cada `intervalo`
    segundos. Se a conexao cair, tenta de novo indefinidamente."""
    proximo = 0.0
    while True:
        try:
            with av.open(url, options={"rtsp_transport": "tcp", "timeout": "10000000"}) as c:
                stream = c.streams.video[0]
                stream.thread_type = "AUTO"
                print(f"  conectado: {ocultar_senha(url)}")
                decodificador = c.decode(stream)
                try:
                    for frame in decodificador:
                        agora = time.monotonic()
                        if agora < proximo:
                            continue  # decodifica tudo (precisa), mas so processa 1 a cada `intervalo`
                        proximo = agora + intervalo
                        yield datetime.now(), frame.to_ndarray(format="bgr24")
                finally:
                    decodificador.close()  # antes do conteiner (ver ler_video)
        except (av.error.FFmpegError, OSError) as e:
            # a mensagem do ffmpeg repete a URL, com a senha
            print(f"  conexao com a camera falhou ({ocultar_senha(e)}); nova tentativa em {espera_reconexao} s")
            time.sleep(espera_reconexao)


class EscritorVideo:
    """Grava MP4 em H.264 (abre em qualquer player, ao contrario do 'mp4v'
    do OpenCV) e bem menor."""

    def __init__(self, caminho, largura, altura, fps=8):
        self.conteiner = av.open(str(caminho), "w")
        self.stream = self.conteiner.add_stream("libx264", rate=fps)
        self.stream.width, self.stream.height = largura - largura % 2, altura - altura % 2
        self.stream.pix_fmt = "yuv420p"
        self.stream.options = {"crf": "26", "preset": "veryfast"}

    def escrever(self, img_bgr):
        img = img_bgr[:self.stream.height, :self.stream.width]
        for pacote in self.stream.encode(av.VideoFrame.from_ndarray(img, format="bgr24")):
            self.conteiner.mux(pacote)

    def fechar(self):
        for pacote in self.stream.encode():
            self.conteiner.mux(pacote)
        self.conteiner.close()
