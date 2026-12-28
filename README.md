<div align="center">

<img src="assets/reso_hub.png" width="96" alt="Resolume HUB Pro">

# Resolume HUB Pro

**Painel nativo de controlo e blindagem para servidores Windows que correm Resolume Arena em eventos ao vivo.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/GUI-PySide6%20%2F%20Qt-41CD52?logo=qt&logoColor=white)
![Windows](https://img.shields.io/badge/Plataforma-Windows%2010%20%2F%2011-0078D6?logo=windows&logoColor=white)
![PyInstaller](https://img.shields.io/badge/Build-PyInstaller-FFD43B)
![Tests](https://img.shields.io/badge/testes-137%20passing-3FB950)
![License](https://img.shields.io/badge/Licen%C3%A7a-MIT-00C2CB)

</div>

---

## O que é

O **Resolume HUB Pro** é uma ferramenta de servidor, à imagem do *Pixera Hub*, que reúne num só painel tudo o que um media server com **Resolume Arena** precisa para não falhar num evento ao vivo: monitorização em tempo real, **blindagem do Windows**, gestão de **GPU / displays / EDID**, verificação de **conteúdos** e um ecrã de **validação pré-show**.

Nasceu de um otimizador de linha de comandos e evoluiu para uma GUI nativa (PySide6/Qt) com o visual do Pixera Hub — coluna de servidor à esquerda, separadores no topo e cartões com *ring gauges*.

As boas práticas que implementa vêm do consenso da comunidade (fórum oficial da Resolume, Team Resolume e integradores): DXV como codec, planos de energia em desempenho máximo, HAGS desligado, GPU dedicada a conduzir as saídas, rede ArtNet isolada, etc.

## Screenshots

### Dashboard — CPU / RAM / GPU em tempo real
![Dashboard](docs/screenshots/dashboard.png)

### Check Server — validação pré-show (verde / amarelo / vermelho)
![Check Server](docs/screenshots/check_server.png)

### Manage → EDID & Sync — EDIDs + gerador de Golden EDID (CVT-RB)
![EDID & Sync](docs/screenshots/manage_edid.png)

### Manage → Arranque — auto-lançar o Resolume no login (com delay e admin)
![Arranque](docs/screenshots/manage_arranque.png)

### Conteúdos — verificador de clips (DXV / resolução / áudio)
![Conteúdos](docs/screenshots/conteudos.png)

### Plataforma — BIOS, iGPU e checklist por servidor
![Plataforma](docs/screenshots/plataforma.png)

### Remote — servir stats e ver servidores remotos
![Remote](docs/screenshots/remote.png)

## Funcionalidades por separador

- **Dashboard** — CPU (uso, temperatura, barras por núcleo), RAM e GPU (uso, memória, temperatura) em tempo real; enumeração de GPUs com driver recomendado e a regra de ouro iGPU/dedicada; atalhos Start Resolume / Alley / Wire.
- **Check Server** — corre todas as verificações automáticas (plano de energia, CPU mínimo 100%, HAGS, Full-Screen Optimization, tema, GPU a conduzir as saídas, NIC única de ArtNet, conteúdos DXV) e dá um estado global **PRONTO / ATENÇÃO / NÃO PRONTO**, com botão de correções automáticas e checklist manual (EDID, genlock, OS de show, fps fixo).
- **Displays** — saídas ligadas, resolução e que GPU as conduz (iGPU a vermelho).
- **Network** — placas de rede, deteção da NIC de ArtNet e aviso de multi-NIC, deteção de placas de captura/saída (Decklink/AJA) e criação de loopback NDI.
- **Resolume** — estado REST/OSC, limpeza de cache e leitura das preferências (DMA Textures, OSC, fps da composição).
- **Conteúdos** — varre a pasta de media (ffprobe) e marca clips não-DXV, com resolução diferente da composição ou com áudio comprimido.
- **Plataforma** — BIOS/motherboard, deteção de iGPU e checklist de BIOS por servidor.
- **Remote** — serve os stats desta máquina por HTTP (`/stats`) para monitorizar de outra máquina ou de um browser, e vê os stats de um servidor remoto. Ideal para não ter GUI pesada a correr no servidor de show.
- **Manage** — blindagem do Windows por secções (Sistema & Kernel, Limpeza de Cache, Rede, Debloat & Defender, GPU & Render, Drivers, Segurança & Silêncio, Latência DPC/ISR), **EDID & Sync** (exportar / fixar / forçar / descarregar EDIDs, reset aos displays, estado de sincronismo e **gerador de Golden EDID em CVT-RB** — EDID 1.4 + extensão CTA-861, validado e aplicável às saídas) e **Arranque** (tarefas de auto-lançamento no login).

## Performance e uso ao vivo

A monitorização usa uma **sessão de PowerShell persistente** (um processo reutilizado em vez de abrir um novo a cada leitura), o que torna cada leitura ~10× mais rápida, e faz **cache** dos dados estáticos (BIOS, GPUs, VRAM). Para shows críticos existe o **Modo Show** (na barra lateral), que abranda o polling para 10s e deixa só o CPU/RAM leves — podes deixar o hub aberto a ver stats sem influenciar o Resolume. Em alternativa, usa o separador **Remote** para monitorizar o servidor a partir de outra máquina.

## Download

Vai a [**Releases**](../../releases) e descarrega o `.exe` mais recente. Corre como administrador (o Hub auto-eleva via UAC) para que as ações de energia, HAGS, EDID e arranque funcionem. A partir daí o Hub **verifica e instala sozinho** as atualizações seguintes (direto da release do GitHub).

## Correr a partir do código

```bash
pip install -r requirements-dev.txt    # PySide6, psutil, pycaw, pytest
python Studio_Master_Suite.py
```

## Compilar

```bash
pip install pyinstaller
pyinstaller Studio_Server_Master_Suite.spec --noconfirm
# resultado em dist\
```

## Testes

```bash
python -m pytest tests -q
```

## Licença

[MIT](LICENSE).
