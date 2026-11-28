# Artes do Mortal Kombat: Shaolin Monks e do Downhill Domination pro Overbox (candidatas do LaunchBox em arte_*\cand,
# baixadas por arte_shaolin_downhill_baixar.py). Banners 1600x900 com a arte inteira (as fotos de 1.64:1 perdem só uma
# faixa fina em cima e embaixo pra fechar 16:9); capa 600x750 da caixa americana sem a faixa do console.
# Saída: arte\banners\<id>_bN.jpg, arte\capas\<id>_capa.jpg e arte_*\folha_final.jpg pra conferir.
import os
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
ARTE = os.path.join(AQUI, "arte")
JOGOS = {
    "shaolin": ("arte_shaolin", ["fan_ps2_0.jpg", "fan_ps2_1.jpg", "tela_ps2_1.png", "tela_ps2_6.png"], "caixa_xbox_0.jpg", 0.118),
    "downhill": ("arte_downhill", ["fan_ps2_0.jpg", "tela_ps2_1.png", "tela_ps2_2.png", "tela_ps2_0.png"], "caixa_ps2_2.png", 0.095),
}


def ate_16_9(im):
    w, h = im.size; alvo = w * 9 / 16
    if h > alvo: c = (h - alvo) / 2; im = im.crop((0, int(c), w, int(c + alvo)))
    elif w > h * 16 / 9: c = (w - h * 16 / 9) / 2; im = im.crop((int(c), 0, int(c + h * 16 / 9), h))
    return im


for jid, (pasta, bans, caixa, topo_frac) in JOGOS.items():
    C = os.path.join(AQUI, pasta, "cand"); feitos = []
    for i, f in enumerate(bans, 1):
        im = ate_16_9(Image.open(os.path.join(C, f)).convert("RGB"))
        dst = os.path.join(ARTE, "banners", "%s_b%d.jpg" % (jid, i)); im.resize((1600, 900), Image.LANCZOS).save(dst, quality=90); feitos.append(dst)
    cx = Image.open(os.path.join(C, caixa)).convert("RGB"); W, H = cx.size
    topo = int(H * topo_frac); alt = H - topo; larg = int(alt * 4 / 5)
    if larg > W: larg = W; alt = int(W * 5 / 4)
    esq = (W - larg) // 2
    capa = cx.crop((esq, topo, esq + larg, topo + alt)).resize((600, 750), Image.LANCZOS)
    dst = os.path.join(ARTE, "capas", jid + "_capa.jpg"); capa.save(dst, quality=90)
    folha = Image.new("RGB", (2 * 640 + 300 + 30, 2 * 360 + 20), "white")
    for k, f in enumerate(feitos): folha.paste(Image.open(f).resize((640, 360)), ((k % 2) * 650, (k // 2) * 370))
    folha.paste(capa.resize((300, 375)), (1310, 0))
    folha.save(os.path.join(AQUI, pasta, "folha_final.jpg"), quality=85)
    print(jid, "ok")
