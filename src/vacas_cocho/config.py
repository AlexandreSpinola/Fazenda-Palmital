"""
Onde ficam modelos, configuracoes e dados, e a configuracao de cada camera.

A raiz e a pasta do repositorio (a que tem o pyproject.toml). Quando o pacote
esta instalado em outro lugar (ex. o kit do pen drive), a raiz vem da
variavel de ambiente VACAS_COCHO_RAIZ. Os dados podem ficar fora da raiz
(ex. fora do OneDrive) com VACAS_COCHO_DADOS.
"""
import os
from functools import lru_cache
from pathlib import Path

import yaml


def _raiz():
    if os.environ.get("VACAS_COCHO_RAIZ"):
        return Path(os.environ["VACAS_COCHO_RAIZ"]).resolve()
    repositorio = Path(__file__).resolve().parents[2]  # src/vacas_cocho/config.py
    if (repositorio / "pyproject.toml").exists():
        return repositorio
    return Path.cwd()


RAIZ = _raiz()
MODELOS = RAIZ / "modelos"
CONFIGS = RAIZ / "configs"
DADOS = Path(os.environ.get("VACAS_COCHO_DADOS", RAIZ / "dados"))
GRAVACOES = DADOS / "gravacoes"
LOTES = DADOS / "lotes"
RESULTADOS = DADOS / "resultados"

RASTREADOR = CONFIGS / "rastreador.yaml"
CAMERAS = CONFIGS / "cameras.yaml"


@lru_cache
def _cameras():
    if not CAMERAS.exists():
        return {"padrao": {}, "cameras": {}}
    dados = yaml.safe_load(CAMERAS.read_text(encoding="utf-8")) or {}
    return {"padrao": dados.get("padrao") or {}, "cameras": dados.get("cameras") or {}}


def config_camera(camera):
    """Configuracao da camera (ex. {'linha': 0.40, 'canal_rtsp': 1}), com os
    valores de 'padrao' para o que nao estiver definido."""
    c = _cameras()
    return {**c["padrao"], **(c["cameras"].get(camera) or {})}


def camera_do_canal(canal):
    """Nome da camera (ex. 'ch00') cujo canal_rtsp e `canal`, ou None."""
    for nome, cfg in _cameras()["cameras"].items():
        if cfg and cfg.get("canal_rtsp") == canal:
            return nome
    return None
