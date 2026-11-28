// Overbox Retrô: jogos de console antigo, com cara de console ligado na TV.
// Tela 1: carrossel em perspectiva com os consoles (← → escolhe, Enter abre).
// Tela 2: lista de jogos à esquerda e painel do jogo à direita (↑ ↓ escolhe, Enter joga, Esc volta).
// Funciona com teclado, mouse e controle. Os dados vêm do programa (comando "retro"), que lê o retro.json;
// "Jogar" pede ao programa pra baixar o que faltar e abrir no emulador (comando "retroJogar").
"use strict";
const Retro = (() => {
  const R = { dados: null, porId: {}, porCon: {}, baixados: new Set(), jogados: {}, prog: {}, pedido: false,
    tela: "consoles", itens: [], ci: 0, montado: false, fonte: null, filtro: "todos", lista: [], gi: 0, busca: "" };
  const raiz = () => document.querySelector("#v-retro .inner");
  const fmt = (n) => Number(n).toLocaleString("pt-BR");
  const tam = (b) => (b >= 1073741824 ? (b / 1073741824).toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + " GB" : Math.max(1, Math.round(b / 1048576)) + " MB");
  const LR = "https://thumbnails.libretro.com/";
  const thumb = (sis, tipo, nome) => LR + encodeURIComponent(sis) + "/Named_" + tipo + "/" + encodeURIComponent(nome.replace(/[&*/:`<>?\\|]/g, "_")) + ".png";
  const capaUrl = (g) => (g.c ? R.dados.capas + g.id + ".jpg" : "");
  // capa original (caixa escaneada ou panfleto do fliperama, retro\baixar_caixas.py). Versões do mesmo jogo dividem ("cxid"). Não é o "x" (lista de arquivos extras do jogo).
  const caixaUrl = (g) => (R.dados.caixas && (g.cx || g.cxid) ? R.dados.caixas + (g.cx ? g.id : g.cxid) + ".jpg" : "");
  // telas originais do jogo: a de título (thumbnails do RetroArch) e as de gameplay (LaunchBox, retro\baixar_midia.py)
  function telasDe(g, c, max) {
    const l = [], sis = g.cs || c.capas;
    if (g.c) l.push(thumb(sis, "Titles", g.c));
    for (let i = 0; i < (g.m && g.m[0] ? g.m[0] : 0) && l.length < max; i++) l.push(midia(g, "t" + i));
    if (l.length < max && g.c) l.push(thumb(sis, "Snaps", g.c));
    return l.slice(0, max);
  }
  // banner perto do nome do jogo, reto, só imagens originais (window.__BANNER escolhe o jeito; padrão "faixa")
  //   capa  = a arte da caixa original ocupando a faixa toda (recorta em cima e embaixo)
  //   faixa = a capa inteira + as telas do jogo na mesma faixa, nada cortado (cabe quantas telas couberem)
  function bannerHtml(g, c) {
    const modo = window.__BANNER || "faixa", cx = caixaUrl(g);
    const img = (u, cls) => `<img class="${cls || ""}" src="${esc(u)}" alt="">`;
    if (modo === "capa") return cx ? `<div class="rt-banner capa">${img(cx)}</div>` : "";
    const t = telasDe(g, c, 3);
    return cx || t.length ? `<div class="rt-banner faixa">${cx ? img(cx, "capa-img") : ""}${t.map((u) => img(u, "tl")).join("")}</div>` : "";
  }
  // na faixa, cada imagem fica no tamanho natural (nada cortado): o que não couber na largura sai
  function ajustarFaixa(f) {
    if (!f || !f.classList.contains("faixa")) return;
    const max = f.clientWidth, gap = 6; let usado = 0;
    for (const im of f.querySelectorAll("img")) {
      if (!im.naturalWidth) continue;
      im.style.display = "";
      const w = im.getBoundingClientRect().width;
      if (usado + w > max + 1) im.style.display = "none"; else usado += w + gap;
    }
  }
  const noPc = (g) => R.baixados.has(g.p + "/" + g.a);
  const disponivel = (c) => c.motor === "retroarch";
  const consoles = () => (R.dados ? R.dados.consoles.filter(disponivel) : []);
  const total = () => consoles().reduce((s, c) => s + c.vis.length, 0);

  // [nome curto (logo), fabricante, ano, frase]
  const INFO = {
    snes: ["Super NES", "Nintendo", 1990, "Super Mario World, Donkey Kong Country, Chrono Trigger. A era de ouro dos jogos de plataforma e de RPG."],
    megadrive: ["Mega Drive", "Sega", 1988, "Sonic, Streets of Rage, Golden Axe. O 16 bits da Sega que marcou a infância de muita gente no Brasil."],
    n64: ["Nintendo 64", "Nintendo", 1996, "Super Mario 64, Ocarina of Time, GoldenEye. A estreia da Nintendo no 3D."],
    ps2: ["PlayStation 2", "Sony", 2000, "God of War, Medal of Honor e os clássicos do console mais vendido da história."],
    psx: ["PlayStation", "Sony", 1994, "Crash, Resident Evil, Tekken. O console que levou os jogos em CD pra todo mundo."],
    nes: ["NES", "Nintendo", 1983, "O Nintendinho: Super Mario Bros., Mega Man, Contra e os clássicos de 8 bits."],
    mame: ["Arcade", "Fliperama", 1980, "Os fliperamas dos anos 80 e 90, do jeito que eram nas casas de jogos."],
    gba: ["GBA", "Nintendo", 2001, "O portátil de 32 bits da Nintendo, com Zelda, Castlevania e Metroid."],
    gbc: ["Game Boy Color", "Nintendo", 1998, "O Game Boy ganhando cor: Pokémon, Zelda e Wario Land."],
    gb: ["Game Boy", "Nintendo", 1989, "O portátil clássico de tela verde: Tetris, Pokémon e Super Mario Land."],
    mastersystem: ["Master System", "Sega", 1985, "Alex Kidd, Sonic e Wonder Boy. O 8 bits que fez sucesso no Brasil com a Tectoy."],
    neogeo: ["Neo Geo", "SNK", 1990, "Metal Slug, The King of Fighters, Samurai Shodown. O fliperama da SNK."],
    dreamcast: ["Dreamcast", "Sega", 1998, "O último console da Sega, à frente do seu tempo."],
    nds: ["Nintendo DS", "Nintendo", 2004, "O portátil de duas telas da Nintendo."],
    gamegear: ["Game Gear", "Sega", 1990, "O portátil colorido da Sega."],
    segacd: ["Mega CD", "Sega", 1991, "Os jogos em CD do Mega Drive."],
    sega32x: ["32X", "Sega", 1994, "O acessório de 32 bits do Mega Drive."],
    fbneo: ["Capcom e cia.", "Fliperama", 1990, "Street Fighter, Final Fight e os fliperamas da Capcom e das outras grandes."],
    arcade: ["Arcade", "Fliperama", 1981, "Galaga, 1942 e os primeiros clássicos do fliperama."],
    neogeocd: ["Neo Geo CD", "SNK", 1994, "A versão em CD do Neo Geo."],
    pcengine: ["PC Engine", "NEC", 1987, "O console da NEC, conhecido nos EUA como TurboGrafx-16."],
    pcenginecd: ["PC Engine CD", "NEC", 1988, "Os jogos em CD do PC Engine."],
    supergrafx: ["SuperGrafx", "NEC", 1989, "A versão turbinada do PC Engine."],
    "3ds": ["Nintendo 3DS", "Nintendo", 2011, "O portátil em 3D da Nintendo."],
    "3do": ["3DO", "Panasonic", 1993, "O console de 32 bits da 3DO."],
    atari2600: ["Atari 2600", "Atari", 1977, "Onde tudo começou: Pac-Man, Pitfall e River Raid."],
    atari5200: ["Atari 5200", "Atari", 1982, "O sucessor do Atari 2600."],
    atari7800: ["Atari 7800", "Atari", 1986, "O último console de 8 bits da Atari."],
    jaguar: ["Jaguar", "Atari", 1993, "O console de 64 bits da Atari."],
    lynx: ["Lynx", "Atari", 1989, "O primeiro portátil colorido."],
    sg1000: ["SG-1000", "Sega", 1983, "O primeiro console da Sega."],
    ngpc: ["Neo Geo Pocket", "SNK", 1999, "O portátil da SNK."],
    wswanc: ["WonderSwan", "Bandai", 2000, "O portátil colorido da Bandai."],
    virtualboy: ["Virtual Boy", "Nintendo", 1995, "O console 3D em vermelho e preto da Nintendo."],
    sufami: ["Sufami Turbo", "Bandai", 1996, "O adaptador de cartuchos da Bandai para o Super Nintendo."],
    msx2: ["MSX2", "Microsoft", 1985, "O computador que virou console de jogos."],
    colecovision: ["ColecoVision", "Coleco", 1982, "O console da Coleco, rival do Atari."],
    vectrex: ["Vectrex", "GCE", 1982, "O console com tela vetorial própria."],
    lightgun: ["Pistola", "Fliperama", 1990, "Os jogos de tiro com pistola dos fliperamas."],
    atomiswave: ["Atomiswave", "Sammy", 2003, "O fliperama da Sammy."],
    naomi: ["Naomi", "Sega", 1998, "O fliperama da Sega irmão do Dreamcast."],
  };
  // o jogo que aparece no painel de cada console
  const ARTE = { snes: "Super Mario World", megadrive: "Sonic The Hedgehog 2", n64: "Ocarina of Time", psx: "Crash Bandicoot", ps2: "Medal of Honor", nes: "Super Mario Bros. 3",
    gba: "Castlevania: Circle of the Moon", gbc: "Zelda", gb: "Aerostar", mastersystem: "Alex Kidd in Miracle World", neogeo: "Metal Slug", mame: "After Burner II", fbneo: "Captain Commando",
    arcade: "1942", dreamcast: "Sonic Adventure", nds: "Castlevania: Dawn of Sorrow", gamegear: "Sonic", segacd: "Sonic", sega32x: "Knuckles", neogeocd: "King of Fighters", pcengine: "Bonk" };
  const FAMOSOS = /mario|zelda|sonic|donkey kong|metroid|street fighter|mortal kombat|mega ?man|castlevania|chrono|top gear|contra|kirby|pok[eé]mon|crash|tekken|resident evil|metal slug|king of fighters|streets of rage|golden ?axe|alex kidd|aladdin|goldeneye|star ?fox|tetris|pac-man|final fight|bomberman/i;

  // os mais procurados: sobem pro topo da busca quando batem com o que foi digitado
  const CLASSICOS = /^(super mario (world|bros|64|kart|all-stars|rpg)|mario kart|donkey kong country|the legend of zelda|sonic the hedgehog|street fighter ii|mortal kombat|chrono trigger|super metroid|mega man x?|castlevania|crash bandicoot|pok[eé]mon|tekken|resident evil|metal slug|the king of fighters|goldeneye|007|top gear|international superstar soccer|winning eleven|streets of rage|golden axe|alex kidd|contra|kirby|star fox|f-zero|final fight|tetris|pac-man|bomberman|aladdin|the lion king|teenage mutant)/i;

  // ---------- dados ----------
  const chave = (n) => n.toLowerCase().replace(/[^a-z0-9]+/g, "");
  function agrupar(c) {
    // mesmo jogo em mais de uma versão (traduzida e original, variações de arcade): um item só, a traduzida na frente
    const grupos = new Map();
    for (const g of c.jogos) { const k = chave(g.n); if (!grupos.has(k)) grupos.set(k, []); grupos.get(k).push(g); }
    c.vis = [];
    for (const l of grupos.values()) {
      l.sort((a, b) => (b.pt ? 1 : 0) - (a.pt ? 1 : 0) || (b.c ? 1 : 0) - (a.c ? 1 : 0) || a.a.length - b.a.length);
      l[0].alts = l.slice(1).map((g) => g.id);
      c.vis.push(l[0]);
    }
  }
  function carregar(m) {
    try { R.dados = JSON.parse(m.dados); } catch (e) { R.dados = null; }
    R.baixados = new Set(m.baixados || []); R.jogados = m.jogados || {}; R.opcoes = m.opcoes || {};
    R.porId = {}; R.porCon = {};
    if (R.dados) for (const c of R.dados.consoles) { R.porCon[c.id] = c; for (const g of c.jogos) R.porId[g.id] = [g, c]; agrupar(c); }
    montarItens(); R.montado = false; render();
  }
  function jogoArte(c, nome) {
    const l = c.vis.filter((g) => g.c);
    return (nome && l.find((g) => g.n.toLowerCase().includes(nome.toLowerCase()))) || l.find((g) => FAMOSOS.test(g.n)) || l[0] || c.vis[0];
  }
  function montarItens() {
    const l = [];
    const rec = recentes();
    if (rec.length) l.push({ tipo: "recentes", nome: "Continue jogando", curto: "Recentes", fab: "Seus jogos", ano: "", desc: "Os últimos jogos que você abriu, de todos os consoles.", n: rec.length, arte: rec[0] });
    const pc = baixadosNoPc();
    if (pc.length) l.push({ tipo: "pc", nome: "Baixados", curto: "No PC", fab: "No seu PC", ano: "", desc: "Os jogos retrô que já estão no seu PC, de todos os consoles. Abrem na hora, sem baixar de novo.", n: pc.length, arte: pc[0] });
    const pts = emPortugues();
    const destaque = pts.find(([g]) => /chrono trigger/i.test(g.n)) || pts.find(([g]) => FAMOSOS.test(g.n)) || pts[0];
    if (pts.length) l.push({ tipo: "pt", nome: "Em português", curto: "PT-BR", fab: "Traduções de fãs", ano: "", desc: "Jogos traduzidos por fãs brasileiros, de todos os consoles, prontos pra jogar.", n: pts.length, arte: destaque });
    for (const c of consoles()) {
      const i = INFO[c.id] || [c.nome, "", "", ""];
      const g = jogoArte(c, ARTE[c.id]);
      l.push({ tipo: "con", id: c.id, nome: c.nome, curto: i[0], fab: i[1], ano: i[2], desc: i[3], n: c.vis.length, npt: c.vis.filter((x) => x.pt).length, arte: g ? [g, c] : null });
    }
    R.itens = l;
    const snes = l.findIndex((x) => x.id === "snes");
    if (!R.montado) R.ci = Math.max(0, snes);
  }
  function baixadosNoPc() { const l = []; for (const c of consoles()) for (const g of c.vis) if (noPc(g)) l.push([g, c]); return l.sort((a, b) => a[0].n.localeCompare(b[0].n)); }
  const recentes = () => Object.entries(R.jogados).sort((a, b) => (b[1].u || 0) - (a[1].u || 0)).map(([id]) => R.porId[id]).filter(Boolean);
  function emPortugues() { const l = []; for (const c of consoles()) for (const g of c.vis) if (g.pt) l.push([g, c]); return l.sort((a, b) => a[0].n.localeCompare(b[0].n)); }

  // ---------- arte: capa por baixo (se as imagens do jogo faltarem), tela de título e cena por cima ----------
  function arte(par, parada) {
    if (!par) return `<div class="rt-arte"></div>`;
    const [g, c] = par, sis = g.cs || c.capas, cap = capaUrl(g);
    if (!g.c) return `<div class="rt-arte"><div class="rt-sem"><span>${esc(g.n)}</span></div></div>`;
    return `<div class="rt-arte ${parada ? "parada" : ""}">${cap ? `<img class="cx-fundo" src="${esc(cap)}" alt="">` : ""}` +
      `<img src="${esc(thumb(sis, "Titles", g.c))}" alt="" onerror="this.remove()"><img class="b" src="${esc(thumb(sis, "Snaps", g.c))}" alt="" onerror="this.remove()"></div>`;
  }
  const tags = (l) => `<div class="rt-tags">${l.filter((x) => x && x[0]).map(([t, c]) => `<span class="${c || ""}">${esc(t)}</span>`).join("")}</div>`;

  // vídeo gravado do jogo da vitrine (retro\videos\gravar.py): por console e pro "Em português"
  function videoDe(it) {
    const k = it.tipo === "con" ? it.id : it.tipo;
    return R.dados.videos && (R.dados.com_video || []).includes(k) ? R.dados.videos + k + ".mp4" + (R.dados.videos_v ? "?v=" + R.dados.videos_v : "") : "";
  }

  // ---------- busca da retrô ----------
  // Na escolha de consoles ela fica no meio, em cima do console, e procura em todos os jogos.
  // Dentro de um console (ou Em português, Baixados...) ela fica embaixo do nome e procura só ali.
  const svgLupa = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4 4"/></svg>`;
  function textoBusca() {
    const f = R.tela === "jogos" ? R.fonte || {} : {};
    if (f.tipo === "con") { const c = R.porCon[f.id]; return "Buscar no " + (c ? c.nome : "console"); }
    if (f.tipo === "pt") return "Buscar nos jogos em português";
    if (f.tipo === "recentes") return "Buscar nos recentes";
    if (f.tipo === "pc") return "Buscar nos baixados";
    return "Buscar entre " + fmt(total()) + " jogos";
  }
  const caixaBusca = (cls) => `<label class="rt-busca ${cls || ""}">${svgLupa}<input class="rt-busca-in" value="${esc(R.tela === "jogos" ? R.busca : "")}" placeholder="${esc(textoBusca())}" autocomplete="off" spellcheck="false"><kbd>Ctrl K</kbd></label>`;
  const naBuscaRetro = () => { const a = document.activeElement; return !!(a && a.classList && a.classList.contains("rt-busca-in")); };
  function focarBusca(fim) {
    const i = raiz() && raiz().querySelector(".rt-busca-in"); if (!i) return;
    i.focus({ preventScroll: true });
    if (fim) { const n = i.value.length; i.setSelectionRange(n, n); } else i.select();
  }
  // a pessoa digitou na busca
  function digitou(t) {
    if (R.tela === "consoles") {   // na escolha de consoles: procura em todos e já mostra os resultados
      if (!t.trim()) return;
      R.busca = t; R.fonte = { tipo: "busca" }; R.filtro = "todos"; R.gi = 0; R.tela = "jogos"; montarLista(); telaJogos(true);
      return;
    }
    R.busca = t;
    if (R.fonte && R.fonte.tipo === "busca" && !t.trim()) { voltar(); focarBusca(); return; }   // apagou a busca geral: volta pros consoles
    R.gi = 0; montarLista(); atualizarLista();
  }
  document.addEventListener("input", (e) => { if (S.view === "retro" && e.target.classList && e.target.classList.contains("rt-busca-in")) digitou(e.target.value); });
  // Esc na busca: na busca geral volta pros consoles; dentro de um console limpa o que foi digitado e depois sai da busca
  function sairDaBusca() {
    const inp = document.activeElement;
    if (R.tela === "jogos" && R.fonte && R.fonte.tipo === "busca") { voltar(); return; }
    if (R.tela === "jogos" && R.busca) { R.busca = ""; inp.value = ""; R.gi = 0; montarLista(); atualizarLista(); return; }
    inp.blur();
  }

  // ---------- tela 1: carrossel ----------
  function telaConsoles() {
    const e = raiz();
    if (!R.montado || !e.querySelector(".rt-cena")) {
      const tinhaFoco = naBuscaRetro();
      e.innerHTML = `<div class="rt"><div class="rt-topo"><h2 class="rt-area">Retrô</h2>${caixaBusca()}</div>
        <div class="rt-cena">${R.itens.map((it, i) => `<div class="rt-pn rt-corte" data-ci="${i}"><div class="arte-slot"></div><div class="nome">${esc(it.nome)}</div></div>`).join("")}</div>
        <div class="rt-legenda"></div>
        <div class="rt-teclas">${dicas("consoles")}</div></div>`;
      R.montado = true;
      if (tinhaFoco) focarBusca(true);
    }
    posicionar();
  }
  // só o console da frente fica vivo (arte se mexendo e o vídeo do jogo); os do lado ficam parados. A arte de cada um é
  // criada uma vez e reaproveitada (trocar de vivo pra parado só troca uma classe, sem carregar as imagens de novo)
  let videoT;
  function posicionar() {
    const pos = { "0": "meio", "-1": "e1", "-2": "e2", "1": "d1", "2": "d2", "3": "d3" };
    document.querySelectorAll(".rt-pn").forEach((p) => {
      const i = +p.dataset.ci, rel = i - R.ci, cls = pos[rel] || "";
      const nova = "rt-pn rt-corte " + cls; if (p.className !== nova) p.className = nova;
      const slot = p.querySelector(".arte-slot");
      const queria = rel === 0 ? "vivo" : Math.abs(rel) <= 3 ? "parado" : "";
      if (slot.dataset.estado === queria) return;
      if (!queria) slot.innerHTML = "";
      else if (!slot.dataset.estado) slot.innerHTML = arte(R.itens[i].arte, queria === "parado");
      else { const a = slot.querySelector(".rt-arte"); if (a) a.classList.toggle("parada", queria === "parado"); const v = slot.querySelector("video"); if (v) v.remove(); }
      slot.dataset.estado = queria;
    });
    // vídeo do console da frente: só depois de parar nele (andando rápido, nenhum vídeo é criado e jogado fora)
    clearTimeout(videoT);
    videoT = setTimeout(() => {
      const slot = document.querySelector(`.rt-pn[data-ci="${R.ci}"] .arte-slot`), it = R.itens[R.ci];
      if (!slot || slot.dataset.estado !== "vivo" || slot.querySelector("video") || !it) return;
      const vid = videoDe(it);
      if (vid) slot.insertAdjacentHTML("beforeend", `<video class="rt-video" src="${esc(vid)}" autoplay muted loop playsinline oncanplay="this.classList.add('ok')" onerror="this.remove()"></video>`);
    }, 450);
    const it = R.itens[R.ci]; if (!it) return;
    const l = [[fmt(it.n) + " jogos", "a"]];
    if (it.tipo === "con") { if (it.npt) l.push([fmt(it.npt) + " em português", "pt"]); if (!permite("retro", it.id)) l.push(["Fora do seu plano", ""]); }
    $(".rt-legenda").innerHTML = `<p class="rt-fab">${esc([it.fab, it.ano].filter(Boolean).join(" · "))}</p><h2>${esc(it.nome)}</h2>${tags(l)}<p class="d">${esc(it.desc)}</p>`;
  }
  function moverConsole(d) { const n = Math.max(0, Math.min(R.itens.length - 1, R.ci + d)); if (n !== R.ci) { R.ci = n; som("roda"); posicionar(); } }
  function abrirItem(i) {
    const it = R.itens[i]; if (!it) return;
    som("ok");
    R.fonte = it.tipo === "con" ? { tipo: "con", id: it.id } : { tipo: it.tipo };
    R.busca = ""; R.filtro = "todos"; R.gi = 0; R.tela = "jogos"; montarLista(); render();
  }

  // ---------- tela 2: lista + painel ----------
  // ordem da busca: começa com o que foi digitado, palavra inteira, clássicos famosos, com capa, consoles mais jogados, em português
  const PRINC = ["snes", "megadrive", "n64", "psx", "nes", "gba", "neogeo", "mame", "fbneo", "mastersystem"];
  const notaBusca = ([g, c], b) => (g.n.toLowerCase().startsWith(b) ? 2 : 0) + (new RegExp("\\b" + b.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).test(g.n.toLowerCase()) ? 1 : 0) +
    (CLASSICOS.test(g.n) ? 4 : 0) + (g.c ? 1.5 : 0) + (PRINC.includes(c.id) ? 2 - PRINC.indexOf(c.id) * 0.1 : 0) + (g.pt ? 0.3 : 0);
  function montarLista() {
    const f = R.fonte; let l = [];
    if (!f) l = [];
    else if (f.tipo === "con") { const c = R.porCon[f.id]; l = c ? c.vis.map((g) => [g, c]) : []; }
    else if (f.tipo === "pt") l = emPortugues();
    else if (f.tipo === "recentes") l = recentes();
    else if (f.tipo === "pc") l = baixadosNoPc();
    else if (f.tipo === "busca") {
      const b = R.busca.trim().toLowerCase();
      for (const c of consoles()) for (const g of c.vis) if (g.n.toLowerCase().includes(b)) l.push([g, c]);
      l.sort((x, y) => notaBusca(y, b) - notaBusca(x, b) || x[0].n.localeCompare(y[0].n));
    }
    // busca dentro de um console (ou de Em português, Baixados, Recentes): só os jogos com esse nome, os clássicos primeiro
    const b = R.busca.trim().toLowerCase();
    if (b && f && f.tipo !== "busca") {
      l = l.filter(([g]) => g.n.toLowerCase().includes(b));
      l.sort((x, y) => notaBusca(y, b) - notaBusca(x, b) || x[0].n.localeCompare(y[0].n));
    }
    if (R.filtro === "pt") l = l.filter(([g]) => g.pt);
    if (R.filtro === "pc") l = l.filter(([g]) => noPc(g));
    R.lista = l; R.gi = Math.max(0, Math.min(R.gi, l.length - 1));
  }
  function tituloFonte() {
    const f = R.fonte || {};
    if (f.tipo === "con") { const c = R.porCon[f.id]; return [c ? c.nome : "", (INFO[f.id] || [""])[0]]; }
    if (f.tipo === "pt") return ["Em português", "PT-BR"];
    if (f.tipo === "recentes") return ["Continue jogando", "Recentes"];
    if (f.tipo === "pc") return ["Baixados", "No PC"];
    return ["Busca", "Busca"];   // o que foi digitado aparece na própria caixa de busca, embaixo
  }
  const contagem = () => `${fmt(R.lista.length)} ${R.lista.length === 1 ? "jogo" : "jogos"}`;
  const svgVoltaR = `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>`;
  function telaJogos(focar) {
    const [tit] = tituloFonte();
    const tinhaFoco = focar || naBuscaRetro();
    const filtros = R.fonte && R.fonte.tipo === "con" ? [["todos", "Todos"], ["pt", "Em português"], ["pc", "No PC"]] : R.fonte && (R.fonte.tipo === "busca" || R.fonte.tipo === "pc") ? [] : [["todos", "Todos"], ["pc", "No PC"]];
    // "< Retrô" no lugar do título da área: mostra onde a pessoa está e volta pros consoles
    raiz().innerHTML = `<div class="rt"><button class="rt-area rt-volta" data-rvoltar title="Voltar pros consoles (Esc)">${svgVoltaR}Retrô</button>
      <p class="rt-tit">${esc(tit)}<em>${contagem()}</em></p>
      ${caixaBusca("na-lista")}
      ${filtros.length ? `<div class="rt-filtros">${filtros.map(([v, r]) => `<button class="${R.filtro === v ? "on" : ""}" data-rf="${v}">${r}</button>`).join("")}</div>` : ""}
      <div class="rt-lista roda"></div><div class="rt-pj rt-corte"></div>
      <div class="rt-teclas">${dicas("jogos")}</div></div>`;
    R.montado = false;
    desenharLista(); desenharPainel(true);
    if (tinhaFoco) focarBusca(true);
  }
  // só a lista e o painel mudam enquanto digita (a caixa de busca fica, sem perder o que está sendo escrito)
  function atualizarLista() {
    const em = document.querySelector("#v-retro .rt-tit em"); if (em) em.textContent = contagem();
    const el = $(".rt-lista"); if (el) el.innerHTML = "";
    desenharLista(); desenharPainel(true);
  }
  // roda de logos: o jogo escolhido grande no meio, os vizinhos menores e apagados em arco.
  // Os elementos são reaproveitados (pela posição na lista) pra a roda girar com animação.
  const ALT = [150, 74, 62, 54, 46];
  function desenharLista() {
    const el = $(".rt-lista"); if (!el) return;
    el.classList.add("roda");
    if (!R.lista.length) { el.innerHTML = `<p class="vazio">${R.busca.trim() ? "Nenhum jogo com esse nome." : "Nenhum jogo aqui."}</p>`; return; }
    const v = el.querySelector(".vazio"); if (v) v.remove();
    const mostrarCon = R.fonte && R.fonte.tipo !== "con";
    const vivos = new Set();
    for (let d = -3; d <= 3; d++) {
      const i = R.gi + d; if (i < 0 || i >= R.lista.length) continue;
      const [g, c] = R.lista[i], a = Math.abs(d);
      let y = 0; for (let k = 1; k <= a; k++) y += ALT[k - 1] / 2 + ALT[k] / 2 + 16;
      if (d < 0) y = -y;
      let it = el.querySelector(`.lg[data-gi="${i}"]`);
      if (!it) {
        it = document.createElement("div"); it.className = "lg"; it.dataset.gi = i;
        const logo = g.m && g.m[2] ? midia(g, "logo") : "";
        it.innerHTML = (logo ? `<img src="${esc(logo)}" alt="${esc(g.n)}" onerror="this.outerHTML='<span class=nm>${esc(g.n).replace(/'/g, "&#39;")}</span>'">` : `<span class="nm">${esc(g.n)}</span>`) +
          `<span class="sub">${g.pt ? '<b>PT-BR</b>' : ""}${mostrarCon ? esc((INFO[c.id] || [c.nome])[0]) : ""}</span>`;
        // entra já na posição da ponta (sem atravessar a roda inteira)
        it.style.cssText = `--w:200px;--h:46px;--x:-72px;--y:${d < 0 ? -420 : 420}px;--o:0`;
        el.appendChild(it); void it.offsetWidth;
      }
      it.classList.toggle("sel", d === 0);
      it.style.cssText = `--w:${d === 0 ? 400 : 300 - a * 28}px;--h:${ALT[a]}px;--x:${-a * 18}px;--y:${y}px;--o:${d === 0 ? 1 : [0, .7, .45, .28, .14][a]}`;
      vivos.add(String(i));
    }
    el.querySelectorAll(".lg").forEach((x) => { if (!vivos.has(x.dataset.gi)) x.remove(); });
  }
  let artePendente;
  function desenharPainel(agora) {
    const el = $(".rt-pj"); if (!el) return;
    const par = R.lista[R.gi];
    if (!par) { el.innerHTML = ""; return; }
    const [g, c] = par;
    if (el.dataset.id !== g.id) {
      el.dataset.id = g.id;
      // banner do jogo, perto do nome, só com imagens originais. Criado só quando troca de jogo
      // (o texto embaixo é redesenhado durante o download, o banner não pisca).
      el.innerHTML = `<div class="rt-base">${bannerHtml(g, c)}<div class="t"></div></div>`;
      const fx = el.querySelector(".rt-banner");
      el.querySelectorAll(".rt-banner img").forEach((im) => {
        const ok = () => { im.classList.add("ok"); ajustarFaixa(fx); };
        im.onload = ok; im.onerror = () => { im.remove(); ajustarFaixa(fx); }; if (im.complete && im.naturalWidth) ok();
      });
      // já pede as capas dos vizinhos na roda, pra trocar sem esperar
      for (const k of [R.gi + 1, R.gi - 1, R.gi + 2]) { const v = R.lista[k]; const u = v && caixaUrl(v[0]); if (u) (new Image()).src = u; }
    }
    const t = el.querySelector(".rt-base .t"); if (!t) return;
    const p = R.prog[g.id];
    const alts = (g.alts || []).filter((id) => R.porId[id]);
    t.innerHTML = `<p class="rt-fab">${esc([c.nome, g.ano].filter(Boolean).join(" · "))}</p><h2>${esc(g.n)}</h2>
      ${tags([[g.g ? g.g.split(/\s*[,/]\s*/)[0] : "", "a"], [g.pt ? "Em português" : "", "pt"], [noPc(g) ? "No PC" : ""]])}
      ${g.d ? `<p class="d">${esc(g.d)}</p>` : ""}
      <div class="rt-acoes">${botaoJogar(g)}<button class="rt-sec rt-cfg" data-rconfig="${c.id}" title="Imagem, resolução e formato de ${esc(c.nome)}">${svgCfg}Configurações</button>${noPc(g) && !(p && p.fase === "baixando") ? `<button class="rt-sec" data-rapagar="${g.id}" title="Apaga o jogo do PC. O save continua guardado.">Apagar do PC <small>${tam(g.b)}</small></button>` : ""}${alts.length ? `<span class="rt-versoes">Outras versões:${alts.map((id) => `<button data-rjogar="${id}">${esc(rotuloVersao(R.porId[id][0], g))}</button>`).join("")}</span>` : ""}</div>
      ${p && p.fase === "erro" ? `<p class="rt-erro">${esc(p.erro)}</p>` : `<p class="rt-dica-sair">Pra sair do jogo: ${sairDica()}</p>`}`;
  }
  // telas de gameplay do jogo passando uma a uma (painel inteiro, zoom lento)
  const midia = (g, tipo) => R.dados.midia + (g.mid || g.id) + "_" + tipo + (tipo === "3d" || tipo === "logo" ? ".webp" : ".jpg");
  function telas(g) {
    const n = g.m[0], dur = n * 4;
    return `<div class="rt-telas" style="--dur:${dur}s">${Array.from({ length: n }, (_, i) =>
      `<img src="${esc(midia(g, "t" + i))}" alt="" style="animation-delay:${i * 4 - 0.01}s;${n === 1 ? "opacity:1;animation:none" : ""}" onerror="this.remove()">`).join("")}</div>`;
  }
  function botaoJogar(g) {
    const con = (R.porId[g.id] || [])[1];
    if (con && !permite("retro", con.id)) return botaoUpgrade();
    const p = R.prog[g.id];
    if (p && p.fase === "baixando") {
      const pc = p.total ? Math.min(100, Math.floor((p.baixado / p.total) * 100)) : 0;
      return `<div class="prog"><div class="bar"><i style="width:${pc}%"></i></div><div class="nums"><span>Baixando ${p.total ? tam(p.baixado) + " de " + tam(p.total) : ""}</span><em>${p.motor ? "Primeira vez: baixando o emulador junto" : ""}</em></div></div><button class="rt-sec" data-rcancelar="${g.id}">Cancelar</button>`;
    }
    if (p && p.fase === "abrindo") return `<button class="play" disabled>${svgPlay}Abrindo...</button>`;
    return `<button class="play" data-rjogar="${g.id}">${svgPlay}Jogar${noPc(g) ? "" : ` <small>${tam(g.b)}</small>`}</button>`;
  }
  function rotuloVersao(v, principal) {
    if (principal.pt && !v.pt) return "Original";
    const extra = (v.a.match(/\(([^)]+)\)/g) || []).join(" ").replace(/[()]/g, "");
    return extra || v.a.replace(/\.[^.]+$/, "");
  }
  function moverJogo(d) {
    if (!R.lista.length) return;
    const n = Math.max(0, Math.min(R.lista.length - 1, R.gi + d));
    if (n !== R.gi) { R.gi = n; som("roda"); desenharLista(); desenharPainel(false); }
  }
  function voltar() { som("voltar"); R.tela = "consoles"; R.busca = ""; render(); }

  function render() {
    const e = raiz(); if (!e) return;
    if (!R.dados) { e.innerHTML = `<div class="rt"><div class="rt-topo"><h2 class="rt-area">Retrô</h2></div><p class="rt-carregando">${R.pedido ? "Carregando os jogos retrô..." : ""}</p></div>`; R.montado = false; return; }
    if (R.tela === "jogos") telaJogos(); else telaConsoles();
  }


  // ---------- configurações de imagem por console ----------
  // Cada opção vira linhas pro retroarch (ra) e/ou opções do núcleo (nucleo); o programa aplica ao abrir o jogo.
  const HW = new Set(["pcsx2", "swanstation", "mupen64plus_next", "flycast", "desmume", "citra"]);   // desenham com aceleração (glcore)
  const RES = {
    ps2: (n) => ({ pcsx2_upscale_multiplier: String(n) }),
    psx: (n) => ({ swanstation_GPU_ResolutionScale: String(n), swanstation_GPU_Renderer: "Auto" }),
    n64: (n) => ({ "mupen64plus-parallel-rdp-upscaling": (n >= 4 ? 4 : n) + "x", "mupen64plus-EnableNativeResFactor": String(n) }),
    dreamcast: (n) => ({ reicast_internal_resolution: 640 * n + "x" + 480 * n }),
    naomi: (n) => ({ reicast_internal_resolution: 640 * n + "x" + 480 * n }),
    atomiswave: (n) => ({ reicast_internal_resolution: 640 * n + "x" + 480 * n }),
    nds: (n) => ({ desmume_internal_resolution: 256 * n + "x" + 192 * n, desmume_opengl_mode: n > 1 ? "enabled" : "disabled" }),
    "3ds": (n) => ({ citra_resolution_factor: n + "x" }),
  };
  function opcoesDe(c) {
    const l = [
      { id: "filtro", nome: "Imagem", valores: [["nitido", "Nítida (pixel puro)"], ["suave", "Suave"], ["crt", "TV antiga"]], padrao: RES[c.id] ? "suave" : "nitido",
        dica: "TV antiga imita as linhas de uma TV de tubo, como era na época." },
      { id: "formato", nome: "Formato", valores: [["original", "Original"], ["esticar", "Esticar na tela toda"]], padrao: "original",
        dica: "Original mantém o formato do console (sem achatar os personagens)." },
    ];
    if (RES[c.id]) l.push({ id: "res", nome: "Resolução", valores: [["1", "Original"], ["2", "2x"], ["3", "3x (1080p)"], ["4", "4x (2K)"]], padrao: "2",
      dica: "Mais alta deixa o jogo mais nítido, mas pesa mais. Se travar, volte para 2x ou Original." });
    if (c.id === "ps2") l.push({ id: "wide", nome: "Widescreen 16:9", valores: [["sim", "Ligado"], ["nao", "Desligado"]], padrao: "sim",
      dica: "Nos jogos que suportam, a cena fica mais larga e ocupa a tela toda." });
    l.push({ id: "fps", nome: "Mostrar FPS", valores: [["nao", "Desligado"], ["sim", "Ligado"]], padrao: "nao" });
    return l;
  }
  const valoresDe = (c) => { const s = (R.opcoes || {})[c.id] || {}, v = {}; for (const o of opcoesDe(c)) v[o.id] = s[o.id] != null ? s[o.id] : o.padrao; return v; };
  function confDe(c) {
    const v = valoresDe(c), ra = {}, nucleo = {};
    ra.video_smooth = v.filtro === "suave" ? "true" : "false";
    if (v.filtro === "crt") {
      const sl = HW.has(c.core);
      ra.video_shader_enable = "true";
      ra.video_shader = "{pacote}\\shaders\\" + (sl ? "shaders_slang\\crt-easymode.slangp" : "shaders_glsl\\crt-easymode.glslp");
    } else ra.video_shader_enable = "false";
    if (v.formato === "esticar") { ra.video_aspect_ratio_auto = "false"; ra.aspect_ratio_index = "24"; }
    ra.fps_show = v.fps === "sim" ? "true" : "false";
    if (RES[c.id]) Object.assign(nucleo, RES[c.id](+v.res || 1));
    if (c.id === "ps2") { nucleo.pcsx2_aspect_ratio = v.wide === "sim" ? "1" : "0"; nucleo.pcsx2_enable_widescreen_patches = v.wide === "sim" ? "enabled" : "disabled"; }
    Object.assign(ra, TECLADO_SEM_ATALHOS, MENU_LIMPO, ANALOGICO.has(c.id) ? TECLADO_ANALOGICO : {}, bindsDe(c.id));   // teclado, menu F1 e as teclas trocadas
    return { ra, nucleo };
  }
  function abrirConfig(cid) {
    const c = R.porCon[cid]; if (!c) return;
    const v = valoresDe(c), os = opcoesDe(c);
    $("#o-sub").textContent = c.nome + ": vale para todos os jogos desse console.";
    $("#o-l").innerHTML = `<div class="o-g">` + os.map((op) => `<div class="op largo" data-op="${esc(op.id)}"><div class="op-n">${esc(op.nome)}${op.dica ? `<small>${esc(op.dica)}</small>` : ""}</div><div class="seg">${op.valores.map(([val, r]) =>
      `<button class="${String(v[op.id]) === String(val) ? "on" : ""}" data-v="${esc(val)}">${esc(r)}</button>`).join("")}</div></div>`).join("") + `</div>`;
    $("#o-port").classList.add("hidden");   // (o cartão das configurações completas é só dos jogos nativos)
    $("#opc .o-corpo").scrollTop = 0;
    $("#opc").classList.remove("hidden");
    $("#o-sim").onclick = () => {
      const out = {}; document.querySelectorAll("#o-l .op").forEach((o) => { const b = o.querySelector("button.on"); if (b) out[o.dataset.op] = b.dataset.v; });
      R.opcoes = R.opcoes || {}; R.opcoes[cid] = out;
      $("#opc").classList.add("hidden"); enviar("retroSalvarOpcoes", { id: cid, valores: out });
    };
    $("#o-nao").onclick = () => $("#opc").classList.add("hidden");
  }

  // ---------- jogar ----------
  // jogo já no PC: a entrada no jogo (portal + carregando) começa na hora; se precisa baixar antes, ela começa quando o
  // programa avisar que abriu (entrada.js recebeu)
  function jogar(id) {
    if (typeof Pausa !== "undefined" && Pausa.aberta) return;   // (menu de pausa aberto: o jogo já está aberto atrás dele)
    const par = R.porId[id];
    if (par && noPc(par[0]) && typeof Entrada !== "undefined") {
      const b = document.querySelector(`#v-retro [data-rjogar="${CSS.escape(id)}"]`), r = b ? b.getBoundingClientRect() : null;
      Entrada.abrir(Object.assign(entradaDe(id), r ? { x: r.left + r.width / 2, y: r.top + r.height / 2 } : {}));
    } else som("jogar");
    R.prog[id] = { fase: "abrindo" }; atualizarJogo(id);
    const vai = () => enviar("retroJogar", { id, conf: par ? confDe(par[1]) : null });
    // 1ª vez no retrô: segura na tela de Carregando pra ler o "Como jogar" (se voltar antes, não abre)
    if (par && noPc(par[0]) && typeof Entrada !== "undefined" && typeof primeiraVez === "function" && primeiraVez("retro"))
      setTimeout(() => { if (Entrada.ativa) vai(); else { delete R.prog[id]; atualizarJogo(id); } }, ESPERA_COMO_JOGAR);
    else vai();
  }
  // ---------- teclado no RetroArch ----------
  // Teclas do retroarch.cfg do pacote: setas = direcional, Z/X/A/S = botões de baixo/direita/esquerda/cima, Q/W = L/R,
  // Enter = Start, F1 = menu, Esc = sai. O pacote deixava o analógico e o L2/R2 sem tecla (N64, PS1, PS2, Dreamcast e 3DS
  // não andavam no teclado) e atalhos de uma tecla só (Espaço acelerava o jogo, H reiniciava, P pausava...). Vai a cada
  // jogo no cfg extra (confDe -> "ra"), sem mexer no pacote.
  const TECLADO_SEM_ATALHOS = {
    input_toggle_fast_forward: "nul", input_hold_fast_forward: "nul", input_hold_slowmotion: "nul", input_frame_advance: "nul",
    input_netplay_game_watch: "nul", input_reset: "nul", input_pause_toggle: "nul", input_movie_record_toggle: "nul",
    input_cheat_index_minus: "nul", input_cheat_index_plus: "nul", input_cheat_toggle: "nul",
    input_shader_next: "nul", input_shader_prev: "nul", input_shader_toggle: "nul",
    // o pacote fecha o jogo com Select + Start no controle (quit combo 4) e abre o menu dele com L3 + R3 (combo 2): o
    // Select + Start agora é o menu do Overbox (Pausa.cs), que abria e o jogo fechava junto
    input_quit_gamepad_combo: "0", input_menu_toggle_gamepad_combo: "0",
  };
  // menu do RetroArch (F1) mais limpo: sem o jogo aparecendo por trás, sem a borda xadrez, sem relógio e só com
  // Continuar, Reiniciar, Salvar/carregar e Controles (o pacote só tem o estilo RGUI; os outros pedem arquivos que ele não traz)
  const MENU_LIMPO = {
    menu_rgui_transparency: "false", rgui_background_filler_thickness_enable: "false", rgui_border_filler_enable: "false",
    rgui_border_filler_thickness_enable: "false", menu_timedate_enable: "false",
    quick_menu_show_options: "false", quick_menu_show_take_screenshot: "false", quick_menu_show_start_recording: "false",
    quick_menu_show_recording: "false", quick_menu_show_streaming: "false", quick_menu_show_cheats: "false",
    quick_menu_show_information: "false", quick_menu_show_core_options_flush: "false",
    menu_show_latency: "false", menu_show_rewind: "false", menu_show_information: "false", menu_show_help: "false",
    menu_show_reboot: "false", menu_show_shutdown: "false",
  };
  const ANALOGICO = new Set(["n64", "psx", "ps2", "dreamcast", "3ds"]);
  const TECLADO_ANALOGICO = {   // setas também no analógico esquerdo; IJKL no direito (botões C do N64); C e V = L2 e R2 (Z do N64)
    input_player1_l_y_minus: "up", input_player1_l_y_plus: "down", input_player1_l_x_minus: "left", input_player1_l_x_plus: "right",
    input_player1_r_y_minus: "i", input_player1_r_y_plus: "k", input_player1_r_x_minus: "j", input_player1_r_x_plus: "l",
    input_player1_l2: "c", input_player1_r2: "v",
  };
  // ---------- trocar teclas e botões (tela Controles do menu de pausa, pausa.js) ----------
  // Cada console tem a lista dos botões dele (o nome no console + a função do RetroArch). O que a pessoa escolhe fica em
  // localStorage "overbox_teclas" ({console: {função: {k: tecla no nome do RetroArch, c: botão do controle no mapa
  // padrão}}}) e vai pro emulador quando o jogo abre (confDe): teclado pelo nome da tecla, controle pelo número do botão
  // no SDL2 (o leitor de controle do RetroArch do pacote), igual em qualquer controle (Xbox, PlayStation, genérico).
  const FUNCOES = ["b", "a", "y", "x", "l", "r", "l2", "r2", "start", "select"];
  const TECLA_PADRAO = { b: "z", a: "x", y: "a", x: "s", l: "q", r: "w", l2: "c", r2: "v", start: "enter", select: "rshift" };
  const BOTAO_PADRAO = { b: 0, a: 1, y: 2, x: 3, l: 4, r: 5, l2: 6, r2: 7, select: 8, start: 9 };
  const SDL = { 0: "0", 1: "1", 2: "2", 3: "3", 4: "9", 5: "10", 8: "4", 9: "6", 10: "7", 11: "8" };   // (6 e 7 = gatilhos: eixos +4 e +5)
  const GEN = (an) => [["b", "Botão de baixo"], ["a", "Botão da direita"], ["y", "Botão da esquerda"], ["x", "Botão de cima"], ["l", "L"], ["r", "R"]]
    .concat(an ? [["l2", "L2"], ["r2", "R2"]] : []).concat([["start", "Start"], ["select", "Select"]]);
  const SNES = [["b", "B"], ["a", "A"], ["y", "Y"], ["x", "X"], ["l", "L"], ["r", "R"], ["start", "Start"], ["select", "Select"]];
  const NES = [["b", "B"], ["a", "A"], ["start", "Start"], ["select", "Select"]];
  const NINT = [["a", "A"], ["b", "B"], ["x", "X"], ["y", "Y"], ["l", "L"], ["r", "R"], ["start", "Start"], ["select", "Select"]];
  const BOTOES = {
    snes: SNES, sufami: SNES, nes: NES, gb: NES, gbc: NES, gba: NES.slice(0, 2).concat([["l", "L"], ["r", "R"]], NES.slice(2)),
    psx: [["b", "✕"], ["a", "○"], ["y", "□"], ["x", "△"], ["l", "L1"], ["r", "R1"], ["l2", "L2"], ["r2", "R2"], ["start", "Start"], ["select", "Select"]],
    n64: [["b", "A"], ["y", "B"], ["l2", "Z"], ["l", "L"], ["r", "R"], ["start", "Start"]],
    dreamcast: [["b", "A"], ["a", "B"], ["y", "X"], ["x", "Y"], ["l2", "Gatilho L"], ["r2", "Gatilho R"], ["start", "Start"]],
    "3ds": NINT, nds: NINT,
  };
  BOTOES.ps2 = BOTOES.psx;
  const botoesDe = (cid) => BOTOES[cid] || GEN(ANALOGICO.has(cid));
  const lerTeclas = () => { try { return JSON.parse(localStorage.getItem("overbox_teclas") || "{}") || {}; } catch (e) { return {}; } };
  function teclasDe(cid) {   // {função: {k, c}} já com o padrão no que a pessoa não trocou
    const s = lerTeclas()[cid] || {}, o = {};
    for (const f of FUNCOES) o[f] = { k: (s[f] && s[f].k) || TECLA_PADRAO[f], c: s[f] && s[f].c != null ? s[f].c : BOTAO_PADRAO[f] };
    return o;
  }
  // troca a tecla (tipo "k") ou o botão ("c") de uma função; se outra função do console já usava, as duas trocam entre si
  function trocarTecla(cid, fn, tipo, valor) {
    const t = lerTeclas(), atual = teclasDe(cid), s = t[cid] || (t[cid] = {});
    const usadas = botoesDe(cid).map((x) => x[0]);
    const outra = usadas.find((f) => f !== fn && atual[f][tipo] === valor);
    if (outra) { s[outra] = s[outra] || {}; s[outra][tipo] = atual[fn][tipo]; }
    s[fn] = s[fn] || {}; s[fn][tipo] = valor;
    try { localStorage.setItem("overbox_teclas", JSON.stringify(t)); } catch (e) {}
    return outra || "";
  }
  function teclasPadrao(cid) { const t = lerTeclas(); delete t[cid]; try { localStorage.setItem("overbox_teclas", JSON.stringify(t)); } catch (e) {} }
  // linhas do cfg do RetroArch com o que a pessoa trocou (nada trocado: fica o do pacote)
  function bindsDe(cid) {
    const s = lerTeclas()[cid]; if (!s || !Object.keys(s).length) return {};
    const t = teclasDe(cid), ra = {}, mexeuControle = FUNCOES.some((f) => s[f] && s[f].c != null);
    for (const f of FUNCOES) {
      ra["input_player1_" + f] = t[f].k;
      if (!mexeuControle) continue;
      const c = t[f].c;
      if (c === 6 || c === 7) { ra["input_player1_" + f + "_axis"] = c === 6 ? "+4" : "+5"; ra["input_player1_" + f + "_btn"] = "nul"; }
      else { ra["input_player1_" + f + "_btn"] = SDL[c] != null ? SDL[c] : "nul"; ra["input_player1_" + f + "_axis"] = "nul"; }
    }
    return ra;
  }
  // tecla apertada (KeyboardEvent) -> nome no RetroArch; F1, F11 e Esc ficam de fora (menu, tela cheia e sair)
  const TECLA_RA = { Enter: "enter", NumpadEnter: "kp_enter", Space: "space", ShiftLeft: "shift", ShiftRight: "rshift", ControlLeft: "ctrl", ControlRight: "rctrl",
    AltLeft: "alt", AltRight: "ralt", Tab: "tab", Backspace: "backspace", ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right",
    Comma: "comma", Period: "period", Slash: "slash", Semicolon: "semicolon", Minus: "minus", Equal: "equals", BracketLeft: "leftbracket",
    BracketRight: "rightbracket", Backquote: "backquote", Quote: "quote", Backslash: "backslash", Insert: "insert", Delete: "del", Home: "home",
    End: "end", PageUp: "pageup", PageDown: "pagedown" };
  function teclaRA(e) {
    const c = e.code || "";
    if (/^Key[A-Z]$/.test(c)) return c.slice(3).toLowerCase();
    if (/^Digit\d$/.test(c)) return "num" + c.slice(5);
    if (/^Numpad\d$/.test(c)) return "keypad" + c.slice(6);
    if (/^F([2-9]|10|12)$/.test(c)) return c.toLowerCase();
    return TECLA_RA[c] || "";
  }
  const NOME_TECLA = { enter: "Enter", kp_enter: "Enter", space: "Espaço", shift: "Shift", rshift: "Shift dir.", ctrl: "Ctrl", rctrl: "Ctrl dir.", alt: "Alt", ralt: "Alt Gr",
    tab: "Tab", backspace: "Backspace", up: "↑", down: "↓", left: "←", right: "→", comma: ",", period: ".", slash: ";", semicolon: "Ç", minus: "-",
    equals: "=", leftbracket: "´", rightbracket: "[", backquote: "'", quote: "~", backslash: "]", insert: "Insert", del: "Delete", home: "Home", end: "End",
    pageup: "Page Up", pagedown: "Page Down", nul: "nenhuma" };
  const nomeTecla = (k) => NOME_TECLA[k] || (/^num\d$/.test(k) ? k.slice(3) : /^keypad\d$/.test(k) ? "Num " + k.slice(6) : /^f\d+$/.test(k) ? k.toUpperCase() : String(k).toUpperCase());
  const NOME_BOTAO = {
    ps: ["✕", "○", "□", "△", "L1", "R1", "L2", "R2", "Share", "Options", "L3", "R3"],
    xbox: ["A", "B", "X", "Y", "LB", "RB", "LT", "RT", "View", "Menu", "LS", "RS"],
    nintendo: ["B", "A", "Y", "X", "L", "R", "ZL", "ZR", "−", "+", "LS", "RS"],
  };
  const nomeBotao = (c, tipo) => (NOME_BOTAO[tipo] || NOME_BOTAO.xbox)[c] || "?";

  // quadro "Como jogar" de cada tipo de console (botões pela posição: Z baixo, X direita, A esquerda, S cima)
  const TROCAR_RETRO = ["trocar", "[F1] (ou Select + Start no controle) abre o menu do Overbox: salvar, carregar e controles. [Esc] fecha o jogo."];
  function controlesRetro(cid) {
    if (cid === "n64") return [["teclado", "Setas: andar. [Z]: A. [A]: B. [C]: Z. [Q] e [W]: L e R. [Enter]: Start."],
      ["teclado", "[I] [J] [K] [L]: botões C, que mexem a câmera."], TROCAR_RETRO];
    if (cid === "psx" || cid === "ps2") return [["teclado", "Setas: andar. [Z]: xis. [X]: bola. [A]: quadrado. [S]: triângulo. [Q] e [W]: L1 e R1. [C] e [V]: L2 e R2. [Enter]: Start."],
      ["teclado", "[I] [J] [K] [L]: analógico direito, que mexe a câmera."], TROCAR_RETRO];
    if (cid === "dreamcast") return [["teclado", "Setas: andar. [Z]: A. [X]: B. [A]: X. [S]: Y. [C] e [V]: gatilhos L e R. [Enter]: Start."], TROCAR_RETRO];
    if (cid === "3ds") return [["teclado", "Setas: andar. [X]: A. [Z]: B. [S]: X. [A]: Y. [Q] e [W]: L e R. [Enter]: Start."],
      ["teclado", "[I] [J] [K] [L]: C-stick."], TROCAR_RETRO];
    return [["teclado", "Setas: direcional. [X] e [Z]: botões principais. [S] e [A]: os outros. [Q] e [W]: L e R. [Enter]: Start."], TROCAR_RETRO];
  }
  // a tela de entrada de um jogo retrô: a tela do jogo (ou a tela de título, ou a capa) em tela cheia, pixelada
  function entradaDe(id) {
    const par = R.porId[id]; if (!par) return null;
    const [g, c] = par, sis = g.cs || c.capas;
    const arte = g.m && g.m[0] ? midia(g, "t0") : g.c ? thumb(sis, "Snaps", g.c) : capaUrl(g);
    return { id, nome: g.n, sub: c.nome, arte, pixel: true, controles: controlesRetro(c.id) };
  }
  function atualizarJogo(id) { const par = R.lista[R.gi]; if (R.tela === "jogos" && par && par[0].id === id) desenharPainel(true); }

  // ---------- teclado, mouse e controle ----------
  function tecla(k) {
    if (S.view !== "retro" || !R.dados) return false;
    if (R.tela === "consoles") {
      if (k === "ArrowRight") moverConsole(1); else if (k === "ArrowLeft") moverConsole(-1);
      else if (k === "Enter" || k === " " || k === "ArrowDown") abrirItem(R.ci); else return false;
      return true;
    }
    if (k === "ArrowDown") moverJogo(1); else if (k === "ArrowUp") moverJogo(-1);
    else if (k === "PageDown") moverJogo(10); else if (k === "PageUp") moverJogo(-10);
    else if (k === "Home") moverJogo(-1e9); else if (k === "End") moverJogo(1e9);
    else if (k === "Enter") { const par = R.lista[R.gi]; if (par) jogar(par[0].id); }
    else if (k === "Escape" || k === "Backspace") voltar();
    else return false;
    return true;
  }
  document.addEventListener("keydown", (e) => {
    if (S.view !== "retro") return;
    const naBusca = naBuscaRetro();
    if (naBusca && !["ArrowDown", "ArrowUp", "Enter", "Escape"].includes(e.key)) return;
    if (naBusca && e.key === "Escape") { sairDaBusca(); e.preventDefault(); return; }
    // na escolha de consoles: ↓ ou Enter sai da busca e volta pro carrossel
    if (naBusca && R.tela === "consoles") { if (e.key === "ArrowDown" || e.key === "Enter") { document.activeElement.blur(); e.preventDefault(); } return; }
    if (naBusca && e.key === "Enter" && R.tela === "jogos") { document.activeElement.blur(); e.preventDefault(); return; }
    if (e.ctrlKey || e.altKey) return;
    if (tecla(e.key)) e.preventDefault();
  });
  let rodaT = 0;
  document.addEventListener("wheel", (e) => {
    if (S.view !== "retro" || !R.dados || !e.target.closest("#v-retro")) return;
    const agora = Date.now();
    if (R.tela === "consoles") { if (agora - rodaT < 260) return; rodaT = agora; moverConsole(e.deltaY > 0 || e.deltaX > 0 ? 1 : -1); }
    else if (e.target.closest(".rt-lista")) { if (agora - rodaT < 40) return; rodaT = agora; moverJogo(e.deltaY > 0 ? 1 : -1); }
  }, { passive: true });
  function clique(e) {
    if (S.view !== "retro") return false;
    if (e.target.closest("[data-rvoltar]")) { voltar(); return true; }
    if (e.target.closest(".rt-busca")) return true;   // clique na caixa de busca: só foca nela
    const cf = e.target.closest("[data-rconfig]"); if (cf) { som("ok"); abrirConfig(cf.dataset.rconfig); return true; }
    const ca = e.target.closest("[data-rcancelar]"); if (ca) { som("voltar"); enviar("retroCancelar", { id: ca.dataset.rcancelar }); return true; }
    const ap = e.target.closest("[data-rapagar]");
    if (ap) { som("ok"); const par = R.porId[ap.dataset.rapagar]; confirmar("Apagar " + (par ? par[0].n : "o jogo") + " do PC?", "O jogo sai do seu PC (" + (par ? tam(par[0].b) : "") + "). Seu save continua guardado e dá pra baixar de novo quando quiser.", () => enviar("retroApagar", { id: ap.dataset.rapagar }), "Apagar"); return true; }
    const j = e.target.closest("[data-rjogar]"); if (j) { jogar(j.dataset.rjogar); return true; }
    const p = e.target.closest(".rt-pn"); if (p) { const i = +p.dataset.ci; if (i === R.ci) abrirItem(i); else { R.ci = i; som("roda"); posicionar(); } return true; }
    const it = e.target.closest(".rt-lista .lg"); if (it) { const i = +it.dataset.gi; if (i !== R.gi) { R.gi = i; som("roda"); desenharLista(); desenharPainel(true); } return true; }
    const f = e.target.closest("[data-rf]"); if (f) { som("ok"); R.filtro = f.dataset.rf; R.gi = 0; montarLista(); telaJogos(); return true; }
    return false;
  }
  document.addEventListener("dblclick", (e) => { const it = S.view === "retro" && e.target.closest(".rt-lista .lg"); if (it) { const par = R.lista[+it.dataset.gi]; if (par) jogar(par[0].id); } });
  // dicas de teclas/botões no rodapé (mudam sozinhas entre teclado e o controle ligado)
  const D = (a, txt) => { const h = Controle.dica(a); return h ? `<span>${h}${txt}</span>` : ""; };
  function dicas(tela) {
    if (tela === "consoles") return D("ed", "Console") + D("ok", "Abrir") + (Controle.usando ? `<span>${Controle.dica("lb")}${Controle.dica("rb")}Abas</span>` : `<span><b>Ctrl K</b>Buscar</span>`);
    return D("cb", "Jogo") + D("ok", "Jogar") + D("x", "Configurações") + D("voltar", "Consoles");
  }
  function sairDica() {
    if (!Controle.usando) return "<b>Esc</b> no teclado ou <b>Start</b>+<b>Select</b> no controle.";
    return Controle.sairTxt().split(/ \+ | e /).map((x) => `<b>${esc(x)}</b>`).join("+") + " juntos no controle.";
  }
  document.addEventListener("controle", () => {
    const el = $(".rt-teclas"); if (el) el.innerHTML = dicas(R.tela);
    if (S.view === "retro" && R.tela === "jogos") desenharPainel(true);
  });

  function receber(m) {
    if (m.tipo === "retro") { carregar(m); return true; }
    if (m.tipo === "retroDisco") {
      R.baixados = new Set(m.baixados || []); R.disco = m;
      discoAjustes();
      if (R.dados) { const ci = R.itens[R.ci]; montarItens(); if (ci) { const n = R.itens.findIndex((x) => x.tipo === ci.tipo && x.id === ci.id); if (n >= 0) R.ci = n; } R.montado = false; if (R.tela === "jogos") { const id = (R.lista[R.gi] || [{}])[0].id; montarLista(); const k = R.lista.findIndex((x) => x[0].id === id); R.gi = Math.max(0, k); } render(); }
      return true;
    }
    if (m.tipo !== "retroProg") return false;
    if (m.fase === "erro" && !(R.prog[m.id] && R.prog[m.id].fase === "erro")) som("erro");
    R.prog[m.id] = m;
    const par = R.porId[m.id];
    if (m.fase === "cancelado") { delete R.prog[m.id]; atualizarJogo(m.id); toast("Download cancelado."); return true; }
    if (m.fase === "aberto") {
      delete R.prog[m.id];
      if (par) { R.baixados.add(par[0].p + "/" + par[0].a); R.jogados[m.id] = { v: ((R.jogados[m.id] || {}).v || 0) + 1, u: Date.now() / 1000 }; }
      toast("Abrindo " + (par ? par[0].n : "o jogo") + ". Pra sair: " + (Controle.usando ? Controle.sairTxt() + " juntos." : "Esc ou Start + Select."));
      if (!R.itens.some((x) => x.tipo === "recentes")) { montarItens(); R.montado = false; }
      enviar("retroDisco");   // atualiza Baixados e o espaço usado
    }
    atualizarJogo(m.id);
    return true;
  }
  function discoAjustes() {
    const el = $("#retro-disco"); if (!el || !R.disco) return;
    const n = R.dados ? baixadosNoPc().length : 0;
    el.innerHTML = R.disco.total ? `${fmt(n)} ${n === 1 ? "jogo" : "jogos"} no PC e o emulador, ocupando ${tam(R.disco.total)} (o emulador sozinho: ${tam(R.disco.motor)}).` : "Nenhum jogo retrô no PC ainda.";
    const b = $("#retro-apagar"); if (b) b.disabled = !R.disco.total;
  }
  function entrar() { if (!R.dados && !R.pedido) { R.pedido = true; enviar("retro"); } render(); }
  const buscar = (t) => digitou(t);
  function fecharFicha() { return false; }
  // engrenagem, igual à das configurações do jogo na Biblioteca
  const svgCfg = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`;
  return { discoAjustes, entrar, receber, clique, buscar, fecharFicha, render, tecla, focarBusca, entradaDe, controlesRetro, confDe: (cid) => (R.porCon[cid] ? confDe(R.porCon[cid]) : null),
    // imagem do console (menu de pausa > Imagem): as mesmas opções da engrenagem do console
    opcoesCon: (cid) => (R.porCon[cid] ? { lista: opcoesDe(R.porCon[cid]), valores: valoresDe(R.porCon[cid]) } : null),
    salvarOpcao: (cid, id, v) => { const c = R.porCon[cid]; if (!c) return; const out = valoresDe(c); out[id] = v; R.opcoes = R.opcoes || {}; R.opcoes[cid] = out; enviar("retroSalvarOpcoes", { id: cid, valores: out }); },
    botoesDe, teclasDe, trocarTecla, teclasPadrao, teclaRA, nomeTecla, nomeBotao, inicio: () => { if (R.tela !== "consoles") voltar(); }, R };
})();
