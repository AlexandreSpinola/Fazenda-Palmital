"""
Ponto de entrada unico:  vacas-cocho <comando> [opcoes]
(ou, sem o atalho instalado:  python -m vacas_cocho <comando> [opcoes])
"""
import importlib
import sys

COMANDOS = {
    "contar-visitas": ("vacas_cocho.cli.contar_visitas", "visitas e ocupacao do cocho (video ou RTSP)"),
    "gerar-lote": ("vacas_cocho.cli.gerar_lote_cvat", "frames com vaca + pre-anotacoes para o CVAT"),
    "enviar-lote": ("vacas_cocho.cli.enviar_lote_cvat", "envia um lote para o CVAT (projeto, task, jobs)"),
    "testar-camera": ("vacas_cocho.cli.testar_camera", "testa o RTSP e salva uma foto de cada camera"),
}


def uso():
    linhas = ["uso: vacas-cocho <comando> [opcoes]", "", "comandos:"]
    linhas += [f"  {nome:<15} {desc}" for nome, (_, desc) in COMANDOS.items()]
    linhas += ["", "ajuda de um comando: vacas-cocho <comando> --help"]
    return "\n".join(linhas)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help"):
        print(uso())
        return 0
    if argv[0] not in COMANDOS:
        print(f"comando desconhecido: {argv[0]}\n\n{uso()}", file=sys.stderr)
        return 2
    modulo = importlib.import_module(COMANDOS[argv[0]][0])
    return modulo.main(argv[1:])


if __name__ == "__main__":
    sys.exit(main())
