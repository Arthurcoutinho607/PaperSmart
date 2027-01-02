"""Local Flask application for school supply quotes."""

import json
import re
import secrets
import sqlite3
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
import database
from services.budget_service import money, review
from services.pricing_service import calculate_sale_price
from services.product_matcher import tokens

EXAMPLE = """2 cadernos capa dura 96 folhas
3 lápis HB
1 borracha branca
2 colas brancas 40 g
1 tesoura sem ponta
1 pasta azul"""


def parse_hundredths(value, label, *, allow_zero=False):
    text = value.strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,2})?", text):
        raise ValueError(f"{label} deve ter até 6 dígitos inteiros e 2 decimais.")
    units = int(Decimal(text) * 100)
    if not units and not allow_zero:
        raise ValueError(f"{label} deve ser maior que zero.")
    return units


def product_pricing(form):
    mode = form.get("pricing_mode", "manual")
    if mode == "manual":
        price = parse_hundredths(form.get("price", ""), "Preço")
        return price, None, None
    if mode != "automatic":
        raise ValueError("Selecione o modo de precificação.")
    cost = parse_hundredths(form.get("cost_price", ""), "Custo")
    markup = parse_hundredths(form.get("markup", ""), "Acréscimo", allow_zero=True)
    price = calculate_sale_price(cost, markup)
    if price > 99_999_999:
        raise ValueError("O preço calculado ultrapassa R$ 999.999,99.")
    return price, cost, markup


def format_hundredths(value):
    return "" if value is None else f"{value // 100},{value % 100:02d}"


def create_app(path=None):
    app = Flask(__name__)
    folder = Path(app.instance_path)
    folder.mkdir(exist_ok=True)
    app.config.update(
        DATABASE=path or folder / "papersmart.db",
        SECRET_KEY=secrets.token_hex(32),
        MAX_CONTENT_LENGTH=256000,
        SESSION_COOKIE_SAMESITE="Strict",
        TRUSTED_HOSTS=["localhost", "127.0.0.1"],
    )
    app.teardown_appcontext(database.close)
    app.jinja_env.filters["money"] = money
    with app.app_context():
        database.initialize()

    @app.before_request
    def protect_forms():
        session.setdefault("csrf", secrets.token_hex(24))
        if request.method == "POST" and request.form.get("csrf") != session["csrf"]:
            abort(400, "Formulário expirado. Reabra a página e tente novamente.")

    @app.get("/")
    def home():
        source = EXAMPLE if "example" in request.args else ""
        if "copy" in request.args:
            source = fetch_quote(request.args.get("copy", type=int))["source"]
        return render_template("index.html", source=source)

    @app.post("/analyze")
    def analyze():
        source = request.form.get("school_list", "")
        action = request.form.get("action", "analyze")
        if action == "edit":
            return render_template("index.html", source=source)
        with database.connect() as db:
            if action == "save":
                db.execute("BEGIN IMMEDIATE")
            try:
                rows = review(
                    source,
                    database.catalog(),
                    None if action == "analyze" else request.form,
                )
            except ValueError as error:
                flash(str(error))
                return render_template("index.html", source=source), 400
            total = sum(row["amount"] for row in rows)
            pending = sum(bool(row["error"]) for row in rows)
            partial = any(row["choice"] == "skip" for row in rows)
            if action == "save" and not pending and total:
                snapshot = [
                    {k: v for k, v in row.items() if k != "options"} for row in rows
                ]
                stamp = datetime.now().strftime("%d/%m/%Y às %H:%M")
                result = db.execute(
                    "INSERT INTO quotes(created,source,snapshot,total,partial) VALUES(?,?,?,?,?)",
                    (stamp, source, json.dumps(snapshot), total, partial),
                )
                return redirect(url_for("quote", number=result.lastrowid))
            if action == "save":
                flash("Resolva as pendências e inclua pelo menos um produto.")
        return render_template(
            "results.html",
            rows=rows,
            source=source,
            total=total,
            partial=partial,
            pending=pending,
        )

    @app.get("/products")
    def products():
        query = request.args.get("q", "").strip()
        items = [p for p in database.catalog() if tokens(query) <= tokens(p["name"])]
        return render_template("products.html", products=items, query=query)

    @app.route("/product", defaults={"number": None}, methods=["GET", "POST"])
    @app.route("/product/<int:number>", methods=["GET", "POST"])
    def product(number):
        db = database.connect()
        item = db.execute("SELECT * FROM products WHERE id=?", (number,)).fetchone()
        if number is not None and not item:
            abort(404)
        if request.method == "POST":
            form = request.form
            if form.get("action") == "delete" and item and form.get("confirm"):
                with db:
                    db.execute("DELETE FROM products WHERE id=?", (number,))
                flash("Produto excluído. Orçamentos anteriores foram preservados.")
                return redirect(url_for("products"))
            name = " ".join(form.get("name", "").split())
            stock = form.get("stock", "")
            try:
                if form.get("action") == "delete":
                    raise ValueError("Marque a confirmação antes de excluir.")
                if not tokens(name) or len(name) > 120:
                    raise ValueError("Informe um nome válido com até 120 caracteres.")
                if not re.fullmatch(r"[0-9]{1,6}", stock):
                    raise ValueError("Informe um estoque inteiro de 0 a 999999.")
                price, cost, markup = product_pricing(form)
                values = (name, name.casefold(), price, int(stock), cost, markup)
                with db:
                    if item:
                        db.execute(
                            """UPDATE products SET name=?, name_key=?, price=?,
                               stock=?, cost_price=?, markup=?, demo=0 WHERE id=?""",
                            values + (number,),
                        )
                    else:
                        db.execute(
                            """INSERT INTO products
                               (name, name_key, price, stock, cost_price, markup)
                               VALUES (?, ?, ?, ?, ?, ?)""",
                            values,
                        )
                flash(f"Produto salvo por {money(price)}.")
                return redirect(url_for("products"))
            except ValueError as error:
                flash(str(error))
            except sqlite3.IntegrityError:
                flash("Já existe um produto com esse nome.")
            return render_template("edit.html", item=item, values=form), 400
        values = (
            dict(
                name=item["name"],
                price=format_hundredths(item["price"]),
                cost_price=format_hundredths(item["cost_price"]),
                markup=format_hundredths(item["markup"]),
                pricing_mode="automatic" if item["cost_price"] is not None else "manual",
                stock=item["stock"],
            )
            if item
            else dict(stock=0)
        )
        return render_template("edit.html", item=item, values=values)

    def fetch_quote(number):
        row = (
            database.connect()
            .execute("SELECT * FROM quotes WHERE id=?", (number,))
            .fetchone()
        )
        if not row:
            abort(404)
        return row

    @app.get("/history")
    def history():
        quotes = database.connect().execute(
            "SELECT id,created,total,partial FROM quotes ORDER BY id DESC"
        )
        return render_template("history.html", quotes=quotes)

    @app.get("/quote/<int:number>")
    def quote(number):
        item = fetch_quote(number)
        rows = json.loads(item["snapshot"])
        return render_template(
            "budget.html",
            quote=item,
            rows=rows,
            demo=any(r["product"] and r["product"]["demo"] for r in rows),
        )

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
