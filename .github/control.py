"""Control de la página: avisa si alguien cambió el alias, los enlaces o el código.

  python .github/control.py            revisa index.html y la página publicada
  python .github/control.py --sellar   vuelve a sellar el script después de un cambio propio
"""
import base64, hashlib, json, pathlib, re, sys, urllib.request

AQUI = pathlib.Path(__file__).resolve().parent
PAGINA = AQUI.parent / "index.html"
DATOS = json.loads((AQUI / "datos.json").read_text(encoding="utf-8"))


def sello(html):
    guion = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    return "sha256-" + base64.b64encode(hashlib.sha256(guion.encode()).digest()).decode()


def revisar(html, donde):
    html = html.replace("\r\n", "\n")
    fallas = []
    visible = re.search(r'id="alias"[^>]*>([^<]*)<', html)
    copiado = re.search(r'const ALIAS = "([^"]*)"', html)
    if not visible or visible.group(1).strip() != DATOS["alias"]:
        fallas.append("el alias que se ve no es " + DATOS["alias"])
    if not copiado or copiado.group(1) != DATOS["alias"]:
        fallas.append("el alias que se copia no es " + DATOS["alias"])
    directo = re.search(r'const MP_LINK = "([^"]*)"', html)
    if not directo or directo.group(1) != DATOS["mp_link"]:
        fallas.append("cambió el enlace directo de Mercado Pago")
    if set(re.findall(r'<a [^>]*href="([^"]*)"', html)) != set(DATOS["enlaces"]):
        fallas.append("cambiaron los enlaces de los botones")
    if len(re.findall(r"<script", html, re.I)) != 1 or re.search(r"<(iframe|form|object|embed|base)\b", html, re.I):
        fallas.append("hay código agregado que no es de la página")
    elif f"script-src '{sello(html)}'" not in html:
        fallas.append("el script no coincide con su sello")
    print(donde + ":", "; ".join(fallas) if fallas else "todo en orden")
    return not fallas


if "--sellar" in sys.argv:
    html = PAGINA.read_text(encoding="utf-8")
    PAGINA.write_text(re.sub(r"script-src '[^']*'", f"script-src '{sello(html)}'", html, count=1), encoding="utf-8")

bien = revisar(PAGINA.read_text(encoding="utf-8"), "index.html")
if DATOS["publicada"] and "--sellar" not in sys.argv:
    pedido = urllib.request.Request(DATOS["publicada"], headers={"User-Agent": "control-de-pagina", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(pedido, timeout=30) as r:
        bien = revisar(r.read().decode("utf-8"), DATOS["publicada"]) and bien
sys.exit(0 if bien else 1)
