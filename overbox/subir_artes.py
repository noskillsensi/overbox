# Sobe as artes do Overbox pro R2 e põe no catalogo.json:
#   arte\banners\<id>_b1.jpg, _b2.jpg...  -> banners do topo (trocam sozinhos no app); o b1 vira também o "destaque"
#   arte\capas\<id>_capa.jpg              -> capa nova do cartão (só dos jogos que tiverem arquivo aqui)
# Uso: py subir_artes.py   e depois   py publicar_catalogo.py
# Como as artes são feitas (LaunchBox -> recorte -> capa com logo): arte\1_baixar_candidatas.py, 2_recortar_banners.py, 3_montar_capas.py
import glob, json, os, re, time
import boto3

AQUI = os.path.dirname(os.path.abspath(__file__))
CRED = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", ".r2")))
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % CRED["conta"], aws_access_key_id=CRED["chave"],
                  aws_secret_access_key=CRED["segredo"], region_name="auto")
BASE = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/"
CAT = os.path.join(AQUI, "catalogo.json")
v = int(time.time())


def subir(arq, chave):
    s3.upload_file(arq, CRED["bucket"], chave, ExtraArgs={"ContentType": "image/jpeg", "CacheControl": "public, max-age=86400"})
    return BASE + chave + "?v=%d" % v


banners = {}
for f in glob.glob(os.path.join(AQUI, "arte", "banners", "*_b*.jpg")):
    m = re.match(r"(.+)_b(\d+)\.jpg$", os.path.basename(f))
    if m: banners.setdefault(m.group(1), []).append((int(m.group(2)), f))
capas = {os.path.basename(f)[:-len("_capa.jpg")]: f for f in glob.glob(os.path.join(AQUI, "arte", "capas", "*_capa.jpg"))}

cat = json.load(open(CAT, encoding="utf-8"))
ids = {j["id"] for j in cat["jogos"]}
sobra = sorted((set(banners) | set(capas)) - ids)
if sobra: print("aviso: artes de jogos que não estão no catálogo (ignoradas):", sobra)
for j in cat["jogos"]:
    oid = j["id"]
    if oid in banners:
        urls = [subir(f, "_arte/%s_b%d.jpg" % (oid, n)) for n, f in sorted(banners[oid])]
        j["banners"] = urls
        j["destaque"] = urls[0]
    if oid in capas:
        j["capa"] = subir(capas[oid], "_arte/%s_capa.jpg" % oid)
    print("%-11s banners: %d%s" % (oid, len(j.get("banners", [])), "  capa nova" if oid in capas else ""))
json.dump(cat, open(CAT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("catalogo.json atualizado. Agora: py publicar_catalogo.py")
