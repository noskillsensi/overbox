# Roda um programa na area de trabalho invisivel por N segundos e fecha (pra testar jogos sem abrir janela pra quem usa o PC).
# Uso: python rodar_invisivel.py <segundos> <pasta> <exe> [argumentos...]
import ctypes, subprocess, sys, time
from ctypes import wintypes as W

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
h = u32.CreateDesktopW(MESA, None, None, 0, 0x10000000, None)
seg, pasta, exe = float(sys.argv[1]), sys.argv[2], sys.argv[3]
cmd = subprocess.list2cmdline([exe] + sys.argv[4:])
si = SI(); si.cb = ctypes.sizeof(SI); si.lpDesktop = MESA; pi = PI()
if not k32.CreateProcessW(None, ctypes.create_unicode_buffer(cmd), None, None, False, 0, None, pasta, ctypes.byref(si), ctypes.byref(pi)):
    sys.exit('falhou: %d' % ctypes.get_last_error())
fim = k32.WaitForSingleObject(pi.hProcess, int(seg * 1000))
print('saiu sozinho' if fim == 0 else 'ainda rodando apos %ds' % seg)
if fim != 0: k32.TerminateProcess(pi.hProcess, 1)
