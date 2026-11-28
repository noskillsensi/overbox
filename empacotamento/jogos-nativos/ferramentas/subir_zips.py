# Uso: py subir_zips.py <pasta> <prefixo>. Sobe só os .zip pro R2 (sem o manifest: nenhum Overbox vê até o manifest subir).
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import boto3
from boto3.s3.transfer import TransferConfig

sys.stdout.reconfigure(encoding="utf-8")
JN = r"C:\Users\PC\Overise\jogos-nativos"
C = json.load(open(os.path.join(JN, ".r2")))
pasta, PRE = sys.argv[1], sys.argv[2] + "/"
s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % C["conta"], aws_access_key_id=C["chave"],
                  aws_secret_access_key=C["segredo"], region_name="auto")
cfg = TransferConfig(multipart_threshold=64 << 20, multipart_chunksize=32 << 20, max_concurrency=4)
ja = {}
for pag in s3.get_paginator("list_objects_v2").paginate(Bucket=C["bucket"], Prefix=PRE):
    for o in pag.get("Contents", []): ja[o["Key"]] = o["Size"]
nomes = sorted(f for f in os.listdir(pasta) if f.endswith(".zip"))
falta = [f for f in nomes if ja.get(PRE + f) != os.path.getsize(os.path.join(pasta, f))]
print("já no bucket: %d | faltam %d (%.2f GB)" % (len(nomes) - len(falta), len(falta), sum(os.path.getsize(os.path.join(pasta, f)) for f in falta) / 2**30), flush=True)
t0, feito = time.time(), [0]


def subir(f):
    for t in range(5):
        try:
            s3.upload_file(os.path.join(pasta, f), C["bucket"], PRE + f, Config=cfg, ExtraArgs={"ContentType": "application/zip"})
            break
        except Exception:
            if t == 4: raise
            time.sleep(5)
    feito[0] += 1
    print("%s ok (%d/%d, %.0f min)" % (f, feito[0], len(falta), (time.time() - t0) / 60), flush=True)


with ThreadPoolExecutor(3) as ex: list(ex.map(subir, falta))
print("PRONTO: zips no R2, manifest NÃO subiu", flush=True)
