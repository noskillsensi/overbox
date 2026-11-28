# Capas ORIGINAIS dos jogos retrô: só a caixa escaneada ("Box - Front" do LaunchBox) e, no fliperama, o panfleto original
# ("Advertisement Flyer - Front"). Nada de capa feita por fã ("Fanart - Box - Front") ou reconstruída.
# A caixa escolhida é da mesma região da ROM: (USA) -> caixa americana, (Japan) -> japonesa, (Brazil) -> brasileira (Tectoy)...
# Saída: caixas/<id>.jpg (até 600 px de altura) + caixas.json {id: [tipo, região, largura, altura]}. Pula o que já existe.
# Depois: finalizar.py marca os jogos ("x") e subir_extras.py sobe pra retro/_caixas/.
import io, json, os, re, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(AQUI, 'caixas'); os.makedirs(DEST, exist_ok=True)
CACHE = os.path.join(AQUI, 'caixas_cache'); os.makedirs(CACHE, exist_ok=True)   # 1 arquivo por imagem do LaunchBox (variantes dividem)
LB = 'https://images.launchbox-app.com/'
lb = json.load(open(os.path.join(AQUI, 'launchbox', 'lb.json'), encoding='utf-8'))
cas = json.load(open(os.path.join(AQUI, 'launchbox', 'casados.json'), encoding='utf-8'))
d = json.load(open(os.path.join(AQUI, 'retro.json'), encoding='utf-8'))
FLIPER = {'mame', 'fbneo', 'arcade', 'lightgun', 'atomiswave', 'naomi', 'model2', 'model3', 'triforce'}

EUA = ['North America', 'United States', 'Canada', 'World', '']
EUR = ['Europe', 'United Kingdom', 'Germany', 'France', 'Spain', 'Italy', 'Australia', 'The Netherlands', 'Sweden']
def regioes(arquivo):
    a = arquivo.lower()
    if re.search(r'\(brazil|\(br\)|tec ?toy', a): return ['Brazil'] + EUA + EUR + ['Japan']
    if re.search(r'\((usa|us|u)[,)]', a): return EUA + ['Brazil'] + EUR + ['Japan']
    if re.search(r'\((europe|uk|eu|e|germany|france|spain|italy|australia)[,)]', a): return EUR + EUA + ['Brazil', 'Japan']
    if re.search(r'\((japan|jp|j)[,)]', a): return ['Japan', 'World', ''] + EUA + EUR
    if re.search(r'\((world|w)[,)]', a): return ['World', ''] + EUA + EUR + ['Japan']
    return EUA + ['Brazil'] + EUR + ['Japan']   # tradução/hack sem região: caixa americana

def escolher(lista, ordem):
    if not lista: return None
    return sorted(lista, key=lambda x: ordem.index(x[1]) if x[1] in ordem else 99)[0]

tarefas = {}   # arquivo do LaunchBox -> [ids]
info = {}
for c in d['consoles']:
    for g in c['jogos']:
        r = cas.get(g['id'])
        if not r: continue
        im = lb['imgs'].get(r['lb'], {})
        ordem = regioes(g['a'])
        cx, pf = escolher(im.get('Box - Front'), ordem), escolher(im.get('Advertisement Flyer - Front'), ['', 'North America', 'Japan', 'World'] + EUR)
        esc = (pf and ('pf', pf)) or (cx and ('cx', cx)) if c['id'] in FLIPER else (cx and ('cx', cx))
        if not esc: continue
        tipo, (arq, reg) = esc
        tarefas.setdefault(arq, []).append(g['id'])
        info[g['id']] = [tipo, reg]
print('jogos com capa original:', len(info), '| imagens diferentes:', len(tarefas), flush=True)

feito = [0]; erros = []; trava = threading.Lock(); tam = {}
def um(item):
    arq, ids = item
    cache = os.path.join(CACHE, os.path.splitext(arq)[0] + '.jpg')
    if not os.path.exists(cache):
        for tent in range(3):
            try:
                b = urllib.request.urlopen(urllib.request.Request(LB + arq, headers={'User-Agent': 'Mozilla/5.0'}), timeout=90).read()
                im = Image.open(io.BytesIO(b))
                if im.mode in ('RGBA', 'LA', 'P'):   # cantos transparentes: fundo escuro do app
                    im = im.convert('RGBA'); fundo = Image.new('RGBA', im.size, (11, 12, 15, 255)); fundo.alpha_composite(im); im = fundo
                im = im.convert('RGB')
                im.thumbnail((800, 600), Image.LANCZOS)
                im.save(cache, quality=85, optimize=True, progressive=True)
                break
            except Exception as e:
                if tent == 2:
                    with trava: erros.append((arq, str(e)[:80]))
                    return
    try:
        w, h = Image.open(cache).size
    except Exception:
        return
    for gid in ids:
        saida = os.path.join(DEST, gid + '.jpg')
        if not os.path.exists(saida):
            with open(cache, 'rb') as fi, open(saida, 'wb') as fo: fo.write(fi.read())
        with trava: tam[gid] = (w, h)
    with trava:
        feito[0] += 1
        if feito[0] % 250 == 0: print(feito[0], '/', len(tarefas), flush=True)

with ThreadPoolExecutor(16) as ex: list(ex.map(um, tarefas.items()))
saida = {gid: info[gid] + list(tam[gid]) for gid in info if gid in tam}
json.dump(saida, open(os.path.join(AQUI, 'caixas.json'), 'w', encoding='utf-8'), ensure_ascii=False)
from collections import Counter
print('PRONTO | capas:', len(saida), '| caixas:', sum(1 for v in saida.values() if v[0] == 'cx'), '| panfletos:', sum(1 for v in saida.values() if v[0] == 'pf'),
      '| regiões:', Counter(v[1] for v in saida.values()).most_common(6), '| erros:', len(erros), erros[:3], flush=True)
