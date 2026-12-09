"""Vigia do Cinefy (nuvem): avisa no iPhone (Bark) quando o Coringa lança um vídeo novo.

Roda no GitHub Actions a cada 5 min. Lê a mesma API pública que a página cinefy.gg/coringa usa.
O estado (IDs já avisados) fica em vistos.json; cada lançamento novo vai para lancamentos.csv,
com a hora de publicação e a hora em que o vigia viu. O workflow faz commit desses dois arquivos
só quando muda alguma coisa.

Variável de ambiente: BARK_KEY (segredo do repositório). Sem ela, só registra.
Uso local: python3 vigia.py [--teste]
"""
import csv
import datetime as dt
import json
import os
import sys

import requests

CANAL = "coringa"
API = f"https://api.cinefy.gg/v2/channels/{CANAL}/videos"
FUSO = dt.timezone(dt.timedelta(hours=-3))  # Brasília
VISTOS = "vistos.json"
CSV = "lancamentos.csv"


def link(v):
    return f"https://cinefy.gg/watch/{v['id']}"


def publicado(v):
    return dt.datetime.fromisoformat(v["publishedAt"].replace("Z", "+00:00")).astimezone(FUSO)


def avisar(v):
    chave = os.environ.get("BARK_KEY")
    dur = round(v.get("stream", {}).get("duration", 0) / 60)
    texto = f"{v['title']} ({dur} min) · no ar desde {publicado(v):%H:%M}. Toque para abrir e baixar."
    print("AVISO:", texto)
    if not chave:
        print("sem BARK_KEY: aviso não enviado")
        return
    r = requests.post(f"https://api.day.app/{chave}", timeout=20, json={
        "title": "🎬 Cinefy: react novo do Coringa", "body": texto, "group": "Streanime",
        "sound": "fanfare", "level": "timeSensitive", "url": link(v)})
    r.raise_for_status()


def main():
    try:
        r = requests.get(API, params={"limit": 10}, timeout=20,
                         headers={"User-Agent": "Mozilla/5.0", "Origin": "https://cinefy.gg"})
        r.raise_for_status()
        itens = r.json()["items"]
    except Exception as e:
        # Falha passageira: não derruba o workflow (evita e-mail de erro a cada 5 min).
        print(f"::warning::não consegui ler a lista do Cinefy: {e}")
        return

    agora = dt.datetime.now(FUSO)
    videos = [v for v in itens if publicado(v) <= agora]  # agendados só contam quando entram no ar

    if "--teste" in sys.argv:
        avisar(videos[0])
        return

    estado = json.load(open(VISTOS)) if os.path.exists(VISTOS) else None
    if estado is None:
        json.dump({"vistos": [v["id"] for v in videos]}, open(VISTOS, "w"), indent=2)
        print(f"início: {len(videos)} vídeos marcados como vistos")
        return

    novos = [v for v in videos if v["id"] not in estado["vistos"]]
    if not novos:
        print("nada novo")
        return

    cabecalho = not os.path.exists(CSV)
    with open(CSV, "a", newline="") as f:
        w = csv.writer(f)
        if cabecalho:
            w.writerow(["publicado_em", "visto_em", "atraso_min", "id", "titulo", "duracao_min", "link"])
        for v in reversed(novos):
            avisar(v)
            pub = publicado(v)
            w.writerow([f"{pub:%Y-%m-%d %H:%M}", f"{agora:%Y-%m-%d %H:%M}",
                        round((agora - pub).total_seconds() / 60), v["id"], v["title"],
                        round(v.get("stream", {}).get("duration", 0) / 60), link(v)])
            estado["vistos"].append(v["id"])
    estado["vistos"] = estado["vistos"][-200:]
    json.dump(estado, open(VISTOS, "w"), indent=2)


if __name__ == "__main__":
    main()
