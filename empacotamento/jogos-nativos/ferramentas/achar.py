import re, sys
sys.stdout.reconfigure(encoding='utf-8')
b = open(sys.argv[1], 'rb').read()
pad = re.compile(sys.argv[2], re.I)
S = set()
for m in re.finditer(rb'[\x20-\x7e]{4,}', b):
    s = m.group().decode()
    if pad.search(s) and len(s) < 170: S.add(s)
for s in sorted(S)[:int(sys.argv[3]) if len(sys.argv) > 3 else 80]: print(s)
