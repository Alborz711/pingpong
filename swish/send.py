"""
Posts the membership-fee card (120 kr) with a "pay with Swish" button to Telegram.
Started by hand from .github/workflows/swish.yml. Does not touch the ping pong bot's state.
Env: BOT_TOKEN, CHAT_ID (private test group), TARGET (private | test | group | channel), CHANNEL, PIN
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = os.environ.get("TELEGRAM_API", "https://api.telegram.org")
PAY_URL = "https://app.swish.nu/1/p/sw/?sw=1230596668&amt=120&cur=SEK&msg=Medlemsavgift&src=url"
BUTTON = "پرداخت ۱۲۰ کرون با Swish"
CAPTION = ("<b>سهم هموندی (عضویت) انجمن: ۱۲۰ کرون</b>\n\n"
           "برای پرداخت، روی دکمهٔ زیر بزنید.\n\n"
           "اگر دکمه باز نشد، ۱۲۰ کرون به شمارهٔ <code>1230596668</code> در Swish بفرستید "
           "و در پیام بنویسید: Medlemsavgift")


def api(method, fields, photo=None):
    b = uuid.uuid4().hex
    body = b""
    for k, v in fields.items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    if photo:
        body += (f'--{b}\r\nContent-Disposition: form-data; name="photo"; filename="card.png"\r\n'
                 "Content-Type: image/png\r\n\r\n").encode() + photo + b"\r\n"
    body += f"--{b}--\r\n".encode()
    req = urllib.request.Request(f"{API}/bot{os.environ['BOT_TOKEN']}/{method}", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)["result"]
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} failed: {json.load(e).get('description')}")


def private_chat():
    """The one person who sent the bot /swish privately during the last 24 hours."""
    found, offset = set(), None
    while True:
        params = {"limit": 100}
        if offset:
            params["offset"] = offset
        updates = api("getUpdates", params)
        if not updates:
            break
        offset = updates[-1]["update_id"] + 1
        for u in updates:
            m = u.get("message") or {}
            words = (m.get("text") or "").split()
            if words and words[0].split("@")[0].lower() == "/swish" and m["chat"]["type"] == "private":
                found.add(m["chat"]["id"])
    if len(found) != 1:
        sys.exit(f"/swish was sent privately by {len(found)} people, expected exactly 1")
    return found.pop()


def target():
    t = os.environ["TARGET"]
    if t == "private":
        return private_chat()
    if t == "test":
        return os.environ["CHAT_ID"]
    if t == "group":
        return json.loads((HERE.parent / "state.json").read_text())["chat_id"]
    name = re.sub(r"^(https?://)?t\.me/|^@", "", os.environ.get("CHANNEL", "").strip()).strip("/")
    if not re.fullmatch(r"[A-Za-z]\w{3,31}", name, re.ASCII):
        sys.exit("CHANNEL must be the channel's public name, e.g. @anjoman")
    return "@" + name


def main():
    chat = target()
    keyboard = {"inline_keyboard": [[{"text": BUTTON, "url": PAY_URL}]]}
    msg = api("sendPhoto", {"chat_id": chat, "caption": CAPTION, "parse_mode": "HTML",
                            "reply_markup": json.dumps(keyboard)}, (HERE / "card.png").read_bytes())
    print("sent")
    if os.environ.get("PIN", "").lower() == "true":
        api("pinChatMessage", {"chat_id": chat, "message_id": msg["message_id"],
                               "disable_notification": "true"})
        print("pinned")


if __name__ == "__main__":
    main()
