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
from services.product_matcher import tokens

EXAMPLE = """2 cadernos capa dura 96 folhas
3 lápis HB
1 borracha branca
2 colas brancas 40 g
1 tesoura sem ponta
1 pasta azul"""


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
            price = form.get("price", "").strip().replace(",", ".")
            stock = form.get("stock", "")
            if form.get("action") == "delete":
                flash("Marque a confirmação antes de excluir.")
            elif (
                not tokens(name)
                or len(name) > 120
                or not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,2})?", price)
                or Decimal(price) <= 0
                or not re.fullmatch(r"[0-9]{1,6}", stock)
            ):
                flash(
                    "Confira o nome, o preço positivo com até duas casas e o estoque inteiro de 0 a 999999."
                )
            else:
                values = (name, name.casefold(), int(Decimal(price) * 100), int(stock))
                try:
                    with db:
                        if item:
                            db.execute(
                                "UPDATE products SET name=?,name_key=?,price=?,stock=?,demo=0 WHERE id=?",
                                values + (number,),
                            )
                        else:
                            db.execute(
                                "INSERT INTO products(name,name_key,price,stock) VALUES(?,?,?,?)",
                                values,
                            )
                    flash("Produto salvo.")
                    return redirect(url_for("products"))
                except sqlite3.IntegrityError:
                    flash("Já existe um produto com esse nome.")
            return render_template("edit.html", item=item, values=form), 400
        values = (
            dict(
                name=item["name"],
                price=money(item["price"])[3:].replace(".", ""),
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
