"""Backend: serves the web page and classifies emails. Email text is never stored or logged."""
import math
from pathlib import Path
import joblib
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator
from email_checks import check_attachments, check_links, check_sender, read_eml
from email_preprocessing import combine

HERE = Path(__file__).parent
MAX_FILE = 10_000_000                         # bytes
model = joblib.load(HERE / "phishing_model.joblib")
vectorizer, classifier = model.named_steps["tfidf"], model.named_steps["clf"]
terms = vectorizer.get_feature_names_out()
app = FastAPI(title="Phishing Email Security System")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

class Email(BaseModel):
    subject: str = Field("", max_length=300)
    body: str = Field("", max_length=20000)
    # used only by the rule-based checks, never by the model
    sender: str = Field("", max_length=320)
    reply_to: str = Field("", max_length=320)
    attachments: list[str] = Field([], max_length=12)

    @model_validator(mode="after")
    def not_empty(self):
        if not (self.subject.strip() or self.body.strip()):
            raise ValueError("Enter a subject or a message.")
        return self

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/predict")
def predict(email: Email):
    text = combine(email.subject, email.body)
    checks = (check_sender(email.sender, email.reply_to) + check_links(text)
              + check_attachments(email.attachments))
    vector = vectorizer.transform([text])
    if vector.nnz == 0:                       # nothing the model has seen before
        return {"label": "unknown", "words": [], "strength": 0.0, "clues": [], "checks": checks}
    margin = float(classifier.decision_function(vector)[0])   # signed distance; > 0 means phishing
    phishing = margin > 0
    # how strongly the wording leans one way (0-1): the SVM margin squashed, not a calibrated probability
    strength = round(1 / (1 + math.exp(-2 * abs(margin))), 3)
    # contribution of each term = TF-IDF value x model weight; above 0 pushes towards phishing
    push = vector.data * classifier.coef_[0][vector.indices]
    order = push.argsort()                    # most legitimate first, most phishing last
    clues = [{"term": str(terms[vector.indices[i]]), "push": round(float(push[i]), 4)}
             for i in sorted({*order[:5], *order[-5:]}, key=lambda i: -push[i]) if push[i] != 0]
    chosen = order[::-1] if phishing else order
    words = [str(terms[vector.indices[i]]) for i in chosen[:6] if (push[i] > 0) == phishing]
    return {"label": "phishing" if phishing else "legitimate", "words": words,
            "strength": strength, "clues": clues, "checks": checks}

@app.post("/read-eml")
async def read_file(request: Request):
    """Read a saved .eml file sent as the raw request body. The file is not kept."""
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > MAX_FILE:
            raise HTTPException(413, "That file is over 10 MB. Paste the message instead.")
    try:
        return read_eml(bytes(raw))
    except Exception:                         # damaged or unusual files should never crash the app
        raise HTTPException(422, "That file could not be read as an email. Save it as .eml and try again.")

@app.get("/")
def home():
    return FileResponse(HERE / "static" / "index.html")
