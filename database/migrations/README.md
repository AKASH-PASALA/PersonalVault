# Database Migrations

Schema initialization currently uses SQLAlchemy `Base.metadata.create_all()` via `database.db.init_db()`.

For future production schema changes on existing user vaults, initialize Alembic in this directory:

```bash
alembic init database/migrations
```

Always create an encrypted backup of `storage/personal_vault.db` before applying destructive migrations.
