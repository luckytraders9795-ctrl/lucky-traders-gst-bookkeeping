import os, sqlite3, hmac, logging
from datetime import datetime, timezone
from flask import Flask, request, jsonify

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
DB_PATH = os.getenv("DB_PATH", "/var/data/lucky_traders.db")
ADMIN_PHONE = "".join(c for c in os.getenv("ADMIN_PHONE", "917330740324") if c.isdigit())
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID", "")
GRAPH_VERSION = os.getenv("GRAPH_VERSION", "v23.0")

def connect():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS entries(
      id INTEGER PRIMARY KEY, kind TEXT, amount REAL, note TEXT,
      message_id TEXT UNIQUE, created_at TEXT)""")
    c.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT)")
    c.commit()
    return c

def rate(c):
    r = c.execute("SELECT value FROM settings WHERE key='rate'").fetchone()
    return float(r["value"]) if r else None

def report():
    c = connect()
    sums = {k: c.execute("SELECT COALESCE(SUM(amount),0) n FROM entries WHERE kind=?", (k,)).fetchone()["n"]
            for k in ("FUND","USDT","PAID")}
    r = rate(c)
    c.close()
    due = sums["FUND"] - sums["PAID"]
    return ("LUCKY TRADERS BOOKKEEPING REPORT\n"
      f"Funds / Payable: INR {sums['FUND']:,.2f}\n"
      f"USDT recorded: {sums['USDT']:,.2f} USDT\n"
      f"Paid: INR {sums['PAID']:,.2f}\n"
      f"Unpaid: INR {due:,.2f}\n"
      f"Rate: {r:.2f}" if r is not None else
      "LUCKY TRADERS BOOKKEEPING REPORT\n"
      f"Funds / Payable: INR {sums['FUND']:,.2f}\n"
      f"USDT recorded: {sums['USDT']:,.2f} USDT\n"
      f"Paid: INR {sums['PAID']:,.2f}\n"
      f"Unpaid: INR {due:,.2f}\nRate: Not set")

def command(sender, body, mid):
    if "".join(ch for ch in sender if ch.isdigit()) != ADMIN_PHONE:
        return None
    p = body.strip().split()
    if not p: return "Send HELP."
    cmd = p[0].upper()
    c = connect()
    try:
        if cmd in ("HELP","START"):
            return ("Commands:\nRATE 103.20\nFUND 650000 [note] (INR payable)\n"
                    "USDT 6298.45 [note]\nPAID 100000 [note] (INR paid)\nCHECK\nREPORT")
        if cmd == "RATE":
            if len(p)!=2: return "Format: RATE 103.20"
            v=float(p[1])
            if v<=0: return "Rate must be positive."
            c.execute("INSERT OR REPLACE INTO settings VALUES('rate',?)",(str(v),)); c.commit()
            return f"Rate updated: {v:.2f}"
        if cmd in ("FUND","USDT","PAID"):
            if len(p)<2: return f"Format: {cmd} amount [note]"
            amount=float(p[1].replace(",",""))
            if amount<=0: return "Amount must be positive."
            c.execute("INSERT INTO entries(kind,amount,note,message_id,created_at) VALUES(?,?,?,?,?)",
              (cmd,amount," ".join(p[2:])[:250],mid,datetime.now(timezone.utc).isoformat()))
            c.commit()
            return f"Saved {cmd}: {amount:,.2f} " + ("USDT" if cmd=="USDT" else "INR")
        if cmd in ("CHECK","REPORT"):
            c.close()
            return report()
        return "Unknown command. Send HELP."
    except sqlite3.IntegrityError:
        return "Duplicate WhatsApp message ignored."
    except ValueError:
        return "Invalid amount. Example: FUND 650000"
    finally:
        try: c.close()
        except: pass

def send(to, text):
    if not WHATSAPP_TOKEN or not PHONE_NUMBER_ID:
        logging.warning("Missing Meta credentials; cannot send reply.")
        return
    import requests
    url=f"https://graph.facebook.com/{GRAPH_VERSION}/{PHONE_NUMBER_ID}/messages"
    r=requests.post(url,headers={"Authorization":f"Bearer {WHATSAPP_TOKEN}"},
      json={"messaging_product":"whatsapp","to":to,"type":"text","text":{"body":text[:4000]}},timeout=20)
    if r.status_code>=300: logging.error("Meta send error %s %s",r.status_code,r.text)

@app.get("/")
def home(): return "Lucky Traders GST WhatsApp Bookkeeping Bot is running.",200

@app.get("/webhook")
def verify():
    if request.args.get("hub.mode")=="subscribe" and hmac.compare_digest(
      request.args.get("hub.verify_token",""), VERIFY_TOKEN) and VERIFY_TOKEN:
        return request.args.get("hub.challenge",""),200
    return "Verification failed",403

@app.post("/webhook")
def webhook():
    data=request.get_json(silent=True) or {}
    try:
      for e in data.get("entry",[]):
       for ch in e.get("changes",[]):
        for m in ch.get("value",{}).get("messages",[]):
         body=m.get("text",{}).get("body","")
         if body:
          reply=command(m.get("from",""),body,m.get("id"))
          if reply: send(m.get("from",""),reply)
      return jsonify(status="ok"),200
    except Exception:
      logging.exception("Webhook error")
      return jsonify(status="accepted"),200

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.getenv("PORT","10000")))
