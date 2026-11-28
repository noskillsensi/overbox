# Põe um jogo montado aqui (montagem\<pasta>) como instalado no Overbox DESTE PC, sem baixar: liga os arquivos (hardlink)
# na pasta de jogos do Overbox, confere com o manifest do ar (quantidade e tamanho de cada pacote; os zips que existirem
# em pacotes\ são conferidos arquivo por arquivo, pelo CRC) e registra no estado.json.
# O Overbox tem que estar FECHADO (ele regrava o estado.json ao sair). Uso:
#   py -I instalar_local.py <id> <montagem> "<nome da pasta do jogo>" [pasta com zips]      (sem --gravar só confere)
import json, os, sys, urllib.request, zipfile, zlib

sys.stdout.reconfigure(encoding="utf-8")
gravar = "--gravar" in sys.argv; a = [x for x in sys.argv[1:] if x != "--gravar"]
jid, mont, nome = a[0], os.path.abspath(a[1]), a[2]
zips = a[3] if len(a) > 3 else None
EST = os.path.join(os.environ["LOCALAPPDATA"], "Overbox", "estado.json")
est = json.load(open(EST, encoding="utf-8-sig"))
dst = os.path.join(est["pasta"], nome)
man = json.loads(urllib.request.urlopen(urllib.request.Request(
    "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/%s/manifest.json?t=1" % jid, headers={"User-Agent": "Overbox"}), timeout=30).read())
arqs = {os.path.relpath(os.path.join(r, f), mont).replace("\\", "/"): os.path.join(r, f) for r, _, fs in os.walk(mont) for f in fs}
tot = sum(os.path.getsize(p) for p in arqs.values())
print("montagem: %d arquivos, %d bytes | manifest v%d: %d arquivos, %d bytes" % (
    len(arqs), tot, man["versao"], sum(p["arquivos"] for p in man["packs"]), man["instalado_bytes"]))
assert len(arqs) == sum(p["arquivos"] for p in man["packs"]) and tot == man["instalado_bytes"], "a montagem não bate com o manifest do ar"
assert os.path.isfile(os.path.join(mont, man["abrir"]))


def crc(p):
    c = 0
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): c = zlib.crc32(b, c)
    return c


for p in man["packs"]:
    z = os.path.join(zips, p["nome"]) if zips else None
    if not (z and os.path.exists(z)): continue
    ruins = [i.filename for i in zipfile.ZipFile(z).infolist() if not i.is_dir() and (i.filename not in arqs or crc(arqs[i.filename]) != i.CRC)]
    print("  %s: %s" % (p["nome"], "confere arquivo por arquivo" if not ruins else "DIFERENTE %s" % ruins[:5]))
    assert not ruins
if not gravar: raise SystemExit("conferido. Com --gravar instala em " + dst)
n = 0
for rel, src in arqs.items():
    d = os.path.join(dst, rel.replace("/", os.sep)); os.makedirs(os.path.dirname(d), exist_ok=True)
    if os.path.exists(d): os.remove(d)
    os.link(src, d); n += 1
est["jogos"][jid] = {"pasta": dst, "versao": man["versao"], "abrir": man["abrir"], "pacotes": {p["nome"]: p["sha256"] for p in man["packs"]},
                     "port_tag": "", "env": {}}
json.dump(est, open(EST, "w", encoding="utf-8-sig"), ensure_ascii=False)
print("instalado: %d arquivos em %s, v%d registrada no estado.json" % (n, dst, man["versao"]))
