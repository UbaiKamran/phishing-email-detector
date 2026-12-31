"""Text cleaning shared by training and prediction."""
import html, quopri, re
from functools import lru_cache
from email.header import decode_header, make_header

URL = re.compile(r"(?:https?://|www\.)([^\s/<>\"'?#)\]]+)[^\s<>\"')\]]*")
EMAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
FINGERPRINTS = re.compile(r"\b(?:[\w.-]*monkey\.org|jose|monkey|enron(?:\.com)?|ect|hou)\b")

@lru_cache(maxsize=60000)          # remembers results, which speeds up repeated training
def clean_email(text):
    text = "" if text is None else str(text)[:30000]          # cap extremely long emails
    if "=?" in text:                                          # encoded header words
        def decode(match):
            try:
                return str(make_header(decode_header(match.group(0))))
            except Exception:
                return match.group(0)
        text = re.sub(r"=\?[^?\s]+\?[bBqQ]\?[^?]*\?=", decode, text)
    if re.search(r"=(?:20|3D)|=\r?\n", text):                 # quoted-printable
        text = quopri.decodestring(text.encode("utf-8")).decode("utf-8", "ignore")
    text = html.unescape(text)
    text = re.sub(r"(?is)<(script|style).*?</\1>", " ", text)
    text = re.sub(r"(?i)<a\s[^>]*href\s*=\s*[\"']?([^\"'\s>]+)[^>]*>", r" \1 ", text)
    text = re.sub(r"</?[a-zA-Z!][^<>]*>", " ", text)
    text = text.lower()
    # drop quoted reply lines and "X wrote:" lines
    text = "\n".join(l for l in text.split("\n")
                     if not l.lstrip().startswith(">") and not l.rstrip().endswith("wrote:"))
    text = EMAIL.sub(r" emailtoken \1 ", text)
    text = URL.sub(r" urltoken \1 ", text)
    text = FINGERPRINTS.sub(" ", text)
    text = re.sub(r"[$£€]", " moneytoken ", text)
    text = text.replace("!", " exclaimtoken ")
    text = re.sub(r"\b\d+(?:[.,:/-]\d+)*\b", " numtoken ", text)
    text = re.sub(r"[^\w\s.\-]|_", " ", text)
    text = re.sub(r"(?<!\w)[.\-]+|[.\-]+(?!\w)", " ", text)   # keep dots only inside domains
    return re.sub(r"\s+", " ", text).strip()

def combine(subject, body):
    """Join subject and body exactly the same way everywhere."""
    subject = "" if subject is None or subject != subject else str(subject)   # x != x means NaN
    body = "" if body is None or body != body else str(body)
    return subject + "\n" + body
