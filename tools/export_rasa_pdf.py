#!/usr/bin/env python3
import argparse, os, json, requests, datetime as dt
from fpdf import FPDF

def fetch_tracker(base_url, sender_id):
    url = f"{base_url}/conversations/{sender_id}/tracker"
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return r.json()

def to_local(ts):
    return dt.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")

def collect_messages(tracker, only_bot=False):
    rows = []
    for ev in tracker.get("events", []):
        t = ev.get("timestamp")
        if ev.get("event") == "bot":
            text = ev.get("text")
            if text is None:
                data = ev.get("metadata") or {}
                text = data.get("text") or (json.dumps(ev.get("data"), ensure_ascii=False) if ev.get("data") else "")
            rows.append(("BOT", to_local(t), text or ""))
        elif not only_bot and ev.get("event") == "user":
            text = ev.get("text") or (ev.get("parse_data") or {}).get("text") or ""
            rows.append(("USER", to_local(t), text))
    return rows

class Pdf(FPDF):
    pass

def build_pdf(rows, sender_id, out_path):
    pdf = Pdf()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()

    # Tenta fonte com acentos/emoji
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    if os.path.exists(font_path):
        pdf.add_font("DejaVu", "", font_path, uni=True)
        pdf.set_font("DejaVu", size=12)
    else:
        pdf.set_font("Helvetica", size=12)

    pdf.set_font_size(16)
    pdf.cell(0, 10, f"Log de respostas - conversa: {sender_id}", ln=1)
    pdf.set_font_size(10)
    pdf.cell(0, 6, f"Gerado em: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=1)
    pdf.ln(2)
    pdf.set_font_size(12)

    for role, when, text in rows:
        if role == "BOT":
            pdf.set_text_color(0, 80, 0)    # verde
        else:
            pdf.set_text_color(0, 0, 120)  # azul
        pdf.multi_cell(0, 7, f"[{when}] {role}: {text}")
        pdf.ln(1)

    pdf.set_text_color(0, 0, 0)
    pdf.output(out_path)

def main():
    ap = argparse.ArgumentParser(description="Exporta respostas do Rasa para PDF")
    ap.add_argument("--base-url", default="http://localhost:5005", help="URL do servidor Rasa")
    ap.add_argument("--sender", required=True, help="conversation_id / sender_id")
    ap.add_argument("--only-bot", action="store_true", help="incluir só mensagens do BOT")
    ap.add_argument("--out", default=None, help="caminho do PDF de saída")
    args = ap.parse_args()

    tracker = fetch_tracker(args.base_url, args.sender)
    rows = collect_messages(tracker, only_bot=args.only_bot)

    os.makedirs("logs", exist_ok=True)
    out_path = args.out or os.path.join(
        "logs", f"log_{args.sender}_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    )
    build_pdf(rows, args.sender, out_path)
    print(f"[ok] PDF gerado em: {out_path}")

if __name__ == "__main__":
    main()
