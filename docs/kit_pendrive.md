# Kit portátil (pen drive)

Roda o `vacas-cocho` em **qualquer Windows 64 bits sem nada instalado**: sem
Python, sem internet, sem placa de vídeo e sem administrador. Serve para usar
o PC da fazenda ou qualquer outro computador. O manual de uso (para quem está
na fazenda) é o [LEIA-ME](../deploy/kit_pendrive/LEIA-ME.md), copiado no
kit como `LEIA-ME.html`.

## Estrutura do kit
```
KIT_FAZENDA\
├── 1_TESTAR_KIT.bat  2_TESTAR_CAMERAS.bat  3_CONTAR_AO_VIVO.bat   (+ _configurar.bat, _camera.bat)
├── LEIA-ME.html  VISITA_FAZENDA.html
├── python\    Python embeddable + PyTorch CPU + vacas_cocho (instalado em Lib\site-packages)
├── app\       configs\  modelos\  dados\resultados\   (VACAS_COCHO_RAIZ aponta para cá)
├── videos\    um vídeo curto para o teste 1
└── extras\    vc_redist.x64.exe (caso falte DLL no PC de destino)
```

## Montar o kit
```powershell
.\deploy\kit_pendrive\montar_kit.ps1 -Destino C:\temp\KIT_FAZENDA `
    -Video "C:\videos\192.168.10.66-Ch.1-VIP Intelbras-2026-10-01-05-00-23.mp4" `
    -ModeloColega ..\Colega\best.pt
robocopy C:\temp\KIT_FAZENDA D:\KIT_FAZENDA /E /MT:8
```
O script baixa o Python oficial (conferindo a assinatura), instala o PyTorch
CPU e o pacote, copia as DLLs do Visual C++, configs, modelos e atalhos, gera
os HTMLs e **pré-compila o Python** no modo `unchecked-hash`. Sem a
pré-compilação, a 1ª execução a partir de um pen drive lento leva mais de 10
minutos. O modo `unchecked-hash` é obrigatório: o FAT32 arredonda o horário
dos arquivos para 2 s, e o cache comum, validado pelo horário, seria
descartado ao copiar o kit para o pen drive. Monte no disco local e
só depois copie para o pen drive: ~26 mil arquivos pequenos são lentos de
gravar em pen drive (~45 min no nosso, de 32 GB FAT32).

O vídeo de teste precisa ter **menos de 4 GB** se o pen drive for FAT32. Para
recortar um trecho de um `.dav` sem recodificar, use PyAV com remux
(`add_stream_from_template`), descartando timestamps repetidos.

## Desempenho medido (10/11/2026)
| Situação | Tempo |
|---|---|
| 5 min de vídeo, a partir do pen drive, só CPU | 69 s (6 s para carregar as bibliotecas) |
| YOLOE na CPU (4 núcleos de um Core Ultra 9) | ~150 ms/frame |
| Modelo da colega (YOLO11n) na CPU | ~20 ms/frame |

## Limitações conhecidas
- **Smart App Control** do Windows pode bloquear DLLs no PC de destino; nesse
  caso o kit não roda (use o notebook).
- Senha do NVR com `&`, `%`, `@`, `:` ou `/` quebra a URL montada pelos `.bat`.
