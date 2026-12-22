"""DOTYK: генерує сайт переадресації з clients.csv у папку site/.

Кожен рядок clients.csv -> site/<code>/index.html:
  є url   -> коротка анімація з назвою закладу і перехід на url
  без url -> сторінка "Картка ще не активована" з демо, як це працює
Папка static/ (демо для головної сторінки) копіюється в site/ як є.
"""
import csv
import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"
STATIC = ROOT / "static"

# Через скільки мілісекунд відкривати сторінку закладу. Менше = швидше для гостя.
GO_MS = 650

# Куди писати, щоб замовити картку (Instagram, Telegram...). Порожньо = кнопки немає.
CONTACT = ""

HEAD = """<!DOCTYPE html>
<html lang="uk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#08080a">
<title>DOTYK</title>
"""

STYLE = """<style>
*{box-sizing:border-box;margin:0}
body{min-height:100vh;min-height:100dvh;display:grid;place-items:center;overflow:hidden;color:#fff;
background:#08080a radial-gradient(ellipse 75% 50% at 50% 42%,#2a2a30,#121215 55%,#08080a);
font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;text-align:center;-webkit-tap-highlight-color:transparent}
.box{padding:24px;position:relative}
svg{display:block;width:176px;height:176px;margin:0 auto 26px;overflow:visible}
h1{font-size:26px;line-height:1.15;font-weight:650;letter-spacing:-.02em;margin:0 0 10px}
p{font-size:17px;line-height:1.4;color:#a3a3ab}
a{color:#fff}
h1,p{animation:up .5s cubic-bezier(.2,.8,.2,1) both}
p{animation-delay:.08s}
@keyframes up{from{opacity:0;transform:translateY(14px)}}
@media (prefers-reduced-motion:reduce){h1,p{animation:none}}
</style>"""

MARK = """<svg viewBox="-88 -88 176 176" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><g id="g"><path id="a0"/><path id="a1"/><path id="a2"/><path id="ck" d="M-29 2L-9 22L31-20" pathLength="1" opacity="0"/></g></svg>"""

LIB = """const $=i=>document.getElementById(i),cl=x=>Math.min(1,Math.max(0,x)),mix=(a,b,k)=>a+(b-a)*k,
sm=(t,a,b)=>{const x=cl((t-a)/(b-a));return x*x*(3-2*x)},
arc=(r,e,o)=>{e=Math.min(e,358);const p=a=>{a=(a-90)*Math.PI/180;return (r*Math.cos(a)).toFixed(3)+' '+(r*Math.sin(a)).toFixed(3)};return `M${p(o-e/2)}A${r} ${r} 0 ${e>180?1:0} 1 ${p(o+e/2)}`},
calm=matchMedia('(prefers-reduced-motion: reduce)').matches,R=[27,48,69];
"""

# Три хвилі NFC -> кільце -> галочка
REDIRECT_JS = LIB + """
const URL_=__URL__,go=()=>location.replace(URL_);
function draw(t){R.forEach((r,i)=>{const o=sm(t,i*.05,.13+i*.05),m=sm(t,.17+i*.03,.52+i*.03),e=$('a'+i);
e.setAttribute('d',arc(mix(r*mix(.7,1,o),66,m),mix(92,360,m),m*(i-1)*150+m*200));e.setAttribute('opacity',o)});
$('g').setAttribute('transform',`translate(0 ${mix(26,0,sm(t,.17,.52))}) scale(${1+.07*Math.sin(Math.PI*cl((t-.56)/.3))})`);
const c=1-Math.pow(1-cl((t-.52)/.22),3);$('ck').setAttribute('opacity',c>0?1:0);$('ck').style.strokeDasharray=c+' 2'}
if(calm){draw(2);go()}else{setTimeout(go,__MS__);let z=0;(function f(n){z=z||n;const t=(n-z)/1000;draw(t);if(t<1)requestAnimationFrame(f)})(performance.now())}
"""

# Хвилі "шукають" телефон; дотик до екрана пускає сильнішу хвилю
IDLE_JS = LIB + """
let hit=-9,z=0;R.forEach((r,i)=>$('a'+i).setAttribute('d',arc(r,92,0)));$('g').setAttribute('transform','translate(0 26)');
if(!calm){addEventListener('pointerdown',()=>hit=performance.now()/1000);
(function f(n){n/=1000;z=z||n;R.forEach((r,i)=>{const t=n-z,x=((t-i*.16)%2.2+2.2)%2.2,h=n-hit-i*.07,k=h>0?Math.exp(-h*5)*sm(h,0,.05):0,b=sm(x,0,.25)*(1-sm(x,.35,1.3));
const e=$('a'+i);e.setAttribute('opacity',Math.min(1,sm(t,0,.4)*(.24+.76*Math.max(b,k))));e.setAttribute('d',arc(r+k*9,92+k*14,0))});requestAnimationFrame(f)})(performance.now())}
"""

INDEX_BODY = """<style>
body{display:block}
iframe{position:fixed;inset:0;width:100%;height:100%;border:0;opacity:0;transition:opacity .35s ease}
iframe.on{opacity:1}
nav{position:fixed;left:50%;bottom:calc(20px + env(safe-area-inset-bottom));transform:translateX(-50%);display:flex;padding:4px;border-radius:26px;
background:rgba(60,60,68,.55);-webkit-backdrop-filter:blur(20px) saturate(180%);backdrop-filter:blur(20px) saturate(180%);box-shadow:inset 0 0 0 1px rgba(255,255,255,.12)}
nav i{position:absolute;top:4px;bottom:4px;left:4px;width:116px;border-radius:22px;background:#fff;transition:transform .4s cubic-bezier(.2,.9,.25,1)}
nav.r i{transform:translateX(116px)}
button{position:relative;width:116px;height:44px;border:0;background:none;color:#fff;font:600 16px system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;transition:color .25s,transform .1s;cursor:pointer}
button:active{transform:scale(.96)}
button[aria-pressed=true]{color:#000}
.b{position:fixed;top:calc(22px + env(safe-area-inset-top));left:50%;transform:translateX(-50%);z-index:2;padding:12px 22px;border-radius:24px;background:#fff;color:#000;font-size:16px;font-weight:600;text-decoration:none;white-space:nowrap}
button:focus-visible{outline:2px solid #fff;outline-offset:3px;border-radius:22px}
@media (prefers-reduced-motion:reduce){nav i,iframe{transition:none}}
</style></head><body>
<iframe id="f" title="Демо картки DOTYK"></iframe>
__LINK__<nav id="n"><i></i><button aria-pressed="true">Відгук</button><button aria-pressed="false">Візитка</button></nav>
<script>
const f=document.getElementById('f'),n=document.getElementById('n'),b=[...n.querySelectorAll('button')],S=['review.html','card.html'];
f.onload=()=>f.classList.add('on');
const show=k=>{f.classList.remove('on');n.classList.toggle('r',k===1);b.forEach((e,i)=>e.setAttribute('aria-pressed',i===k));f.contentWindow.location.replace(S[k])};
b.forEach((e,i)=>e.onclick=()=>show(i));show(0);
</script></body></html>
"""


INACTIVE_BODY = """<style>
body{display:flex;flex-direction:column;height:100vh;height:100dvh;background:#08080a}
header{padding:calc(30px + env(safe-area-inset-top)) 24px 0}
h1{font-size:24px;margin-bottom:6px}
p{font-size:16px}
iframe{flex:1;min-height:0;width:100%;border:0;opacity:0;transition:opacity .6s ease;pointer-events:none;
-webkit-mask-image:linear-gradient(transparent,#000 7%,#000 93%,transparent);mask-image:linear-gradient(transparent,#000 7%,#000 93%,transparent)}
iframe.on{opacity:1}
footer{padding:4px 24px calc(22px + env(safe-area-inset-bottom))}
footer a{display:inline-block;padding:13px 24px;border-radius:24px;background:rgba(255,255,255,.12);font-size:16px;font-weight:600;text-decoration:none;transition:transform .1s}
footer a.b{background:#fff;color:#000}
footer a:active{transform:scale(.96)}
</style></head><body>
<header><h1>Картка ще не активована</h1><p>Скоро тут буде сторінка закладу. А поки ось як це працює:</p></header>
<iframe src="../card.html" title="Демо: як працює картка DOTYK" onload="this.classList.add('on')"></iframe>
<footer>__LINK__</footer></body></html>
"""


def contact_link() -> str:
    if not CONTACT:
        return ""
    return f'<a class="b" href="{html.escape(CONTACT, quote=True)}">Хочу таку картку</a>'


def inactive_page() -> str:
    if not (STATIC / "card.html").exists():
        return info_page("Картка ще не активована", "Скоро тут буде сторінка закладу")
    link = contact_link() or '<a href="../">Більше про DOTYK</a>'
    return HEAD + STYLE + INACTIVE_BODY.replace("__LINK__", link)


def redirect_page(url: str, name: str) -> str:
    u = html.escape(url, quote=True)
    js = REDIRECT_JS.replace("__MS__", str(GO_MS)).replace("__URL__", json.dumps(url).replace("</", "<\\/"))
    title = f"<h1>{html.escape(name)}</h1>" if name else ""
    return (
        HEAD
        + f'<noscript><meta http-equiv="refresh" content="0;url={u}"></noscript>\n'
        + STYLE
        + f'</head><body><div class="box">{MARK}{title}<p><a href="{u}" style="color:inherit;text-decoration:none">Відкриваємо...</a></p></div>'
        + f"<script>{js}</script></body></html>\n"
    )


def info_page(title: str, text: str) -> str:
    return (
        HEAD + STYLE
        + f'</head><body><div class="box">{MARK}<h1>{title}</h1><p>{text}</p></div>'
        + f"<script>{IDLE_JS}</script></body></html>\n"
    )


def main() -> None:
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()

    if (STATIC / "review.html").exists():
        shutil.copytree(STATIC, SITE, dirs_exist_ok=True)
        index = HEAD + STYLE + INDEX_BODY.replace("__LINK__", contact_link())
    else:
        index = info_page("DOTYK", "NFC-картки для бізнесу")
    (SITE / "index.html").write_text(index, encoding="utf-8")
    (SITE / "404.html").write_text(info_page("Сторінку не знайдено", "Перевірте посилання"), encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")

    with open(ROOT / "clients.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    for r in rows:
        code = (r.get("code") or "").strip().lower()
        name = (r.get("name") or "").strip()
        url = (r.get("url") or "").strip()
        if not code:
            continue
        if url and not url.startswith(("http://", "https://")):
            url = "https://" + url
        d = SITE / code
        d.mkdir()
        page = redirect_page(url, name) if url else inactive_page()
        (d / "index.html").write_text(page, encoding="utf-8")
        print(f"{code:>4}  ->  {url or '(не активована)'}")

    print(f"\nГотово: {len(rows)} кодів у папці site/")


if __name__ == "__main__":
    main()
