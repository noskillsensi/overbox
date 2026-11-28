# Baixa do LaunchBox as candidatas de arte do Shaolin Monks (fichas 8779 Xbox e 5388 PS2) e do Downhill Domination (21114)
# para overbox\arte_shaolin\cand e overbox\arte_downhill\cand, e monta uma folha de contato de cada.
import json, os, urllib.request
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
lb = json.load(open(os.path.join(AQUI, "retro", "launchbox", "lb.json"), encoding="utf-8"))
JOGOS = {"arte_shaolin": [("xbox", "8779"), ("ps2", "5388")], "arte_downhill": [("ps2", "21114")]}
TIPOS = {"Fanart - Background": "fan", "Box - Front": "caixa", "Screenshot - Gameplay": "tela", "Advertisement Flyer - Front": "flyer", "Clear Logo": "logo"}
for pasta, fichas in JOGOS.items():
    d = os.path.join(AQUI, pasta, "cand"); os.makedirs(d, exist_ok=True); arqs = []
    for plat, i in fichas:
        for tipo, pre in TIPOS.items():
            for n, (f, reg) in enumerate(lb["imgs"].get(i, {}).get(tipo, [])):
                p = os.path.join(d, "%s_%s_%d%s" % (pre, plat, n, os.path.splitext(f)[1]))
                if not os.path.exists(p):
                    try: open(p, "wb").write(urllib.request.urlopen(urllib.request.Request("https://images.launchbox-app.com/" + f, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
                    except Exception as e: print("falhou", f, e); continue
                arqs.append(p)
    folha = Image.new("RGB", (4 * 420, ((len(arqs) + 3) // 4) * 300), "white")
    for k, p in enumerate(sorted(arqs)):
        im = Image.open(p).convert("RGB"); print(os.path.basename(p), im.size)
        im.thumbnail((410, 260)); folha.paste(im, ((k % 4) * 420, (k // 4) * 300))
    folha.save(os.path.join(AQUI, pasta, "folha_cand.jpg"), quality=80)
