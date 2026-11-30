import xml.etree.ElementTree as ET

import numpy as np

from vacas_cocho.anotacao import escrever_xml_cvat, mascara_para_poligono, selecionar


def test_barra_cortando_a_vaca_vira_um_poligono_so():
    mascara = np.zeros((720, 1280), np.float32)
    mascara[100:270, 500:600] = 1   # cabeca, acima da barra
    mascara[285:600, 450:650] = 1   # corpo, abaixo (15 px de barra no meio)
    pol = mascara_para_poligono(mascara)
    assert pol is not None
    assert pol[:, 1].min() <= 105 and pol[:, 1].max() >= 595


def test_mascara_minuscula_e_ignorada():
    mascara = np.zeros((720, 1280), np.float32)
    mascara[10:30, 10:30] = 1
    assert mascara_para_poligono(mascara) is None


def test_selecao_cobre_todas_as_horas():
    # hora 6 tem muito mais frames que as outras; mesmo assim todas aparecem
    candidatos = [{"hora": 6, "t": i} for i in range(500)]
    candidatos += [{"hora": h, "t": 10_000 + h * 10 + i} for h in (0, 12, 18) for i in range(5)]
    escolhidos = selecionar(candidatos, 40)
    assert len(escolhidos) == 40
    assert {c["hora"] for c in escolhidos} == {0, 6, 12, 18}
    assert [c["t"] for c in escolhidos] == sorted(c["t"] for c in escolhidos)


def test_xml_cvat(tmp_path):
    pol = np.array([[10, 10], [100, 10], [100, 100]])
    registros = [{"imagem": "ch00_a.jpg", "largura": 1280, "altura": 720, "vacas": [(pol, 0.9)]}]
    escrever_xml_cvat(registros, tmp_path / "annotations.xml")
    raiz = ET.parse(tmp_path / "annotations.xml").getroot()
    img = raiz.find("image")
    assert img.get("name") == "ch00_a.jpg" and img.get("id") == "0"
    assert img.find("polygon").get("label") == "vaca"
    assert img.find("polygon").get("points") == "10.0,10.0;100.0,10.0;100.0,100.0"
