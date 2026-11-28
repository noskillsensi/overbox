# O RetroArch do pacote nao abre .7z: converte as roms .7z de uma pasta em .zip (o .7z original fica).
# Uso: python converter_7z.py <pasta>
import os, subprocess, sys, tempfile, shutil, zipfile

PASTA = sys.argv[1]
SEVEN = r'C:\Program Files\7-Zip\7z.exe'
n = 0
for f in sorted(os.listdir(PASTA)):
    if not f.lower().endswith('.7z'): continue
    zp = os.path.join(PASTA, f[:-3] + '.zip')
    if os.path.exists(zp): continue
    tmp = tempfile.mkdtemp(prefix='overbox7z_')
    try:
        subprocess.run([SEVEN, 'x', '-y', '-o' + tmp, os.path.join(PASTA, f)], check=True, stdout=subprocess.DEVNULL)
        with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
            for r, _, fs in os.walk(tmp):
                for x in fs: z.write(os.path.join(r, x), os.path.relpath(os.path.join(r, x), tmp))
        n += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
print('convertidos:', n)
