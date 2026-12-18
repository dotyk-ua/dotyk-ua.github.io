"""DOTYK: генерує сторінки переадресації з clients.csv у папку site/.

Кожен рядок clients.csv -> site/<code>/index.html, яка одразу перекидає на url.
Якщо url порожній -> сторінка "Картка ще не активована".
"""
import csv
import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"

STYLE = """<style>
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;
background:#111;color:#fff;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;text-align:center}
a{color:#fff}
.box{padding:24px}
h1{font-size:22px;margin:0 0 8px}
p{opacity:.7;margin:0}
</style>"""


def redirect_page(url: str) -> str:
    u = html.escape(url, quote=True)
    return f"""<!DOCTYPE html>
<html lang="uk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0;url={u}">
<title>DOTYK</title>
<script>location.replace({json.dumps(url).replace("</", "<\\/")});</script>
{STYLE}
</head><body><div class="box"><p>Переходимо... <a href="{u}">натисніть тут</a>, якщо не відкрилось.</p></div></body></html>
"""


def info_page(title: str, text: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="uk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>DOTYK</title>
{STYLE}
</head><body><div class="box"><h1>{title}</h1><p>{text}</p></div></body></html>
"""


def main() -> None:
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()

    (SITE / "index.html").write_text(info_page("DOTYK", "NFC-картки для бізнесу"), encoding="utf-8")
    (SITE / "404.html").write_text(info_page("Сторінку не знайдено", "Перевірте посилання"), encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")

    with open(ROOT / "clients.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    for r in rows:
        code = (r.get("code") or "").strip().lower()
        url = (r.get("url") or "").strip()
        if not code:
            continue
        if url and not url.startswith(("http://", "https://")):
            url = "https://" + url
        d = SITE / code
        d.mkdir()
        page = redirect_page(url) if url else info_page("Картка ще не активована", "Скоро тут буде сторінка закладу")
        (d / "index.html").write_text(page, encoding="utf-8")
        print(f"{code:>4}  ->  {url or '(не активована)'}")

    print(f"\nГотово: {len(rows)} кодів у папці site/")


if __name__ == "__main__":
    main()
