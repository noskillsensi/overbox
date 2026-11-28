# Abre um programa numa área de trabalho invisível (nada aparece na tela dela), espera N segundos e fecha.
# Uso: py rodar_escondido_args.py <exe> <segundos> <nome do processo do jogo> [CHAVE=valor ...] [-- argumentos do exe]
#   o "processo do jogo" é o que fica rodando (o atalho do Overbox abre o jogo e sai); no fim diz se ele ainda estava vivo
#   e mata só os processos com esse nome que estão dentro da pasta do exe.
import ctypes, os, subprocess, sys, time
from ctypes import wintypes

sys.stdout.reconfigure(encoding="utf-8")
exe, seg, proc = os.path.abspath(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
resto = sys.argv[4:]
ARGS = resto[resto.index("--") + 1:] if "--" in resto else []
for kv in (resto[:resto.index("--")] if "--" in resto else resto): k, v = kv.split("=", 1); os.environ[k] = v
pasta = os.path.dirname(exe)


def vivos():
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-Process -Name '%s' -ErrorAction SilentlyContinue | ForEach-Object { \"$($_.Id)|$($_.Path)\" }" % proc.replace(".exe", "")],
                       capture_output=True, text=True)
    return [l.split("|", 1) for l in r.stdout.splitlines() if "|" in l]


if vivos(): raise SystemExit("já tem %s aberto: não testo (pode ser o jogo dela)" % proc)
u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
u32.CreateDesktopW.restype = wintypes.HANDLE
u32.CreateDesktopW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
class SI(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD), ('lpReserved', wintypes.LPWSTR), ('lpDesktop', wintypes.LPWSTR), ('lpTitle', wintypes.LPWSTR)] + \
               [(n, wintypes.DWORD) for n in ('dwX', 'dwY', 'dwXSize', 'dwYSize', 'dwXCountChars', 'dwYCountChars', 'dwFillAttribute', 'dwFlags')] + \
               [('wShowWindow', wintypes.WORD), ('cbReserved2', wintypes.WORD), ('lpReserved2', ctypes.c_void_p), ('hStdInput', wintypes.HANDLE), ('hStdOutput', wintypes.HANDLE), ('hStdError', wintypes.HANDLE)]
class PI(ctypes.Structure):
    _fields_ = [('hProcess', wintypes.HANDLE), ('hThread', wintypes.HANDLE), ('dwProcessId', wintypes.DWORD), ('dwThreadId', wintypes.DWORD)]
hd = u32.CreateDesktopW("testeoculto", None, None, 0, 0x10000000, None)
si = SI(); si.cb = ctypes.sizeof(SI); si.lpDesktop = "WinSta0\\testeoculto"; pi = PI()
ok = k32.CreateProcessW(exe, ctypes.create_unicode_buffer(subprocess.list2cmdline([exe] + ARGS)), None, None, False, 0, None, pasta, ctypes.byref(si), ctypes.byref(pi))
print("aberto:", bool(ok), flush=True)
t0 = time.time(); visto = False
while time.time() - t0 < seg:
    time.sleep(3)
    v = vivos()
    if v and not visto: visto = True; print("jogo rodando aos %.0f s" % (time.time() - t0), flush=True)
    if visto and not v: print("JOGO FECHOU sozinho aos %.0f s" % (time.time() - t0)); break
else:
    print("fim dos %d s: jogo %s" % (seg, "VIVO" if vivos() else "não estava rodando"))
for pid, caminho in vivos():
    if os.path.abspath(caminho).lower().startswith(pasta.lower()): os.system("taskkill /F /T /PID %s >nul 2>nul" % pid)
time.sleep(2); u32.CloseDesktop(hd)

