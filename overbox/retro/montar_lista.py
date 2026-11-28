# Monta a lista de jogos retro (retro_jogos.json) a partir das pastas de ROMs do GPBOX e dos gamelist.xml delas.
# Uso: python montar_lista.py <pasta roms>
import json, os, re, sys, zipfile
import xml.etree.ElementTree as ET

ROMS = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\PC\Downloads\GPBOXPC\gpbox\roms'
SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'retro_jogos.json')
NAO_JOGO = re.compile(r'\.(xml|txt|cfg|ini|srm|nv|fs|hi|sav|state\d*|png|jpg|mp4|lst|dat|bios|bat)$', re.I)
FORA = {'windows', 'media', 'lutro'}

tot = sem = 0
saida = {}
for s in sorted(os.listdir(ROMS)):
    pasta = os.path.join(ROMS, s)
    if s in FORA or not os.path.isdir(pasta): continue
    meta = {}
    g = os.path.join(pasta, 'gamelist.xml')
    if os.path.exists(g):
        try:
            # alguns gamelist do GPBOX tem tags invalidas (<:anonymous>): tira antes de ler
            t = open(g, encoding='utf-8', errors='replace').read()
            t = re.sub(r'<:anonymous>.*?</:anonymous>', '', t, flags=re.S)
            for e in ET.fromstring(t).iter('game'):
                p = (e.findtext('path') or '').replace('\\', '/')
                if p.startswith('./'): p = p[2:]
                meta[p.lower()] = dict(nome=e.findtext('name'), desc=(e.findtext('desc') or '').strip(),
                                       ano=(e.findtext('releasedate') or '')[:4], genero=e.findtext('genre'),
                                       jogadores=e.findtext('players'))
        except Exception as ex:
            print('gamelist com erro', s, ex)
    jogos = []
    itens = sorted(os.listdir(pasta))
    arquivos = {os.path.splitext(f)[0].lower() for f in itens if os.path.isfile(os.path.join(pasta, f))}
    arquivos_zip = {os.path.splitext(f)[0].lower() for f in itens if f.lower().endswith('.zip')}
    citados = {}
    for f in itens:
        if f.lower().endswith('.cue'):
            for l in open(os.path.join(pasta, f), encoding='utf-8', errors='replace'):
                m = re.match(r'\s*FILE\s+"([^"]+)"', l)
                if m: citados.setdefault(f, []).append(m.group(1))
    usados = {x.lower() for l in citados.values() for x in l}
    for f in itens:
        if NAO_JOGO.search(f) or f.lower() in FORA: continue
        if f.lower() in usados: continue   # .bin de um .cue: vai junto do .cue
        if f.lower().endswith('.7z') and os.path.splitext(f)[0].lower() in arquivos_zip: continue   # convertido pra .zip (converter_7z.py)
        if os.path.isdir(os.path.join(pasta, f)) and s != 'lutro':
            continue   # pasta de suporte (samples, configs) ou disco de um arcade: vai junto do zip de mesmo nome (extra)
        m = meta.get(f.lower()) or (meta.get(os.path.splitext(f)[0].lower() + '.7z') if f.lower().endswith('.zip') else None)
        nome = (m or {}).get('nome') or f
        if nome.lower().startswith(('zzz(notgame)', '#', 'saves ')): continue   # bios, cartucho de teste, pasta de saves
        if not m: sem += 1
        caminho = os.path.join(pasta, f)
        if os.path.isfile(caminho):                       # rom vazia ou zip quebrado (vieram assim no GPBOX): fora
            if os.path.getsize(caminho) == 0: continue
            if f.lower().endswith('.zip'):
                try: zipfile.ZipFile(caminho).testzip()
                except Exception: continue
        tam = os.path.getsize(caminho) if os.path.isfile(caminho) else sum(os.path.getsize(os.path.join(r, x)) for r, _, xs in os.walk(caminho) for x in xs)
        j = dict(arq=f, bytes=tam, **(m or {'nome': None}))
        extra = os.path.join(pasta, os.path.splitext(f)[0])
        if os.path.isfile(caminho) and os.path.isdir(extra):            # ex.: kinst.zip + pasta kinst com o disco (chd)
            j['extra'] = os.path.basename(extra)
            j['bytes'] += sum(os.path.getsize(os.path.join(r, x)) for r, _, xs in os.walk(extra) for x in xs)
        if f in citados:
            j['arquivos'] = citados[f]
            j['bytes'] += sum(os.path.getsize(os.path.join(pasta, x)) for x in citados[f] if os.path.exists(os.path.join(pasta, x)))
        jogos.append(j)
    saida[s] = jogos
    tot += len(jogos)
    print('%-15s %5d jogos  %5d com nome  ex: %s' % (s, len(jogos), sum(1 for j in jogos if j['nome']), [j['nome'] or j['arq'] for j in jogos[:2]]))
print('TOTAL', tot, '| sem dados no gamelist:', sem)
json.dump(saida, open(SAIDA, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
