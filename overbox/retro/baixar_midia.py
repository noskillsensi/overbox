# Baixa do banco do LaunchBox as imagens do painel de cada jogo (launchbox\casados.json):
#   ate 4 telas de gameplay -> midia/<id>_t<n>.jpg (ate 960 px de largura)
#   caixa 3D               -> midia/<id>_3d.webp (400 px de altura, fundo transparente)
# e grava midia.json {id: [quantas telas, tem caixa 3D]} pro finalizar.py por no catalogo. Pula o que ja existe.
import io, json, os, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(AQUI, 'midia'); os.makedirs(DEST, exist_ok=True)
LB = 'https://images.launchbox-app.com/'
casados = json.load(open(os.path.join(AQUI, 'launchbox', 'casados.json'), encoding='utf-8'))
tarefas = []
for gid, r in casados.items():
    for n, f in enumerate(r.get('telas', [])): tarefas.append((gid, 't%d' % n, f))
    if r.get('cx3d'): tarefas.append((gid, '3d', r['cx3d']))
    if r.get('logo'): tarefas.append((gid, 'logo', r['logo']))
feito = [0]; erros = []; trava = threading.Lock()

def um(t):
    gid, tipo, f = t
    saida = os.path.join(DEST, '%s_%s.%s' % (gid, tipo, 'webp' if tipo in ('3d', 'logo') else 'jpg'))
    if os.path.exists(saida): return
    for tent in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(LB + f, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
            im = Image.open(io.BytesIO(b))
            if tipo == 'logo':   # logo transparente: no maximo 600x220, sem esticar
                im = im.convert('RGBA'); im.thumbnail((600, 220), Image.LANCZOS)
                im.save(saida, 'WEBP', quality=88)
            elif tipo == '3d':
                im = im.convert('RGBA'); h = 400; w = max(1, round(im.width * h / im.height))
                im.resize((w, h), Image.LANCZOS).save(saida, 'WEBP', quality=86)
            else:
                im = im.convert('RGB')
                if im.width > 960: im = im.resize((960, round(im.height * 960 / im.width)), Image.LANCZOS)
                im.save(saida, quality=80, optimize=True)
            break
        except Exception as e:
            if tent == 2:
                with trava: erros.append((gid, tipo, str(e)[:60]))
    with trava:
        feito[0] += 1
        if feito[0] % 1000 == 0: print(feito[0], '/', len(tarefas), flush=True)

print('imagens:', len(tarefas), flush=True)
with ThreadPoolExecutor(16) as ex: list(ex.map(um, tarefas))
m = {}
for f in os.listdir(DEST):
    gid, resto = f.split('_', 1)
    e = m.setdefault(gid, [0, 0, 0])
    if resto.startswith('t'): e[0] += 1
    elif resto.startswith('3d'): e[1] = 1
    elif resto.startswith('logo'): e[2] = 1
json.dump(m, open(os.path.join(AQUI, 'midia.json'), 'w'))
print('PRONTO, jogos com midia:', len(m), '| erros:', len(erros), erros[:3], flush=True)
