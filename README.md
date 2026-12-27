<div align="center">

<br />

<img src="assets/icon.png" alt="PersonalVault Emblem" width="96" height="96" />

<br /><br />

# P E R S O N A L V A U L T

### Offline-First Encrypted Digital Vault for Windows

*Precision-engineered local privacy for notes, credentials, links, documents, and photographs.*

<br />

[![Platform](https://img.shields.io/badge/Windows-10%20%7C%2011%20x64-252525?style=flat-square&labelColor=F4F1EA)](https://github.com/AKASH-PASALA/PersonalVault/releases/latest)
[![Encryption](https://img.shields.io/badge/AES--256--GCM-Authenticated-B3262D?style=flat-square&labelColor=252525)](#security-architecture)
[![KDF](https://img.shields.io/badge/Argon2id-Key%20Derivation-252525?style=flat-square&labelColor=E5E1D9)](#security-architecture)
[![Release](https://img.shields.io/badge/Release-v1.0.0-252525?style=flat-square&labelColor=F4F1EA)](https://github.com/AKASH-PASALA/PersonalVault/releases/latest)

<br />

[**Download for Windows (`v1.0.0`)**](https://github.com/AKASH-PASALA/PersonalVault/releases/latest)
&nbsp;&nbsp;&middot;&nbsp;&nbsp;
[**View All Releases**](https://github.com/AKASH-PASALA/PersonalVault/releases)
&nbsp;&nbsp;&middot;&nbsp;&nbsp;
[**Security Architecture**](#security-architecture)
&nbsp;&nbsp;&middot;&nbsp;&nbsp;
[**Developer Setup**](#developer-setup)

<br />

<img src="docs/screenshots/dashboard.png" alt="PersonalVault Overview Dashboard" width="920" />

</div>

<br />

---

<br />

<p align="center">
  <a href="#interface-gallery">Interface</a> &nbsp;&nbsp;&bull;&nbsp;&nbsp;
  <a href="#capabilities">Capabilities</a> &nbsp;&nbsp;&bull;&nbsp;&nbsp;
  <a href="#security-architecture">Security</a> &nbsp;&nbsp;&bull;&nbsp;&nbsp;
  <a href="#installation">Installation</a> &nbsp;&nbsp;&bull;&nbsp;&nbsp;
  <a href="#technology-stack">Stack</a> &nbsp;&nbsp;&bull;&nbsp;&nbsp;
  <a href="#project-structure">Structure</a> &nbsp;&nbsp;&bull;&nbsp;&nbsp;
  <a href="#developer-setup">Developers</a> &nbsp;&nbsp;&bull;&nbsp;&nbsp;
  <a href="#limitations--disclosures">Limitations</a> &nbsp;&nbsp;&bull;&nbsp;&nbsp;
  <a href="#roadmap">Roadmap</a>
</p>

<br />

---

<br />

## Philosophy

PersonalVault is designed around two commitments: **strict local custody** and **calm, precision craftsmanship**.

Every private note, credential secret, PDF document, and photograph is encrypted locally on your machine before touching disk. There are no cloud accounts, no telemetry, and no external sync servers. The desktop interface pairs a bright, warm-ivory aesthetic (`#F4F1EA`, pearl-white surfaces `#FFFFFF`, champagne-silver hardware `#C7C5BE`, graphite typography `#252525`, and anodized deep-red accents `#B3262D`) with smooth Qt Quick and Qt Quick 3D interactions.

<br />

---

<br />

## Interface Gallery

All screenshots below were captured directly from the live **PersonalVault** desktop application using an isolated temporary database populated with synthetic demonstration data.

### Vault Access & Animated 3D Centerpiece

An asymmetric studio unlock screen built with **Qt Quick 3D** featuring a brushed champagne-silver vault door, chronograph bezel indices, and an anodized red locking bolt. On successful verification, the dial rotates, the bolt retracts, and the hinged door swings open before revealing the workspace.

<p align="center">
  <img src="docs/screenshots/login.png" alt="PersonalVault 3D Vault Unlock Screen" width="860" />
</p>

<br />

### Dashboard Overview

A calm command center showing a time-aware greeting, live local clock, quick-creation actions, floating KPI cards, recently accessed items (cleared automatically on lock), and category composition.

<p align="center">
  <img src="docs/screenshots/dashboard.png" alt="PersonalVault Dashboard Overview" width="860" />
</p>

<br />

### Notes &nbsp;/&nbsp; Passwords

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/screenshots/notes.png" alt="PersonalVault Notes Workspace" width="440" />
      <br /><br />
      <strong>Notes</strong><br />
      <sub>Balanced split-pane editorial workspace with live search across decrypted content, category and favorite filters, and per-save AES-256-GCM re-encryption.</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/screenshots/passwords.png" alt="PersonalVault Password Manager" width="440" />
      <br /><br />
      <strong>Passwords</strong><br />
      <sub>List views omit secret values by default. Credentials decrypt individually on demand with reveal, copy, encrypted notes, and a CSPRNG password generator modal.</sub>
    </td>
  </tr>
</table>

<br />

### Links &nbsp;/&nbsp; Documents

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/screenshots/links.png" alt="PersonalVault Saved Links" width="440" />
      <br /><br />
      <strong>Links</strong><br />
      <sub>Curated bookmark cards with strict <code>http://</code> and <code>https://</code> scheme validation, category filtering, favorites, clipboard copy, and external launch.</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/screenshots/documents.png" alt="PersonalVault Encrypted Documents" width="440" />
      <br /><br />
      <strong>Documents</strong><br />
      <sub>Validated uploads encrypted into random <code>.enc</code> files before writing to disk. Includes in-memory PDF page-1 previews via QtPdf and safe attachment downloads.</sub>
    </td>
  </tr>
</table>

<br />

### Photos &nbsp;/&nbsp; Global Search

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <img src="docs/screenshots/photos.png" alt="PersonalVault Private Photo Gallery" width="440" />
      <br /><br />
      <strong>Photos</strong><br />
      <sub>Gallery-grade pearl matte frames decrypted exclusively in memory via a custom <code>QQuickImageProvider</code>, with an animated lightbox preview and zero plaintext temp files.</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <img src="docs/screenshots/search.png" alt="PersonalVault Global Search Modal" width="440" />
      <br /><br />
      <strong>Global Search (<code>Ctrl+K</code>)</strong><br />
      <sub>Unified overlay searching across notes, credential metadata, saved links, documents, and photos from any screen inside the unlocked session.</sub>
    </td>
  </tr>
</table>

<br />

---

<br />

## Capabilities

| Module | Highlights |
| :--- | :--- |
| **Vault Access** | First-time master password setup (minimum 12 characters, variety check), Argon2id authentication, 3D animated unlock, persistent exponential brute-force lockout, idle session timeout, and immediate manual locking. |
| **Notes** | AES-256-GCM encrypted note bodies, search across titles, categories, and decrypted text, favorite toggling, and fresh nonce generation on every update. |
| **Passwords** | Encrypted passwords and credential notes, masked bulk listings, on-demand single-record decryption, `http`/`https` URL validation, copy controls, and a `secrets`-backed CSPRNG password generator with entropy estimation. |
| **Links** | Organized web bookmarks with URL scheme validation, descriptions, category chips, favorites, and quick external launch. |
| **Documents** | Extension allowlist, leading magic-byte checks, chunked size enforcement (default 50 MB), path-traversal defense, random 32-hex `.enc` filenames, atomic writes, in-memory PDF/text previews, and best-effort zero-overwrite deletion. |
| **Photos** | Encrypted image vault (default 20 MB per file; `.jpg`, `.jpeg`, `.png`, `.webp`, `.gif`, `.bmp`, `.tiff`, `.tif`) with magic-byte validation, in-memory thumbnail/lightbox rendering, and zero-overwrite deletion. |
| **Desktop Shell** | Single-click Windows launcher with automatic loopback backend management, duplicate-instance prevention (`QLockFile`), port-conflict detection, no terminal window, custom taskbar/window icon, and graceful key-wiping shutdown. |

<br />

---

<br />

## Security Architecture

PersonalVault separates authentication, key derivation, authenticated encryption, and local storage into dedicated modules under `security/`.

```text
Master Password (never stored)
   │
   ├── Argon2id Password Hash ──────► Stored in vault_config (verification only)
   │
   └── Argon2id KDF (32-byte salt) ─► 256-bit Key held in mutable bytearray (RAM only)
                                         │
                                         ├── Encrypted Key Verifier Sentinel (AAD: vault:verifier)
                                         │
                                         ├── Text Envelope (v1:<b64url(nonce)>:<b64url(ct+tag)>)
                                         │     • Notes content (AAD: note:content)
                                         │     • Credential password (AAD: password:secret)
                                         │     • Credential notes (AAD: password:notes)
                                         │
                                         └── Binary File Envelope (PVLT1 | 0x01 | 12B nonce | ct+tag)
                                               • Documents (.enc, AAD: file:document:<stored_name>)
                                               • Photos    (.enc, AAD: file:photo:<stored_name>)
```

### Cryptographic & Hardening Defaults

| Layer | Implementation |
| :--- | :--- |
| **Encryption** | `AES-256-GCM` via `cryptography.hazmat.primitives.ciphers.aead.AESGCM` |
| **Nonces & Context** | Fresh 96-bit CSPRNG nonce (`os.urandom(12)`) per operation with Associated Authenticated Data (AAD) preventing ciphertext transplantation |
| **Key Derivation** | `Argon2id` (`time_cost=3`, `memory_cost=65536 KiB`, `parallelism=4`, 32-byte salt, 32-byte key) |
| **Session Handling** | Random 256-bit bearer token; only its SHA-256 digest is retained in memory; monotonic-clock idle timeout (default 15 minutes) |
| **Brute-Force Defense** | Persistent failed-attempt counter in SQLite triggering exponential lockout (5 attempts &rarr; 30 s base, capped at 900 s) |
| **SQLite Hardening** | `PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=WAL`, `PRAGMA secure_delete=ON`, singleton `CHECK (id = 1)` constraint on `vault_config` |
| **Local API Binding** | Bound strictly to `127.0.0.1` inside the launcher with `access_log=False`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: no-referrer` |
| **Secret Hygiene** | No hardcoded keys, no plaintext passwords or encryption keys persisted to disk, logs, or database; image/PDF caches and mutable key buffer cleared on lock and exit |

<br />

---

<br />

## Installation

### Windows Requirements

| Requirement | Specification |
| :--- | :--- |
| **Operating System** | Windows 10 or Windows 11 (64-bit, `x64`) |
| **Runtime Dependencies** | None — Python and VS Code are **not** required |
| **Disk Space** | ~500 MB for the installed application (plus your encrypted vault data) |
| **Graphics** | Hardware OpenGL / Direct3D 11 recommended for smooth Qt Quick 3D rendering *(optional fallback: `QSG_RHI_BACKEND=software`)* |

### Standalone Windows Installer

1. Download **`PersonalVault_Setup.exe`** from the [**Latest GitHub Release**](https://github.com/AKASH-PASALA/PersonalVault/releases/latest).
2. Run the installer, choose your installation directory (default: per-user `Programs\PersonalVault`), and optionally keep **Create a desktop icon** checked.
3. Open **PersonalVault** anytime from the **Start Menu** or **Desktop shortcut**.
   The launcher automatically starts the local backend, waits for readiness, and opens the interface without displaying a terminal window.

> **SmartScreen Notice:** Release binaries are currently unsigned. Windows SmartScreen may display an *Unknown publisher* prompt on first launch.

### Persistent Data Storage

Your encrypted vault is stored separately from the application installation directory so upgrades and uninstalls **never** delete or overwrite user data:

```text
%LOCALAPPDATA%\PersonalVault\
├── storage\
│   ├── personal_vault.db     # SQLite database (ciphertext + metadata)
│   ├── documents\*.enc       # AES-256-GCM encrypted document files
│   └── photos\*.enc          # AES-256-GCM encrypted photograph files
├── logs\
│   └── launcher.log          # Non-sensitive startup / QML diagnostics (windowed mode)
├── personalvault.lock        # Single-instance guard file
└── .env                      # Optional non-secret overrides (e.g., PORT=8010)
```

If an earlier development database exists in `./storage/personal_vault.db`, first launch performs a **non-destructive copy-only migration** into `%LOCALAPPDATA%\PersonalVault\storage\` without modifying or removing the original files.

<br />

---

<br />

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Desktop Interface** | Python 3.14, PySide6 6.12, Qt Quick / QML, Qt Quick 3D, Qt Quick Effects, QtPdf |
| **Backend API** | FastAPI, Uvicorn (loopback-only), Pydantic v2, HTTPX |
| **Persistence** | SQLite, SQLAlchemy 2.x |
| **Cryptography** | `argon2-cffi` (Argon2id), `cryptography` (AES-256-GCM), Python `secrets` |
| **Packaging** | PyInstaller 6 (onedir executable), Inno Setup 6 (`PersonalVault_Setup.exe`) |
| **Testing** | Pytest, FastAPI TestClient |

<br />

---

<br />

## Project Structure

```text
PersonalVault/
├── launcher.py                 # Single-click desktop launcher (single-instance + loopback server)
├── app.py                      # FastAPI application entry point, headers, lifespan, exception handler
├── config.py                   # Persistent Windows data paths, safe migration, non-secret settings
├── PersonalVault.spec          # PyInstaller onedir build specification
├── PACKAGING.md                # Windows packaging, build, and deployment guide
├── assets/
│   ├── icon.svg                # Original vector PersonalVault emblem
│   ├── icon.png                # 512x512 RGBA raster emblem
│   └── icon.ico                # Multi-size Windows icon (16–256 px)
├── database/
│   ├── db.py                   # SQLAlchemy 2.x engine, SQLite PRAGMAs, session lifecycle
│   ├── models.py               # VaultConfig, Note, PasswordEntry, Link, Document, Photo
│   └── migrations/             # Future Alembic migrations directory
├── schemas/                    # Pydantic v2 request/response schemas
├── security/
│   ├── encryption.py           # AES-256-GCM text (v1) and binary (PVLT1) envelopes
│   ├── key_manager.py          # Argon2id KDF, in-memory key buffer, session expiration
│   ├── authentication.py       # Setup, unlock, persistent lockout, FastAPI auth guards
│   └── password_generator.py   # CSPRNG password generator with entropy classification
├── modules/                    # Business logic & hardened file storage (notes, passwords, links, documents, photos)
├── routers/                    # FastAPI REST routers (/api/auth, /notes, /passwords, /links, /documents, /photos)
├── frontend/
│   ├── main.py                 # PySide6 app bootstrap, icon, QML import path, warning logger
│   ├── api_client.py           # Thread-safe HTTPX REST client
│   ├── bridge.py               # Async QObject bridge keeping UI smooth off the network thread
│   ├── image_provider.py       # In-memory QQuickImageProvider for photos and QtPdf previews
│   ├── recent_tracker.py       # Session-only recent-items tracker (cleared on lock)
│   └── qml/
│       ├── Main.qml            # Root window & animated login/dashboard transitions
│       ├── theme/              # Theme singleton (palette, spacing, typography, timings)
│       ├── components/         # LuxuryCard, LuxuryButton, fields, modal, chips, icons, toast
│       └── views/              # Login, VaultObject3D, AppShell, Dashboard, Notes, Passwords, Links, Documents, Photos
├── installer/
│   └── PersonalVault.iss       # Inno Setup 6 Windows installer script
├── scripts/
│   └── generate_icon.py        # Supersampled SVG → PNG/ICO generator
├── docs/
│   └── screenshots/            # Real application screenshots referenced by this README
└── tests/                      # Automated Pytest suite (security, auth, CRUD, storage, launcher)
```

<br />

---

<br />

## Developer Setup

### 1. Clone & Install Dependencies

```powershell
git clone https://github.com/AKASH-PASALA/PersonalVault.git
cd PersonalVault

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt -r frontend/requirements.txt
```

### 2. Run the Application

**Integrated single-click launcher (recommended):**

```powershell
python launcher.py
```

**Or run backend and frontend separately during development:**

```powershell
# Terminal 1 — FastAPI backend (Swagger UI: http://127.0.0.1:8000/docs)
python app.py

# Terminal 2 — PySide6 / QML desktop frontend
python frontend/main.py
```

Optional non-secret configuration can be placed in `.env` (copied from `.env.example`). **Never** place master passwords or encryption keys in `.env`.

### 3. Run Automated Tests

```powershell
python -m pytest -v
```

Tests run against isolated temporary SQLite databases and synthetic placeholder credentials.

### 4. Build Windows Executable & Installer

```powershell
pip install pyinstaller

# Regenerate icon assets (optional)
python scripts/generate_icon.py

# Build standalone executable -> dist\PersonalVault\PersonalVault.exe
python -m PyInstaller --clean --noconfirm PersonalVault.spec

# Compile Windows installer -> dist\installer\PersonalVault_Setup.exe
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" installer\PersonalVault.iss
```

See [PACKAGING.md](PACKAGING.md) for additional deployment details.

<br />

---

<br />

## Limitations & Disclosures

PersonalVault favors transparency over absolute claims. Review the following architectural limitations before storing high-stakes data:

1. **No Master Password Recovery (By Design):** Forgetting your master password makes encrypted notes, credentials, documents, and photos **permanently unrecoverable**. There is no reset link, backdoor, or support override.
2. **Unencrypted Searchable Metadata:** Sensitive payloads (`encrypted_content`, `encrypted_password`, `encrypted_notes`, and all document/photo file contents) are encrypted with AES-256-GCM. However, indexed metadata fields (`Note.title`, `PasswordEntry.website_name`, `username`, `website_url`, `Link.*`, `Document.filename`, `Photo.filename`, and `category`) are stored unencrypted in SQLite to support fast filtering and search.
3. **Direct KDF Key Encryption (No Envelope DEK Yet):** The Argon2id-derived key currently encrypts records and files directly. Changing the master password without full re-encryption requires a future DEK/KEK envelope architecture.
4. **Python In-Memory Key Lifetime:** While `KeyManager.lock()` overwrites the mutable `bytearray` key buffer with zeros, immutable Python `bytes` objects passed internally to `cryptography` and garbage collection prevent guaranteeing complete physical RAM scrubbing.
5. **Localhost HTTP Transport:** The desktop app communicates with its embedded backend over `http://127.0.0.1` without TLS. Do not expose the backend port to a LAN or public network without terminating HTTPS and adding stronger remote authentication.
6. **Best-Effort Secure Deletion on SSDs:** `PRAGMA secure_delete=ON` and zero-overwriting files before unlink cannot guarantee physical erasure on modern SSDs, wear-leveled flash media, or SQLite WAL checkpoints. Full-disk encryption (e.g., BitLocker) is recommended as defense in depth.
7. **Same-User / Malware Threat Model:** PersonalVault protects data at rest when locked; it cannot defend against malicious software executing with your OS user privileges while the vault is unlocked or capturing clipboard/keystrokes.
8. **Single-Process Sessions & Unsigned Binaries:** Active sessions reside in single-process memory (designed for one local desktop worker), and current Windows binaries are not EV code-signed.

<br />

---

<br />

## Roadmap

- [ ] **Envelope Encryption (DEK / KEK)** — Enable fast master password rotation without re-encrypting every record and attachment.
- [ ] **Optional Offline Recovery Key** — Generate a printable, cryptographically strong emergency key wrapping the DEK.
- [ ] **Full Database / Metadata Encryption** — Evaluate SQLCipher or field-level metadata encryption for stronger offline confidentiality.
- [ ] **Encrypted Import / Export & Backups** — Single-archive portable backups with integrity verification.
- [ ] **Auto-Clear Clipboard** — Timed clipboard clearing after copying usernames or passwords.
- [ ] **Code-Signed Releases** — Signed Windows executables and installers to eliminate SmartScreen warnings.

<br />

---

<br />

## Releases

| Release | Status | Download |
| :--- | :--- | :--- |
| **`v1.0.0`** | Latest Release | [Download `PersonalVault_Setup.exe`](https://github.com/AKASH-PASALA/PersonalVault/releases/latest) |
| **Release History** | All Versions | [Browse GitHub Releases](https://github.com/AKASH-PASALA/PersonalVault/releases) |

<br />

<div align="center">

<sub>Built for offline personal privacy &nbsp;&middot;&nbsp; No cloud &nbsp;&middot;&nbsp; No telemetry</sub>

<br />

<sub>*PersonalVault is an original project. Its visual aesthetic is inspired by minimalist luxury industrial design and is not affiliated with, endorsed by, or associated with any automotive brand.*</sub>

</div>
