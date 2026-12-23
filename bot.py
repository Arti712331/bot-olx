import json
import os
import requests
from bs4 import BeautifulSoup

SCIEZKA = "/elektronika/telefony/smartfony-telefony-komorkowe/"
FILTRY = "?q=iphone&search%5Border%5D=created_at:desc&search%5Bfilter_float_price:to%5D=2000"
OLX_URL = "https://olx.pl" + SCIEZKA + FILTRY
NTFY_URL = "https://ntfy.sh" + "/okazje-olx-marek-2026"

MAX_CENA = 2000
MIN_CENA = 150
PLIK_BAZY = "widziane.json"

NAGLOWKI = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
}
ZAKAZANE = (
    "uszkodzon", "na czesci", "na części", "icloud", "blokada",
    "skup", "przejechany", "pekniet", "pęknięt", "etui", "szklo", "szkło"
)

widziane = json.load(open(PLIK_BAZY, "r", encoding="utf-8")) if os.path.exists(PLIK_BAZY) else []
pierwszy_raz = len(widziane) == 0

r = requests.get(OLX_URL, headers=NAGLOWKI, timeout=20)
soup = BeautifulSoup(r.text, "html.parser")

wyslano = 0
for karta in soup.select('[data-cy="l-card"]'):
    a = karta.find("a", href=True)
    if not a:
        continue
    link = ("https://olx.pl" + a["href"]) if a["href"].startswith("/") else a["href"]
    link = link.split("#")[0].split("?")[0]
    if link in widziane:
        continue

    t_tag = karta.find("h4") or karta.find("h6")
    tytul = t_tag.get_text(strip=True) if t_tag else "Brak tytulu"

    c_tag = karta.select_one('[data-testid="ad-price"]')
    cyfry = "".join(c for c in (c_tag.get_text(strip=True) if c_tag else "") if c.isdigit())
    cena = int(cyfry) if cyfry else 0

    widziane.append(link)
    if pierwszy_raz and wyslano >= 1:
        continue
    if any(w in tytul.lower() for w in ZAKAZANE):
        continue
    if MIN_CENA <= cena <= MAX_CENA:
        requests.post(
            NTFY_URL,
            data=f"{tytul}\nCena: {cena} zl".encode("utf-8"),
            headers={"Title": f"OKAZJA OLX: {cena} zl", "Click": link}
        )
        wyslano += 1

with open(PLIK_BAZY, "w", encoding="utf-8") as f:
    json.dump(widziane[-500:], f, ensure_ascii=False)
