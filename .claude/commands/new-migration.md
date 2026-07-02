# /new-migration

Create a new Alembic migration following the project's conventions.

## Usage

```
/new-migration <description>
```

Example: `/new-migration add status to products`

---

## Step-by-step instructions

### 1. Generate the migration file

Run:
```bash
make migration msg="<description from $ARGUMENTS>"
```

This creates `alembic/versions/<hash>_<description>.py`.

### 2. Fill in the migration

Open the generated file. The standard template:

```python
"""<description>

Revision ID: <auto>
Revises: <auto>
Create Date: <auto>
"""
from alembic import op
import sqlalchemy as sa
from db.helpers import timestamps_triggers, drop_timestamps_triggers

revision = "<auto>"
down_revision = "<auto>"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "<table_name>",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("uid", sa.String(36), nullable=False),
        sa.Column("status", sa.SmallInteger(), nullable=False, server_default="0"),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        # --- module-specific columns below ---
        sa.Column("name", sa.String(150), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("uid"),
    )
    op.create_index("ix_<table>_uid", "<table_name>", ["uid"])
    op.create_index("ix_<table>_is_deleted", "<table_name>", ["is_deleted"])

    for sql in timestamps_triggers("<table_name>"):
        op.execute(sql)


def downgrade() -> None:
    for sql in drop_timestamps_triggers("<table_name>"):
        op.execute(sql)
    op.drop_table("<table_name>")
```

### 3. For ALTER TABLE migrations (add/remove columns)

```python
def upgrade() -> None:
    op.add_column("<table>", sa.Column("new_col", sa.String(100), nullable=True))

def downgrade() -> None:
    op.drop_column("<table>", "new_col")
```

**Warn the developer** before any of these:
- Dropping a column or table
- Changing a column type
- Adding a NOT NULL column to an existing table with data

### 4. Apply and verify

```bash
make migrate          # apply
make history          # confirm it appears in history
```

---

## Rules

- Every new table migration must call `timestamps_triggers()` in upgrade and `drop_timestamps_triggers()` in downgrade.
- Always include `uid` (String 36, unique) and standard `BaseModel` columns for entity tables.
- Index any column used in WHERE clauses (`is_deleted`, `uid`, foreign keys).
- Never skip `downgrade()` — it must fully reverse `upgrade()`.
