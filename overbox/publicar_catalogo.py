# Publica o catalogo do Overbox no R2 (o app le de la toda vez que abre).
# Uso: python publicar_catalogo.py            (sobe overbox\catalogo.json)
# Antes de subir confere: campos obrigatorios, manifest de cada jogo no ar e tamanhos batendo com o manifest.
import json, os, sys, urllib.request
import boto3

AQUI = os.path.dirname(os.path.abspath(__file__))
CRED = json.load(open(os.path.join(AQUI, "..", "jogos-nativos", ".r2")))
OBRIG = ("id", "nome", "plataforma", "tipo", "origem", "abrir", "baixar_bytes", "instalado_bytes", "versao")

cat = json.load(open(os.path.join(AQUI, "catalogo.json"), encoding="utf-8"))
erros = []
for j in cat["jogos"]:
    falta = [k for k in OBRIG if not j.get(k)]
    if falta: erros.append("%s: faltam %s" % (j.get("id"), falta)); continue
    try:
        m = json.loads(urllib.request.urlopen(urllib.request.Request(j["origem"] + "manifest.json", headers={"User-Agent": "Overbox"}), timeout=30).read())
        if m["baixar_bytes"] != j["baixar_bytes"] or m.get("versao", 1) != j["versao"]:
            erros.append("%s: catalogo diz %s bytes v%s, manifest no ar diz %s bytes v%s" % (j["id"], j["baixar_bytes"], j["versao"], m["baixar_bytes"], m.get("versao", 1)))
    except Exception as e:
        erros.append("%s: manifest nao abriu (%s)" % (j["id"], e))
if erros:
    print("NAO publiquei:"); [print("  " + e) for e in erros]; sys.exit(1)

s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % CRED["conta"], aws_access_key_id=CRED["chave"],
                  aws_secret_access_key=CRED["segredo"], region_name="auto")
s3.upload_file(os.path.join(AQUI, "catalogo.json"), CRED["bucket"], "catalogo.json",
               ExtraArgs={"ContentType": "application/json; charset=utf-8", "CacheControl": "no-cache"})
print("catalogo publicado:", len(cat["jogos"]), "jogos")
