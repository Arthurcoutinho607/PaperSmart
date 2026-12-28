import pytest
from app import create_app, EXAMPLE
from services.list_parser import parse_list
from services.budget_service import review, money
from services.product_matcher import tokens


@pytest.fixture
def client(tmp_path):
    app = create_app(tmp_path / "test.db")
    app.testing = True
    browser = app.test_client()
    browser.get("/")
    return browser


def submit(client, path="/analyze", **fields):
    with client.session_transaction() as session:
        fields["csrf"] = session["csrf"]
    return client.post(path, data=fields, follow_redirects=True)


@pytest.mark.parametrize(
    "text", ["", "  ", "0 cola", "-2 lápis", "caneta", "1000 x papel", "1 cola\n" * 101]
)
def test_invalid(text):
    with pytest.raises(ValueError):
        parse_list(text)


def test_clean():
    rows = parse_list("  02 cadernos  \n\n  1x lápis HB ")
    assert [(r.quantity, r.description) for r in rows] == [
        (2, "cadernos"),
        (1, "lápis HB"),
    ]


def test_tokens():
    assert tokens("LÁPIS") == tokens("lapis")
    assert tokens("2 colas brancas 40g") == tokens("2 cola branca 40 g")
    assert tokens("96 fls") != tokens("80 folhas")


def test_currency():
    assert money(123456) == "R$ 1.234,56"


def test_aggregate_stock():
    products = [dict(id=1, name="Caneta azul", stock=4, price=200)]
    assert review("3 canetas\n2 canetas", products)[1]["error"]
    assert review("5 canetas", products)[0]["error"]


def test_demo_and_snapshot(client):
    data = dict(
        school_list=EXAMPLE,
        action="save",
        item0="1",
        item1="4",
        item2="5",
        item3="6",
        item4="7",
        item5="skip",
        total="1",
    )
    assert "2 a revisar" in submit(client, school_list=EXAMPLE).text
    result = submit(client, **data).text
    assert "46,50" in result and "Fora do orçamento" in result
    data["item0"] = "2"
    assert "53,50" in submit(client, **data).text
    submit(client, "/product/1", action="delete", confirm="on")
    assert "46,50" in client.get("/quote/1").text
    assert "pasta azul" in client.get("/?copy=1").text
    assert "53,50" in client.get("/history").text


def test_reject_invalid_selection(client):
    for choice in ["13", "skip", "", "-3"]:
        assert (
            "Resolva"
            in submit(
                client, school_list="1 lápis HB", action="save", item0=choice
            ).text
        )
    assert client.get("/quote/1").status_code == 404


def test_catalog(client):
    data = dict(name="Pasta azul", price="5,25", stock="10")
    assert "5,25" in submit(client, "/product", **data).text
    assert submit(client, "/product", **data).status_code == 400
    assert "10,50" in submit(client, school_list="2 pastas azuis").text
    data.update(price="6.20", stock="1")
    submit(client, "/product/14", **data)
    assert "Estoque insuficiente" in submit(client, school_list="2 pastas azuis").text
    assert "6,20" in client.get("/products?q=azul").text


@pytest.mark.parametrize("value", ["0", "-1", "5.999", "nan", "1e3"])
def test_invalid_price(client, value):
    assert (
        submit(client, "/product", name="Teste", stock="1", price=value).status_code
        == 400
    )


def test_protection(client):
    assert client.post("/product").status_code == 400
    assert "<script>" not in submit(client, school_list="2 <script>").text
