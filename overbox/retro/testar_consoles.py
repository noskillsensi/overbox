# Testa um jogo de cada console como o Overbox faz: copia so a rom e os arquivos que o catalogo diz (x) pra uma pasta
# vazia, abre no RetroArch montado (motores/retroarch) e tira um print pelo comando de rede. Saida: teste/consoles/<id>.png
import json, os, shutil, socket, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
ROMS = r'C:\Users\PC\Downloads\GPBOXPC\gpbox\roms'
RA = os.path.join(AQUI, 'motores', 'retroarch')
OUT = os.path.join(AQUI, 'teste', 'consoles'); os.makedirs(OUT, exist_ok=True)
TMP = os.path.join(AQUI, 'teste', 'roms')
cat = json.load(open(os.path.join(AQUI, 'retro.json'), encoding='utf-8'))
so = set(sys.argv[1:])
cfg = os.path.join(AQUI, 'teste', 'consoles.cfg')
open(cfg, 'w').write('system_directory = "%s"\nsavefile_directory = "%s"\nsavestate_directory = "%s"\nscreenshot_directory = "%s"\n'
                     'cache_directory = "%s"\nnetwork_cmd_enable = "true"\nnetwork_cmd_port = "55355"\nvideo_fullscreen = "false"\nlog_to_file = "true"\nlog_dir = "%s"\nlog_verbosity = "true"\n'
                     % (os.path.join(RA, 'system'), TMP, TMP, OUT, os.path.join(AQUI, 'teste', 'cache'), os.path.join(AQUI, 'teste')))
res = {}
for c in cat['consoles']:
    if c['motor'] != 'retroarch' or (so and c['id'] not in so): continue
    jogos = [g for g in c['jogos'] if g.get('c') and g.get('d')] or c['jogos']
    g = max(jogos[:60], key=lambda g: (bool(g.get('x')), len(g.get('d', ''))))   # de preferencia um que tenha dependencia
    pasta = os.path.join(TMP, g['p'])
    shutil.rmtree(TMP, ignore_errors=True); os.makedirs(pasta)
    for a in [g['a']] + g.get('x', []):
        o = os.path.join(ROMS, g['p'], a); d = os.path.join(pasta, a)
        os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(o, d)
    for f in os.listdir(OUT):
        if f.startswith(g['a'].rsplit('.', 1)[0][:20]): os.remove(os.path.join(OUT, f))
    p = subprocess.Popen([os.path.join(RA, 'retroarch.exe'), '-L', os.path.join(RA, 'cores', c['core'] + '_libretro.dll'),
                          os.path.join(pasta, g['a']), '--appendconfig', cfg], cwd=RA)
    time.sleep(35 if c['id'] in ('psx', 'dreamcast', '3ds', 'segacd', 'neogeocd', '3do', 'naomi', 'atomiswave', 'pcenginecd', 'n64') else 14)
    vivo = p.poll() is None
    if vivo:
        antes = set(os.listdir(OUT))
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.sendto(b'SCREENSHOT', ('127.0.0.1', 55355)); s.close()
        for _ in range(20):
            time.sleep(0.5)
            if set(os.listdir(OUT)) - antes: break
        p.kill()
    p.wait()
    novos = [f for f in (set(os.listdir(OUT)) - antes if vivo else []) if f.endswith('.png')]
    if novos: os.replace(os.path.join(OUT, novos[0]), os.path.join(OUT, c['id'] + '.png'))
    res[c['id']] = {'jogo': g['n'], 'arquivos': 1 + len(g.get('x', [])), 'abriu': vivo, 'print': bool(novos)}
    print(c['id'], res[c['id']], flush=True)
json.dump(res, open(os.path.join(AQUI, 'teste', 'consoles.json'), 'w'), ensure_ascii=False, indent=1)
shutil.rmtree(TMP, ignore_errors=True)
