import aiosqlite
import json
from pathlib import Path
from config import DATABASE_PATH


async def get_db():
    """Get database connection."""
    db = await aiosqlite.connect(str(DATABASE_PATH))
    db.row_factory = aiosqlite.Row
    return db


async def init_db():
    """Initialize the database with required tables."""
    db = await get_db()
    try:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS vaults (
                id TEXT PRIMARY KEY,
                url TEXT NOT NULL,
                platform TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                title TEXT,
                uploader TEXT,
                upload_date TEXT,
                file_path TEXT,
                file_size INTEGER,
                sha256_hash TEXT,
                ipfs_cid TEXT,
                ipfs_url TEXT,
                metadata_cid TEXT,
                screenshot_path TEXT,
                comments TEXT,
                error_message TEXT,
                created_at TEXT NOT NULL,
                completed_at TEXT,
                updated_at TEXT NOT NULL
            )
        """)
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_vaults_status ON vaults(status)
        """)
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_vaults_platform ON vaults(platform)
        """)
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_vaults_created ON vaults(created_at DESC)
        """)
        await db.commit()
    finally:
        await db.close()


async def insert_vault(vault_data: dict):
    """Insert a new vault record."""
    db = await get_db()
    try:
        columns = ", ".join(vault_data.keys())
        placeholders = ", ".join(["?" for _ in vault_data])
        values = list(vault_data.values())
        await db.execute(
            f"INSERT INTO vaults ({columns}) VALUES ({placeholders})",
            values
        )
        await db.commit()
    finally:
        await db.close()


async def update_vault(vault_id: str, updates: dict):
    """Update a vault record."""
    db = await get_db()
    try:
        set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
        values = list(updates.values()) + [vault_id]
        await db.execute(
            f"UPDATE vaults SET {set_clause} WHERE id = ?",
            values
        )
        await db.commit()
    finally:
        await db.close()


async def get_vault(vault_id: str) -> dict | None:
    """Get a single vault record by ID."""
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM vaults WHERE id = ?", (vault_id,))
        row = await cursor.fetchone()
        if row:
            return dict(row)
        return None
    finally:
        await db.close()


async def get_all_vaults(
    limit: int = 50,
    offset: int = 0,
    platform: str | None = None,
    status: str | None = None,
    search: str | None = None
) -> tuple[list[dict], int]:
    """Get all vault records with pagination and filtering."""
    db = await get_db()
    try:
        where_clauses = []
        params = []

        if platform:
            where_clauses.append("platform = ?")
            params.append(platform)
        if status:
            where_clauses.append("status = ?")
            params.append(status)
        if search:
            where_clauses.append("(title LIKE ? OR url LIKE ? OR uploader LIKE ?)")
            params.extend([f"%{search}%"] * 3)

        where_sql = " WHERE " + " AND ".join(where_clauses) if where_clauses else ""

        # Get total count
        cursor = await db.execute(
            f"SELECT COUNT(*) FROM vaults{where_sql}", params
        )
        row = await cursor.fetchone()
        total = row[0]

        # Get records
        cursor = await db.execute(
            f"SELECT * FROM vaults{where_sql} ORDER BY created_at DESC LIMIT ? OFFSET ?",
            params + [limit, offset]
        )
        rows = await cursor.fetchall()
        records = [dict(r) for r in rows]

        return records, total
    finally:
        await db.close()


async def delete_vault(vault_id: str) -> bool:
    """Delete a vault record."""
    db = await get_db()
    try:
        cursor = await db.execute("DELETE FROM vaults WHERE id = ?", (vault_id,))
        await db.commit()
        return cursor.rowcount > 0
    finally:
        await db.close()
