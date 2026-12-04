"""Gera os cartões diários de prévia do link (og/AAAA-MM-DD.jpg) e o og/dias.json.

Uso (na raiz do repositório):  python3 tools/gerar_cartoes.py
Precisa de: node, Playwright para Python e a fonte Liberation Serif.
Para cada data em og/chamariz.json que tenha Evangelho no index.html, gera o cartão.
"""
import html, json, os, re, subprocess
from playwright.sync_api import sync_playwright

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ABREV = {"Mateus": "Mt", "Marcos": "Mc", "Lucas": "Lc", "João": "Jo"}

pagina = open(os.path.join(RAIZ, "index.html"), encoding="utf-8").read()
ini = pagina.index("const GOSPELS = ") + len("const GOSPELS = ")
fim = pagina.index("\n  };", ini) + len("\n  }")
gospels = json.loads(subprocess.check_output(
    ["node", "-e", "let s='';process.stdin.on('data',d=>s+=d).on('end',()=>process.stdout.write(JSON.stringify(eval('('+s+')'))))"],
    input=pagina[ini:fim].encode("utf-8")))
chamariz = json.load(open(os.path.join(RAIZ, "og", "chamariz.json"), encoding="utf-8"))

MODELO = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0}
body{width:1200px;height:630px;background:#15110c;color:#ece1c6;display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:"Liberation Serif",serif;box-sizing:border-box;padding:20px 70px}
.cruz{color:#c9a227;font-size:36px;line-height:1;margin-bottom:4px}
h1{font-weight:700;color:#d9b45a;font-size:70px;line-height:1;margin:0;text-align:center}
.ev{margin-top:16px;font-size:24px;letter-spacing:.14em;color:#b89a55;text-transform:uppercase}
.ch{margin-top:12px;font-style:italic;font-size:FONTpx;line-height:1.22;text-align:center;color:#f3ead3;max-width:1040px}
hr{width:440px;border:0;border-top:1.5px solid #6b5a33;margin:24px 0 16px}
.rodape{display:flex;align-items:center;gap:34px}
.marca{font-weight:700;font-size:32px;letter-spacing:.16em}.marca b{color:#d9b45a}
.btn{background:#cdb06a;color:#2a2214;font-weight:700;font-size:24px;letter-spacing:.06em;padding:10px 30px;border-radius:6px;border-top:5px solid #e2c56f}
</style></head><body>
<div class="cruz">+</div>
<h1>DEUS QUER FALAR<br>COM VOCÊ HOJE!</h1>
<div class="ev">Evangelho de hoje · REF</div>
<div class="ch">CHAMARIZ</div>
<hr>
<div class="rodape"><div class="marca">SANTOS <b>AGAPE</b></div><div class="btn">TOQUE NO LINK E LEIA</div></div>
</body></html>"""

def abrev(ref):
    livro, resto = ref.split(" ", 1)
    return ABREV.get(livro, livro) + " " + resto

dias = {}
os.makedirs(os.path.join(RAIZ, "og"), exist_ok=True)
with sync_playwright() as p:
    nav = p.chromium.launch()
    pg = nav.new_page(viewport={"width": 1200, "height": 630})
    for data, texto in sorted(chamariz.items()):
        g = gospels.get(data)
        if not g:
            print("sem Evangelho, pulando:", data); continue
        ref = abrev(g["ref"])
        for fonte in (46, 42, 38, 34):  # diminui a letra até caber
            doc = (MODELO.replace("FONT", str(fonte)).replace("REF", html.escape(ref))
                   .replace("CHAMARIZ", html.escape(texto)))
            pg.set_content(doc)
            if pg.evaluate("document.body.scrollHeight") <= 630:
                break
        png = pg.screenshot(type="jpeg", quality=86)
        open(os.path.join(RAIZ, "og", data + ".jpg"), "wb").write(png)
        dias[data] = {"ref": ref, "tema": g["theme"], "chamariz": texto}
    nav.close()

json.dump(dias, open(os.path.join(RAIZ, "og", "dias.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=0)
print(len(dias), "cartões gerados")
