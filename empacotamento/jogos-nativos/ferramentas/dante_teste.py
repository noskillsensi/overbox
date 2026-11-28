# Teste escondido do Dante's Inferno (hells-gate-recomp) com o toml corrigido: área de trabalho invisível, sem som
# (SDL dummy), em janela (fullscreen = false só no teste, pra não trocar o modo do monitor), N segundos; a saída do
# programa vai pra <saída>\saida.txt e tudo que o jogo criou/mudou na pasta Dante é listado (texto pequeno é copiado).
# Uso: py dante_teste.py <pasta do jogo> <toml> <saída> <segundos>
import ctypes, msvcrt, os, shutil, subprocess, sys, time
from ctypes import wintypes

sys.stdout.reconfigure(encoding="utf-8")
jogo, toml, saida, seg = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3]), int(sys.argv[4])
dante = os.path.join(jogo, "Dante")
os.makedirs(saida, exist_ok=True)
t = open(toml, encoding="utf-8").read().replace("fullscreen = true", "fullscreen = false")
open(os.path.join(dante, "dantes_inferno.toml"), "w", encoding="utf-8", newline="\n").write(t)


def estado():
    r = {}
    for raiz, pastas, arqs in os.walk(dante):
        if os.path.relpath(raiz, dante).split(os.sep)[0] in ("game", "tu"): continue
        for a in arqs:
            f = os.path.join(raiz, a); r[f] = (os.path.getmtime(f), os.path.getsize(f))
    return r


antes = estado()
u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
u32.CreateDesktopW.restype = wintypes.HANDLE
u32.CreateDesktopW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
class SI(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD), ('lpReserved', wintypes.LPWSTR), ('lpDesktop', wintypes.LPWSTR), ('lpTitle', wintypes.LPWSTR)] + \
               [(n, wintypes.DWORD) for n in ('dwX', 'dwY', 'dwXSize', 'dwYSize', 'dwXCountChars', 'dwYCountChars', 'dwFillAttribute', 'dwFlags')] + \
               [('wShowWindow', wintypes.WORD), ('cbReserved2', wintypes.WORD), ('lpReserved2', ctypes.c_void_p), ('hStdInput', wintypes.HANDLE), ('hStdOutput', wintypes.HANDLE), ('hStdError', wintypes.HANDLE)]
class PI(ctypes.Structure):
    _fields_ = [('hProcess', wintypes.HANDLE), ('hThread', wintypes.HANDLE), ('dwProcessId', wintypes.DWORD), ('dwThreadId', wintypes.DWORD)]
k32.CreateProcessW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.BOOL, wintypes.DWORD,
                               ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p]
r = subprocess.run('tasklist /FI "IMAGENAME eq dantes_inferno.exe" /FO CSV /NH', shell=True, capture_output=True, text=True)
if "dantes_inferno.exe" in r.stdout: raise SystemExit("já tem um Dante aberto: não testo")
# sem SDL_AUDIO_DRIVER: o port não tem o driver "dummy"; o som sai mudo pelo audio_mute = true do toml de teste
log = open(os.path.join(saida, "saida.txt"), "wb")
h = msvcrt.get_osfhandle(log.fileno()); os.set_handle_inheritable(h, True)
hd = u32.CreateDesktopW("danteteste", None, None, 0, 0x10000000, None)
si = SI(); si.cb = ctypes.sizeof(SI); si.lpDesktop = "WinSta0\\danteteste"; si.dwFlags = 0x100; si.hStdOutput = h; si.hStdError = h
pi = PI()
exe = os.path.join(dante, "dantes_inferno.exe")
ok = k32.CreateProcessW(exe, ctypes.create_unicode_buffer('"%s"' % exe), None, None, True, 0x08000000, None, dante, ctypes.byref(si), ctypes.byref(pi))
print("aberto:", bool(ok), flush=True)
t0 = time.time(); rc = 258
while time.time() - t0 < seg:
    rc = k32.WaitForSingleObject(pi.hProcess, 5000)
    if rc == 0: break
if rc != 0: os.system("taskkill /F /T /PID %d >nul 2>nul" % pi.dwProcessId); print("rodando: fechei aos %d s" % seg)
else:
    c = wintypes.DWORD(); k32.GetExitCodeProcess(pi.hProcess, ctypes.byref(c)); print("FECHOU sozinho aos %.0f s, código %s" % (time.time() - t0, hex(c.value)))
time.sleep(2); u32.CloseDesktop(hd); log.close()
depois = estado()
for f, v in sorted(depois.items()):
    if antes.get(f) != v:
        rel = os.path.relpath(f, dante); print("mudou:", rel, v[1])
        if v[1] < 5 << 20 and os.path.splitext(f)[1].lower() in (".log", ".txt", ".toml", ".json", ".ini", ""):
            shutil.copy2(f, os.path.join(saida, rel.replace(os.sep, "__")))
