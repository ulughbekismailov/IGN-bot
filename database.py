"""
database.py — SQLite bilan barcha asinxron amallar.
Jadvallar: admins, users, materials, products, recipes, production_batches
"""

import aiosqlite

DB_PATH = "factory.db"


# ─────────────────────────────────────────────────────────────────────────────
# Bazani ishga tushirish
# ─────────────────────────────────────────────────────────────────────────────

async def init_db() -> None:
    """Barcha kerakli jadvallarni yaratadi (agar mavjud bo'lmasa)."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS admins (
                chat_id    INTEGER PRIMARY KEY,
                full_name  TEXT    NOT NULL,
                username   TEXT,
                is_super   INTEGER NOT NULL DEFAULT 0,
                added_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS users (
                chat_id    INTEGER PRIMARY KEY,
                full_name  TEXT    NOT NULL,
                username   TEXT,
                joined_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS materials (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT    NOT NULL,
                unit          TEXT    NOT NULL DEFAULT 'kg',
                current_stock REAL    NOT NULL DEFAULT 0,
                min_stock     REAL    NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS products (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT    NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS recipes (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id     INTEGER NOT NULL REFERENCES products(id)  ON DELETE CASCADE,
                material_id    INTEGER NOT NULL REFERENCES materials(id) ON DELETE CASCADE,
                quantity_grams REAL    NOT NULL
            );

            CREATE TABLE IF NOT EXISTS production_batches (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id  INTEGER   NOT NULL REFERENCES products(id),
                quantity    INTEGER   NOT NULL,
                produced_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        await db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# Admins
# ─────────────────────────────────────────────────────────────────────────────

async def ensure_super_admin(chat_id: int, full_name: str, username: str | None) -> None:
    """.env dagi ADMIN_ID ni super-admin sifatida yozadi (agar mavjud bo'lmasa)."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO admins (chat_id, full_name, username, is_super)
            VALUES (?, ?, ?, 1)
            ON CONFLICT(chat_id) DO UPDATE
                SET full_name = excluded.full_name,
                    username  = excluded.username,
                    is_super  = 1
            """,
            (chat_id, full_name, username),
        )
        await db.commit()


async def is_admin(chat_id: int) -> bool:
    """Foydalanuvchi admin ekanligini tekshiradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT 1 FROM admins WHERE chat_id = ?", (chat_id,)
        ) as cur:
            return await cur.fetchone() is not None


async def add_admin(chat_id: int, full_name: str, username: str | None) -> None:
    """Yangi adminni bazaga qo'shadi (agar mavjud bo'lsa — hech narsa qilmaydi)."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO admins (chat_id, full_name, username, is_super)
            VALUES (?, ?, ?, 0)
            ON CONFLICT(chat_id) DO NOTHING
            """,
            (chat_id, full_name, username),
        )
        await db.commit()


async def get_all_admins() -> list[aiosqlite.Row]:
    """Barcha adminlarni qaytaradi (super + oddiy)."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM admins ORDER BY is_super DESC, added_at"
        ) as cur:
            return await cur.fetchall()


async def get_super_admin_ids() -> list[int]:
    """Faqat super-adminlar (is_super=1) chat_id larini qaytaradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT chat_id FROM admins WHERE is_super = 1"
        ) as cur:
            rows = await cur.fetchall()
            return [r[0] for r in rows]


# ─────────────────────────────────────────────────────────────────────────────
# Users
# ─────────────────────────────────────────────────────────────────────────────

async def upsert_user(chat_id: int, full_name: str, username: str | None) -> None:
    """Foydalanuvchini bazaga qo'shadi yoki yangilaydi."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO users (chat_id, full_name, username)
            VALUES (?, ?, ?)
            ON CONFLICT(chat_id) DO UPDATE
                SET full_name = excluded.full_name,
                    username  = excluded.username
            """,
            (chat_id, full_name, username),
        )
        await db.commit()


async def get_user(chat_id: int) -> aiosqlite.Row | None:
    """Foydalanuvchi ma'lumotlarini qaytaradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM users WHERE chat_id = ?", (chat_id,)
        ) as cur:
            return await cur.fetchone()


# ─────────────────────────────────────────────────────────────────────────────
# Materials (xomashyolar)
# ─────────────────────────────────────────────────────────────────────────────

async def add_material(
    name: str, unit: str, current_stock: float, min_stock: float
) -> int:
    """Yangi xomashyo qo'shadi, yangi id qaytaradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO materials (name, unit, current_stock, min_stock) VALUES (?,?,?,?)",
            (name, unit, current_stock, min_stock),
        )
        await db.commit()
        return cur.lastrowid  # type: ignore[return-value]


async def get_all_materials() -> list[aiosqlite.Row]:
    """Barcha xomashyolarni qaytaradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM materials ORDER BY id") as cur:
            return await cur.fetchall()


async def get_material_by_id(material_id: int) -> aiosqlite.Row | None:
    """ID bo'yicha xomashyo qaytaradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM materials WHERE id = ?", (material_id,)
        ) as cur:
            return await cur.fetchone()


async def update_stock(material_id: int, new_stock: float) -> None:
    """Materialning yangi qoldig'ini yozadi."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE materials SET current_stock = ? WHERE id = ?",
            (new_stock, material_id),
        )
        await db.commit()


async def get_low_stock_materials() -> list[aiosqlite.Row]:
    """Minimal me'yordan past bo'lgan materiallarni qaytaradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM materials WHERE current_stock < min_stock ORDER BY id"
        ) as cur:
            return await cur.fetchall()


# ─────────────────────────────────────────────────────────────────────────────
# Products (dorilar)
# ─────────────────────────────────────────────────────────────────────────────

async def add_product(name: str) -> int:
    """Yangi dori qo'shadi; agar mavjud bo'lsa, mavjud id qaytaradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id FROM products WHERE name = ?", (name,)
        ) as cur:
            row = await cur.fetchone()
        if row:
            return row["id"]
        cur = await db.execute("INSERT INTO products (name) VALUES (?)", (name,))
        await db.commit()
        return cur.lastrowid  # type: ignore[return-value]


async def get_all_products() -> list[aiosqlite.Row]:
    """Barcha dorilarni qaytaradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM products ORDER BY id") as cur:
            return await cur.fetchall()


async def get_product_by_id(product_id: int) -> aiosqlite.Row | None:
    """ID bo'yicha dori qaytaradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ) as cur:
            return await cur.fetchone()


# ─────────────────────────────────────────────────────────────────────────────
# Recipes (retseptlar)
# ─────────────────────────────────────────────────────────────────────────────

async def add_recipe_item(
    product_id: int, material_id: int, quantity_grams: float
) -> None:
    """Retseptga bitta material qatorini qo'shadi."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO recipes (product_id, material_id, quantity_grams) VALUES (?,?,?)",
            (product_id, material_id, quantity_grams),
        )
        await db.commit()


async def get_recipe_for_product(product_id: int) -> list[aiosqlite.Row]:
    """Berilgan dori uchun barcha retsept qatorlarini qaytaradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """
            SELECT r.id,
                   r.quantity_grams,
                   m.id   AS material_id,
                   m.name AS material_name,
                   m.unit
            FROM   recipes   r
            JOIN   materials m ON m.id = r.material_id
            WHERE  r.product_id = ?
            """,
            (product_id,),
        ) as cur:
            return await cur.fetchall()


async def get_all_recipes_grouped() -> list[aiosqlite.Row]:
    """Barcha dorilar va ularning retseptlarini qaytaradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """
            SELECT p.id   AS product_id,
                   p.name AS product_name,
                   m.id   AS material_id,
                   m.name AS material_name,
                   r.quantity_grams
            FROM   products  p
            JOIN   recipes   r ON r.product_id  = p.id
            JOIN   materials m ON m.id = r.material_id
            ORDER  BY p.id, m.id
            """
        ) as cur:
            return await cur.fetchall()


# ─────────────────────────────────────────────────────────────────────────────
# Production batches (ishlab chiqarish partiyalari)
# ─────────────────────────────────────────────────────────────────────────────

async def add_production_batch(product_id: int, quantity: int) -> int:
    """Ishlab chiqarish partiyasini yozadi, yangi id qaytaradi."""
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO production_batches (product_id, quantity) VALUES (?,?)",
            (product_id, quantity),
        )
        await db.commit()
        return cur.lastrowid  # type: ignore[return-value]
