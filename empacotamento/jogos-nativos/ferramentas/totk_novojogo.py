# Testa "Novo jogo" do TotK escondido (área de trabalho invisível, sem som), com perfil/save numa pasta de teste
# (TOTK_PROFILE_DIR: os saves da dona não são tocados), apertando A por roteiro (TOTK_INPUT_SCRIPT) e com fotos tiradas
# pelo próprio jogo (TOTK_SHOTS). Abre pelo atalho do Overbox (mesmo caminho do cliente). Uso: py totk_novojogo.py <saída> <segundos>
import ctypes, os, shutil, subprocess, sys, time
from ctypes import wintypes

D = r"C:\Overbox\Jogos\Zelda Tears of the Kingdom"
EXE = os.path.join(D, "Zelda Tears of the Kingdom.exe")
saida, SEG = os.path.abspath(sys.argv[1]), int(sys.argv[2])
if os.path.exists(saida): shutil.rmtree(saida)
perfil = os.path.join(saida, "profile"); fotos = os.path.join(saida, "fotos")
os.makedirs(perfil); os.makedirs(fotos)
roteiro = os.path.join(saida, "roteiro.txt")
with open(roteiro, "w") as f:   # A a cada 2 s do 15º ao 150º segundo (frame = tick de 60 Hz)
    for fr in range(900, 9001, 120): f.write("%d A 6\n" % fr)

r = subprocess.run('tasklist /FI "IMAGENAME eq totk.exe" /FO CSV /NH', shell=True, capture_output=True, text=True)
if "totk.exe" in r.stdout: raise SystemExit("o TotK está aberto (ela pode estar jogando): não testo")
u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
u32.CreateDesktopW.restype = wintypes.HANDLE
u32.CreateDesktopW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
class SI(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD), ('lpReserved', wintypes.LPWSTR), ('lpDesktop', wintypes.LPWSTR), ('lpTitle', wintypes.LPWSTR)] + \
               [(n, wintypes.DWORD) for n in ('dwX', 'dwY', 'dwXSize', 'dwYSize', 'dwXCountChars', 'dwYCountChars', 'dwFillAttribute', 'dwFlags')] + \
               [('wShowWindow', wintypes.WORD), ('cbReserved2', wintypes.WORD), ('lpReserved2', ctypes.c_void_p), ('hStdInput', wintypes.HANDLE), ('hStdOutput', wintypes.HANDLE), ('hStdError', wintypes.HANDLE)]
class PI(ctypes.Structure):
    _fields_ = [('hProcess', wintypes.HANDLE), ('hThread', wintypes.HANDLE), ('dwProcessId', wintypes.DWORD), ('dwThreadId', wintypes.DWORD)]

os.environ.update(SDL_AUDIO_DRIVER="dummy", TOTK_PROFILE_DIR=perfil, TOTK_INPUT_SCRIPT=roteiro,
                  TOTK_SHOTS="10-%d:10" % SEG, TOTK_SHOTS_DIR=fotos)
hd = u32.CreateDesktopW("totknovo", None, None, 0, 0x10000000, None)
si = SI(); si.cb = ctypes.sizeof(SI); si.lpDesktop = "WinSta0\\totknovo"; pi = PI()
ok = k32.CreateProcessW(EXE, ctypes.create_unicode_buffer('"%s"' % EXE), None, None, False, 0, None, D, ctypes.byref(si), ctypes.byref(pi))
print("atalho aberto:", bool(ok), flush=True)
def pids():
    r = subprocess.run('tasklist /FI "IMAGENAME eq totk.exe" /FO CSV /NH', shell=True, capture_output=True, text=True)
    return {int(c.split('","')[1]) for c in r.stdout.splitlines() if c.startswith('"totk.exe"')}
nossos = set(); t0 = time.time()
while time.time() - t0 < SEG:
    time.sleep(5)
    if not nossos and time.time() - t0 < 40: nossos = pids()
    if time.time() - t0 > 20 and not pids(): print("totk.exe FECHOU aos %.0f s" % (time.time() - t0)); break
print("pid:", nossos, "| rodando no fim:", bool(pids()))
for pid in nossos: os.system('taskkill /F /PID %d >nul 2>nul' % pid)
time.sleep(3); u32.CloseDesktop(hd)
shutil.copy2(os.path.join(D, "logs", "jogo.log"), os.path.join(saida, "jogo.log"))
print("fotos:", sorted(os.listdir(fotos)))
