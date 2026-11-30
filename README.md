# Vacas no Cocho

**GEDAI / Fazenda Palmital.** Visão computacional para medir, a partir das
câmeras zenitais sobre o cocho:
- **quantas vezes cada vaca vai ao cocho** e **quanto tempo fica**;
- a **taxa de ocupação do cocho** ao longo do dia.

O objetivo é correlacionar esses dados com produção de leite, mastite e
outros indicadores.

```
câmeras Intelbras (1 fps) → NVR → vídeo .dav / RTSP
   → segmentação das vacas (YOLOE → modelo próprio via fine-tuning)
   → rastreamento + regra "cabeça além da barra"  → visitas e ocupação
   → re-ID por clusters (padrão de manchas)       → visitas por vaca
```

## Situação

| Etapa | Estado |
|---|---|
| Pré-anotação automática + CVAT local para os bolsistas | ✅ pronto |
| Ocupação do cocho e visitas anônimas (`contar-visitas`) | ✅ v0, falta validar contra contagem manual |
| Fine-tuning do segmentador com as anotações do CVAT | ⏳ aguardando anotação do `lote_001` |
| Identificação individual (re-ID por clusters) | ⏳ |
| Execução contínua (laboratório × fazenda) | ⏳ em decisão, ver [docs/infraestrutura.md](docs/infraestrutura.md) |

## Instalação

Requer Python ≥ 3.12. Com placa NVIDIA, instale **antes** o PyTorch com CUDA
(a RTX 5070 exige CUDA ≥ 12.8):

```powershell
winget install Microsoft.VCRedist.2015+.x64      # o PyTorch precisa no Windows
python -m venv ..\venv
..\venv\Scripts\python -m pip install torch==2.14.1 torchvision==0.29.1 --index-url https://download.pytorch.org/whl/cu130
..\venv\Scripts\python -m pip install -e ".[cvat,dev]"
..\venv\Scripts\vacas-cocho --help
```

Sem GPU, pule a linha do PyTorch: o `pip` instala a versão CPU. Na 1ª
execução, o modelo padrão (YOLOE "cow", ~700 MB) é baixado para `modelos/`.

## Uso

Um comando, `vacas-cocho`, com subcomandos (também funciona como
`python -m vacas_cocho`):

```powershell
# visitas e ocupação num vídeo gravado (ou ao vivo, passando a URL rtsp://)
vacas-cocho contar-visitas dados\gravacoes\VIDEO.dav --inicio 05:30 --fim 06:30 --video

# testar o RTSP e conferir a linha da barra em cada câmera
vacas-cocho testar-camera "rtsp://admin:SENHA@192.168.10.66:554/cam/realmonitor?channel=1&subtype=1"

# lote pré-anotado para o CVAT, e envio para os bolsistas
vacas-cocho gerar-lote "dados\gravacoes\*.dav" --saida dados\lotes\lote_002 --previews
vacas-cocho enviar-lote dados\lotes\lote_002 --responsaveis bolsista1,bolsista2
```

`contar-visitas` grava em `dados/resultados/<camera>_<data>/`:
- `visitas.csv`: entrada, saída e duração de cada visita;
- `ocupacao.csv`: vacas no cocho por minuto;
- `deteccoes.csv`: todas as detecções;
- opcionalmente o vídeo anotado e os recortes de cada vaca.

**Como o tempo é contado:** a visita começa no primeiro frame em que a cabeça
passa da barra e termina quando a vaca fica mais de 60 s fora
(`--tolerancia`). Visitas com menos de 20 s são descartadas.

**Confiabilidade atual** (01/10, ch01, 5h30–6h30):
- a **ocupação** é robusta entre modelos e configurações (variação de 2–8% no
  tempo total de cocho);
- os **limites de cada visita** ainda fragmentam quando o rastreador perde a vaca.

## Estrutura

```
├── src/vacas_cocho/      pacote Python
│   ├── config.py           caminhos (raiz, modelos, dados) e configuração por câmera
│   ├── video.py            leitura de .dav (por timestamp) e RTSP; gravação MP4 H.264
│   ├── modelos.py          carregamento do YOLOE / modelos treinados
│   ├── visitas.py          regras de visita e ocupação (independentes do modelo)
│   ├── anotacao.py         máscaras → polígonos, seleção de frames, XML do CVAT
│   └── cli/                um módulo por subcomando
├── configs/              rastreador (ByteTrack a 1 fps) e câmeras (linha da barra, canal RTSP)
├── tests/                testes das regras de visita, anotação e leitura de vídeo (pytest)
├── deploy/kit_pendrive/  kit portátil: .bat, LEIA-ME e montar_kit.ps1
├── docs/                 documentação (índice abaixo)
├── apresentacoes/        apresentações do projeto
├── modelos/              pesos dos modelos (fora do git, ver modelos/README.md)
└── dados/                gravações, lotes e resultados (fora do git, ver dados/README.md)
```

## Documentação

| Documento | Conteúdo |
|---|---|
| [docs/contexto.md](docs/contexto.md) | fatos levantados, decisões de arquitetura e porquês, fases, achados |
| [docs/infraestrutura.md](docs/infraestrutura.md) | onde rodar o modelo: laboratório × fazenda (opções, banda, recomendação) |
| [docs/cvat.md](docs/cvat.md) | ciclo de anotação, regras para os bolsistas, acesso e servidor CVAT |
| [docs/kit_pendrive.md](docs/kit_pendrive.md) | kit portátil: estrutura, como montar, desempenho |
| [docs/acesso_remoto.md](docs/acesso_remoto.md) | Tailscale + RustDesk na máquina do laboratório |
| [docs/visita_fazenda.md](docs/visita_fazenda.md) | roteiro de visita: teste ao vivo, gabarito manual, pendências |

## Desenvolvimento

```powershell
..\venv\Scripts\python -m pytest          # testes
..\venv\Scripts\python -m pyflakes src tests
```

Os dados (`dados/`) podem ficar fora do OneDrive com a variável de ambiente
`VACAS_COCHO_DADOS`.
