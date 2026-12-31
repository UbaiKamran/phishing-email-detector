import pytest
from fastapi.testclient import TestClient
from email_checks import check_attachments, check_links, check_sender, read_eml, site
from main import app
client = TestClient(app)

def level(results):
    return [r["level"] for r in results]

@pytest.mark.parametrize("text, expected", [
    ("see https://www.paypal.com/help", "clear"),
    ("see https://accounts.google.com.", "clear"),
    ("see https://docs.python.org/3/", "clear"),
    ("see http://docs.python.org/3/", "note"),
    ("go to https://paypal.com.account-check.ru/x", "warn"),
    ("go to https://paypa1-login.com", "warn"),
    ("go to http://192.168.4.20/login", "warn"),
    ("go to https://bank.com@evil.ru/login", "warn"),
    ("go to https://bit.ly/abc", "warn"),
    ("go to https://xn--pypal-4ve.com", "warn"),
    ("www.mybank.com [https://evil.ru/login]", "warn"),
    ("www.mybank.com [https://login.mybank.com/x]", "clear"),
])
def test_links(text, expected):
    assert expected in level(check_links(text))
    if expected != "warn":
        assert "warn" not in level(check_links(text))

def test_no_links_and_broken_links():
    assert check_links("no links here") == []
    check_links("http://[broken http://")                      # must not raise

@pytest.mark.parametrize("sender, expected", [
    ("Ali <ali@uni.edu.pk>", ["clear"]),
    ("PayPal <service@paypal.com>", ["clear"]),
    ("PayPal <paypal.help@gmail.com>", ["warn"]),
    ('"service@paypal.com" <x@evil.ru>', ["warn"]),
    ("Bilal Ahmed, Director <b@freemail.com>", ["clear"]),
    ("just a name", ["note"]),
    ("", []),
])
def test_sender(sender, expected):
    assert level(check_sender(sender)) == expected

def test_reply_to_elsewhere_and_site():
    assert level(check_sender("a@shop.com", "b@other.com")) == ["clear", "note"]
    assert site("www.shop.co.uk") == "shop.co.uk" and site("a.b.com") == "b.com"

def test_attachments():
    assert level(check_attachments(["report.pdf", "invoice.pdf.exe", "photos.zip", "noending"])) == ["clear", "warn", "note", "clear"]

EML = (b"From: Bank <help@bank.example>\r\nReply-To: x@other.example\r\nSubject: =?utf-8?b?SGVsbG8=?=\r\n"
       b"MIME-Version: 1.0\r\nContent-Type: multipart/mixed; boundary=B\r\n\r\n--B\r\nContent-Type: text/html\r\n\r\n"
       b"<style>p{color:red}</style><p>Please sign in at <a href='http://evil.example/x'>www.bank.example</a></p>\r\n"
       b"--B\r\nContent-Type: application/octet-stream\r\nContent-Disposition: attachment; filename=form.html\r\n\r\nx\r\n--B--\r\n")

def test_eml_file_end_to_end():
    email = client.post("/read-eml", content=EML).json()
    assert email["subject"] == "Hello" and email["attachments"] == ["form.html"]
    assert "color" not in email["body"] and "[http://evil.example/x]" in email["body"]
    email.pop("shortened")
    checks = client.post("/predict", json=email).json()["checks"]
    assert {c["about"] for c in checks if c["level"] == "warn"} == {"link", "attachment"}

def test_eml_rejects_other_files():
    assert client.post("/read-eml", content=b"\x89PNG not an email").status_code == 422
    assert client.post("/read-eml", content=b"").status_code == 422
    assert client.post("/read-eml", content=b"a" * 10_000_001).status_code == 413

def test_checks_do_not_change_the_model_answer():
    plain = {"subject": "Project meeting", "body": "Can we move our meeting to Thursday? Thanks, Ali"}
    extra = {**plain, "sender": "PayPal <x@evil.ru>", "attachments": ["a.exe"]}
    a, b = (client.post("/predict", json=j).json() for j in (plain, extra))
    assert (a["label"], a["strength"], a["clues"]) == (b["label"], b["strength"], b["clues"])
    assert a["checks"] == [] and level(b["checks"]) == ["warn", "warn"]
