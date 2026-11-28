# Sobe as ROMs da lista (retro_jogos.json) pro R2 em retro/<console>/<arquivo>, uma por uma (o app baixa so o jogo que for jogar).
# Pula o que ja esta la com o mesmo tamanho, entao pode rodar de novo se cair.
import json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
import boto3
from boto3.s3.transfer import TransferConfig

AQUI = os.path.dirname(os.path.abspath(__file__))
ROMS = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\PC\Downloads\GPBOXPC\gpbox\roms'
CRED = json.load(open(os.path.join(AQUI, '..', '..', 'jogos-nativos', '.r2')))
s3 = boto3.client('s3', endpoint_url='https://%s.r2.cloudflarestorage.com' % CRED['conta'], aws_access_key_id=CRED['chave'],
                  aws_secret_access_key=CRED['segredo'], region_name='auto')
CFG = TransferConfig(multipart_threshold=64 * 2**20, multipart_chunksize=64 * 2**20, max_concurrency=4)

lista = json.load(open(os.path.join(AQUI, 'retro_jogos.json'), encoding='utf-8'))
no_ar = {}
pag = s3.get_paginator('list_objects_v2')
for p in pag.paginate(Bucket=CRED['bucket'], Prefix='retro/'):
    for o in p.get('Contents', []): no_ar[o['Key']] = o['Size']

tarefas = []
for s, jogos in lista.items():
    for j in jogos:
        arqs = [j['arq']] + list(j.get('arquivos', []))   # .bin de um .cue
        if j.get('extra'):
            base = os.path.join(ROMS, s, j['extra'])
            arqs += [os.path.relpath(os.path.join(r, x), os.path.join(ROMS, s)) for r, _, xs in os.walk(base) for x in xs]
        for a in arqs:
            local = os.path.join(ROMS, s, a)
            chave = 'retro/%s/%s' % (s, a.replace('\\', '/'))
            if no_ar.get(chave) != os.path.getsize(local): tarefas.append((local, chave))

total = sum(os.path.getsize(l) for l, _ in tarefas)
print('a subir: %d arquivos, %.1f GB (ja no ar: %d)' % (len(tarefas), total / 2**30, len(no_ar)), flush=True)
feito = [0, 0]; trava = threading.Lock(); erros = []

def subir(t):
    local, chave = t
    try:
        s3.upload_file(local, CRED['bucket'], chave, Config=CFG)
        with trava:
            feito[0] += 1; feito[1] += os.path.getsize(local)
            if feito[0] % 200 == 0 or feito[0] == len(tarefas):
                print('%d/%d arquivos, %.1f/%.1f GB' % (feito[0], len(tarefas), feito[1] / 2**30, total / 2**30), flush=True)
    except Exception as e:
        with trava: erros.append((chave, str(e)))

with ThreadPoolExecutor(8) as ex: list(ex.map(subir, tarefas))
print('PRONTO' if not erros else 'ERROS: %d %s' % (len(erros), erros[:5]), flush=True)
