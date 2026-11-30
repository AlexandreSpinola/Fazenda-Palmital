# dados/

Tudo aqui fica **fora do git**, exceto este arquivo.

| Pasta | Conteúdo | Gerado por |
|---|---|---|
| `gravacoes/` | Vídeos `.dav` exportados do NVR. **Não renomeie**: a câmera e o horário de início vêm do nome | Exportação do NVR (HD externo / pen drive) |
| `lotes/` | Lotes de imagens pré-anotadas para o CVAT | `vacas-cocho gerar-lote` |
| `resultados/` | Visitas, ocupação, detecções, vídeos e recortes | `vacas-cocho contar-visitas`, `testar-camera` |

Volume: ~5,3 GB por câmera por dia de vídeo. Para manter os dados fora do
OneDrive (recomendado), defina a variável de ambiente `VACAS_COCHO_DADOS`
com outra pasta (ex. `D:\dados_fazenda`). Os comandos passam a usá-la no
lugar desta.
