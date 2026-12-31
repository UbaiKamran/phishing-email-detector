"""Simple rule-based checks on links, sender and attachments, and reading .eml files.

These rules are separate from the machine learning model and never change its answer.
Nothing here opens a link or contacts another server.
"""
import re
from email import message_from_bytes, policy
from email.utils import parseaddr
from html.parser import HTMLParser
from ipaddress import ip_address
from urllib.parse import urlsplit

URL = re.compile(r"(?:https?://|www\.)[^\s<>\"'\])]+", re.I)
# "www.bank.com [http://other.site/x]" or "www.bank.com <http://other.site/x>": shown text, then the real link
SHOWN_AND_REAL = re.compile(r"((?:https?://)?(?:[\w-]+\.)+[a-z]{2,}[^\s\[<]*)\s*[\[<](https?://[^\s\]>]+)[\]>]", re.I)
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "ow.ly", "cutt.ly", "rebrand.ly", "rb.gy", "tiny.cc"}
# names that scammers often borrow; the real site has exactly this name before its ending (paypal.com)
BRANDS = {"paypal", "microsoft", "apple", "amazon", "google", "netflix", "facebook", "instagram", "whatsapp",
          "linkedin", "dhl", "fedex", "easypaisa", "jazzcash", "hbl", "meezanbank"}
LOOKALIKE = str.maketrans("0135", "oles")                      # paypa1 -> paypal, g00gle -> google
RUNS_CODE = {"exe", "scr", "js", "vbs", "bat", "cmd", "msi", "jar", "lnk", "iso", "hta", "ps1", "docm", "xlsm", "html", "htm", "svg"}
ARCHIVES = {"zip", "rar", "7z", "gz"}

def site(host):
    """login.paypal.com -> paypal.com, www.shop.co.uk -> shop.co.uk"""
    parts = host.split(".")
    two_part_ending = len(parts) > 2 and len(parts[-1]) == 2 and parts[-2] in {"co", "com", "org", "net", "gov", "edu", "ac"}
    return ".".join(parts[-3 if two_part_ending else -2:])

def borrowed_brand(text, host):
    """The well-known name used in the text when the host is not that company's own site, else None."""
    own_name = site(host).split(".")[0]
    for word in re.split(r"[^a-z0-9]+", text.lower()):
        name = word.translate(LOOKALIKE)
        if name in BRANDS and own_name != name:
            return name
    return None

def split_link(link):
    """(host, has hidden user part, uses https) or None when the link cannot be read."""
    try:
        parts = urlsplit(link if "://" in link else "http://" + link)
        host = (parts.hostname or "").rstrip(".")
    except ValueError:
        return None
    return (host, "@" in parts.netloc, parts.scheme.lower() == "https") if host else None

def is_ip(host):
    try:
        ip_address(host)
        return True
    except ValueError:
        return False

def check(about, level, title, detail):
    return {"about": about, "level": level, "title": title, "detail": detail}

def check_links(text):
    found, seen = [], set()
    for shown, real in SHOWN_AND_REAL.findall(text):
        a, b = split_link(shown), split_link(real)
        if a and b and site(a[0]) != site(b[0]) and (a[0], b[0]) not in seen:
            seen.update({(a[0], b[0]), a[0], b[0]})
            found.append(check("link", "warn", b[0], f"The text says {a[0]}, but the link goes to {b[0]}."))
    for link in URL.findall(text):
        parts = split_link(link.rstrip(".,;:!?"))
        if not parts or parts[0] in seen:
            continue
        host, hidden_user, https = parts
        seen.add(host)
        brand = borrowed_brand(host, host)
        if hidden_user:
            result = ("warn", f"The part before the @ is a disguise. The link really goes to {host}.")
        elif is_ip(host):
            result = ("warn", "The link uses a bare number instead of a website name.")
        elif not host.isascii() or "xn--" in host:
            result = ("warn", "The name uses special letters that can imitate another website.")
        elif brand:
            result = ("warn", f"It uses the name {brand}, but the website is really {site(host)}.")
        elif host in SHORTENERS:
            result = ("warn", "A short link hides where it really goes.")
        elif not https and link.lower().startswith("http"):
            result = ("note", "The link is not encrypted (http, not https).")
        else:
            result = ("clear", "Nothing odd in the address itself.")
        found.append(check("link", result[0], host, result[1]))
    return found[:12]

def check_sender(sender, reply_to=""):
    if not sender.strip():
        return []
    in_brackets = re.fullmatch(r"\s*(.*?)\s*<\s*([^<>\s]+)\s*>\s*", sender, re.S)      # copes with commas in names
    name, address = in_brackets.groups() if in_brackets else parseaddr(sender)
    host = address.rpartition("@")[2].lower().rstrip(".")
    if "@" not in address or "." not in host:
        return [check("sender", "note", sender.strip()[:80], "This is not a full email address, so it cannot be checked.")]
    in_name = re.search(r"@([\w.-]+\.\w+)", name)
    brand = borrowed_brand(name + " " + host, host)
    if in_name and site(in_name.group(1).lower()) != site(host):
        found = [check("sender", "warn", address, f"The name shows {in_name.group(1)}, but it was sent from {host}.")]
    elif brand:
        found = [check("sender", "warn", address, f"It uses the name {brand}, but was sent from {site(host)}.")]
    elif not host.isascii() or "xn--" in host:
        found = [check("sender", "warn", address, "The address uses special letters that can imitate another one.")]
    else:
        found = [check("sender", "clear", address, "Nothing odd in the address. Sender names can still be faked.")]
    reply_host = parseaddr(reply_to)[1].rpartition("@")[2].lower()
    if reply_host and site(reply_host) != site(host):
        found.append(check("sender", "note", "Replies go elsewhere", f"Your reply would go to {reply_host}, not {host}."))
    return found

def check_attachments(names):
    found = []
    for name in names[:12]:
        ending = name.lower().rpartition(".")[2]
        if ending in RUNS_CODE:
            found.append(check("attachment", "warn", name, f"A .{ending} file can run code or open a fake page."))
        elif ending in ARCHIVES:
            found.append(check("attachment", "note", name, "A compressed file can hide what is inside."))
        else:
            found.append(check("attachment", "clear", name, "A common file type. Its contents were not scanned."))
    return found

class _Readable(HTMLParser):
    """HTML email -> plain text, writing each link as: text [address]"""
    BREAKS = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "table"}

    def __init__(self):
        super().__init__()
        self.out, self.skip, self.href = [], 0, None

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "title"):
            self.skip += 1
        elif tag == "a":
            self.href = dict(attrs).get("href")
        elif tag in self.BREAKS:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "title"):
            self.skip = max(0, self.skip - 1)
        elif tag == "a":
            if self.href and self.href.lower().startswith("http"):
                self.out.append(f" [{self.href.strip()}] ")
            self.href = None
        elif tag in self.BREAKS:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(re.sub(r"\s+", " ", data))

def html_to_text(source):
    reader = _Readable()
    reader.feed(source)
    reader.close()
    return "".join(reader.out)

def read_eml(raw):
    """Take the parts we need from a saved email file. Raises ValueError when it is not an email."""
    message = message_from_bytes(raw, policy=policy.default)
    if not (message["from"] or message["subject"]):
        raise ValueError("not an email")
    part = message.get_body(preferencelist=("html", "plain"))
    body = ""
    if part is not None:
        try:
            body = part.get_content()
        except LookupError:                                     # unknown character set
            body = (part.get_payload(decode=True) or b"").decode("utf-8", "replace")
        if part.get_content_type() == "text/html":
            body = html_to_text(body)
    body = re.sub(r"[ \t\u200b\u200c\xa0]+", " ", body.replace("\r", ""))
    body = re.sub(r"\s*\n\s*\n\s*", "\n\n", body).strip()
    return {"sender": str(message["from"] or "")[:320], "reply_to": str(message["reply-to"] or "")[:320],
            "subject": str(message["subject"] or "")[:300], "body": body[:20000], "shortened": len(body) > 20000,
            "attachments": [(a.get_filename() or "unnamed file")[:200] for a in message.iter_attachments()][:12]}
