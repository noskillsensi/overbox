# Baixa a capa de cada jogo do retro.json no banco do RetroArch e grava pequena (320 px de altura, jpg) em capas/<id>.jpg.
# As originais tem uns 500 KB: numa tela com centenas de capas ficaria pesado. Pula as que ja existem.
import io, json, os, sys, threading, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(AQUI, 'capas'); os.makedirs(DEST, exist_ok=True)
cat = json.load(open(os.path.join(AQUI, 'retro.json'), encoding='utf-8'))
tarefas = [(g['id'], g.get('cs') or c['capas'], g['c']) for c in cat['consoles'] for g in c['jogos']
           if g.get('c') and not os.path.exists(os.path.join(DEST, g['id'] + '.jpg'))]
print('capas a baixar:', len(tarefas), flush=True)
feito = [0]; erros = []; trava = threading.Lock()

def uma(t):
    gid, sis, nome = t
    url = 'https://thumbnails.libretro.com/%s/Named_Boxarts/%s.png' % (urllib.parse.quote(sis), urllib.parse.quote(nome.replace('&', '_')))
    for tentativa in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
            im = Image.open(io.BytesIO(b)).convert('RGB')
            h = 320; w = max(1, round(im.width * h / im.height))
            im.resize((w, h), Image.LANCZOS).save(os.path.join(DEST, gid + '.jpg'), quality=82, optimize=True)
            break
        except Exception as e:
            if tentativa == 2:
                with trava: erros.append((gid, nome, str(e)))
    with trava:
        feito[0] += 1
        if feito[0] % 250 == 0: print(feito[0], '/', len(tarefas), flush=True)

with ThreadPoolExecutor(12) as ex: list(ex.map(uma, tarefas))
print('PRONTO, erros:', len(erros), erros[:5], flush=True)
