# Varredura: sorteia jogos de cada console e abre no nucleo do catalogo, com o RetroArch montado (motores/retroarch).
# Conta como falha o jogo que fecha sozinho logo ao abrir (rom que nao bate com o nucleo, bios faltando que derruba, etc.).
# Uso: python varredura.py [por console] [console ...]     Saida: teste/varredura.json
import json, os, random, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
ROMS = r'C:\Users\PC\Downloads\GPBOXPC\gpbox\roms'
RA = os.path.join(AQUI, 'motores', 'retroarch')
n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
so = set(sys.argv[2:])
cat = json.load(open(os.path.join(AQUI, 'retro.json'), encoding='utf-8'))
cfg = os.path.join(AQUI, 'teste', 'varredura.cfg')
os.makedirs(os.path.join(AQUI, 'teste', 'cache'), exist_ok=True)
open(cfg, 'w').write('system_directory = "%s"\ncache_directory = "%s"\nvideo_fullscreen = "false"\naudio_enable = "false"\n'
                     % (os.path.join(RA, 'system'), os.path.join(AQUI, 'teste', 'cache')))
LENTOS = {'psx', 'dreamcast', '3ds', 'segacd', 'neogeocd', '3do', 'naomi', 'atomiswave', 'pcenginecd', 'n64', 'nds'}
res = {}
random.seed(11)
for c in cat['consoles']:
    if c['motor'] != 'retroarch' or (so and c['id'] not in so): continue
    amostra = random.sample(c['jogos'], min(n, len(c['jogos'])))
    falhas = []
    for g in amostra:
        p = subprocess.Popen([os.path.join(RA, 'retroarch.exe'), '-L', os.path.join(RA, 'cores', c['core'] + '_libretro.dll'),
                              os.path.join(ROMS, g['p'], g['a']), '--appendconfig', cfg], cwd=RA)
        time.sleep(14 if c['id'] in LENTOS else 7)
        vivo = p.poll() is None
        if vivo: p.kill()
        p.wait()
        if not vivo: falhas.append(g['p'] + '/' + g['a'])
    res[c['id']] = {'testados': len(amostra), 'falhas': falhas}
    print('%-13s %2d/%2d ok  %s' % (c['id'], len(amostra) - len(falhas), len(amostra), ' | '.join(falhas)[:150]), flush=True)
    json.dump(res, open(os.path.join(AQUI, 'teste', 'varredura.json'), 'w'), ensure_ascii=False, indent=1)
