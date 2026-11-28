# Qual versao do MAME roda as roms de uma pasta: abre uma amostra de jogos em cada nucleo e ve se o jogo fica aberto
# (rom que nao bate com o nucleo fecha na hora com "Required files are missing").
# Uso: python testar_nucleos.py <pasta> <nucleo1,nucleo2,...> [quantos]
import json, os, random, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
ROMS = r'C:\Users\PC\Downloads\GPBOXPC\gpbox\roms'
GP = r'C:\Users\PC\Downloads\GPBOXPC\gpbox\emulators\retroarch'
pasta, nucleos = sys.argv[1], sys.argv[2].split(',')
n = int(sys.argv[3]) if len(sys.argv) > 3 else 12
cat = json.load(open(os.path.join(AQUI, 'retro.json'), encoding='utf-8'))
jogos = [g for c in cat['consoles'] for g in c['jogos'] if g['p'] == pasta]
random.seed(7); amostra = random.sample(jogos, min(n, len(jogos)))
cfg = os.path.join(AQUI, 'teste', 'nucleos.cfg')
open(cfg, 'w').write('system_directory = "%s"\nvideo_fullscreen = "false"\naudio_enable = "false"\n' % os.path.join(AQUI, 'motores', 'retroarch', 'system'))
placar = {}
for nu in nucleos:
    dll = os.path.join(GP, 'cores', nu + '_libretro.dll')
    ok = []
    for g in amostra:
        p = subprocess.Popen([os.path.join(GP, 'retroarch.exe'), '-L', dll, os.path.join(ROMS, pasta, g['a']), '--appendconfig', cfg], cwd=GP)
        time.sleep(7)
        vivo = p.poll() is None
        if vivo: p.kill()
        p.wait()
        if vivo: ok.append(g['a'])
    placar[nu] = ok
    print('%-16s %2d/%d  %s' % (nu, len(ok), len(amostra), ' '.join(ok)), flush=True)
