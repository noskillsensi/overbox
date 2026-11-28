# Baixa e extrai um jogo do Overbox (manifest no ar) numa pasta de teste, igual ao Overbox faz (todos os pacotes por cima).
# Uso: py baixar_jogo_teste.py <id> <pasta destino>
import json, os, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
import boto3

sys.stdout.reconfigure(encoding="utf-8")
JN = r"C:\Users\PC\Overise\jogos-nativos"
C = json.load(open(os.path.join(JN, ".r2")))
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % C["conta"], aws_access_key_id=C["chave"],
                  aws_secret_access_key=C["segredo"], region_name="auto")
jid, dest = sys.argv[1], os.path.abspath(sys.argv[2])
man = json.loads(urllib.request.urlopen(urllib.request.Request(
    "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/%s/manifest.json?t=3" % jid, headers={"User-Agent": "Overbox"}), timeout=30).read())
zips = os.path.join(dest, "_zips"); os.makedirs(zips, exist_ok=True)


def um(p):
    z = os.path.join(zips, p["nome"])
    if not (os.path.isfile(z) and os.path.getsize(z) == p["bytes"]): s3.download_file(C["bucket"], jid + "/" + p["nome"], z)
    with zipfile.ZipFile(z) as f: f.extractall(dest)
    os.remove(z); print(p["nome"], "ok", flush=True)


with ThreadPoolExecutor(3) as ex: list(ex.map(um, man["packs"]))
os.rmdir(zips)
print("PRONTO %s v%d em %s" % (jid, man["versao"], dest))
