# Grava o video do painel dos jogos mais famosos (um por jogo), na area de trabalho invisivel.
# Saida: videos/jogos/<id do jogo>.mp4. Pula o que ja existe, entao pode parar e rodar de novo.
# Uso: python gravar_jogos.py [quantos]
import os, re, sys, time
import gravar as G

SAIDA = os.path.join(G.AQUI, 'jogos'); os.makedirs(SAIDA, exist_ok=True)
FAMOSOS = re.compile(r'mario|zelda|sonic|donkey kong|metroid|street fighter|mortal kombat|mega ?man|castlevania|final fantasy|chrono|top gear|'
                     r'contra|kirby|pok[eé]mon|crash|spyro|tekken|resident evil|metal slug|king of fighters|samurai shodown|streets of rage|golden ?axe|'
                     r'alex kidd|aladdin|lion king|goldeneye|star ?fox|f-zero|tetris|pac-man|final fight|ninja turtles|tmnt|bomberman|earthworm|'
                     r'ecco|phantasy star|shinobi|altered beast|wonder boy|double dragon|ninja gaiden|duck ?tales|punch-out|fifa|winning eleven|'
                     r'international superstar|fatal fury|art of fighting|garou|galaga|out ?run|daytona|virtua|crazy taxi|x-men|batman|spider-man|'
                     r'simpsons|dragon ball|yoshi|wario|banjo|diddy|bubble bobble|sunset riders|captain commando|cadillacs|knights of the round|'
                     r'1942|1943|1944|raiden|god of war|medal of honor|marvel|darkstalkers|vampire|blazing star|twinkle star|magician lord|'
                     r'super bomberman|mario kart|smash|paper mario|turtles|toy story|jurassic|lemmings|rock n|road rash|comix zone|vectorman|'
                     r'gunstar|shining|actraiser|secret of mana|breath of fire|earthbound|super punch|killer instinct|mk ?[0-9]', re.I)
ORDEM = ['snes', 'megadrive', 'nes', 'n64', 'psx', 'ps2', 'neogeo', 'fbneo', 'mame', 'gba', 'mastersystem', 'gbc', 'dreamcast', 'segacd',
         'arcade', 'nds', 'gamegear', 'pcengine', 'sega32x', 'neogeocd']
quantos = int(sys.argv[1]) if len(sys.argv) > 1 else 400
chave = lambda n: re.sub(r'[^a-z0-9]+', '', n.lower())
fila = []
for cid in ORDEM:
    c = next((x for x in G.cat['consoles'] if x['id'] == cid), None)
    if not c: continue
    vistos = set()
    for g in sorted(c['jogos'], key=lambda g: (not g.get('pt'), len(g['a']))):   # uma versao por jogo, a traduzida primeiro
        k = chave(g['n'])
        if k in vistos or not FAMOSOS.search(g['n']): continue
        vistos.add(k); fila.append((g, c))
# intercala os consoles pra que, se parar no meio, todos tenham alguns
TETO = {'snes': 40, 'megadrive': 35, 'nes': 30, 'n64': 25, 'psx': 14, 'ps2': 4, 'neogeo': 20, 'fbneo': 20, 'mame': 15, 'gba': 20,
        'mastersystem': 15, 'gbc': 12, 'dreamcast': 4, 'segacd': 5, 'arcade': 5, 'nds': 10, 'gamegear': 8, 'pcengine': 5, 'sega32x': 5, 'neogeocd': 6}
por = {}
for g, c in fila:
    l = por.setdefault(c['id'], [])
    if len(l) < TETO.get(c['id'], 5): l.append((g, c))
fila = []
while any(por.values()) and len(fila) < quantos:
    for cid in ORDEM:
        if por.get(cid): fila.append(por[cid].pop(0))
fila = fila[:quantos]
import subprocess
def parado(f):
    # fracao da tela que muda entre quadros (4 por segundo): media e mediana. Parado = tela titulo / menu esperando Start
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'fps=4,scale=64:48,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    t = 64 * 48; q = [r[i:i + t] for i in range(0, len(r) - t + 1, t)]
    if len(q) < 3: return True
    fr = sorted(sum(1 for a, b in zip(q[i], q[i - 1]) if abs(a - b) > 12) / t for i in range(1, len(q)))
    return fr[len(fr) // 2] < 0.005 and sum(fr) / len(fr) < 0.07
REFEITOS = os.path.join(G.AQUI, 'jogos_refeitos.txt')
ja = set(open(REFEITOS).read().split()) if os.path.exists(REFEITOS) else set()
print('jogos:', len(fila), flush=True)
for n, (g, c) in enumerate(fila, 1):
    saida = os.path.join(SAIDA, g['id'] + '.mp4')
    if g['id'] in ja: continue                      # ja tentado com a gravacao longa
    if os.path.exists(saida) and not parado(saida): continue
    tempos = G.LONGO.get(c['id'], (45, 5))
    t0 = time.time()
    try:
        r = 'ja tinha' if os.path.exists(saida) else G.gravar_jogo(g, c, 'j_' + g['id'], saida, tempos)
        if os.path.exists(saida) and parado(saida):
            # parado na tela titulo: tenta de novo esperando a demonstracao (muitos jogos so mostram depois de um tempo)
            r = 'parado, de novo mais longo: ' + G.gravar_jogo(g, c, 'j_' + g['id'], saida, (max(130, tempos[0]), max(60, tempos[1])))
            if os.path.exists(saida) and parado(saida): os.remove(saida); r += ' | continua parado, descartado'
        with open(REFEITOS, 'a') as fh: fh.write(g['id'] + '\n')
    except Exception as e: r = 'ERRO %s' % e
    print('%d/%d %s | %s | %s (%.0fs)' % (n, len(fila), c['id'], g['n'], r, time.time() - t0), flush=True)
G.u32.CloseDesktop(G.hdesk)
print('PRONTO', flush=True)
