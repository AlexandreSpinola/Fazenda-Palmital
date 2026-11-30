"""
Gera um lote pre-anotado para o CVAT a partir dos videos .dav do NVR Intelbras.

Para cada video:
  1. le os frames em sequencia. O NVR grava por MOVIMENTO (o arquivo de 24h
     tem buracos), entao o horario de cada frame vem do timestamp do video,
     nunca da contagem de frames;
  2. pega 1 frame candidato a cada --intervalo segundos de video;
  3. segmenta as vacas e descarta os frames sem vaca;
  4. escolhe ate --max-por-video frames espalhados pelas horas do dia
     (variedade de luz: madrugada, manha, tarde, noite).

Saida (pasta --saida, padrao dados/lotes/lote_<data_hora>):
  imagens/             JPGs selecionados (nome = camera + data/hora)
  imagens.zip          as mesmas imagens, para criar a task no CVAT
  anotacoes_cvat.zip   pre-anotacoes (formato "CVAT for images 1.1")
  frames.csv           indice: imagem, video, camera, data_hora, n_vacas
  previews/            (com --previews) imagens com os poligonos desenhados

Modelo: por padrao usa YOLOE com o vocabulario "cow" (zero-shot, sem treino).
Depois do 1o ciclo de anotacao, passe o modelo treinado com --modelo.

Uso:
    vacas-cocho gerar-lote dados\\gravacoes\\VIDEO.dav
    vacas-cocho gerar-lote "dados\\gravacoes\\*.dav" --saida dados\\lotes\\lote_002 --previews
    vacas-cocho gerar-lote VIDEO.dav --modelo runs\\segment\\v1\\weights\\best.pt
"""
import argparse
import csv
import glob
import sys
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

import cv2

from ..anotacao import desenhar_preview, escrever_xml_cvat, segmentar, selecionar
from ..config import LOTES
from ..modelos import carregar_modelo
from ..video import info_video, ler_video


def expandir_videos(padroes):
    # o PowerShell nao expande '*.dav', entao o proprio comando expande
    videos = []
    for p in padroes:
        achados = sorted(glob.glob(p))
        videos += achados if achados else [p]
    return [Path(v) for v in videos]


def criar_parser():
    p = argparse.ArgumentParser(prog="vacas-cocho gerar-lote", description=__doc__.split("\n\n")[0])
    p.add_argument("videos", nargs="+", help="arquivos .dav (aceita curingas: *.dav)")
    p.add_argument("--saida", help="pasta do lote (padrao: dados/lotes/lote_AAAAMMDD_HHMM)")
    p.add_argument("--intervalo", type=float, default=30,
                   help="segundos de video entre frames candidatos (padrao 30)")
    p.add_argument("--max-por-video", type=int, default=150,
                   help="maximo de frames selecionados por video (padrao 150)")
    p.add_argument("--min-vacas", type=int, default=1,
                   help="descarta frames com menos vacas que isso (padrao 1)")
    p.add_argument("--conf", type=float, default=0.15,
                   help="confianca minima da deteccao (padrao 0.15; baixa de proposito: "
                        "e mais rapido apagar um falso positivo no CVAT do que desenhar uma vaca)")
    p.add_argument("--modelo", help="modelo .pt de segmentacao (padrao: YOLOE 'cow')")
    p.add_argument("--previews", action="store_true", help="salva imagens com as mascaras desenhadas")
    return p


def main(argv=None):
    args = criar_parser().parse_args(argv)

    videos = expandir_videos(args.videos)
    faltando = [v for v in videos if not v.exists()]
    if faltando:
        sys.exit("Arquivo(s) nao encontrado(s):\n  " + "\n  ".join(map(str, faltando)))

    saida = Path(args.saida or LOTES / f"lote_{datetime.now():%Y%m%d_%H%M}")
    if saida.exists() and any(saida.iterdir()):
        sys.exit(f"A pasta de saida ja existe e nao esta vazia: {saida}")
    pasta_imagens = saida / "imagens"
    pasta_imagens.mkdir(parents=True)
    if args.previews:
        (saida / "previews").mkdir()

    modelo = carregar_modelo(args.modelo)
    registros = []

    for video in videos:
        camera, inicio = info_video(video)
        print(f"\n{video.name}  (camera {camera}, inicio {inicio or 'desconhecido'})")
        candidatos, n_lidos = [], 0
        for t, frame in ler_video(video, args.intervalo):
            n_lidos += 1
            vacas = segmentar(modelo, frame, args.conf)
            if len(vacas) < args.min_vacas:
                continue
            quando = inicio + timedelta(seconds=t) if inicio else None
            ok, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
            candidatos.append({
                "t": t, "quando": quando, "vacas": vacas, "jpg": jpg,
                "hora": quando.hour if quando else int(t // 3600),
                "altura": frame.shape[0], "largura": frame.shape[1],
            })

        selecionados = selecionar(candidatos, args.max_por_video)
        for c in selecionados:
            marca = f"{c['quando']:%Y-%m-%d_%H-%M-%S}" if c["quando"] else f"t{int(c['t']):06d}"
            nome = f"{camera}_{marca}.jpg"
            c["jpg"].tofile(pasta_imagens / nome)  # tofile: aceita acento no caminho
            if args.previews:
                img = cv2.imdecode(c["jpg"], cv2.IMREAD_COLOR)
                cv2.imencode(".jpg", desenhar_preview(img, c["vacas"]))[1].tofile(saida / "previews" / nome)
            registros.append({
                "imagem": nome, "video": video.name, "camera": camera,
                "data_hora": c["quando"].isoformat(sep=" ") if c["quando"] else "",
                "t_video_s": round(c["t"], 1), "n_vacas": len(c["vacas"]),
                "vacas": c["vacas"], "altura": c["altura"], "largura": c["largura"],
            })
        horas = sorted({c["hora"] for c in selecionados})
        print(f"  {n_lidos} candidatos lidos | {len(candidatos)} com vaca | "
              f"{len(selecionados)} selecionados | horas cobertas: {horas}")

    if not registros:
        sys.exit("Nenhum frame com vaca encontrado; nada foi gerado.")

    registros.sort(key=lambda r: r["imagem"])
    escrever_xml_cvat(registros, saida / "annotations.xml")
    with zipfile.ZipFile(saida / "anotacoes_cvat.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(saida / "annotations.xml", "annotations.xml")
    (saida / "annotations.xml").unlink()
    with zipfile.ZipFile(saida / "imagens.zip", "w", zipfile.ZIP_STORED) as z:
        for r in registros:
            z.write(pasta_imagens / r["imagem"], r["imagem"])

    colunas = ["imagem", "video", "camera", "data_hora", "t_video_s", "n_vacas"]
    with open(saida / "frames.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=colunas, extrasaction="ignore")
        w.writeheader()
        w.writerows(registros)

    total_vacas = sum(r["n_vacas"] for r in registros)
    print(f"\nLote pronto: {saida}")
    print(f"  {len(registros)} imagens, {total_vacas} vacas pre-anotadas")
    print(f"  Para enviar ao CVAT: vacas-cocho enviar-lote {saida}")


if __name__ == "__main__":
    main()
