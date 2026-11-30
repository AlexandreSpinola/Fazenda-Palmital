# Onde rodar o modelo: laboratório ou fazenda

_Análise de 30/11/2026. A decisão depende da internet da fazenda, que ainda
precisa ser medida (ver "Dados que faltam")._

## Situação
- **Na fazenda:** câmeras Intelbras PoE, switch, NVR NVD 1416 (16 canais) e
  fonte. 2 câmeras instaladas; 14 compradas para cobrir o cocho inteiro.
- **No laboratório:** máquina com RTX 5070, em outra rede.
- **Acesso hoje:** só pelo **SIM Next**, que usa a nuvem P2P da Intelbras.
  Serve para assistir, mas é lento para baixar vídeo, não oferece RTSP e não
  tem integração com programas.
- **Pedido:** o modelo deve rodar **no laboratório**, porque a fazenda pertence
  a outro setor.

## Por que o RTSP "não funciona" hoje
O RTSP não exige estar na mesma rede. Exige que o laboratório **consiga
alcançar o NVR**, e hoje não consegue: o NVR está atrás do roteador da
fazenda e a nuvem da Intelbras só faz a ponte para o app.

## Opções

| Opção | Como funciona | Na fazenda | Avaliação |
|---|---|---|---|
| A. Nuvem Intelbras (SIM Next / P2P) | Lab puxa vídeo pela nuvem | nada | ❌ lenta, sem RTSP, sem integração. O SDK da Intelbras talvez permita, mas seria frágil para 16 câmeras contínuas (consultar o suporte) |
| B. Abrir porta no roteador | Lab acessa o NVR por IP público | configurar roteador | ❌ expõe o NVR na internet (equipamentos desse tipo já tiveram falhas graves); provedores rurais costumam usar CGNAT, sem IP público |
| **C. Túnel VPN + modelo no lab** | Gateway pequeno na rede da fazenda (mini PC, Raspberry Pi ou roteador com VPN) abre um túnel **de saída** (Tailscale/WireGuard) até o lab. O lab lê o RTSP como se estivesse lá | gateway (~R$ 400–1.000) + **upload estável** | ✅ possível; depende da internet |
| **D. Modelo na fazenda (edge)** | Mini PC na fazenda roda o modelo e envia só os resultados (CSV) | mini PC (~R$ 2–3 mil) | ✅ possível; quase não depende da internet |

**Nenhuma opção viável funciona sem instalar algo na fazenda.** A escolha
real é entre **um gateway que só repassa o vídeo (C)** e **um computador que
processa (D)**. As duas exigem autorização do setor dono da fazenda.

## Banda necessária para a opção C

Medido nas gravações: cada câmera grava ~0,5 Mbit/s (5,3 GB/dia, 720p, 1 fps, H.265).

| Cenário | Upload contínuo (16 câmeras) |
|---|---|
| Qualidade atual de gravação | ~8 Mbit/s |
| Substream reduzido (640x360, 1 fps) | ~2–4 Mbit/s (estimativa, a confirmar) |

Regra prática: com **upload estável ≥ 10 Mbit/s**, sem disputar com o resto
da fazenda (o robô de ordenha pode usar a internet), a opção C é viável.

## Comparação C × D

| Critério | C: modelo no lab (túnel) | D: modelo na fazenda |
|---|---|---|
| Equipamento na fazenda | gateway pequeno | mini PC |
| Internet | upload **contínuo** de vários Mbit/s | quase nada (CSV) |
| Queda de internet | perde o ao vivo; o NVR continua gravando e o lab **reprocessa depois** pelo túnel (direto, bem mais rápido que a nuvem) | nada se perde |
| Atualizar o modelo | direto no lab | remoto, por túnel |
| Capacidade | RTX 5070 aguenta 16 câmeras com folga | após o fine-tuning, um modelo leve roda 16 câmeras em CPU (YOLO11n: ~20 ms/frame) |
| Vídeo sai da fazenda? | sim, criptografado | não, só números |
| Acesso à rede do outro setor | túnel **restrito ao NVR, porta 554** (regra de acesso do Tailscale) | PC na rede local lendo o NVR |

A pesquisa **não precisa de tempo real**: correlacionar alimentação com leite
e mastite funciona com processamento diário. Na opção C, queda de internet
vira **atraso**, não perda de dados.

## Recomendação
1. **Medir o upload** da fazenda (vários horários) e confirmar com o setor
   responsável se aceita um gateway na rede.
2. Upload suficiente → **opção C**, que atende o pedido de manter o modelo no lab.
3. Upload insuficiente ou instável → **opção D**, com a justificativa técnica medida.

Para a opção C, a máquina do laboratório precisa ficar **ligada 24 h** e ser
mais robusta do que hoje. Com Windows Home, o Docker depende de login; vale
considerar Windows Pro ou Linux, rodando como serviço.

## Dados que faltam
- [ ] Upload da internet da fazenda (Mbit/s), em vários horários
- [ ] Quem administra o roteador da fazenda; se há CGNAT
- [ ] Se o setor dono da fazenda autoriza um gateway (opção C) ou um PC (opção D)
- [ ] Bitrate real do substream das câmeras configurado a 1 fps
