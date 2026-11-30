"""
Pre-anotacao para o CVAT: mascaras -> poligonos, selecao de frames variados
e escrita no formato "CVAT for images 1.1".
"""
import xml.etree.ElementTree as ET
from collections import defaultdict

import cv2
import numpy as np

ROTULO = "vaca"
AREA_MIN = 2000  # px; descarta mascaras minusculas (pedaco de rabo/pata na borda)
# a barra do cocho as vezes corta a mascara em duas (cabeca / corpo);
# um fechamento morfologico une os pedacos antes de virar poligono
KERNEL_FECHAMENTO = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))


def mascara_para_poligono(mascara, tolerancia_px=2.0):
    m = (mascara > 0.5).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, KERNEL_FECHAMENTO)
    contornos, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contornos:
        return None
    c = max(contornos, key=cv2.contourArea)
    if cv2.contourArea(c) < AREA_MIN:
        return None
    c = cv2.approxPolyDP(c, tolerancia_px, True).reshape(-1, 2)
    return c if len(c) >= 3 else None


def segmentar(modelo, frame, conf):
    """Retorna [(poligono Nx2, confianca), ...] das vacas no frame."""
    r = modelo.predict(frame, conf=conf, iou=0.5, retina_masks=True, verbose=False)[0]
    if r.masks is None:
        return []
    vacas = []
    for mascara, c in zip(r.masks.data.cpu().numpy(), r.boxes.conf.tolist()):
        pol = mascara_para_poligono(mascara)
        if pol is not None:
            vacas.append((pol, c))
    return vacas


def espalhados(lista, k):
    """k itens igualmente espacados de `lista` (todos, se k >= len)."""
    if k >= len(lista):
        return list(lista)
    idx = np.linspace(0, len(lista) - 1, k).round().astype(int)
    return [lista[i] for i in idx]


def selecionar(candidatos, n):
    """Ate n candidatos espalhados pelas horas do dia: cada hora recebe uma
    cota igual; o que uma hora vazia nao usa passa para as mais cheias.
    Cada candidato e um dict com 'hora' e 't' (segundos no video)."""
    if len(candidatos) <= n:
        return candidatos
    por_hora = defaultdict(list)
    for c in candidatos:
        por_hora[c["hora"]].append(c)
    grupos = sorted(por_hora.values(), key=len)
    escolhidos, restante = [], n
    for i, grupo in enumerate(grupos):
        pegar = espalhados(grupo, restante // (len(grupos) - i))
        escolhidos += pegar
        restante -= len(pegar)
    return sorted(escolhidos, key=lambda c: c["t"])


def escrever_xml_cvat(registros, caminho):
    """Formato 'CVAT for images 1.1'. O id de cada imagem segue a ordem dos
    registros, que deve ser a alfabetica dos nomes (a ordem padrao em que o
    CVAT monta a task)."""
    raiz = ET.Element("annotations")
    ET.SubElement(raiz, "version").text = "1.1"
    for i, r in enumerate(registros):
        img = ET.SubElement(raiz, "image", id=str(i), name=r["imagem"],
                            width=str(r["largura"]), height=str(r["altura"]))
        for pol, _ in r["vacas"]:
            ET.SubElement(img, "polygon", label=ROTULO, source="auto",
                          occluded="0", z_order="0",
                          points=";".join(f"{x:.1f},{y:.1f}" for x, y in pol))
    ET.indent(raiz)
    ET.ElementTree(raiz).write(caminho, encoding="utf-8", xml_declaration=True)


def desenhar_preview(img, vacas):
    sobreposicao = img.copy()
    for pol, _ in vacas:
        cv2.fillPoly(sobreposicao, [pol.astype(np.int32)], (0, 0, 255))
    saida = cv2.addWeighted(img, 0.6, sobreposicao, 0.4, 0)
    for pol, conf in vacas:
        cv2.polylines(saida, [pol.astype(np.int32)], True, (0, 0, 255), 2)
        x, y = pol.min(axis=0)
        cv2.putText(saida, f"{conf:.2f}", (int(x) + 4, int(y) + 24), 0, 0.8, (0, 0, 255), 2)
    return saida
