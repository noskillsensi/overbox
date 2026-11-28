# Publica só jogos NOVOS no catálogo do Overbox, sem levar o resto das mudanças locais que ainda não foram aprovadas:
# baixa o catálogo que está no ar, sobe as artes dos jogos pedidos (arte\banners\<id>_bN.jpg e arte\capas\<id>_capa.jpg),
# põe esses jogos no topo (vindos do catalogo.json local, sem os campos de SEGURAR) e publica.
# Uso: py publicar_novos.py <id> [<id>...]      (confere o manifest de cada jogo no ar antes de publicar)
import glob, json, os, re, sys, time, urllib.request
import boto3

AQUI = os.path.dirname(os.path.abspath(__file__))
CRED = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", ".r2")))
BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"
SEGURAR = ()   # campos do local que não podem ir pro ar (o "controles" saiu daqui: as telas v7 com o Como jogar estão no ar desde 30/10/2026)
ids = sys.argv[1:]
if not ids: raise SystemExit("uso: py publicar_novos.py <id> [<id>...]")
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % CRED["conta"], aws_access_key_id=CRED["chave"],
                  aws_secret_access_key=CRED["segredo"], region_name="auto")

def baixar(url):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Overbox"}), timeout=30).read())

vivo = baixar(BASE + "catalogo.json?t=%d" % time.time())
local = {j["id"]: j for j in json.load(open(os.path.join(AQUI, "catalogo.json"), encoding="utf-8"))["jogos"]}
v = int(time.time())
novos = []
for oid in ids:
    j = dict(local[oid])
    for k in SEGURAR: j.pop(k, None)
    m = baixar(j["origem"] + "manifest.json")
    if m["baixar_bytes"] != j["baixar_bytes"] or m.get("versao", 1) != j["versao"] or m.get("abrir") != j["abrir"]:
        raise SystemExit("%s: catálogo e manifest não batem (%s)" % (oid, {k: m.get(k) for k in ("baixar_bytes", "versao", "abrir")}))
    bans = sorted(glob.glob(os.path.join(AQUI, "arte", "banners", oid + "_b*.jpg")), key=lambda f: int(re.search(r"_b(\d+)\.jpg$", f).group(1)))
    urls = []
    for f in bans:
        chave = "_arte/" + os.path.basename(f)
        s3.upload_file(f, CRED["bucket"], chave, ExtraArgs={"ContentType": "image/jpeg", "CacheControl": "public, max-age=86400"})
        urls.append(BASE + chave + "?v=%d" % v)
    if urls: j["banners"] = urls; j["destaque"] = urls[0]
    capa = os.path.join(AQUI, "arte", "capas", oid + "_capa.jpg")
    if os.path.exists(capa):
        s3.upload_file(capa, CRED["bucket"], "_arte/%s_capa.jpg" % oid, ExtraArgs={"ContentType": "image/jpeg", "CacheControl": "public, max-age=86400"})
        j["capa"] = BASE + "_arte/%s_capa.jpg?v=%d" % (oid, v)
    local[oid].update({k: j[k] for k in ("banners", "destaque", "capa") if k in j})   # o local fica com as mesmas URLs
    novos.append(j)
    print("%-8s manifest ok (%.2f GB), %d banners, capa %s" % (oid, m["baixar_bytes"] / 2**30, len(urls), "ok" if os.path.exists(capa) else "-"))

cat = dict(vivo)
cat["jogos"] = novos + [j for j in vivo["jogos"] if j["id"] not in ids]
arq = os.path.join(AQUI, "catalogo_no_ar.json")
json.dump(cat, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
s3.upload_file(arq, CRED["bucket"], "catalogo.json", ExtraArgs={"ContentType": "application/json; charset=utf-8", "CacheControl": "no-cache"})
loc = json.load(open(os.path.join(AQUI, "catalogo.json"), encoding="utf-8"))
loc["jogos"] = [local[j["id"]] for j in loc["jogos"]]
json.dump(loc, open(os.path.join(AQUI, "catalogo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("catálogo publicado: %d jogos (%s no topo)" % (len(cat["jogos"]), ", ".join(ids)))
