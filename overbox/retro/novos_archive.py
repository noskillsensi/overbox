# Jogos novos do Retrô vindos direto do archive.org (o app baixa de lá pelo campo "u"; Retro.cs).
# Parte do catálogo que está NO AR, mantém tudo que já existe (versão do R2) e soma só os que faltam.
# Filtro: USA/Europe/World, sem demo/beta/protótipo, sem jogos de mais de um disco, um por título (prefere USA).
# Para cada novo: capa do banco do RetroArch (gravada em capas/<id>.jpg e subida em retro/_capas/), ano, gênero e
# descrição do LaunchBox (traduzida pro português, guardada em traducoes.json).
# Uso: py novos_archive.py            -> retro_archive_teste.json (não publica nada além das capas novas)
import hashlib, io, json, os, re, sys, urllib.parse, urllib.request, zipfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from montar_catalogo import indice, norm, melhor, resumo          # mesmas regras de capa e de nome do catálogo
from traduzir import traduzir

R2 = "https://pub-111f28a641aa4bc596d28798e2994400.r2.dev/retro/"
FONTES = {   # console do Retrô: (item, pastas no catálogo, plataforma no LaunchBox, extrair?, o que abre depois de extrair, extensão, regiões)
    # regiões: "ocidente" = só USA/Europe/World; "todas" = aceita Japão também (console que quase só saiu lá); None = nome sem região
    "psx":       ("ef_Sony_PlayStation1_Redump_Collection_1of4", ["psx"], "Sony Playstation", True, ".cue", ".zip", "ocidente"),
    "n64":       ("ef_nintendo_64_no-intro_2024-02-10", ["n64", "n64br"], "Nintendo 64", False, None, ".zip", "ocidente"),
    "3ds":       ("3ds-decrypted-roms321com", ["3ds"], "Nintendo 3DS", True, " Decrypted.3ds", ".zip", "ocidente"),
    "3do":       ("redump.panasonic_3do", ["3do"], "3DO Interactive Multiplayer", True, ".cue", ".zip", "ocidente"),
    "pcengine":  ("nointro.tg-16", ["pcengine"], "NEC TurboGrafx-16", False, None, ".7z", "todas"),     # o RetroArch abre .7z direto
    "sg1000":    ("ni-se-sg1000", ["sg1000"], "Sega SG-1000", False, None, ".7z", "todas"),
    "lynx":      ("AtariLynxRomCollectionByGhostware", ["lynx"], "Atari Lynx", False, None, ".lnx", None),
    "atari5200": ("Atari5200RomCollectionByGhostware", ["atari5200"], "Atari 5200", False, None, ".a52", None),
}
REG_TODAS = __import__("re").compile(r"^[^(]*\((?:[^)]*, )?(USA|Europe|World|Japan|Korea|Brazil)(?:, [^)]*)?\)")
REG_OK = re.compile(r"^[^(]*\((?:[^)]*, )?(USA|Europe|World)(?:, [^)]*)?\)")      # 1º parêntese = região
FORA = re.compile(r"\((Beta|Proto|Sample|Demo|Kiosk|Pirate|Unl|Program|Debug|LodgeNet|Aftermarket|Competition|Promo)[^)]*\)|\(Disc [2-9]|\[b\]", re.I)
GENERO = {"Action": "Ação", "Platform": "Plataforma", "Sports": "Esporte", "Fighting": "Luta", "Racing": "Corrida, Pilotagem",
          "Shooter": "Tiro", "Role-Playing": "Jogos de RPG", "Puzzle": "Quebra-cabeças", "Beat 'em Up": "Briga de rua",
          "Strategy": "Estratégia", "Adventure": "Aventura", "Simulation": "Simulação", "Horror": "Terror", "Music": "Música",
          "Stealth": "Furtividade", "Flight Simulator": "Simulação de voo", "Party": "Festa", "Casino": "Cassino",
          "Construction and Management Simulation": "Simulação", "Board Game": "Tabuleiro", "Education": "Educativo",
          "Compilation": "Coletânea", "Sandbox": "Mundo aberto", "Shoot 'em Up": "Shoot'em Up", "Pinball": "Pinball", "Quiz": "Perguntas"}


def baixar(url, t=120):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Overbox"}), timeout=t).read()


def launchbox(plats):
    """{plataforma: {nome normalizado: {ano, g, d}}} lido do Metadata.xml do LaunchBox."""
    out = {p: {} for p in plats}
    with zipfile.ZipFile(os.path.join(AQUI, "launchbox", "Metadata.zip")).open("Metadata.xml") as f:
        for _, el in ET.iterparse(f):
            if el.tag != "Game":
                continue
            p = el.findtext("Platform")
            if p in out:
                ano = (el.findtext("ReleaseYear") or (el.findtext("ReleaseDate") or "")[:4] or "").strip()
                gen = [g.strip() for g in (el.findtext("Genres") or "").split(";") if g.strip()]
                out[p].setdefault(norm(el.findtext("Name") or ""), {"ano": int(ano) if ano.isdigit() else None,
                                                                     "g": " / ".join(GENERO.get(g, g) for g in gen[:2]) or None,
                                                                     "d": (el.findtext("Overview") or "").strip() or None})
            el.clear()
    return out


def main():
    cat = json.loads(baixar(R2 + "retro.json"))
    lb = launchbox({v[2] for v in FONTES.values()})
    trad_arq = os.path.join(AQUI, "traducoes.json")
    trad = json.load(open(trad_arq, encoding="utf-8")) if os.path.exists(trad_arq) else {}
    novos_total = []
    for cid, (item, pastas, plat, extrair, abre, ext, reg) in FONTES.items():
        con = next(c for c in cat["consoles"] if c["id"] == cid)
        ja = {norm(g["n"]) for g in con["jogos"]} | {norm(os.path.splitext(g["a"])[0]) for g in con["jogos"]}
        meta = json.loads(baixar("https://archive.org/metadata/" + item))
        por_titulo = {}
        for f in meta["files"]:
            nome = f["name"]
            regx = REG_OK if reg == "ocidente" else REG_TODAS if reg == "todas" else None
            base = nome.rsplit("/", 1)[-1]
            if not nome.lower().endswith(ext) or (regx and not regx.search(base)) or FORA.search(base):
                continue
            stem = base[: -len(ext)]
            por_titulo.setdefault(norm(stem), []).append(f)
        idx = indice(con["capas"]); exato = {n.lower(): n for n in idx}
        porn = {}
        for n in idx: porn.setdefault(norm(n), []).append(n)
        novos = []
        for chave, fs in por_titulo.items():
            if chave in ja or not chave:
                continue
            f = next(x for x in fs if x["name"] == melhor([y["name"] for y in fs]))
            stem = f["name"].rsplit("/", 1)[-1][: -len(ext)]
            limpo = re.sub(r"\s*\([^)]*\)|\s*\[[^\]]*\]", "", stem).strip()
            g = {"id": hashlib.sha1(("archive/%s/%s" % (cid, f["name"])).encode()).hexdigest()[:12],
                 "n": limpo, "p": pastas[0], "a": (stem + abre) if extrair else f["name"].rsplit("/", 1)[-1], "b": int(f["size"]),
                 "u": "https://archive.org/download/%s/%s" % (item, urllib.parse.quote(f["name"]))}
            if extrair: g["z"] = True
            capa = exato.get(stem.lower()) or (melhor(porn[chave]) if chave in porn else None)
            if capa: g["c"] = capa
            info = lb[plat].get(chave) or lb[plat].get(norm(limpo))
            if info:
                if info["ano"]: g["ano"] = info["ano"]
                if info["g"]: g["g"] = info["g"]
                if info["d"]: g["d"] = resumo(info["d"])
            novos.append(g)
        # descrições em português (o que não estiver traduzido ainda)
        falta = [g["d"] for g in novos if g.get("d") and g["d"] not in trad]
        with ThreadPoolExecutor(8) as ex:
            for orig, pt in zip(falta, ex.map(traduzir, falta)):
                if pt: trad[orig] = pt
        json.dump(trad, open(trad_arq, "w", encoding="utf-8"), ensure_ascii=False)
        for g in novos:
            if g.get("d"):
                if g["d"] in trad: g["d"] = resumo(trad[g["d"]])
                else: del g["d"]
        antes = len(con["jogos"])
        con["jogos"] = sorted(con["jogos"] + novos, key=lambda x: x["n"].lower())
        novos_total += [(cid, con["capas"], g) for g in novos]
        print("%-4s %d já tinha | %d novos (%d com capa, %d com descrição) | %.1f GB" % (
            cid, antes, len(novos), sum(1 for g in novos if g.get("c")),
            sum(1 for g in novos if g.get("d")), sum(g["b"] for g in novos) / 1e9))
    # capas novas: baixa do banco do RetroArch, grava pequena e sobe em retro/_capas/<id>.jpg
    dest = os.path.join(AQUI, "capas")
    def capa(t):
        cid, sis, g = t
        arq = os.path.join(dest, g["id"] + ".jpg")
        if os.path.exists(arq): return True
        # o thumbnails.libretro.com passou a dar 404: a mesma base fica no GitHub (libretro-thumbnails)
        url = "https://raw.githubusercontent.com/libretro-thumbnails/%s/master/Named_Boxarts/%s.png" % (sis.replace(" ", "_"), urllib.parse.quote(g["c"].replace("&", "_")))
        for tent in range(3):
            try:
                raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
                im = Image.open(io.BytesIO(raw)).convert("RGB")
                h = 320; w = max(1, round(im.width * h / im.height))
                im.resize((w, h), Image.LANCZOS).save(arq, quality=82, optimize=True); return True
            except Exception:
                pass
        return False
    com_capa = [t for t in novos_total if t[2].get("c")]
    with ThreadPoolExecutor(12) as ex:
        res = list(ex.map(capa, com_capa))
    for t, ok in zip(com_capa, res):
        if not ok: del t[2]["c"]
    import boto3
    C = json.load(open(os.path.join(AQUI, "..", "..", "jogos-nativos", ".r2")))
    s3 = boto3.client("s3", endpoint_url="https://%s.r2.cloudflarestorage.com" % C["conta"], aws_access_key_id=C["chave"],
                      aws_secret_access_key=C["segredo"], region_name="auto")
    def sobe(t):
        g = t[2]; arq = os.path.join(dest, g["id"] + ".jpg")
        if g.get("c") and os.path.exists(arq):
            s3.upload_file(arq, C["bucket"], "retro/_capas/%s.jpg" % g["id"], ExtraArgs={"ContentType": "image/jpeg", "CacheControl": "public, max-age=86400"})
    with ThreadPoolExecutor(12) as ex:
        list(ex.map(sobe, novos_total))
    saida = os.path.join(AQUI, "retro_archive_teste.json")
    json.dump(cat, open(saida, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("capas: %d de %d | salvo em %s" % (sum(res), len(novos_total), saida))


if __name__ == "__main__":
    main()
