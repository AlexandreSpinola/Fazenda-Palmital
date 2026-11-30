# Anotação no CVAT

O CVAT roda **nesta máquina do laboratório**, em Docker, e é acessado pelo
navegador em **http://100.84.211.55:8080**, só pela rede do Tailscale (ver
[acesso_remoto.md](acesso_remoto.md)).

## Ciclo de anotação

```
vídeos .dav ──gerar-lote──► lote pré-anotado ──enviar-lote──► CVAT ──bolsistas corrigem──► export
     ▲                                                                                  │
     └──────────── modelo treinado (fine-tuning) pré-anota o próximo lote ◄─────────────┘
```

1. **Gerar o lote** (frames com vaca, espalhados pelas horas do dia, já com polígonos):
   ```powershell
   vacas-cocho gerar-lote "dados\gravacoes\*.dav" --saida dados\lotes\lote_002 --previews
   ```
   ~1min45s por câmera-dia na RTX 5070. Opções principais: `--intervalo 30`
   (segundos entre candidatos), `--max-por-video 150`, `--conf 0.15` (baixa de
   propósito: apagar um falso positivo é mais rápido que desenhar uma vaca),
   `--modelo` (depois do 1º treino, o `best.pt`).

2. **Enviar ao CVAT** (cria o projeto "Vacas no cocho" na 1ª vez, sobe as
   imagens, importa as pré-anotações e divide em jobs de 50 imagens):
   ```powershell
   vacas-cocho enviar-lote dados\lotes\lote_002 --responsaveis bolsista1,bolsista2
   ```
   Pede usuário e senha do CVAT (ou use as variáveis `CVAT_USUARIO` / `CVAT_SENHA`).

3. **Corrigir** (bolsistas), seguindo as regras abaixo, e marcar o job como concluído.

4. **Exportar**: na task, *Export task dataset* → **Ultralytics YOLO Segmentation**.

### Regras de anotação
- Rótulo único: `vaca`, tipo **polígono**. A identidade da vaca **não** é
  anotada no CVAT; ela vem dos clusters de re-ID.
- Anotar **toda vaca visível**, inclusive as cortadas na borda e as que só
  mostram a cabeça.
- O polígono cobre **cabeça + corpo**, passando por cima da barra do cocho.
- Vaca atrás de outra: anotar **só a parte visível**, sem invadir a vizinha.
- Corrigir os erros típicos do pré-anotador:
  - **vaca preta não detectada**: desenhar;
  - **um polígono cobrindo duas vacas**: separar;
  - **sombra ou pedaço de cocho marcado como vaca**: apagar.
- Na dúvida se é uma vaca ou duas, olhar o frame anterior e o seguinte.

## Acesso dos bolsistas

Os bolsistas **não** recebem usuário do Windows nem do RustDesk; só o CVAT.

**Bolsista (uma vez):**
1. Criar conta no Tailscale com **Gmail pessoal** (não o e-mail da UFLA: o
   domínio `estudante.ufla.br` já tem uma rede de outra pessoa) e instalar o
   app (https://tailscale.com/download).
2. Aceitar o convite de compartilhamento que chega por e-mail.
3. Com o Tailscale ligado, abrir **http://100.84.211.55:8080**, clicar em
   **Create an account** e informar o nome de usuário ao administrador.

**Administrador (por bolsista):**
1. Painel do Tailscale → *Machines* → `alienware-gedai` → **⋯ → Share** →
   e-mail do bolsista. Não ocupa vaga do plano gratuito; ele só vê esta máquina.
2. http://100.84.211.55:8080/admin → *Users* → usuário → *Groups*: **só `worker`**
   (vê apenas os jobs atribuídos a ele).
3. Atribuir jobs: `--responsaveis` no `enviar-lote`, ou *Assignee* de cada job no CVAT.

**Restringir os bolsistas ao CVAT** (uma vez): painel do Tailscale →
*Access controls*:

```json
{
  "hosts": {
    "laboratorio": "100.84.211.55"
  },
  "grants": [
    // administrador e membros da rede: acesso a tudo
    {"src": ["autogroup:member"], "dst": ["*"], "ip": ["*"]},
    // bolsistas (máquina compartilhada com eles): só o CVAT
    {"src": ["autogroup:shared"], "dst": ["laboratorio"], "ip": ["tcp:8080"]}
  ]
}
```

Teste com o primeiro bolsista: o CVAT abre; o RustDesk (porta 21118) não conecta.

## Servidor (como foi instalado)

| Item | Onde / como |
|---|---|
| Docker Desktop 4.96 (WSL2) | Inicia no login do Windows (`AutoStart` nas configurações) |
| CVAT v2.80.0 | `C:\Users\gedai\cvat` (clone do repositório oficial, fora do OneDrive) |
| Endereço | `C:\Users\gedai\cvat\.env`: `CVAT_HOST=100.84.211.55` |
| Porta | `docker-compose.override.yml` publica só a 8080 |
| Firewall | Regra "CVAT - bloquear fora do Tailscale": porta 8080 bloqueada para qualquer origem fora de `100.64.0.0/10` (o CVAT permite auto-cadastro) |
| Dados do CVAT | Volumes do Docker (dentro do WSL, fora do OneDrive) |

Comandos úteis (em `C:\Users\gedai\cvat`):
```powershell
docker compose up -d          # subir (os contêineres também voltam sozinhos com o Docker)
docker compose ps             # estado
docker compose down           # parar (os dados ficam nos volumes)
docker exec -it cvat_server bash -ic "python3 ~/manage.py createsuperuser"   # novo administrador
```

**Para o CVAT estar no ar**, a máquina precisa estar ligada **e com o Windows
logado**: o Docker Desktop só inicia após o login. Depois de reiniciar, entre
pelo RustDesk e aguarde 1–2 min.
