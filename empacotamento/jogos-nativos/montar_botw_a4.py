# Monta o Zelda BotW pro Savage Wind Alpha 4 (ou mais nova) a partir dos pacotes do Overbox, sem os arquivos originais.
# A Alpha 4 não usa mais o romfs.bin (a imagem de 15 GB que as versões antigas criavam): lê a pasta extracted/romfs/.
# Então o romfs.bin do pacote antigo (botw-002.zip) é desmontado de volta em pasta: é a imagem RomFS padrão do Switch
# (cabeçalho de 0x50 bytes, dados dos arquivos, tabelas de pastas e arquivos no fim), cada arquivo sai idêntico.
# Lê direto de dentro do zip (duas passadas: a 1ª só pra chegar nas tabelas do fim), sem gravar o romfs.bin no disco.
# Uso: py montar_botw_a4.py <zip do release Windows> <botw-001.zip antigo> <botw-002.zip antigo> <pasta de montagem nova>
# Depois: py compilar_botw.py <pasta de montagem> (recompila o código do jogo) e py pacote_botw_a4.py.
import os, shutil, struct, sys, time, zipfile

ROMFS_ZIP = "Savage Wind/extracted/romfs.bin"
EXEFS = "Savage Wind/extracted/exefs/"
VAZIO = 0xFFFFFFFF
sys.stdout.reconfigure(encoding="utf-8")


def pular(f, n):
    while n > 0:
        b = f.read(min(n, 16 << 20))
        if not b: raise SystemExit("o romfs.bin acabou antes do esperado")
        n -= len(b)


def ler_tabelas(zp):
    """Cabeçalho e as tabelas de pastas e arquivos do romfs.bin (lista de (caminho, início, tamanho), tamanho total)."""
    with zipfile.ZipFile(zp) as z:
        total = z.getinfo(ROMFS_ZIP).file_size
        with z.open(ROMFS_ZIP) as f:
            h = struct.unpack("<10Q", f.read(0x50))
            if h[0] != 0x50: raise SystemExit("cabeçalho do romfs.bin estranho: %r" % (h,))
            dh_off, dh_sz, dm_off, dm_sz, fh_off, fh_sz, fm_off, fm_sz, dados = h[1:]
            ini = min(dh_off, dm_off, fh_off, fm_off)
            fim = max(dh_off + dh_sz, dm_off + dm_sz, fh_off + fh_sz, fm_off + fm_sz)
            if not (dados <= ini < fim <= total): raise SystemExit("tabelas fora do lugar: %r" % (h,))
            t0 = time.time()
            pular(f, ini - 0x50)
            tab = f.read(fim - ini)
            print("tabelas lidas (%.1f MB) em %.1f min" % (len(tab) / 2**20, (time.time() - t0) / 60), flush=True)
    dm = tab[dm_off - ini:dm_off - ini + dm_sz]
    fm = tab[fm_off - ini:fm_off - ini + fm_sz]
    arquivos, vistos_d, vistos_f = [], set(), set()

    def pasta(o, caminho):
        if o in vistos_d: raise SystemExit("pasta repetida nas tabelas")
        vistos_d.add(o)
        _, _, filho_d, filho_f, _, n = struct.unpack_from("<6I", dm, o)
        a = filho_f
        while a != VAZIO:
            if a in vistos_f: raise SystemExit("arquivo repetido nas tabelas")
            vistos_f.add(a)
            _, irmao, off, tam, _, nl = struct.unpack_from("<IIQQII", fm, a)
            nome = fm[a + 0x20:a + 0x20 + nl].decode("utf-8")
            if not nome or "/" in nome or "\\" in nome or nome in (".", ".."): raise SystemExit("nome inválido: %r" % nome)
            arquivos.append((caminho + nome, dados + off, tam))
            a = irmao
        d = filho_d
        while d != VAZIO:
            irmao, nl = struct.unpack_from("<I", dm, d + 4)[0], struct.unpack_from("<I", dm, d + 0x14)[0]
            nome = dm[d + 0x18:d + 0x18 + nl].decode("utf-8")
            if not nome or "/" in nome or "\\" in nome or nome in (".", ".."): raise SystemExit("nome inválido: %r" % nome)
            pasta(d, caminho + nome + "/")
            d = irmao

    pasta(0, "")
    return arquivos, total


def desmontar(zp, destino):
    arquivos, total = ler_tabelas(zp)
    arquivos.sort(key=lambda a: (a[1], a[2]))
    minusc = {}
    for c, ini, tam in arquivos:
        if ini + tam > total: raise SystemExit("arquivo passa do fim da imagem: " + c)
        if c.lower() in minusc: raise SystemExit("dois arquivos com o mesmo nome no Windows: %s / %s" % (c, minusc[c.lower()]))
        minusc[c.lower()] = c
    for (c1, i1, t1), (c2, i2, t2) in zip(arquivos, arquivos[1:]):
        if t1 and i1 + t1 > i2: raise SystemExit("arquivos sobrepostos: %s e %s" % (c1, c2))
    print("%d arquivos, %.2f GB" % (len(arquivos), sum(a[2] for a in arquivos) / 2**30), flush=True)
    os.makedirs(destino, exist_ok=True)
    pos, t0, feito = 0, time.time(), 0
    with zipfile.ZipFile(zp) as z, z.open(ROMFS_ZIP) as f:
        for n, (c, ini, tam) in enumerate(arquivos, 1):
            pular(f, ini - pos)
            alvo = os.path.join(destino, *c.split("/"))
            os.makedirs(os.path.dirname(alvo), exist_ok=True)
            with open(alvo, "wb") as o:
                falta = tam
                while falta:
                    b = f.read(min(falta, 16 << 20))
                    if not b: raise SystemExit("o romfs.bin acabou no meio de " + c)
                    o.write(b)
                    falta -= len(b)
            pos = ini + tam
            feito += tam
            if n % 5000 == 0: print("  %d/%d arquivos (%.1f GB, %.1f min)" % (n, len(arquivos), feito / 2**30, (time.time() - t0) / 60), flush=True)
    return arquivos


if __name__ == "__main__":
    rel, z1, z2, montagem = sys.argv[1:5]
    sw = os.path.join(montagem, "Savage Wind")
    ex = os.path.join(sw, "extracted")
    if os.path.exists(montagem): raise SystemExit("a pasta de montagem já existe: " + montagem)
    os.makedirs(montagem)
    base = os.path.normpath(montagem) + os.sep

    def extrair(z, i):
        alvo = os.path.normpath(os.path.join(montagem, i.filename))
        if not alvo.startswith(base): return
        if i.is_dir(): os.makedirs(alvo, exist_ok=True); return
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        with z.open(i) as f, open(alvo, "wb") as o: shutil.copyfileobj(f, o, 4 << 20)

    # 1) o programa novo: só a pasta "Savage Wind/" do zip do release
    with zipfile.ZipFile(rel) as z:
        for i in z.infolist():
            if i.filename.startswith("Savage Wind/"): extrair(z, i)
    print("release extraído", flush=True)
    # 2) o exefs (código original do jogo, 1.8.2) do pacote antigo
    with zipfile.ZipFile(z1) as z:
        ex_itens = [i for i in z.infolist() if i.filename.startswith(EXEFS)]
        for i in ex_itens: extrair(z, i)
    if not os.path.isfile(os.path.join(ex, "exefs", "main")): raise SystemExit("o botw-001 não tem o exefs/main")
    print("exefs: %d arquivos" % len(ex_itens), flush=True)
    # 3) o romfs.bin vira a pasta romfs/
    arqs = desmontar(z2, os.path.join(ex, "romfs"))
    ver = open(os.path.join(ex, "romfs", "System", "Version.txt"), "rb").read().decode("utf-8-sig").strip()
    filmes = len(os.listdir(os.path.join(ex, "romfs", "Movie")))
    print("romfs pronto: %d arquivos, System/Version.txt = %s, Movie/ = %d vídeos" % (len(arqs), ver, filmes))
    if filmes < 30: raise SystemExit("faltam vídeos em Movie/")
