# Baixa os pacotes de um jogo do Overbox (manifest no R2) e extrai numa pasta, um por vez (baixa, confere o sha256,
# extrai e apaga o zip), pra gastar pouco disco. Uso: py -I baixar_pacotes.py <id> <pasta destino>
import hashlib, json, os, sys, urllib.request, zipfile

BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"
jid, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)


def abrir(url, ini=0):
    r = urllib.request.Request(url, headers={"User-Agent": "Overbox", "Range": "bytes=%d-" % ini})
    return urllib.request.urlopen(r, timeout=60)


m = json.load(abrir(BASE + jid + "/manifest.json"))
feitos = os.path.join(dst, "_feitos.txt")
ja = set(open(feitos).read().split()) if os.path.exists(feitos) else set()
for p in m["packs"]:
    if p["nome"] in ja: continue
    z = os.path.join(dst, p["nome"])
    for _ in range(30):
        tam = os.path.getsize(z) if os.path.exists(z) else 0
        if tam >= p["bytes"]: break
        try:
            with abrir(BASE + jid + "/" + p["nome"], tam) as r, open(z, "ab") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    f.write(b)
        except Exception as e:
            print("  de novo:", e, flush=True)
    h = hashlib.sha256()
    with open(z, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    assert h.hexdigest() == p["sha256"], "sha256 diferente: " + p["nome"]
    with zipfile.ZipFile(z) as zf: zf.extractall(dst)
    os.remove(z)
    open(feitos, "a").write(p["nome"] + "\n")
    print("ok", p["nome"], "%.0f MB" % (p["bytes"] / 2**20), flush=True)
print("PRONTO v%s" % m.get("versao"))
