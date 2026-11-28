# Recria o totk-install.json da instalação do TotK no Overbox (o pacote do Overbox não leva esse arquivo), pra
# TotK-Setup 0.1.6 rodar em modo "update": mantém romfs/ e exefs/ (só confere o hash) e refaz lift/compile/prepare.
# Roda com o python da 0.1.6: python\python.exe totk_estado.py <pasta> [--gravar]
import hashlib, json, sys
from pathlib import Path
from installer import layout as L, steps as S
from installer import state as ST
import extract

dest = Path(sys.argv[1])
lay = L.find(None)
print("release nova:", lay.release)
exp = extract.load_expected()
main = extract.sha256(dest / "exefs" / "main")
versao = next((v for v, e in exp.items() if e["version"] and e["exefs_sha256"]["main"] == main), None)
print("exefs/main bate com a versão:", versao)
assert versao in L.SUPPORTED, "versão do exefs não suportada"
e = exp[versao]
print("problemas no exefs:", extract.exefs_problems(dest / "exefs", e))
print("romfs/index.json confere com o esperado:", extract.romfs_verified(dest / "romfs", e))
class C: pass
c = C(); c.layout = lay; c.state = {"version": versao}
chave = S.Extract().key(c)
st = (dest / "romfs" / "romfs.bin").stat()
estado = {"format": 1, "release": "0.1.1+701bd62", "lang": "pt-BR", "version": versao, "inputs": {},
          "steps": {"extract": {"key": chave, "release": "0.1.1+701bd62", "finished": "2026-10-29T23:57:48Z", "seconds": 0,
                                "romfs_size": st.st_size, "romfs_mtime_ns": st.st_mtime_ns}}}
print(json.dumps(estado, indent=1))
if "--gravar" in sys.argv:
    assert not (dest / ST.NAME).exists(), "já existe um totk-install.json"
    ST.save(dest, estado); print("gravado", dest / ST.NAME)
