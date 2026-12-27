# PersonalVault — Windows Packaging & Deployment Guide

This document explains how to build, install, run, and maintain the standalone Windows desktop version of **PersonalVault** without requiring Python or VS Code.

## Overview

- **Single-Click Launcher** (`launcher.py`):
  - Enforces a single running instance per user using `QLockFile` (`%LOCALAPPDATA%\PersonalVault\personalvault.lock`).
  - Automatically starts the FastAPI backend exclusively on `127.0.0.1` (default port `8000`) inside a managed background thread with `access_log=False` and `log_config=None`.
  - Detects port conflicts and displays clear native Windows dialogs when another application occupies the port.
  - Waits until `GET http://127.0.0.1:8000/api/health` responds `200 OK` before displaying the PySide6 / Qt Quick / Qt Quick 3D interface.
  - Runs with no console window (`console=False`).
  - Locks the vault (wiping in-memory keys and image caches) and shuts down the backend gracefully when the window closes.
- **Original Custom Icon** (`assets/`):
  - `assets/icon.svg` — Vector emblem (shield + machined vault dial + anodized red `#B3262D` accents on warm ivory/champagne silver; zero trademarks or text).
  - `assets/icon.png` — 512×512 RGBA PNG.
  - `assets/icon.ico` — Multi-size Windows icon (`16`, `24`, `32`, `48`, `64`, `128`, `256` px).
  - Applied to the executable, application window, taskbar (via explicit `AppUserModelID`), Start Menu shortcut, Desktop shortcut, and installer.
- **Persistent User Data**:
  - Default encrypted storage location: **`%LOCALAPPDATA%\PersonalVault\storage`**
    - SQLite database: `%LOCALAPPDATA%\PersonalVault\storage\personal_vault.db`
    - Encrypted documents: `%LOCALAPPDATA%\PersonalVault\storage\documents\*.enc`
    - Encrypted photos: `%LOCALAPPDATA%\PersonalVault\storage\photos\*.enc`
  - Non-sensitive runtime logs (in packaged windowed mode only): `%LOCALAPPDATA%\PersonalVault\logs\launcher.log`
  - Optional non-secret overrides (e.g., `PORT=8010`): `%LOCALAPPDATA%\PersonalVault\.env`
  - **Safe Legacy Migration**: On first launch when `%LOCALAPPDATA%\PersonalVault\storage\personal_vault.db` does not exist yet, PersonalVault non-destructively **copies** any existing `storage\personal_vault.db` and encrypted `.enc` files without deleting or modifying the originals.
  - Application upgrades and uninstallation **never** delete or overwrite `%LOCALAPPDATA%\PersonalVault\storage`.

## Building from Source

### Prerequisites
- Windows 10/11 (x64)
- Python 3.14.6 with project dependencies installed (`pip install -r requirements.txt -r frontend/requirements.txt pyinstaller`)
- [Inno Setup 6](https://jrsoftware.org/isinfo.php) (`ISCC.exe`)

### 1. Regenerate Icon Assets (optional)
```powershell
python scripts/generate_icon.py
```

### 2. Build Standalone Executable (`dist\PersonalVault\PersonalVault.exe`)
```powershell
python -m PyInstaller --clean --noconfirm PersonalVault.spec
```

### 3. Build Windows Installer (`dist\installer\PersonalVault_Setup.exe`)
```powershell
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" installer\PersonalVault.iss
```
*(If Inno Setup is installed globally, use `"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"`.)*

## Installing & Launching

1. Run `dist\installer\PersonalVault_Setup.exe`.
2. Choose your installation directory (default: per-user `Programs\PersonalVault`) and whether to create a Desktop shortcut.
3. Launch **PersonalVault** anytime from:
   - The **Start Menu** (search `PersonalVault`),
   - The **Desktop shortcut**, or
   - Directly via `PersonalVault.exe`.

No terminal, Python installation, or VS Code is required.

## Remaining Limitations

- **Unsigned Binary**: `PersonalVault.exe` and `PersonalVault_Setup.exe` are not EV code-signed, so Windows SmartScreen may show an "Unknown publisher" prompt on first run on a new PC.
- **Software Graphics Fallback**: Machines without hardware OpenGL/D3D11 acceleration may render Qt Quick 3D slowly; setting `QSG_RHI_BACKEND=software` enables compatibility fallback.
- **Target Architecture**: Built for 64-bit Windows (`x64compatible`).
