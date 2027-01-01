"""Deletes only the Swish card the bot posted in the old test group. A message counts as the card
only if the bot can re-save it with the identical caption and button."""
import json, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, "swish")
from send import CAPTION, BUTTON, PAY_URL
def call(m, **p):
    r = urllib.request.Request(f"https://api.telegram.org/bot{os.environ['BOT_TOKEN']}/{m}", data=json.dumps(p).encode(), headers={"Content-Type": "application/json"})
    try:
        return True, json.load(urllib.request.urlopen(r, timeout=30))["result"]
    except urllib.error.HTTPError as e:
        d = json.load(e)
        if e.code == 429:
            time.sleep(d["parameters"]["retry_after"] + 1); return call(m, **p)
        return False, d.get("description", "")
chat = os.environ["CHAT_ID"]; n = 0
for i in range(44, 110):
    ok, d = call("editMessageCaption", chat_id=chat, message_id=i, caption=CAPTION, parse_mode="HTML",
                 reply_markup={"inline_keyboard": [[{"text": BUTTON, "url": PAY_URL}]]})
    if ok or "message is not modified" in d:
        print("RES card found, deleted:", call("deleteMessage", chat_id=chat, message_id=i)); n += 1
    elif "not found" not in d:
        print("RES other message skipped:", d)
    time.sleep(0.4)
print("RES cards:", n)
