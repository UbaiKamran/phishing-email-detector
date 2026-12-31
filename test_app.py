from fastapi.testclient import TestClient
from main import app
client = TestClient(app)

def post(subject="", body=""):
    return client.post("/predict", json={"subject": subject, "body": body})

def test_health():
    assert client.get("/health").json() == {"status": "ok"}

def test_page():
    page = client.get("/").text
    assert "Group # 11" in page and 'rel="icon"' in page

def test_phishing():
    assert post("Verify your account", "Your account is suspended. Verify your password now.").json()["label"] == "phishing"

def test_legitimate():
    assert post("Project meeting", "Can we move our meeting to Thursday? Thanks, Ali").json()["label"] == "legitimate"

def test_empty_and_too_long():
    assert post().status_code == 422
    assert post(body="a" * 20001).status_code == 422

def test_strength_is_reported():
    # every real verdict carries a strength; the page shows "Hard to tell" when it is near 0.5
    data = post("Verify your account", "Your account is suspended. Verify your password now.").json()
    assert 0.5 <= data["strength"] <= 1.0

def test_unknown_when_nothing_recognised():
    # text the model has never seen returns a safe, explicit "unknown" instead of a guess
    data = post(body="qzxwvk").json()
    assert data["label"] == "unknown" and data["words"] == []
