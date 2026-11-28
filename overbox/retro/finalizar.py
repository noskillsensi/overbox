# Junta tudo no catalogo que o app le: tira a capa dos jogos cuja imagem nao baixou e poe os enderecos
# (roms, capas e pacotes do emulador). Uso: python finalizar.py teste   -> retro_teste.json (capas e emulador servidos local)
#                                          python finalizar.py           -> retro_publicar.json (tudo no R2)
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
R2 = 'https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/retro/'
teste = len(sys.argv) > 1 and sys.argv[1] == 'teste'
base = 'http://127.0.0.1:8760/' if teste else R2
d = json.load(open(os.path.join(AQUI, 'retro.json'), encoding='utf-8'))
m = json.load(open(os.path.join(AQUI, 'motores', 'motores.json')))
sem = 0
for c in d['consoles']:
    for g in c['jogos']:
        if g.get('c') and not os.path.exists(os.path.join(AQUI, 'capas', g['id'] + '.jpg')):
            g.pop('c'); g.pop('cs', None); sem += 1
mj = os.path.join(AQUI, 'midia.json')
md = json.load(open(mj)) if os.path.exists(mj) else {}
for c in d['consoles']:
    for g in c['jogos']:
        if g['id'] in md: g['m'] = md[g['id']]
# descricoes que vieram em ingles: troca pela traducao (traduzir.py)
tj = os.path.join(AQUI, 'traducoes.json')
tr = json.load(open(tj, encoding='utf-8')) if os.path.exists(tj) else {}
for c in d['consoles']:
    for g in c['jogos']:
        if g.get('d') in tr: g['d'] = tr[g['d']]
# capa original (caixa escaneada ou panfleto do fliperama, baixar_caixas.py): "cx" = tem caixas/<id>.jpg
# (NUNCA "x": no jogo, "x" e a lista de arquivos extras - .bin do .cue, disco do fliperama - e o app quebra se vier outra coisa)
cxj = os.path.join(AQUI, 'caixas.json')
cxs = json.load(open(cxj, encoding='utf-8')) if os.path.exists(cxj) else {}
for c in d['consoles']:
    for g in c['jogos']:
        if g['id'] in cxs and os.path.exists(os.path.join(AQUI, 'caixas', g['id'] + '.jpg')): g['cx'] = 1
vj = os.path.join(AQUI, 'videos', 'jogos')
com_v = {f[:-4] for f in os.listdir(vj) if f.endswith('.mp4')} if os.path.isdir(vj) else set()
for c in d['consoles']:
    for g in c['jogos']:
        if g['id'] in com_v: g['v'] = 1
# versoes do mesmo jogo (traduzida e original) dividem imagens e video: quem nao tem usa as do irmao
import re as _re
for c in d['consoles']:
    grupos = {}
    for g in c['jogos']: grupos.setdefault(_re.sub(r'[^a-z0-9]+', '', g['n'].lower()), []).append(g)
    for l in grupos.values():
        dm = max((g for g in l if g.get('m')), key=lambda g: sum(g['m']), default=None)
        dv = next((g for g in l if g.get('v')), None)
        dx = next((g for g in l if g.get('cx')), None)
        for g in l:
            if dm and g is not dm and (not g.get('m') or sum(g['m']) < sum(dm['m'])): g['m'] = dm['m']; g['mid'] = dm['id']
            if dv and not g.get('v'): g['v'] = 1; g['vid'] = dv['id']
            if dx and not g.get('cx'): g['cxid'] = dx['id']   # tradução sem caixa própria usa a caixa do jogo original
d['vjogos'] = base + ('videos/jogos/' if teste else '_vjogos/')
d['midia'] = base + ('midia/' if teste else '_midia/')
d['roms'] = R2
d['capas'] = base + ('capas/' if teste else '_capas/')
d['caixas'] = base + ('caixas/' if teste else '_caixas/')
d['videos'] = base + ('videos/final/' if teste else '_videos/')
vd = os.path.join(AQUI, 'videos', 'final')
d['com_video'] = sorted(f[:-4] for f in os.listdir(vd) if f.endswith('.mp4')) if os.path.isdir(vd) else []
d['videos_v'] = int(max([os.path.getmtime(os.path.join(vd, f)) for f in os.listdir(vd) if f.endswith('.mp4')] or [0]))
d['motores'] = {k: {'url': base + ('motores/' if teste else '_motores/') + v['arquivo'], 'bytes': v['bytes'], 'sha256': v['sha256']} for k, v in m.items()}
saida = os.path.join(AQUI, 'retro_teste.json' if teste else 'retro_publicar.json')
json.dump(d, open(saida, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(os.path.basename(saida), '| jogos sem capa:', sem, '| motores:', list(d['motores']))
