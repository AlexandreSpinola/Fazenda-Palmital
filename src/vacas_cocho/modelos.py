"""Carregamento dos modelos de deteccao/segmentacao (Ultralytics)."""
import os
from pathlib import Path

from .config import MODELOS

MODELO_PADRAO = MODELOS / "yoloe-vaca.pt"


def preparar_modelo_padrao():
    """Cria modelos/yoloe-vaca.pt: YOLOE com o vocabulario 'cow' embutido,
    para nao precisar carregar o codificador de texto (~600 MB) toda vez."""
    from ultralytics import YOLOE

    print("Preparando o modelo padrao (download unico, ~700 MB)...")
    MODELOS.mkdir(parents=True, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(MODELOS)  # os downloads do ultralytics caem na pasta atual
    try:
        m = YOLOE("yoloe-11l-seg.pt")
        m.set_classes(["cow"], m.get_text_pe(["cow"]))
        m.save(MODELO_PADRAO.name)
    finally:
        os.chdir(cwd)
    for f in ("yoloe-11l-seg.pt", "mobileclip_blt.ts"):
        (MODELOS / f).unlink(missing_ok=True)


def carregar_modelo(caminho=None):
    """Sem caminho: YOLOE 'cow' (zero-shot). Com caminho: qualquer .pt do
    Ultralytics (deteccao ou segmentacao), ex. o modelo treinado no CVAT."""
    from ultralytics import YOLO, YOLOE

    if caminho is None:
        if not MODELO_PADRAO.exists():
            preparar_modelo_padrao()
        caminho = MODELO_PADRAO
    caminho = Path(caminho)
    return YOLOE(str(caminho)) if "yoloe" in caminho.stem else YOLO(str(caminho))
