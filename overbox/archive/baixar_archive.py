# Baixa arquivos de um item do Internet Archive (archive.org): lista, filtra e baixa em paralelo e resumível.
# Uso como módulo:
#   from baixar_archive import baixar_do_archive
#   baixar_do_archive("identificador ou URL", filtro=[".zip", ".chd"], pasta_destino=r"D:\jogos", busca="Crash")
# Uso pela linha de comando:
#   py baixar_archive.py <identificador|url> <pasta> [--ext .zip,.chd] [--busca texto] [--listar] [--conexoes 6] [--cookie "..."]
import json, os, re, sys, threading, time, urllib.parse, urllib.request

UA = "Overbox/1.0 (+downloader)"
EXT_PADRAO = (".zip", ".iso", ".chd", ".7z")
BLOCO = 1 << 20                      # 1 MB por leitura
MIN_PARTE = 8 << 20                  # não divide em partes menores que 8 MB


def extrair_id(entrada):
    """Aceita o identificador puro ou URLs archive.org/details/<id> e /download/<id>/..."""
    m = re.search(r"archive\.org/(?:details|download|metadata)/([^/?#]+)", entrada)
    return urllib.parse.unquote(m.group(1)) if m else entrada.strip().strip("/")


def _abrir(url, headers=None, intervalo=None, timeout=60):
    h = {"User-Agent": UA}
    h.update(headers or {})
    if intervalo:
        h["Range"] = "bytes=%d-%d" % intervalo
    # urllib segue os redirecionamentos (Location) sozinho, mantendo os headers
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout)


def listar(identificador, headers=None):
    """Devolve (meta, arquivos) do item. Cada arquivo: name, size (int), format, url."""
    ident = extrair_id(identificador)
    meta = json.loads(_abrir("https://archive.org/metadata/%s" % urllib.parse.quote(ident), headers).read())
    if not meta or "files" not in meta:
        raise RuntimeError("Item não encontrado ou sem arquivos: %s" % ident)
    arquivos = []
    for f in meta["files"]:
        if f.get("source") == "metadata" or f["name"].endswith(("_meta.xml", "_files.xml", "_meta.sqlite")):
            continue
        arquivos.append({
            "name": f["name"], "size": int(f.get("size") or 0), "format": f.get("format", ""),
            "md5": f.get("md5"),
            "url": "https://archive.org/download/%s/%s" % (urllib.parse.quote(ident), urllib.parse.quote(f["name"])),
            "espelhos": ["https://%s%s/%s" % (s, meta.get("dir", ""), urllib.parse.quote(f["name"]))
                         for s in [meta.get("server")] + meta.get("workable_servers", []) if s and meta.get("dir")],
        })
    return meta, arquivos


def filtrar(arquivos, extensoes=EXT_PADRAO, busca=None):
    ext = tuple(e.lower() for e in (extensoes or ()))
    termos = [t for t in (busca or "").lower().split() if t]
    saida = []
    for a in arquivos:
        n = a["name"].lower()
        if ext and not n.endswith(ext):
            continue
        if termos and not all(t in n for t in termos):
            continue
        saida.append(a)
    return saida


def escolher_espelho(arquivo, headers=None, amostra=16 << 20, maximo=2):
    """Baixa ~16 MB de até 2 espelhos e devolve a URL mais rápida (cai na URL padrão se der erro)."""
    candidatos = list(dict.fromkeys(arquivo["espelhos"]))[:maximo]
    if len(candidatos) < 2 or arquivo["size"] < amostra * 2:
        return arquivo["url"]
    melhor, melhor_vel = arquivo["url"], 0
    for url in candidatos:
        try:
            t0, lido = time.time(), 0
            with _abrir(url, headers, (0, amostra - 1), timeout=20) as r:
                while lido < amostra:
                    b = r.read(BLOCO)
                    if not b:
                        break
                    lido += len(b)
            vel = lido / max(time.time() - t0, 0.001)
            if vel > melhor_vel:
                melhor, melhor_vel = url, vel
        except Exception:
            continue
    return melhor


def _baixar_parte(url, headers, caminho, ini, fim, prog, lock, erros, tentativas=5):
    """Baixa os bytes [ini, fim] para caminho.partN, continuando de onde parou."""
    feito = os.path.getsize(caminho) if os.path.exists(caminho) else 0
    with lock:
        prog["feito"] += feito
    for t in range(tentativas):
        if ini + feito > fim:
            return
        try:
            with _abrir(url, headers, (ini + feito, fim)) as r, open(caminho, "ab") as out:
                if r.status != 206:
                    raise RuntimeError("o servidor não aceitou Range (HTTP %d)" % r.status)
                while True:
                    b = r.read(BLOCO)
                    if not b:
                        break
                    out.write(b)
                    feito += len(b)
                    with lock:
                        prog["feito"] += len(b)
            if ini + feito > fim:
                return
        except Exception as e:
            if t == tentativas - 1:
                erros.append("%s: %s" % (os.path.basename(caminho), e))
                return
            time.sleep(2 * (t + 1))


def baixar_arquivo(arquivo, pasta_destino, headers=None, conexoes=6, on_progresso=None, testar_espelhos=True):
    """Baixa um arquivo da lista em partes paralelas. Resumível: rode de novo e ele continua."""
    conexoes = max(1, min(conexoes, 8))
    destino = os.path.join(pasta_destino, *arquivo["name"].split("/"))
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    total = arquivo["size"]
    if os.path.exists(destino) and os.path.getsize(destino) == total:
        return destino                                       # já baixado
    url = escolher_espelho(arquivo, headers) if testar_espelhos else arquivo["url"]
    if total <= 0:                                           # tamanho desconhecido: download simples
        with _abrir(url, headers) as r, open(destino, "wb") as out:
            while True:
                b = r.read(BLOCO)
                if not b:
                    break
                out.write(b)
        return destino
    n = max(1, min(conexoes, total // MIN_PARTE or 1))
    tam = -(-total // n)
    faixas = [(i * tam, min(total, (i + 1) * tam) - 1) for i in range(n)]
    partes = ["%s.part%d" % (destino, i) for i in range(n)]
    prog, lock, erros = {"feito": 0}, threading.Lock(), []
    threads = [threading.Thread(target=_baixar_parte, args=(url, headers, p, a, b, prog, lock, erros), daemon=True)
               for p, (a, b) in zip(partes, faixas)]
    for t in threads:
        t.start()
    t0, ult_t, ult_b = time.time(), time.time(), 0
    while any(t.is_alive() for t in threads):
        time.sleep(0.5)
        agora = time.time()
        with lock:
            feito = prog["feito"]
        vel = (feito - ult_b) / max(agora - ult_t, 0.001)
        ult_t, ult_b = agora, feito
        if on_progresso:
            on_progresso(arquivo["name"], feito, total, vel)
    if erros:
        raise RuntimeError("Falhou (rode de novo que continua): " + "; ".join(erros))
    with open(destino + ".tmp", "wb") as out:                # junta as partes
        for p in partes:
            with open(p, "rb") as f:
                while True:
                    b = f.read(8 << 20)
                    if not b:
                        break
                    out.write(b)
    if os.path.getsize(destino + ".tmp") != total:
        raise RuntimeError("Tamanho final diferente do esperado: %s" % destino)
    os.replace(destino + ".tmp", destino)
    for p in partes:
        os.remove(p)
    if on_progresso:
        on_progresso(arquivo["name"], total, total, total / max(time.time() - t0, 0.001))
    return destino


def baixar_do_archive(identificador, filtro=EXT_PADRAO, pasta_destino=".", on_progresso=None, busca=None,
                      headers=None, cookie=None, conexoes=6, primeiro_so=False):
    """Lista o item, filtra (extensões e/ou nome) e baixa cada arquivo. Devolve os caminhos baixados.
    cookie: o header Cookie do archive.org (logged-in-user=...; logged-in-sig=...), só para itens restritos."""
    h = dict(headers or {})
    if cookie:
        h["Cookie"] = cookie
    _, arquivos = listar(identificador, h)
    escolhidos = filtrar(arquivos, filtro, busca)
    if primeiro_so:
        escolhidos = escolhidos[:1]
    return [baixar_arquivo(a, pasta_destino, h, conexoes, on_progresso) for a in escolhidos]


def _mostra(nome, feito, total, vel):
    pct = 100 * feito / total if total else 0
    sys.stdout.write("\r%-50s %6.1f%%  %7.1f MB/s  %8.1f/%.1f MB" % (nome[-50:], pct, vel / 1e6, feito / 1e6, total / 1e6))
    sys.stdout.flush()
    if feito >= total:
        sys.stdout.write("\n")


if __name__ == "__main__":
    import argparse
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("item"); ap.add_argument("pasta", nargs="?", default=".")
    ap.add_argument("--ext", default=",".join(EXT_PADRAO)); ap.add_argument("--busca")
    ap.add_argument("--listar", action="store_true"); ap.add_argument("--conexoes", type=int, default=6)
    ap.add_argument("--cookie"); ap.add_argument("--primeiro", action="store_true")
    a = ap.parse_args()
    ext = [e.strip() for e in a.ext.split(",") if e.strip()]
    h = {"Cookie": a.cookie} if a.cookie else {}
    if a.listar:
        _, arqs = listar(a.item, h)
        for f in filtrar(arqs, ext, a.busca):
            print("%10.1f MB  %s" % (f["size"] / 1e6, f["name"]))
    else:
        for c in baixar_do_archive(a.item, ext, a.pasta, _mostra, a.busca, h, None, a.conexoes, a.primeiro):
            print("salvo:", c)
