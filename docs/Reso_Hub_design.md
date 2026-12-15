# Reso Hub — Desenho (aprovado 2026-12-15)

## Intenção / porquê
Preparar e corrigir a máquina Resolume local para eventos ao vivo que não podem falhar.
Tudo à mão num painel estilo Pixera Hub: ver o estado real de cada subsistema, editar ali, e verificar.

## Objetivos
- Painel local por subsistema: lê estado ao vivo → edita → verifica.
- Incluir integralmente a blindagem Windows já feita (código praticamente intacto).
- Entregar no mesmo `.exe` (PySide6 + PyInstaller), com o visual escuro atual.

## Não-objetivos
- Gestão multi-máquina na rede.
- Painel web/tablet (possível fase 2).

## Anti-objetivos
- Perder ou estragar as tarefas de blindagem que já funcionam.
- Prometer IDs de display 100% estáveis só por software (EDID/hardware).

## Abordagens
- **A — Nova página "Reso Hub" dentro do mesmo .exe** — ESCOLHIDA. Extensão natural, reusa motor de tarefas e visual.
- B — App separada só para o Hub — rejeitada (duplica infraestrutura, duas apps a manter).
- C — Painel web local (browser/tablet) — adiada para fase 2.

## Estrutura
`QStackedWidget` existente: Home (perfil de GPU) → **Hub**. O Hub tem cartões por subsistema:

1. **Sistema & Blindagem** — checklist atual intacta + botão "Executar Blindagem Completa".
2. **GPU & Displays** (prioridade nº 1) — lê `nvidia-smi` (modelo, driver, temp, utilização, power state) e lista de monitores (resolução, GPU associada, ativo/inativo). Editar: forçar `Arena.exe` → NVIDIA dedicada (`HKCU\Software\Microsoft\DirectX\UserGpuPreferences`) e perfil de energia máximo. Verificar: relê.
3. **Rede** — placas com estado, IP, máscara, gateway, velocidade. Editar: IP estático/DHCP + otimizações DPC existentes (EEE, interrupt moderation). Verificar.
4. **Áudio** — dispositivos, default, estado. Mostra tudo; edita o que o Windows permitir por software. Verificar.
5. **Resolume (OSC / REST)** — ping a `http://localhost:8080/api/v1/...` → online/offline + versão/composição; mostra portas OSC; botão limpar cache do Resolume (existente). Verificar.

Cada cartão: estado lido ao vivo + controlos + botão "Verificar"; log e barra de progresso partilhados.

## Decisões técnicas (do Claude, aceites)
- Camada nova de *readers* Python que devolvem dados estruturados, a correr em `QThread` (padrão `WorkerThread`).
- Motor de tarefas atual reutilizado para as ações de "aplicar".
- Blindagem como 1ª secção do Hub, código quase inalterado.
- Leitura e ações por botão primeiro; auto-refresh fica como extra posterior.
- Bugs conhecidos (`os.name == 'win32'`, etc.) ficam para depois, salvo se bloquearem o Hub.

## Deixado à implementação
- Layout exato dos cartões.
- Log global vs. um por cartão.
