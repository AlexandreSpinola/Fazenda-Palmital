# Acesso remoto à máquina do laboratório

```
Seu computador ──(Tailscale: rede privada criptografada)──► alienware-gedai (100.84.211.55)
  RustDesk (cliente)                                          RustDesk (serviço, porta 21118)
  navegador                                                   CVAT (porta 8080)
```

- **Tailscale** coloca os computadores numa rede privada virtual, como se
  estivessem no mesmo roteador. Ele **não mostra a tela**.
- **RustDesk** mostra e controla a área de trabalho. É necessário porque o
  **Windows 11 Home não aceita Área de Trabalho Remota (RDP)**.

## Tailscale (rede)

| Item | Valor |
|---|---|
| Conta (administrador) | conta **pessoal** Gmail. Nunca use o e-mail da UFLA: o domínio `estudante.ufla.br` já tem uma rede de outra pessoa, e o login cai nela |
| Máquina | `alienware-gedai`, IP `100.84.211.55`, *key expiry* desativado |
| Modo | `--unattended`: fica conectado mesmo sem ninguém logado no Windows |

```powershell
winget install --id Tailscale.Tailscale -e
& "C:\Program Files\Tailscale\tailscale.exe" up --unattended   # imprime um link de login
& "C:\Program Files\Tailscale\tailscale.exe" status             # conferir
```

## RustDesk (tela)

Instalado do GitHub oficial (`rustdesk/rustdesk`, MSI 1.5.0), com o hash
SHA-256 e a assinatura digital (PURSLANE) conferidos. Roda como **serviço do
Windows**: funciona na tela de login e depois de reiniciar.

Configuração (feita como administrador):
```powershell
rustdesk.exe --option direct-server Y               # aceita conexão direta por IP
rustdesk.exe --option direct-access-port 21118
rustdesk.exe --option whitelist "100.64.0.0/10"     # só aceita IPs do Tailscale
New-NetFirewallRule -DisplayName "RustDesk direto (Tailscale)" -Direction Inbound -Protocol TCP `
    -LocalPort 21118 -RemoteAddress "100.64.0.0/10" -Action Allow -Profile Any
```
- A **lista de IPs permitidos** e o **firewall** bloqueiam qualquer conexão de
  fora do Tailscale. Mesmo com a senha, ninguém conecta pela rede da
  universidade ou pela internet.
- **Senha permanente:** RustDesk → Configurações → Segurança → Desbloquear →
  Usar senha permanente. É definida só pelo administrador.

**Para conectar** de outro computador: instalar Tailscale (mesma conta) e
RustDesk → digitar `100.84.211.55` no campo de ID remoto → senha. Conecte
sempre **pelo IP**, nunca pelo número de ID do RustDesk.

## Energia e disponibilidade
- Suspensão na tomada: **nunca** (já configurado).
- Pendente: na BIOS, ligar sozinho quando a energia volta ("AC Recovery").
- Depois de reiniciar, entre pelo RustDesk e faça login no Windows, porque o
  Docker (CVAT) só inicia após o login.

## Diagnóstico
| Sintoma | O que verificar |
|---|---|
| RustDesk não conecta | Tailscale ligado no seu computador? `ping 100.84.211.55` responde? |
| `ping` não responde | Máquina ligada? Aparece online no painel do Tailscale? |
| `ping` responde, RustDesk não | Serviço rodando (`Get-Service RustDesk`)? Conectou pelo IP, e não pelo ID? |
| CVAT não abre | Windows logado? `docker compose ps` em `C:\Users\gedai\cvat` |
