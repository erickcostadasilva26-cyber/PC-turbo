<p align="center"><img src="docs/imagens/logo.png" alt="PC Turbo logo" width="120"></p>

# PC Turbo

<p align="center">
  <a href="https://github.com/erickcostadasilva26-cyber/PC-turbo/releases/latest/download/PC_Turbo_Setup.exe"><img src="docs/imagens/baixar.svg" alt="Baixar o PC Turbo (download)" width="340"></a>
</p>

<p align="center">O download começa na hora. Abra o arquivo e siga a instalação.<br>Se aparecer "O Windows protegeu o computador", clique em <b>Mais informações &gt; Executar assim mesmo</b>.<br>
<sub>The download starts right away: open the file and follow the installer. If SmartScreen appears, click More info &gt; Run anyway.</sub></p>

[![Tests](https://github.com/erickcostadasilva26-cyber/PC-turbo/actions/workflows/testes.yml/badge.svg)](https://github.com/erickcostadasilva26-cyber/PC-turbo/actions/workflows/testes.yml)

A Windows 10 and 11 optimizer written in Python with Tkinter. It checks your PC, applies safe tweaks in one click, cleans temporary files, helps with drivers, apps and the network, and records every change so you can undo it later.

> The app's interface is in Brazilian Portuguese. Screen names below show the Portuguese label in parentheses.

![Home screen](docs/imagens/inicio.png)

## What it does

| Screen | What it is for |
|---|---|
| **Home and Dashboard** (Início, Painel) | PC score, CPU and memory usage, recommended actions and the **Speed up my PC** button |
| **Diagnostics** (Diagnóstico) | Devices with errors, quick fixes (sound, Bluetooth, Microsoft Store, Windows Update, stuck print jobs), Microsoft Defender (status and quick scan), Windows updates, HTML report and support pack |
| **Optimizations** (Otimizações) | Reversible performance tweaks and **ready-made profiles** (Gaming, Work, Low-end PC) |
| **Games** (Jogos) | High priority for any game (shown with the game's own icon), a Counter-Strike 2 profile, mouse and keyboard tweaks |
| **Graphics card** (Placa de vídeo) | Reversible tweaks for the card's brand (NVIDIA, AMD, Intel): telemetry, background recording, vendor tasks; shader cache and driver restart |
| **Network** (Rede) | Connection test (router, internet, packet loss, DNS and download) and network repair (Winsock, TCP/IP and DNS) |
| **Services and Startup** (Serviços, Inicialização) | What runs in the background and what starts with Windows, explained before you turn anything off |
| **Drivers** | Driver updates from Windows Update, matched to the right device, to update one or all |
| **Apps** (Programas) | Outdated apps, install and uninstall through winget, backup before reinstalling Windows |
| **System and Cleanup** (Sistema, Limpeza) | Disk health and speed, file system errors (chkdsk), battery health (laptops), quick cleanup, browser and app caches (with a file preview and a receipt), what is using space and duplicate files |
| **Restore** (Restauração) | History of everything PC Turbo changed, with undo; restore point; Windows repair (DISM and SFC) |
| **About** (Sobre) | Version, release notes and a form to report a problem |

It also has search with **Ctrl+K**, keyboard navigation, and support for Windows high contrast and text size.

| Optimizations | Dashboard |
|---|---|
| ![Optimizations](docs/imagens/otimizacoes.png) | ![Dashboard](docs/imagens/painel.png) |

| Games | Network |
|---|---|
| ![Games](docs/imagens/jogos.png) | ![Network](docs/imagens/rede.png) |

## Safety

- **Asks first** before anything that deletes, uninstalls or makes deep system changes.
- **Undo:** every tweak saves the original value, and the Restore screen puts it back. Before bigger changes, it offers to create a Windows restore point.
- **Uses Windows' own tools:** Windows Update, Microsoft Defender, DISM, SFC and winget. It does not install third-party "boosters".
- **No account and no telemetry.** It only goes online for what you ask (updates, apps, speed test) and to check for a new version of itself. A problem report is sent only when you press Send (Enviar): it carries the name you type, your text and the PC Turbo and Windows versions. [Web3Forms](https://web3forms.com) delivers it and may record your IP address.
- **Not everything can be undone:** files deleted by cleanup, uninstalled apps and installed drivers cannot be restored by PC Turbo. That is why it warns you first.

## Getting started

**With the installer** (recommended): download [`PC_Turbo_Setup.exe`](https://github.com/erickcostadasilva26-cyber/PC-turbo/releases/latest/download/PC_Turbo_Setup.exe) and run it. It installs to `Program Files` and asks for administrator permission. After that, new versions arrive on their own.

Only download PC Turbo from this repository's Releases page. The `.exe` is not code-signed yet, so Windows SmartScreen may show "Unknown publisher"; click **More info → Run anyway**.

**From source:**

1. Install [Python](https://www.python.org/downloads/) 3.10 or newer (tested on 3.14), with Tkinter (selected by default).
2. Download this repository and double-click `Abrir PC Turbo.bat`, or run:
   ```
   py -3 PC_Turbo_v6.py
   ```

No dependencies beyond Python's standard library.

## Updates

The installed app checks for a new version when it opens and updates in one click, verifying the publisher's signature and the file's SHA-256 before replacing it. It only accepts updates from this repository's Releases. How to publish a new version is in [docs/PUBLICAR.md](docs/PUBLICAR.md) (Portuguese).

## Tests

```
py -3 PC_Turbo_v6.py --self-test
```

The tests do not change anything in Windows.

## Building the .exe and the installer

Clone the repository with Git or GitHub Desktop (the ZIP download leaves out the build files), then double-click `Gerar EXE v6.bat`. It runs the tests, then builds `dist_v6\PC_Turbo_6.exe` with [PyInstaller](https://pyinstaller.org), the `atualizacao.json` update manifest, and the installer `dist_v6\PC_Turbo_Setup.exe` with [Inno Setup](https://jrsoftware.org/isinfo.php). If either tool is missing, the `.bat` installs it for your user account the first time.

## For contributors

The code map, the safety rules for system commands and how auto-update works are in [docs/ARQUITETURA.md](docs/ARQUITETURA.md) (Portuguese). Changes in each version are in [CHANGELOG.md](CHANGELOG.md).

## Requirements

- Windows 10 or 11.
- Administrator permission for most actions.
- winget (App Installer, included with Windows) for the Apps screen.

## Disclaimer

PC Turbo changes real Windows settings. Most changes can be undone, but you use it at your own risk. Creating a restore point before applying tweaks is recommended. See the license for the full terms.

## License

Copyright (C) 2026 Erick_cs. PC Turbo is free software under the [GNU General Public License v3.0](LICENSE): you can use, study, change and share it, but if you distribute a modified version you must release its source code under the same license.

Versions up to 6.6.5 were released under the MIT license.
