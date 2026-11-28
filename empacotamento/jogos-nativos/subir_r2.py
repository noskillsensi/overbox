# Sobe os pacotes de um jogo pro Cloudflare R2 (bucket overise-jogos). Pode rodar de novo: pula o que ja subiu.
# Uso: python subir_r2.py <pasta dos pacotes> <prefixo no bucket>      (credenciais no arquivo .r2 ao lado)
import os, sys, json, time
from concurrent.futures import ThreadPoolExecutor
import boto3
from boto3.s3.transfer import TransferConfig

AQUI = os.path.dirname(os.path.abspath(__file__))
cred = json.load(open(os.path.join(AQUI, ".r2")))
pasta, prefixo = sys.argv[1], sys.argv[2].strip("/")
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % cred["conta"],
                  aws_access_key_id=cred["chave"], aws_secret_access_key=cred["segredo"], region_name="auto")
BUCKET = cred["bucket"]
cfg = TransferConfig(multipart_threshold=64 << 20, multipart_chunksize=32 << 20, max_concurrency=4)

ja = {}
for pag in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefixo + "/"):
    for o in pag.get("Contents", []): ja[o["Key"]] = o["Size"]
nomes = sorted(f for f in os.listdir(pasta) if f.endswith(".zip"))
falta = [f for f in nomes if ja.get(prefixo + "/" + f) != os.path.getsize(os.path.join(pasta, f))]
total = sum(os.path.getsize(os.path.join(pasta, f)) for f in falta)
print("no bucket: %d | faltam: %d (%.2f GB)" % (len(nomes) - len(falta), len(falta), total / 2**30), flush=True)
t0, feito = time.time(), [0, 0]

def subir(f):
    p = os.path.join(pasta, f)
    tipo = {"ContentType": "application/zip"}
    for tentativa in range(5):
        try:
            s3.upload_file(p, BUCKET, prefixo + "/" + f, Config=cfg, ExtraArgs=tipo); break
        except Exception as e:
            if tentativa == 4: raise
            time.sleep(5)
    feito[0] += os.path.getsize(p); feito[1] += 1
    seg = time.time() - t0
    print("%s ok (%d/%d, %.2f GB, %.1f MB/s, %.0f min)" % (f, feito[1], len(falta), feito[0] / 2**30, feito[0] / 2**20 / seg, seg / 60), flush=True)

with ThreadPoolExecutor(3) as ex: list(ex.map(subir, falta))
# o manifest vai por ultimo: so aparece quando todos os pacotes ja estao la
s3.upload_file(os.path.join(pasta, "manifest.json"), BUCKET, prefixo + "/manifest.json", ExtraArgs={"ContentType": "application/json", "CacheControl": "no-cache"})
print("PRONTO: %d arquivos no bucket em %s/" % (len(nomes) + 1, prefixo), flush=True)
