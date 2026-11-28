# Sobe pro R2 o que o Retrô do Overbox lê além das roms: capas (_capas), pacotes do emulador (_motores),
# vídeos da vitrine (_videos) e o catálogo (retro.json, gerado por finalizar.py). Pula o que já está lá com o mesmo tamanho.
import json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
import boto3

AQUI = os.path.dirname(os.path.abspath(__file__))
CRED = json.load(open(os.path.join(AQUI, '..', '..', 'jogos-nativos', '.r2')))
s3 = boto3.client('s3', endpoint_url='https://%s.r2.cloudflarestorage.com' % CRED['conta'], aws_access_key_id=CRED['chave'],
                  aws_secret_access_key=CRED['segredo'], region_name='auto')
no_ar = {}
for p in s3.get_paginator('list_objects_v2').paginate(Bucket=CRED['bucket'], Prefix='retro/_'):
    for o in p.get('Contents', []): no_ar[o['Key']] = o['Size']

tarefas = []
def pasta(local, prefixo, tipo, ext):
    for f in os.listdir(local):
        if f.endswith(ext) and not f.startswith('_'):
            a = os.path.join(local, f); k = prefixo + f
            if no_ar.get(k) != os.path.getsize(a): tarefas.append((a, k, tipo))
pasta(os.path.join(AQUI, 'capas'), 'retro/_capas/', 'image/jpeg', '.jpg')
pasta(os.path.join(AQUI, 'caixas'), 'retro/_caixas/', 'image/jpeg', '.jpg')   # capas originais (baixar_caixas.py)
pasta(os.path.join(AQUI, 'motores'), 'retro/_motores/', 'application/zip', '.zip')
pasta(os.path.join(AQUI, 'midia'), 'retro/_midia/', 'image/jpeg', '.jpg')
pasta(os.path.join(AQUI, 'midia'), 'retro/_midia/', 'image/webp', '.webp')
pasta(os.path.join(AQUI, 'videos', 'jogos'), 'retro/_vjogos/', 'video/mp4', '.mp4')
pasta(os.path.join(AQUI, 'videos', 'final'), 'retro/_videos/', 'video/mp4', '.mp4')
print('a subir:', len(tarefas), flush=True)
feito = [0]; trava = threading.Lock(); erros = []
def subir(t):
    a, k, tipo = t
    try:
        s3.upload_file(a, CRED['bucket'], k, ExtraArgs={'ContentType': tipo, 'CacheControl': 'public, max-age=86400'})
    except Exception as e:
        with trava: erros.append((k, str(e)))
    with trava:
        feito[0] += 1
        if feito[0] % 500 == 0: print(feito[0], flush=True)
with ThreadPoolExecutor(12) as ex: list(ex.map(subir, tarefas))
# catalogo por ultimo, sem cache (o app le de novo toda vez que abre)
s3.upload_file(os.path.join(AQUI, 'retro_publicar.json'), CRED['bucket'], 'retro/retro.json',
               ExtraArgs={'ContentType': 'application/json; charset=utf-8', 'CacheControl': 'no-cache'})
print('PRONTO' if not erros else 'ERROS %d %s' % (len(erros), erros[:3]), flush=True)
