# Grava um trecho de cada console (o jogo da vitrine) com o RetroArch rodando numa area de trabalho invisivel do Windows
# (CreateDesktop): nenhuma janela aparece pra quem esta usando o PC. Depois corta o trecho com mais movimento e gera um
# mp4 leve (sem som, em loop) por console. Uso: python gravar.py [console ...]
import ctypes, json, os, socket, subprocess, sys, time
from ctypes import wintypes as W

AQUI = os.path.dirname(os.path.abspath(__file__))
RA = os.path.join(AQUI, '..', 'motores', 'retroarch')
ROMS = r'C:\Users\PC\Downloads\GPBOXPC\gpbox\roms'
BRUTO = os.path.join(AQUI, 'bruto'); FINAL = os.path.join(AQUI, 'final')
os.makedirs(BRUTO, exist_ok=True); os.makedirs(FINAL, exist_ok=True); os.makedirs(os.path.join(AQUI, 'lixo'), exist_ok=True)
FF = 'ffmpeg'
cat = json.load(open(os.path.join(AQUI, '..', 'retro.json'), encoding='utf-8'))

# jogo da vitrine de cada console (pedaco do nome) e quantos segundos gravar
VITRINE = {
    'snes': 'Super Mario World', 'megadrive': 'Sonic The Hedgehog 2', 'n64': 'Ocarina of Time', 'psx': 'Crash Bandicoot',
    'nes': 'Super Mario Bros. 3', 'mame': 'After Burner II', 'gba': 'Castlevania: Circle of the Moon', 'gbc': 'Zelda', 'gb': 'Aerostar',
    'mastersystem': 'Alex Kidd in Miracle World', 'neogeo': 'Metal Slug', 'fbneo': 'Captain Commando', 'arcade': '1942',
    'dreamcast': 'Sonic Adventure', 'nds': 'Castlevania: Dawn of Sorrow', 'gamegear': 'Sonic', 'segacd': 'Sonic', 'sega32x': 'Knuckles',
    'ps2': 'Medal of Honor', 'neogeocd': 'King of Fighters', 'pcengine': 'Bonk', 'pt': 'Chrono Trigger',
}
SEG = 55
# console que demora pra chegar na demonstracao (logo da empresa, CD carregando): grava mais e so corta depois de X s
LONGO = {'ps2': (150, 40), 'psx': (150, 45), 'dreamcast': (150, 45), 'segacd': (130, 30), 'gba': (100, 25), 'gb': (100, 25), 'nds': (100, 25), 'fbneo': (110, 30), 'pt': (120, 30)}

k32 = ctypes.WinDLL('kernel32', use_last_error=True); u32 = ctypes.WinDLL('user32', use_last_error=True)
class SI(ctypes.Structure):
    _fields_ = [('cb', W.DWORD), ('lpReserved', W.LPWSTR), ('lpDesktop', W.LPWSTR), ('lpTitle', W.LPWSTR), ('dwX', W.DWORD), ('dwY', W.DWORD),
                ('dwXSize', W.DWORD), ('dwYSize', W.DWORD), ('dwXCountChars', W.DWORD), ('dwYCountChars', W.DWORD), ('dwFillAttribute', W.DWORD),
                ('dwFlags', W.DWORD), ('wShowWindow', W.WORD), ('cbReserved2', W.WORD), ('lpReserved2', ctypes.c_void_p),
                ('hStdInput', W.HANDLE), ('hStdOutput', W.HANDLE), ('hStdError', W.HANDLE)]
class PI(ctypes.Structure):
    _fields_ = [('hProcess', W.HANDLE), ('hThread', W.HANDLE), ('dwProcessId', W.DWORD), ('dwThreadId', W.DWORD)]
u32.CreateDesktopW.restype = W.HANDLE
MESA = 'OverboxGravacao'
hdesk = u32.CreateDesktopW(MESA, None, None, 0, 0x10000000, None)   # GENERIC_ALL
if not hdesk: sys.exit('nao consegui criar a area de trabalho invisivel: %d' % ctypes.get_last_error())

def rodar_invisivel(cmd, cwd):
    si = SI(); si.cb = ctypes.sizeof(SI); si.lpDesktop = MESA
    pi = PI()
    ok = k32.CreateProcessW(None, ctypes.create_unicode_buffer(cmd), None, None, False, 0, None, cwd, ctypes.byref(si), ctypes.byref(pi))
    if not ok: raise OSError('CreateProcess falhou: %d' % ctypes.get_last_error())
    return pi

cfg = os.path.join(AQUI, 'grava.cfg')
def quote(s): return '"%s"' % s

def escolher(cid):
    if cid == 'pt':
        for c in cat['consoles']:
            for g in c['jogos']:
                if g.get('pt') and 'chrono trigger' in g['n'].lower(): return g, c
        return None, None
    c = next((x for x in cat['consoles'] if x['id'] == cid), None)
    if not c: return None, None
    nome = VITRINE.get(cid, '').lower()
    l = [g for g in c['jogos'] if g.get('c')] or c['jogos']
    g = (next((g for g in l if g['n'].lower() == nome), None) or next((g for g in l if g['n'].lower().startswith(nome)), None)
         or next((g for g in l if nome and nome in g['n'].lower()), None) or l[0])
    return g, c

def gravar(cid):
    g, c = escolher(cid)
    if not g: return 'sem jogo'
    return gravar_jogo(g, c, cid, os.path.join(FINAL, cid + '.mp4'), LONGO.get(cid, (SEG, 5)))

def gravar_jogo(g, c, chave, saida, tempos):
    bruto = os.path.join(BRUTO, chave + '.mkv')
    if os.path.exists(bruto): os.remove(bruto)
    rom = os.path.join(ROMS, g['p'], g['a'])
    dll = os.path.join(RA, 'cores', c['core'] + '_libretro.dll')
    cmd = ' '.join([quote(os.path.join(RA, 'retroarch.exe')), '-L', quote(dll), quote(rom), '--appendconfig', quote(cfg), '--record', quote(bruto)])
    pi = rodar_invisivel(cmd, RA)
    time.sleep(tempos[0])
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    for _ in range(3): s.sendto(b'QUIT', ('127.0.0.1', 55366)); time.sleep(0.3)
    s.close()
    if k32.WaitForSingleObject(pi.hProcess, 15000) != 0: k32.TerminateProcess(pi.hProcess, 1)
    k32.CloseHandle(pi.hProcess); k32.CloseHandle(pi.hThread)
    if not os.path.exists(bruto) or os.path.getsize(bruto) < 20000: return 'nao gravou'
    r = cortar(g, bruto, saida, tempos[1])
    try: os.remove(bruto)
    except OSError: pass
    return r

def cortar(g, bruto, saida, pular=5):
    # acha os 12 s com mais movimento (pula os 5 primeiros: tela preta e logo da empresa)
    r = subprocess.run([FF, '-v', 'error', '-i', bruto, '-an', '-vf', 'fps=4,scale=64:-1,format=gray', '-f', 'rawvideo', '-'], capture_output=True)
    dados = r.stdout
    pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', bruto], capture_output=True, text=True).stdout.strip().split(',')
    w0, h0 = int(pr[0]), int(pr[1]); h = round(64 * h0 / w0); h += h % 2; tam = 64 * h
    quadros = [dados[i:i + tam] for i in range(0, len(dados) - tam + 1, tam)]
    mov = [0] + [sum(abs(a - b) for a, b in zip(quadros[i], quadros[i - 1])) for i in range(1, len(quadros))]
    janela = 12 * 4
    luz = [sum(q) / len(q) for q in quadros]
    def nota(i):
        if min(luz[i:i + janela] or [0]) < 14: return -1e18 + sum(mov[i:i + janela])   # trecho com tela preta: so se nao tiver outro
        return sum(mov[i:i + janela])
    ini = max(range(pular * 4, max(pular * 4 + 1, len(mov) - janela)), key=nota, default=pular * 4)
    if max(luz or [0]) < 14: return 'tudo preto, descartado'
    t0 = ini / 4
    # pixel nitido: amplia 4x sem borrar e entrega em 960 de largura
    subprocess.run([FF, '-v', 'error', '-y', '-ss', '%.2f' % t0, '-t', '12', '-i', bruto, '-an', '-vf',
                    ('scale=iw*4:ih*4:flags=neighbor,scale=960:-2:flags=lanczos,fps=30' if w0 < 600 else 'scale=960:-2:flags=neighbor,fps=30'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '26',
                    '-pix_fmt', 'yuv420p', '-movflags', '+faststart', saida], check=True)
    return 'ok %s (a partir de %.0fs, %.1f MB)' % (g['n'], t0, os.path.getsize(saida) / 2**20)

if __name__ == '__main__':
    lista = sys.argv[1:] or list(VITRINE)
    for cid in lista:
        try: print(cid, gravar(cid), flush=True)
        except Exception as e: print(cid, 'ERRO', e, flush=True)
    u32.CloseDesktop(hdesk)
