# Publica o manifest de um jogo NOVO do Overbox (que ainda não tem manifest no ar): confere que cada pacote está no R2
# com o tamanho certo e sobe pacotes\<id>_v1\manifest.json pra <id>/manifest.json. Depois: overbox\publicar_novos.py <id>.
# Versão nova de jogo que já existe = publicar_manifest.py.
# Uso: py -I publicar_manifest_novo.py <id>
import json, os, shutil, sys
import boto3

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(os.path.join(AQUI, ".r2")))
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % C["conta"], aws_access_key_id=C["chave"],
                  aws_secret_access_key=C["segredo"], region_name="auto")
jid = sys.argv[1]
try:
    s3.head_object(Bucket=C["bucket"], Key=jid + "/manifest.json")
    raise SystemExit("%s já tem manifest no ar: use publicar_manifest.py" % jid)
except s3.exceptions.ClientError:
    pass
pasta = os.path.join(AQUI, "pacotes", "%s_v1" % jid)
man = json.load(open(os.path.join(pasta, "manifest.json")))
assert man["versao"] == 1
for p in man["packs"]:
    tam = s3.head_object(Bucket=C["bucket"], Key=jid + "/" + p["nome"])["ContentLength"]
    assert tam == p["bytes"], "%s no R2 com %d bytes, manifest diz %d" % (p["nome"], tam, p["bytes"])
s3.upload_file(os.path.join(pasta, "manifest.json"), C["bucket"], jid + "/manifest.json",
               ExtraArgs={"ContentType": "application/json", "CacheControl": "no-cache"})
shutil.copy2(os.path.join(pasta, "manifest.json"), os.path.join(AQUI, "pacotes", "manifest_%s.json" % jid))
print("%s: manifest v1 no ar (%d pacotes conferidos, %.2f GB)" % (jid, len(man["packs"]), man["baixar_bytes"] / 2**30))
