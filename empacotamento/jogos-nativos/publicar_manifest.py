# Publica o manifest de uma versão nova de um jogo do Overbox (depois do trocar_no_pacote.py + subir os zips):
# confere que é a versão seguinte à do ar e que cada pacote está no R2 com o tamanho certo, guarda o manifest do ar em
# pacotes\manifest_<id>_v<N>.json (voltar = subir ele de volta) e sobe o novo. O catálogo vem depois (publicar_catalogo.py
# confere versao/baixar_bytes com o manifest do ar).
# Uso: py publicar_manifest.py <id> [pasta com o manifest.json; padrão pacotes\<id>_v<N>]
import json, os, shutil, sys, urllib.request
import boto3

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(os.path.join(AQUI, ".r2")))
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % C["conta"], aws_access_key_id=C["chave"],
                  aws_secret_access_key=C["segredo"], region_name="auto")
jid = sys.argv[1]
ar = json.loads(urllib.request.urlopen(urllib.request.Request(
    "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/%s/manifest.json?t=%d" % (jid, os.getpid()), headers={"User-Agent": "Overbox"}), timeout=30).read())
pasta = sys.argv[2] if len(sys.argv) > 2 else os.path.join(AQUI, "pacotes", "%s_v%d" % (jid, ar["versao"] + 1))
man = json.load(open(os.path.join(pasta, "manifest.json")))
assert man["versao"] == ar["versao"] + 1, "manifest novo é v%d, o do ar é v%d" % (man["versao"], ar["versao"])
for p in man["packs"]:
    tam = s3.head_object(Bucket=C["bucket"], Key=jid + "/" + p["nome"])["ContentLength"]
    assert tam == p["bytes"], "%s no R2 com %d bytes, manifest diz %d" % (p["nome"], tam, p["bytes"])
volta = os.path.join(AQUI, "pacotes", "manifest_%s_v%d.json" % (jid, ar["versao"]))
json.dump(ar, open(volta, "w"), indent=1)
s3.upload_file(os.path.join(pasta, "manifest.json"), C["bucket"], jid + "/manifest.json",
               ExtraArgs={"ContentType": "application/json", "CacheControl": "no-cache"})
shutil.copy2(os.path.join(pasta, "manifest.json"), os.path.join(AQUI, "pacotes", "manifest_%s.json" % jid))
print("%s: manifest v%d -> v%d no ar (%d pacotes conferidos) | voltar = %s" % (jid, ar["versao"], man["versao"], len(man["packs"]), volta))
