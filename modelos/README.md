# modelos/

Pesos dos modelos. Ficam **fora do git** (`*.pt` no `.gitignore`), porque são grandes.

| Arquivo | O que é | Como obter |
|---|---|---|
| `yoloe-vaca.pt` | YOLOE-11L com o vocabulário "cow" embutido (zero-shot, sem treino). É o modelo padrão de todos os comandos | Criado automaticamente na 1ª execução (download de ~700 MB) |
| `colega.pt` | YOLO11n de detecção treinado pela colega do laboratório (~100 vacas de 27/07/2026). Usado para comparação | Pasta `Colega/` do laboratório |
| `vaca-seg-vN.pt` | (futuro) nosso modelo de segmentação, fine-tuning a partir das anotações do CVAT | Treino local na RTX 5070 |

Para usar outro modelo em qualquer comando: `--modelo modelos\<arquivo>.pt`.
