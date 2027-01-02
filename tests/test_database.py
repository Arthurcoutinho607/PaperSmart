import sqlite3

import pytest

import database
from app import create_app


def test_upgrade_preserves_existing_data_and_can_restart(tmp_path):
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as db:
        database._create_v1(db)
        db.execute("PRAGMA user_version=1")
        db.execute("UPDATE products SET price=245, stock=5, demo=0 WHERE id=1")
        db.execute("INSERT INTO quotes VALUES(1, '2026', '1 item', '[]', 245, 0)")
        products = db.execute("SELECT * FROM products").fetchall()
        quotes = db.execute("SELECT * FROM quotes").fetchall()

    create_app(path)
    create_app(path)
    with sqlite3.connect(path) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (2,)
        assert db.execute("SELECT * FROM products").fetchall() == [
            (*product, None, None) for product in products
        ]
        assert db.execute("SELECT * FROM quotes").fetchall() == quotes


def test_manual_and_automatic_pricing_fields(tmp_path):
    app = create_app(tmp_path / "fresh.db")
    with app.app_context():
        db = database.connect()
        db.execute("UPDATE products SET cost_price=800, markup=5000 WHERE id=1")
        product = next(p for p in database.catalog() if p["id"] == 1)
        assert product["price"] == 1200
        assert "cost_price" not in product and "markup" not in product
        db.execute("UPDATE products SET markup=0 WHERE id=1")
        for cost, markup in [(0, 0), (1, -1), (1.5, 0), (1, 0.5)]:
            with pytest.raises(sqlite3.IntegrityError):
                db.execute("UPDATE products SET cost_price=?, markup=?", (cost, markup))


def test_failed_upgrade_rolls_back(tmp_path):
    path = tmp_path / "conflict.db"
    with sqlite3.connect(path) as db:
        database._create_v1(db)
        db.execute("PRAGMA user_version=1")
        db.execute("ALTER TABLE products ADD COLUMN markup INTEGER")
    with pytest.raises(sqlite3.OperationalError, match="duplicate column"):
        create_app(path)
    with sqlite3.connect(path) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (1,)
        assert "cost_price" not in [r[1] for r in db.execute("PRAGMA table_info(products)")]
