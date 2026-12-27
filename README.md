# PersonalVault Backend

Offline-first personal digital vault REST API built with **Python 3.14**, **FastAPI**, **SQLAlchemy 2.x**, **SQLite**, **Argon2id**, and **AES-256-GCM**.

> This phase implements the **backend only** (no frontend UI). A future desktop frontend can communicate with this service over localhost REST APIs.

## Features

- **Authentication & Security**
  - First-time master password setup with minimum strength enforcement.
  - Argon2id password verification hash + separate salted Argon2id 256-bit key derivation.
  - AES-256-GCM authenticated encryption with unique 96-bit random nonce per operation and Associated Authenticated Data (AAD) context binding.
  - In-memory derived key storage (`bytearray`) zeroized on lock and shutdown.
  - Bearer session tokens (only SHA-256 digest stored in memory) with monotonic-clock idle session expiration.
  - Persistent brute-force protection with exponential lockout backoff stored in SQLite.
  - Security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` on `/api/*`).
- **Vault Modules**
  - **Notes**: Encrypted content, search (including inside decrypted note content), category filtering, favorites.
  - **Passwords**: Encrypted passwords and notes, masked list responses (secrets omitted in bulk listings), full decrypt on single-item fetch, URL scheme validation, CSPRNG password generator.
  - **Links**: Bookmarked URLs with `http`/`https` validation, search, category filtering, favorites.
  - **Documents**: Hardened upload validation (extension allowlist, magic-byte check, chunked size limit, path traversal defense), random `.enc` filenames, AES-256-GCM encrypted disk storage (`PVLT1` format), safe downloads, zero-overwrite delete.
  - **Photos**: Encrypted image storage with magic-byte validation, metadata updates, inline retrieval, zero-overwrite delete.
  - **Dashboard & Search**: Aggregated vault counts, storage totals, category breakdown, and unified search endpoint.

## Project Structure

```text
PersonalVault/
├── app.py                     # FastAPI app, middleware, lifespan, exception handler
├── config.py                  # Environment-driven non-secret configuration
├── database/
│   ├── db.py                  # SQLAlchemy 2.x engine, SQLite PRAGMAs, sessions
│   ├── models.py              # ORM models (VaultConfig, Note, PasswordEntry, Link, Document, Photo)
│   └── migrations/            # Future Alembic migration directory
├── schemas/
│   ├── auth_schema.py         # Auth, status, password generator, dashboard schemas
│   ├── note_schema.py         # Note schemas
│   ├── password_schema.py     # Credential schemas (summary + detail)
│   ├── link_schema.py         # Link schemas
│   └── document_schema.py     # Document & photo metadata schemas
├── security/
│   ├── encryption.py          # AES-256-GCM text/bytes encryption & decryption
│   ├── key_manager.py         # Argon2id KDF & thread-safe session key manager
│   ├── authentication.py      # Setup, unlock, lockout, FastAPI auth guards
│   └── password_generator.py  # CSPRNG password generator with entropy estimation
├── modules/
│   ├── notes.py               # Notes business/DB logic
│   ├── passwords.py           # Passwords business/DB logic
│   ├── links.py               # Links business/DB logic
│   ├── documents.py           # Shared secure file storage helpers & document logic
│   └── photos.py              # Photo storage logic
├── routers/
│   ├── auth_routes.py         # /api/auth/*, /api/dashboard/stats, /api/search
│   ├── note_routes.py         # /api/notes/*
│   ├── password_routes.py     # /api/passwords/*
│   ├── link_routes.py         # /api/links/*
│   ├── document_routes.py     # /api/documents/*
│   └── photo_routes.py        # /api/photos/*
├── storage/                   # Local SQLite DB & encrypted files (gitignored)
├── tests/                     # Automated Pytest suite
├── requirements.txt
├── .env.example
└── .gitignore
```

## Installation

1. Create and activate a virtual environment (recommended):

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. (Optional) Copy `.env.example` to `.env` to customize ports, storage path, timeouts, or Argon2id tuning:

   ```powershell
   Copy-Item .env.example .env
   ```

   **Never** store your master password or encryption keys in `.env`.

## Running the Backend

Start the server bound to localhost (`127.0.0.1:8000`):

```powershell
python app.py
```

Or directly via Uvicorn:

```powershell
uvicorn app:app --host 127.0.0.1 --port 8000
```

### API Documentation (Swagger UI)

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Health check: http://127.0.0.1:8000/api/health

In Swagger UI, call `POST /api/auth/setup` (first run) or `POST /api/auth/unlock`, copy `session_token`, click **Authorize**, and paste the token to call protected endpoints.

## Key API Endpoints

| Area | Method & Path | Description |
| --- | --- | --- |
| Auth | `POST /api/auth/setup` | First-time master password setup |
| Auth | `POST /api/auth/unlock` | Verify master password and unlock session |
| Auth | `POST /api/auth/lock` | Lock vault and wipe active key in memory |
| Auth | `GET /api/auth/status` | Initialization, unlock, and lockout state |
| Notes | `POST /api/notes` | Create encrypted note |
| Notes | `GET /api/notes` | List/search/filter notes (`search`, `category`, `is_favorite`) |
| Notes | `GET /api/notes/{id}` | Retrieve decrypted note |
| Notes | `PUT /api/notes/{id}` | Update note (re-encrypts content with fresh nonce) |
| Notes | `DELETE /api/notes/{id}` | Delete note |
| Passwords | `POST /api/passwords/generate` | Generate CSPRNG password |
| Passwords | `POST /api/passwords` | Store encrypted credential |
| Passwords | `GET /api/passwords` | List credential metadata (passwords omitted) |
| Passwords | `GET /api/passwords/{id}` | Retrieve decrypted credential |
| Passwords | `PUT /api/passwords/{id}` | Update credential |
| Passwords | `DELETE /api/passwords/{id}` | Delete credential |
| Links | `POST /api/links` | Save link (`http`/`https` validated) |
| Links | `GET /api/links` | List/search/filter links |
| Links | `GET /api/links/{id}` | Get single link |
| Links | `PUT /api/links/{id}` | Update link |
| Links | `DELETE /api/links/{id}` | Delete link |
| Documents | `POST /api/documents/upload` | Validate, encrypt, and store document |
| Documents | `GET /api/documents` | List/search/filter document metadata |
| Documents | `GET /api/documents/{id}/download` | Decrypt and download attachment |
| Documents | `PUT /api/documents/{id}` | Update category/favorite status |
| Documents | `DELETE /api/documents/{id}` | Delete record and wipe encrypted file |
| Photos | `POST /api/photos/upload` | Validate, encrypt, and store photo |
| Photos | `GET /api/photos` | List/search/filter photo metadata |
| Photos | `GET /api/photos/{id}` | Decrypt and serve image inline |
| Photos | `PUT /api/photos/{id}` | Update category/favorite status |
| Photos | `DELETE /api/photos/{id}` | Delete record and wipe encrypted file |
| Dashboard | `GET /api/dashboard/stats` | Aggregated counts, favorites, storage bytes |
| Search | `GET /api/search?q=...` | Unified search across vault collections |

## Running Tests

```powershell
python -m pytest -v
```

All tests run against isolated temporary storage directories and synthetic placeholder credentials.

## Security Review & Known Limitations

### Mitigations Implemented
- No plaintext master passwords, encryption keys, note contents, credential passwords, credential notes, or document/photo contents are stored in SQLite or on disk.
- Every encryption operation generates a fresh 96-bit CSPRNG nonce (`os.urandom(12)`) and binds AAD context to block ciphertext swapping across fields or files.
- SQLite enables `PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=WAL`, and `PRAGMA secure_delete=ON`.
- Uploads enforce extension allowlists, basic magic-byte checks, chunked size caps, sanitized display filenames, random `.enc` disk filenames, strict `is_relative_to()` path-traversal checks, atomic writes, and zero-overwrite deletes.
- Singleton vault setup is protected by both application logic and a database `CHECK (id = 1)` constraint with `IntegrityError` handling.
- Brute-force lockout counters survive app restarts.

### Remaining Limitations & Future Hardening
1. **Metadata Encryption**: Fields used for SQL indexing and search (`Note.title`, `PasswordEntry.website_name`, `PasswordEntry.username`, `PasswordEntry.website_url`, `Link.*`, `Document.filename`, `Photo.filename`, `category`) are stored unencrypted in SQLite. If full offline confidentiality against local disk inspection is required, encrypt the entire SQLite database with SQLCipher or encrypt metadata fields client-side.
2. **Envelope Encryption / Master Password Rotation**: The Argon2id-derived key currently encrypts records and files directly. Introducing a random Data Encryption Key (DEK) wrapped by the Argon2id-derived Key Encryption Key (KEK) would enable fast master password changes without re-encrypting every record and file.
3. **No Password Recovery (By Design)**: Forgetting the master password makes encrypted data permanently unrecoverable. An offline recovery key mechanism (wrapping the DEK) can be added in a future phase.
4. **Python In-Memory Residual Copies**: `KeyManager.lock()` overwrites the mutable `bytearray` key buffer with zeros, but Python's immutable `bytes` objects passed to `cryptography` and garbage collection mean temporary copies cannot be guaranteed scrubbed from RAM.
5. **Localhost HTTP / No TLS**: The backend binds to `127.0.0.1` for offline desktop use. Do not bind to `0.0.0.0` or expose over a network without terminating TLS/HTTPS and adding stricter authentication controls.
6. **File Overwrite on Modern Storage (SSD/WAL)**: Zero-overwriting files before unlink and `PRAGMA secure_delete=ON` are best-effort on SSDs/copy-on-write filesystems due to wear leveling and SQLite WAL checkpoints. Full-disk encryption (e.g., BitLocker/FileVault/LUKS) is recommended as defense in depth.
7. **Uvicorn Access Logs & Query Strings**: Default Uvicorn access logs record request paths and query strings (e.g., `/api/search?q=...`). Disable access logs or avoid sending sensitive terms via query parameters in production packaging.
8. **Single-Process In-Memory Session**: Session state is stored in process memory, intended for a single local desktop backend worker (not multi-worker deployment).
9. **Local Malware / Same-User Compromise**: An attacker with code execution inside the same OS user account can read memory while the vault is unlocked or intercept API calls to `127.0.0.1:8000`.
