# Monta o catalogo retro (retro.json) que o Overbox le: consoles, motor de cada um e jogos com capa, descricao e dependencias.
# Entrada: retro_jogos.json (montar_lista.py) + listas de capas do banco do RetroArch (thumbnails.libretro.com)
#          + dat do FBNeo (quais jogos de arcade dependem de outro zip, o "pai" ou a bios).
# Uso: python montar_catalogo.py
import hashlib, html, json, os, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

AQUI = os.path.dirname(os.path.abspath(__file__))
ROMS = r'C:\Users\PC\Downloads\GPBOXPC\gpbox\roms'
IDX = os.path.join(AQUI, 'indices'); os.makedirs(IDX, exist_ok=True)

# id: (nome, grupo, pasta de capas no libretro, motor, core/exe, ordem)
RA = 'retroarch'
CONSOLES = {
    'snes':        ('Super Nintendo', 'Nintendo', 'Nintendo - Super Nintendo Entertainment System', RA, 'snes9x', 1),
    'megadrive':   ('Mega Drive', 'Sega', 'Sega - Mega Drive - Genesis', RA, 'genesis_plus_gx', 2),
    'n64':         ('Nintendo 64', 'Nintendo', 'Nintendo - Nintendo 64', RA, 'mupen64plus_next', 3),
    'psx':         ('PlayStation', 'Sony', 'Sony - PlayStation', RA, 'swanstation', 4),
    'ps2':         ('PlayStation 2', 'Sony', 'Sony - PlayStation 2', RA, 'pcsx2', 4.5),
    'nes':         ('NES', 'Nintendo', 'Nintendo - Nintendo Entertainment System', RA, 'fceumm', 5),
    'mame':        ('Arcade', 'Arcade', 'MAME', RA, 'mame2003_plus', 6),
    'gba':         ('Game Boy Advance', 'Nintendo', 'Nintendo - Game Boy Advance', RA, 'mgba', 7),
    'gbc':         ('Game Boy Color', 'Nintendo', 'Nintendo - Game Boy Color', RA, 'gambatte', 8),
    'gb':          ('Game Boy', 'Nintendo', 'Nintendo - Game Boy', RA, 'gambatte', 9),
    'mastersystem':('Master System', 'Sega', 'Sega - Master System - Mark III', RA, 'genesis_plus_gx', 10),
    'neogeo':      ('Neo Geo', 'Arcade', 'SNK - Neo Geo', RA, 'fbneo', 11),
    'dreamcast':   ('Dreamcast', 'Sega', 'Sega - Dreamcast', RA, 'flycast', 12),
    'nds':         ('Nintendo DS', 'Nintendo', 'Nintendo - Nintendo DS', RA, 'desmume', 13),
    'gamegear':    ('Game Gear', 'Sega', 'Sega - Game Gear', RA, 'genesis_plus_gx', 14),
    'segacd':      ('Mega CD', 'Sega', 'Sega - Mega-CD - Sega CD', RA, 'genesis_plus_gx', 15),
    'sega32x':     ('32X', 'Sega', 'Sega - 32X', RA, 'picodrive', 16),
    'fbneo':       ('Arcade Capcom e cia.', 'Arcade', 'FBNeo - Arcade Games', RA, 'fbneo', 17),
    'arcade':      ('Arcade clássico', 'Arcade', 'FBNeo - Arcade Games', RA, 'fbneo', 18),
    'neogeocd':    ('Neo Geo CD', 'Arcade', 'SNK - Neo Geo CD', RA, 'neocd', 19),
    'pcengine':    ('PC Engine', 'Outros', 'NEC - PC Engine - TurboGrafx 16', RA, 'mednafen_pce', 20),
    'pcenginecd':  ('PC Engine CD', 'Outros', 'NEC - PC Engine CD - TurboGrafx-CD', RA, 'mednafen_pce', 21),
    'supergrafx':  ('SuperGrafx', 'Outros', 'NEC - PC Engine SuperGrafx', RA, 'mednafen_supergrafx', 22),
    '3ds':         ('Nintendo 3DS', 'Nintendo', 'Nintendo - Nintendo 3DS', RA, 'citra', 23),
    '3do':         ('3DO', 'Outros', 'The 3DO Company - 3DO', RA, 'opera', 24),
    'atari2600':   ('Atari 2600', 'Atari', 'Atari - 2600', RA, 'stella', 25),
    'atari5200':   ('Atari 5200', 'Atari', 'Atari - 5200', RA, 'a5200', 26),
    'atari7800':   ('Atari 7800', 'Atari', 'Atari - 7800', RA, 'prosystem', 27),
    'jaguar':      ('Atari Jaguar', 'Atari', 'Atari - Jaguar', RA, 'virtualjaguar', 28),
    'lynx':        ('Atari Lynx', 'Atari', 'Atari - Lynx', RA, 'mednafen_lynx', 29),
    'sg1000':      ('SG-1000', 'Sega', 'Sega - SG-1000', RA, 'gearsystem', 30),
    'ngpc':        ('Neo Geo Pocket Color', 'Arcade', 'SNK - Neo Geo Pocket Color', RA, 'mednafen_ngp', 31),
    'wswanc':      ('WonderSwan Color', 'Outros', 'Bandai - WonderSwan Color', RA, 'mednafen_wswan', 32),
    'virtualboy':  ('Virtual Boy', 'Nintendo', 'Nintendo - Virtual Boy', RA, 'mednafen_vb', 33),
    'sufami':      ('Sufami Turbo', 'Nintendo', 'Nintendo - Sufami Turbo', RA, 'snes9x', 34),
    'msx2':        ('MSX2', 'Outros', 'Microsoft - MSX2', RA, 'bluemsx', 35),
    'colecovision':('ColecoVision', 'Outros', 'Coleco - ColecoVision', RA, 'gearcoleco', 36),
    'vectrex':     ('Vectrex', 'Outros', 'GCE - Vectrex', RA, 'vecx', 37),
    'lightgun':    ('Arcade de pistola', 'Arcade', 'MAME', RA, 'mame2003_plus', 38),
    'atomiswave':  ('Atomiswave', 'Arcade', 'Sammy Corporation - Atomiswave', RA, 'flycast', 39),
    'naomi':       ('Naomi', 'Arcade', 'Sega - Naomi', RA, 'flycast', 40),
    'model2':      ('Sega Model 2', 'Arcade', 'Sega - Model 2', 'm2emulator', 'emulator_multicpu.exe', 41),
    'model3':      ('Sega Model 3', 'Arcade', 'Sega - Model 3', 'supermodel', 'supermodel.exe', 42),
    'triforce':    ('Triforce', 'Arcade', 'Triforce', 'dolphin-triforce', 'Dolphin.exe', 43),
}
BR = {'snesbr': 'snes', 'megadrivebr': 'megadrive', 'n64br': 'n64', 'mastersystembr': 'mastersystem'}
ARCADE = {'mame', 'fbneo', 'arcade', 'neogeo', 'lightgun'}
RESERVA_MAME = {'neogeo', 'fbneo', 'arcade', 'atomiswave', 'naomi', 'model2', 'model3', 'triforce', 'lightgun', 'mame'}
PT_NOME = re.compile(r'[\[(](BR|T-BR|PT-BR|Brazil|Traduzido|PT)[\])]|\bPT-?BR\b', re.I)


def baixar(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()


def indice(sis):
    # lista de capas de um console no banco do RetroArch (guardada em indices/)
    arq = os.path.join(IDX, re.sub(r'[^\w-]+', '_', sis) + '.txt')
    if not os.path.exists(arq):
        try:
            h = baixar('https://thumbnails.libretro.com/' + urllib.parse.quote(sis) + '/Named_Boxarts/').decode('utf-8', 'replace')
            nomes = [html.unescape(urllib.parse.unquote(m))[:-4] for m in re.findall(r'href="([^"?/][^"]*\.png)"', h)]
        except Exception as e:
            print('  sem lista de capas para', sis, e); nomes = []
        open(arq, 'w', encoding='utf-8').write('\n'.join(nomes))
    return [l for l in open(arq, encoding='utf-8').read().split('\n') if l]


def norm(s):
    s = s.lower().replace('&', ' and ').replace('_', ' ')
    s = re.sub(r'\([^)]*\)|\[[^\]]*\]', ' ', s)
    s = re.sub(r'^(the|a)\s+', '', s.strip())
    s = re.sub(r',\s*(the|a)\b', ' ', s)
    s = re.sub(r'\bii\b', '2', s); s = re.sub(r'\biii\b', '3', s); s = re.sub(r'\biv\b', '4', s)
    return re.sub(r'[^a-z0-9]+', '', s)


REGIAO = ['(USA)', '(World)', '(USA, Europe)', '(Brazil)', '(Europe)', '(Japan, USA)', '(Japan)']
def melhor(lista):
    lista = [n for n in lista if not re.search(r'\((Beta|Proto|Sample|Demo|Kiosk|Pirate|Unl)', n)] or lista
    return sorted(lista, key=lambda n: (next((i for i, r in enumerate(REGIAO) if r in n), 99), len(n)))[0]


def resumo(t, limite=420):
    # descricao curta pra ficha: corta no fim de uma frase; se a primeira frase ja for longa, na ultima palavra com "..."
    t = re.sub(r'\s+', ' ', t).strip()
    if len(t) <= limite: return t
    corte = t[:limite]
    p = max(corte.rfind('. '), corte.rfind('! '), corte.rfind('? '))
    if p > 120: return corte[:p + 1]
    return corte[:corte.rfind(' ')].rstrip(',;:') + '...'


def deps_arcade():
    # zip -> zips de que ele depende (romof: pai e bios), pela dat XML do FBNeo/FBA
    dep = {}
    for dat in [os.path.join(ROMS, 'mame', 'clrmamepro', 'FB Alpha v0.2.97.43 (ClrMame Pro XML).dat')]:
        try:
            for g in ET.parse(dat).getroot().iter('game'):
                r = g.get('romof') or g.get('cloneof')
                if r: dep[g.get('name')] = r
        except Exception as e:
            print('dat com erro', e)
    return dep


PS2_INFO = {
    'God of War II': dict(ano=2007, g='Ação', d='Kratos, agora deus da guerra, é traído por Zeus e parte atrás das Irmãs do Destino pra mudar o próprio passado. Com legendas em português.'),
    'God of War': dict(ano=2005, g='Ação', d='Kratos, o fantasma de Esparta, enfrenta os deuses do Olimpo pra se livrar dos pesadelos do passado. Versão com dublagem em português feita por inteligência artificial.'),
    'Medal of Honor - Vanguard': dict(ano=2007, g='Tiro', d='O cabo Frank Keegan salta de paraquedas atrás das linhas inimigas na Segunda Guerra Mundial, da Sicília à Alemanha.'),
    'Agent Hugo - Hula Holiday': dict(ano=2008, g='Plataforma', d='O agente Hugo tira férias numa ilha tropical e acaba numa nova missão cheia de aventura.'),
}


def main():
    lista = json.load(open(os.path.join(AQUI, 'retro_jogos.json'), encoding='utf-8'))
    dep = deps_arcade()
    saida = {'versao': 1, 'consoles': []}
    sem_capa = {}
    mame_n = {}
    for sis_r in ('MAME', 'FBNeo - Arcade Games'):
        for n in indice(sis_r):
            mame_n.setdefault(norm(n), []).append((sis_r, n))
            if ' _ ' in n: mame_n.setdefault(norm(n.split(' _ ')[0]), []).append((sis_r, n))
    for cid, (nome, grupo, sis, motor, core, ordem) in sorted(CONSOLES.items(), key=lambda c: c[1][5]):
        pastas = [cid] + [b for b, base in BR.items() if base == cid]
        idx = indice(sis)
        exato = {n.lower(): n for n in idx}
        porn = {}
        for n in idx:
            porn.setdefault(norm(n), []).append(n)
            if ' _ ' in n: porn.setdefault(norm(n.split(' _ ')[0]), []).append(n)   # nome com titulo japones depois do _
        jogos = []
        for pasta in pastas:
            existentes = {j['arq'].lower() for j in lista.get(pasta, [])}
            for j in lista.get(pasta, []):
                stem = os.path.splitext(j['arq'])[0]
                g_cs = None
                capa = exato.get(stem.lower())
                if not capa:
                    for cand in (stem, j.get('nome') or '', (j.get('nome') or '').replace(' : ', ' - ')):
                        c = porn.get(norm(cand))
                        if c: capa = melhor(c); break
                if not capa and cid in RESERVA_MAME:
                    for cand in (j.get('nome') or '', (j.get('nome') or '').replace(' : ', ' - '), stem):
                        c = mame_n.get(norm(cand))
                        if c:
                            g_cs, capa = c[0][0], melhor([x[1] for x in c if x[0] == c[0][0]]); break
                pt = pasta in BR or bool(PT_NOME.search(j['arq']))
                g = {'id': hashlib.sha1(('%s/%s' % (pasta, j['arq'])).encode()).hexdigest()[:12],
                     'n': (j.get('nome') or stem).replace(' : ', ': ').strip(), 'p': pasta, 'a': j['arq'], 'b': j['bytes']}
                if j.get('ano') and j['ano'].isdigit(): g['ano'] = int(j['ano'])
                if j.get('genero'): g['g'] = j['genero']
                if j.get('desc'): g['d'] = resumo(j['desc'])
                for k, v in PS2_INFO.items():
                    if pasta == 'ps2' and g['n'].startswith(k): g.update({kk: vv for kk, vv in v.items() if kk not in g})
                if pt: g['pt'] = 1
                if capa: g['c'] = capa
                if capa and g_cs: g['cs'] = g_cs
                else: sem_capa.setdefault(cid, []).append(g['n'])
                # arquivos que vao junto: pasta de mesmo nome (disco de arcade) e zips de que o arcade depende
                extra = list(j.get('arquivos', []))
                if j.get('extra'):
                    base = os.path.join(ROMS, pasta, j['extra'])
                    extra += [os.path.relpath(os.path.join(r, x), os.path.join(ROMS, pasta)).replace('\\', '/') for r, _, xs in os.walk(base) for x in xs]
                if pasta in ARCADE:
                    z = stem; vistos = set()
                    while z in dep and dep[z] not in vistos:
                        z = dep[z]; vistos.add(z)
                        if (z + '.zip').lower() in existentes: extra.append(z + '.zip')
                    if pasta == 'neogeo' and stem != 'neogeo': extra.append('neogeo.zip')
                if extra: g['x'] = sorted(set(extra))
                jogos.append(g)
        jogos.sort(key=lambda g: g['n'].lower())
        c = {'id': cid, 'nome': nome, 'grupo': grupo, 'capas': sis, 'motor': motor, 'core': core, 'jogos': jogos}
        saida['consoles'].append(c)
        print('%-13s %5d jogos  %5d com capa  %4d em portugues' % (cid, len(jogos), sum(1 for g in jogos if 'c' in g), sum(1 for g in jogos if g.get('pt'))))
    tot = sum(len(c['jogos']) for c in saida['consoles'])
    cap = sum(1 for c in saida['consoles'] for g in c['jogos'] if 'c' in g)
    print('TOTAL %d jogos, %d com capa (%.0f%%), %d em portugues' % (tot, cap, 100 * cap / tot, sum(1 for c in saida['consoles'] for g in c['jogos'] if g.get('pt'))))
    json.dump(saida, open(os.path.join(AQUI, 'retro.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(sem_capa, open(os.path.join(AQUI, 'sem_capa.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('retro.json: %.1f MB' % (os.path.getsize(os.path.join(AQUI, 'retro.json')) / 2**20))


if __name__ == '__main__':
    main()
