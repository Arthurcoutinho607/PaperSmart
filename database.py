"""One SQLite connection per request. Seed the catalog once."""

import sqlite3
from flask import current_app, g

SAMPLES = [
    ("Caderno capa dura 96 folhas Sol", 1200),
    ("Caderno capa dura 96 folhas Lua", 1550),
    ("Caderno capa dura 80 folhas", 990),
    ("Lápis HB", 150),
    ("Borracha branca", 250),
    ("Cola branca 40 g", 400),
    ("Tesoura sem ponta", 750),
    ("Régua 30 cm", 350),
    ("Lápis de cor 12 cores", 1800),
    ("Caneta azul", 230),
    ("Pasta verde", 600),
    ("Apontador", 300),
    ("Papel A4 100 folhas", 820),
]


def connect():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def initialize():
    with connect() as db:
        if db.execute("PRAGMA user_version").fetchone()[0]:
            return
        db.execute("""CREATE TABLE products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, name_key TEXT UNIQUE NOT NULL,
            price INTEGER NOT NULL CHECK(price > 0),
            stock INTEGER NOT NULL CHECK(stock >= 0),
            demo INTEGER DEFAULT 0)""")
        db.execute("""CREATE TABLE quotes (
            id INTEGER PRIMARY KEY, created TEXT, source TEXT,
            snapshot TEXT, total INTEGER, partial INTEGER)""")
        db.executemany(
            "INSERT INTO products(name,name_key,price,stock,demo) VALUES(?,?,?,30,1)",
            [(name, name.casefold(), price) for name, price in SAMPLES],
        )
        db.execute("PRAGMA user_version=1")


def catalog():
    return [
        dict(row)
        for row in connect().execute("SELECT * FROM products ORDER BY price,name")
    ]
