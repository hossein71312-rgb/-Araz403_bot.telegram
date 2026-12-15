import json, os, random, sys, time, zipfile
import requests

TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "@MobileAsia1389")
BASE = "https://api.telegram.org/bot%s/" % TOKEN
FA = "۰۱۲۳۴۵۶۷۸۹"
STATE_FILE = "state_telegram.json"


def api(method, data=None, files=None):
    r = requests.post(BASE + method, data=data or {}, files=files, timeout=60)
    try:
        j = r.json()
    except Exception:
        raise SystemExit("پاسخ نامعتبر از تلگرام (%s): %s" % (r.status_code, r.text[:300]))
    if not j.get("ok"):
        raise SystemExit("خطای تلگرام در %s: %s" % (method, json.dumps(j, ensure_ascii=False)[:400]))
    return j.get("result", {})


def fa(s):
    return "".join(FA[int(c)] if c.isdigit() else c for c in str(s))


def money(v):
    return fa("{:,}".format(int(v)))


def load_cfg():
    with open("config.json", encoding="utf-8") as f:
        return json.load(f)


def make_text(p, cfg):
    cat = (p.get("cat") or "").strip()
    phrases = cfg["phrases"].get(cat) or cfg["phrases"]["default"]
    lines = [p["name"].strip(), "", random.choice(phrases), "",
             "💰 قیمت: %s %s" % (money(p["sell"]), cfg["unit"]),
             "✅ موجود در " + cfg["shop"]]
    if cfg.get("order_line"):
        lines.append(cfg["order_line"])
    tags = ["#" + cfg["shop"].replace(" ", "_")]
    if cat:
        tags.append("#" + cat.replace(" ", "_"))
    lines += ["", " ".join(tags)]
    return "\n".join(lines)


def send_photo(data, name, caption, tries=3):
    last_err = None
    for i in range(tries):
        try:
            files = {"photo": (name, data, "image/jpeg")}
            form = {"chat_id": CHAT, "caption": caption}
            return api("sendPhoto", form, files)
        except SystemExit as e:
            last_err = str(e)
        except requests.exceptions.RequestException as e:
            last_err = "خطای اتصال در آپلود: %s" % e
        if i < tries - 1:
            time.sleep(10 * (i + 1))
    raise SystemExit(last_err)


def cmd_test():
    me = api("getMe")
    print("ربات:", json.dumps(me, ensure_ascii=False)[:300])
    api("sendMessage", {"chat_id": CHAT, "text": "✅ تست ربات آسیا"})
    print("پیام تست به کانال فرستاده شد")


def cmd_post(force):
    cfg = load_cfg()
    z = zipfile.ZipFile("catalog.zip")
    items = json.loads(z.read("catalog.json").decode("utf-8"))
    st = {"posted": []}
    if os.path.exists(STATE_FILE):
        st = json.load(open(STATE_FILE, encoding="utf-8"))
    ids = {p["id"] for p in items}
    now = time.time()
    if not force:
        hour = time.gmtime(now + 12600).tm_hour
        if not (9 <= hour < 22):
            print("خارج از ساعت پست")
            return
        if now - st.get("last", 0) < 45 * 60:
            print("هنوز زود است، پست قبلی تازه رفته")
            return
    posted = [i for i in st["posted"] if i in ids]
    todo = [p for p in items if p["id"] not in posted and p.get("photo")]
    if not todo:
        posted = []
        todo = [p for p in items if p.get("photo")]
    if not todo:
        raise SystemExit("کالایی با عکس در کاتالوگ نیست")
    p = random.choice(todo)
    text = make_text(p, cfg)
    data = z.read("photos/" + p["photo"])
    send_photo(data, p["photo"], text)
    posted.append(p["id"])
    json.dump({"posted": posted, "last": now}, open(STATE_FILE, "w", encoding="utf-8"), ensure_ascii=False)
    print("ارسال شد:", p["name"])


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("TELEGRAM_TOKEN تنظیم نشده")
    mode = sys.argv[1] if len(sys.argv) > 1 else "post"
    if mode == "test":
        cmd_test()
    else:
        cmd_post(mode == "force")
