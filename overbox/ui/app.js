// Overbox: tela do hub. Conversa com o programa (Overbox.exe) por mensagens do WebView2.
// Aberta fora do programa (no navegador), mostra dados de exemplo pra conferir o visual.
"use strict";
const ponte = window.chrome && window.chrome.webview;
const $ = (s) => document.querySelector(s);
const S = { catalogo: { jogos: [] }, instalados: {}, fila: {}, atualizandoPort: [], pasta: "", livre: 0, versao: "0.1", sel: null, filtro: "Todos", busca: "", view: "biblioteca", offline: false };

document.body.dataset.view = S.view;
const enviar = (cmd, extra) => { const m = Object.assign({ cmd }, extra || {}); if (ponte) ponte.postMessage(m); else demo(m); };
const som = (n) => { if (typeof Sons !== "undefined") Sons.tocar(n); };   // sons.js: mover, roda, ok, voltar, aba, jogar, pronto, erro

// ---------- formatos ----------
const gb = (b) => (b / 1073741824).toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " GB";
const mbs = (b) => (b / 1048576).toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " MB/s";
const falta = (t) => {
  if (!t.velocidade || t.velocidade < 1000) return "calculando";
  const s = (t.total - t.baixado) / t.velocidade;
  return s > 5400 ? "faltam " + (s / 3600).toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + " h" : "faltam " + Math.max(1, Math.round(s / 60)) + " min";
};
// o que está acontecendo no download: velocidade, ou a conferência/instalação depois de baixar cada parte
const andamento = (t) => t.etapa === "instalando" ? "Instalando: " + gb(t.etapa_feito) + " de " + gb(t.etapa_total)
  : t.etapa === "conferindo" ? "Conferindo o arquivo baixado: " + Math.floor(100 * t.etapa_feito / Math.max(1, t.etapa_total)) + "%"
  : mbs(t.velocidade) + ", " + falta(t);
const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
// 1ª vez que a pessoa abre um jogo (ou o retrô): a tela de Carregando segura um pouco antes de abrir, pra dar tempo de
// ler o "Como jogar". Depois abre na hora. primeiraVez() já marca como visto.
const ESPERA_COMO_JOGAR = 2600;
function primeiraVez(chave) {
  try {
    const vistos = JSON.parse(localStorage.getItem("overbox_como_jogar") || "[]");
    if (vistos.includes(chave)) return false;
    vistos.push(chave); localStorage.setItem("overbox_como_jogar", JSON.stringify(vistos)); return true;
  } catch (e) { return false; }
}
// desempenho curto: "60 FPS ou mais" vira "60 FPS+", "30 ou 60 FPS" vira "30/60 FPS"
const fpsCurto = (t) => String(t || "").replace(/\s*FPS ou mais$/i, " FPS+").replace(/^(\d+) ou (\d+) FPS$/i, "$1/$2 FPS");

// ---------- estado de cada jogo ----------
function situacao(j) {
  const t = S.fila[j.id], ins = S.instalados[j.id];
  if (ins && S.atualizandoPort.includes(j.id)) return "port";
  if (t && ["fila", "baixando", "pausado", "erro"].includes(t.fase)) return t.fase;
  if (ins) return (j.versao || 1) > (ins.versao || 1) ? "atualizar" : "instalado";
  return "novo";
}
// versao nova do programa (port) disponivel pra este jogo instalado: "" se nao tiver
function portNovo(j) {
  const ins = S.instalados[j.id];
  if (!j.port || !ins || !ins.port_disponivel) return "";
  const atual = ins.port_tag || j.port.tag_pacote || "";
  return ins.port_disponivel !== atual ? ins.port_disponivel : "";
}
const curtaTag = (tag) => String(tag || "").replace(/^windows-/, "").replace(/^(v\d{4}\.\d{2}\.\d{2})-.*/, "$1");
function versaoPort(j) {
  const ins = S.instalados[j.id];
  if (!j.port || !ins) return "";
  const tag = ins.port_tag || j.port.tag_pacote || "";
  return tag.replace(/^windows-/, "").replace(/^(v\d{4}\.\d{2}\.\d{2})-.*/, "$1");
}
const pct = (t) => (t && t.total ? Math.min(100, Math.floor((t.baixado / t.total) * 100)) : 0);

// capa: imagem ou capa desenhada (jogo sem arte)
function capa(j, cls) {
  if (j.capa) return `<img class="${cls || ""}" src="${esc(j.capa)}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'gen',innerHTML:'${esc(geradaTxt(j)).replace(/'/g, "\\'")}'}))">`;
  return `<div class="gen">${geradaTxt(j)}</div>`;
}
function geradaTxt(j) {
  const m = String(j.nome).match(/^(.*?)\s*(\d+)$/);
  const t = m ? `${esc(m[1])}<em>${m[2]}</em>` : esc(j.nome);
  return `<div class="t">${t}${j.subtitulo ? `<span class="s">${esc(j.subtitulo).toUpperCase()}</span>` : ""}</div>`;
}

// ---------- favoritos ----------
// estrela no jogo (botão ao lado do Requisitos, ou o Y/△ do controle numa capa): o jogo ganha a marca na capa, vai pra
// frente da biblioteca e aparece no filtro "Favoritos". Guardado neste PC (localStorage "overbox_favoritos").
const Fav = (() => {
  let ids = [];
  try { ids = JSON.parse(localStorage.getItem("overbox_favoritos") || "[]").filter((x) => typeof x === "string"); } catch (e) {}
  const salvar = () => { try { localStorage.setItem("overbox_favoritos", JSON.stringify(ids)); } catch (e) {} };
  return {
    tem: (id) => ids.includes(id),
    alternar(id) { if (ids.includes(id)) ids = ids.filter((x) => x !== id); else ids.push(id); salvar(); return ids.includes(id); },
    get algum() { return ids.some((id) => S.catalogo.jogos.some((j) => j.id === id)); },
  };
})();
// marcador (fitinha de livro): vazado no botão, cheio quando o jogo é favorito; na capa ele fica pendurado no alto (CSS)
const svgEstrela = (cheia) => `<svg width="20" height="20" viewBox="0 0 24 24" fill="${cheia ? "currentColor" : "none"}" stroke="currentColor" stroke-width="1.9" stroke-linejoin="miter"><path d="M6.5 3.5h11v17l-5.5-4-5.5 4z"/></svg>`;
function favoritar(id) {
  const j = S.catalogo.jogos.find((x) => x.id === id); if (!j) return;
  const on = Fav.alternar(id);
  if (!on && S.filtro === "Favoritos" && !Fav.algum) S.filtro = "Todos";
  som(on ? "ok" : "voltar");
  toast(on ? j.nome + " está nos favoritos." : j.nome + " saiu dos favoritos.");
  render.selVisto = null; render();
}

// ---------- biblioteca ----------
function jogosVisiveis() {
  const b = S.busca.trim().toLowerCase();
  const l = S.catalogo.jogos.filter((j) => (S.filtro === "Todos" || (S.filtro === "Favoritos" ? Fav.tem(j.id) : j.plataforma === S.filtro)) &&
    (!b || (j.nome + " " + (j.subtitulo || "") + " " + j.plataforma + " " + (j.genero || "")).toLowerCase().includes(b)));
  return l.map((j, i) => [j, i]).sort((a, c) => (Fav.tem(c[0].id) - Fav.tem(a[0].id)) || a[1] - c[1]).map((x) => x[0]);   // favoritos na frente
}

function render() {
  const jogos = S.catalogo.jogos;
  if (!S.sel || !jogos.find((j) => j.id === S.sel)) {
    const inst = jogos.find((j) => S.instalados[j.id]);
    S.sel = (inst || jogos[0] || {}).id || null;
  }
  // filtros
  if (S.filtro === "Favoritos" && !Fav.algum) S.filtro = "Todos";
  const plats = ["Todos"].concat(Fav.algum ? ["Favoritos"] : [], [...new Set(jogos.map((j) => j.plataforma))]);
  $("#filters").innerHTML = plats.map((p) => `<button class="${p === S.filtro ? "on" : ""}" data-f="${esc(p)}">${esc(p)}</button>`).join("");
  const nInst = jogos.filter((j) => S.instalados[j.id]).length;
  $("#count").textContent = `${jogos.length} ${jogos.length === 1 ? "jogo" : "jogos"}, ${nInst} ${nInst === 1 ? "instalado" : "instalados"}`;
  // prateleira
  const ordem = (j) => (Fav.tem(j.id) ? 0 : S.instalados[j.id] ? 1 : S.fila[j.id] ? 2 : 3);   // fileira: favoritos, instalados, baixando
  const vis = modoFileira() ? jogosVisiveis().map((j, i) => [j, i]).sort((a, b) => ordem(a[0]) - ordem(b[0]) || a[1] - b[1]).map((x) => x[0]) : jogosVisiveis();
  $("#grid").innerHTML = vis.length ? vis.map(card).join("") : `<p class="vazio">${jogos.length ? "Nenhum jogo encontrado com essa busca." : "Carregando a lista de jogos..."}</p>`;
  if (modoFileira() && S.sel !== render.selVisto) { render.selVisto = S.sel; alinharFileira($("#grid .card.sel"), false); }
  document.querySelectorAll("[data-modo]").forEach((b) => b.classList.toggle("on", (b.dataset.modo === "fileira") === modoFileira()));
  destaque();
  dock();
  downloads();
  ajustes();
  const ativos = Object.values(S.fila).filter((t) => ["fila", "baixando", "pausado", "erro"].includes(t.fase)).length;
  $("#pip").textContent = ativos; $("#pip").classList.toggle("hidden", !ativos);
  $("#offline").classList.toggle("hidden", !S.offline);
  $("#ver").textContent = "v" + S.versao;
  requestAnimationFrame(alturaHero);   // na fileira, a posição dela pode ter mudado (barra de download, texto do jogo)
}

function card(j) {
  const st = situacao(j), t = S.fila[j.id];
  let estado;
  if (st === "instalado" && portNovo(j)) estado = `<div class="state"><span class="dot up"></span>Atualização do programa</div>`;
  else if (st === "instalado") estado = `<div class="state"><span class="dot"></span>Instalado</div>`;
  else if (st === "port") estado = `<div class="state"><span class="dot up"></span>Atualizando o programa</div>`;
  else if (st === "atualizar") estado = `<div class="state"><span class="dot up"></span>Atualização disponível</div>`;
  else if (st === "baixando" || st === "fila" || st === "pausado")
    estado = `<div class="state">${st === "baixando" ? "Baixando" : st === "fila" ? "Na fila" : "Pausado"}<span class="pct">${pct(t)}%</span></div><div class="bar ${st === "pausado" ? "pause" : ""}"><i style="width:${pct(t)}%"></i></div>`;
  else if (st === "erro") estado = `<div class="state" style="color:var(--bad)">O download parou</div>`;
  else if (!permite("nativos", j.id)) estado = `<div class="state"><span class="get">Fora do seu plano</span></div>`;
  else estado = `<div class="state"><span class="get">Instalar<small>${gb(j.baixar_bytes)}</small></span></div>`;
  return `<button class="card ${j.id === S.sel ? "sel" : ""}" data-id="${esc(j.id)}">${capa(j)}<span class="plat">${esc(j.plataforma).toUpperCase()}</span>${Fav.tem(j.id) ? `<span class="fav-mk" title="Favorito"></span>` : ""}<div class="foot"><div class="name">${esc(curto(j.nome))}</div>${estado}</div></button>`;
}
const curto = (n) => n.replace(/^Dragon Ball Z /, "DBZ ");

// ---------- jeito de mostrar a Biblioteca ----------
// "grade" (todos os jogos, padrão) ou "fileira" (como a tela inicial de um console). Fica guardado no localStorage
// "overbox_biblioteca"; o index.html já põe a classe modo-fileira no <html> antes de desenhar (sem piscar).
const modoFileira = () => document.documentElement.classList.contains("modo-fileira");
function mudarModo(m) {
  if ((m === "fileira") === modoFileira()) return;
  const trocar = () => {
    try { localStorage.setItem("overbox_biblioteca", m); } catch (e) {}
    document.documentElement.classList.toggle("modo-fileira", m === "fileira");
    render.selVisto = null; $("#grid").__alvo = null; $("#grid").scrollLeft = 0; $("#v-biblioteca").scrollTo({ top: 0 }); render(); alturaHero();
  };
  // animação: cada capa voa do lugar dela na grade pro lugar na fileira (e volta), e o destaque e a barra dos filtros
  // deslizam pra posição nova. Fora da Biblioteca (Configurações) troca direto.
  const anima = document.startViewTransition && S.view === "biblioteca" && !matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!anima) { trocar(); return; }
  som("aba");
  nomearParaTroca(true);
  const vt = document.startViewTransition(() => { trocar(); nomearParaTroca(true); });
  vt.finished.finally(() => nomearParaTroca(false));
}
// cada capa ganha um nome próprio durante a troca: é assim que o navegador sabe qual capa vira qual. Só as que aparecem
// na tela (antes ou depois) ganham nome: as outras não são fotografadas (fotografar as 21 deixava a troca pesada)
const nomesTroca = new Set();
function nomearParaTroca(sim) {
  const naTela = (c) => { const r = c.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth; };
  document.querySelectorAll("#grid .card").forEach((c) => {
    const n = "cp-" + c.dataset.id.replace(/[^A-Za-z0-9_-]/g, ""), usa = sim && (nomesTroca.has(n) || naTela(c));
    c.style.viewTransitionName = usa ? n : ""; if (usa) nomesTroca.add(n);
  });
  if (!sim) nomesTroca.clear();
  $("#feature").style.viewTransitionName = sim ? "destaque" : "";
  const sh = document.querySelector("#v-biblioteca .shelf-head"); if (sh) sh.style.viewTransitionName = sim ? "estante" : "";
}

// ---------- fileira ----------
// andar pelas capas (controle ou setas) já escolhe o jogo e troca o banner (andando rápido, o banner troca quando para)
let fileiraT;
function escolherNaFileira(c) {
  if (!modoFileira() || !c || c.dataset.id === S.sel) return;
  S.sel = c.dataset.id; render.selVisto = S.sel;
  document.querySelectorAll("#grid .card.sel").forEach((x) => x.classList.remove("sel")); c.classList.add("sel");
  alinharFileira(c, true);   // (a escolha pode vir do foco voltando sozinho depois de redesenhar: a capa tem que aparecer)
  clearTimeout(fileiraT); fileiraT = setTimeout(destaque, 90);
}
$("#grid").addEventListener("focusin", (e) => escolherNaFileira(e.target.closest(".card")));
// a fileira anda de capa em capa, como nos consoles: só rola quando a escolhida chega na borda, e sempre para com uma
// capa inteira encostada na esquerda (nada cortado). __alvo guarda pra onde ela está indo (andando rápido, não se perde)
function alinharFileira(c, suave) {
  const g = $("#grid"); if (!modoFileira() || !g || !c) return;
  const cards = [...g.querySelectorAll(".card")], i = cards.indexOf(c); if (i < 0 || !c.offsetWidth) return;
  const passo = cards.length > 1 ? cards[1].offsetLeft - cards[0].offsetLeft : c.offsetWidth;
  const vao = passo - c.offsetWidth;
  const cabem = Math.max(1, Math.floor((g.clientWidth - 20 + vao + 6) / passo));   // (20: a folga de 10px de cada lado; 6: tolera capa cortada por um fio)
  let ini = Math.round((g.__alvo != null ? g.__alvo : g.scrollLeft) / passo);
  if (i < ini) ini = i; else if (i > ini + cabem - 1) ini = i - cabem + 1;
  ini = Math.max(0, Math.min(ini, cards.length - cabem));
  const alvo = Math.min(ini * passo, g.scrollWidth - g.clientWidth);
  g.__alvo = alvo;
  if (Math.abs(g.scrollLeft - alvo) > 1) g.scrollTo({ left: alvo, behavior: suave ? "smooth" : "instant" });   // ("auto" seguiria o scroll-behavior:smooth do CSS)
}
addEventListener("resize", () => { const g = $("#grid"); if (g) g.__alvo = null; alinharFileira($("#grid .card.sel"), false); });
// rodinha do mouse em cima da fileira: rola pros lados
$("#grid").addEventListener("wheel", (e) => {
  if (!modoFileira() || Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return;
  e.preventDefault(); $("#grid").__alvo = null; $("#grid").scrollBy({ left: e.deltaY * 1.4, behavior: "smooth" });
}, { passive: false });
// teclado: setas pros lados andam pela fileira, como o controle
document.addEventListener("keydown", (e) => {
  if (!modoFileira() || S.view !== "biblioteca" || (e.key !== "ArrowLeft" && e.key !== "ArrowRight") || e.ctrlKey || e.altKey) return;
  if (e.target.closest && e.target.closest("input, textarea, #feature")) return;
  if (document.querySelector(".modal:not(.hidden), #menu-pop:not(.hidden), #login:not(.hidden)")) return;
  const cards = [...document.querySelectorAll("#grid .card")]; if (!cards.length) return;
  const i = Math.max(0, cards.findIndex((c) => c.dataset.id === S.sel));
  const n = cards[Math.min(cards.length - 1, Math.max(0, i + (e.key === "ArrowRight" ? 1 : -1)))];
  e.preventDefault(); if (n === document.activeElement) return;
  som("mover"); n.focus({ preventScroll: true }); escolherNaFileira(n); alinharFileira(n, true);
});
// A do controle (ou Enter) numa capa da fileira: jogo instalado já abre; senão vai pro botão principal dele (Instalar...),
// pra ninguém começar um download sem querer
function abrirDaFileira() {
  clearTimeout(fileiraT); destaque();
  const b = document.querySelector("#feature .parte, #acoes button"); if (!b) return;
  if (b.dataset.a === "jogar" && !b.classList.contains("parte")) { b.click(); return; }
  b.focus({ preventScroll: true });
}
// na fileira o banner vai do topo até um pouco abaixo do título dela (a fileira fica centralizada na altura)
function alturaHero() {
  const v = $("#v-biblioteca"), sh = v && v.querySelector(".shelf");
  if (!modoFileira()) { if (v) v.style.removeProperty("--alt-hero"); return; }
  if (!sh || !sh.offsetParent) return;
  v.style.setProperty("--alt-hero", (sh.offsetTop + 70) + "px");
}
if (typeof ResizeObserver !== "undefined") { const ro = new ResizeObserver(alturaHero); ro.observe($("#feature")); ro.observe($("#v-biblioteca")); }
addEventListener("resize", alturaHero);

// ---------- requisitos do jogo (botão em todo jogo, no lugar do aviso amarelo) ----------
function requisitos(id) {
  const j = S.catalogo.jogos.find((x) => x.id === id); if (!j) return;
  $("#r-sub").textContent = j.nome + (j.subtitulo ? " " + j.subtitulo : "");
  const l = [
    ["Sistema", "Windows 10 ou 11, 64 bits"],
    ["Espaço no disco", (j.instalado_bytes ? gb(j.instalado_bytes) + " depois de instalado" : "") + (j.baixar_bytes ? " (download de " + gb(j.baixar_bytes) + ")" : "")],
    ["Desempenho", j.fps],
    ["Atenção", j.requisito, "aviso"],
  ].filter((x) => x[1]);
  $("#r-l").innerHTML = l.map(([t, v, c]) => `<div class="r ${c || ""}"><dt>${esc(t)}</dt><dd>${esc(v)}</dd></div>`).join("") +
    (j.requisito ? "" : `<p class="r-nada">Nenhuma exigência especial informada pra este jogo.</p>`);
  $("#reqs").classList.remove("hidden");
}

// ---------- banner do jogo em destaque ----------
// As artes do jogo (catálogo: "banners", ou só o "destaque") trocam sozinhas com um zoom lento.
// A primeira aparece assim que carrega; as outras só baixam depois, e cada uma só entra em cena já carregada.
const Banner = (() => {
  const TEMPO = 7000;
  let el = null, lista = [], i = 0, t = null, n = 0;
  const imgs = () => (el ? [...el.querySelectorAll("img.sl")].filter((x) => x.dataset.vez === String(n)) : []);
  function mostrar(hero, artes) {
    parar(); el = hero; lista = artes; i = 0; const vez = String(++n);
    const velhas = [...hero.querySelectorAll("img")];
    const novas = artes.map((u, k) => { const im = new Image(); im.className = "sl"; im.alt = ""; im.dataset.vez = vez; im.dataset.k = k; if (k === 0) im.src = u; else im.dataset.src = u; return im; });
    novas.forEach((im) => hero.appendChild(im));
    const comecar = () => {
      if (String(n) !== vez) return;   // já trocou de jogo
      velhas.forEach((v) => { v.classList.remove("on"); setTimeout(() => v.remove(), 1300); });
      novas[0].classList.add("on", "zoom");
      setTimeout(() => novas.slice(1).forEach((im) => { im.src = im.dataset.src; }), 800);
      if (novas.length > 1) agendar();
      pontos();
    };
    if (novas[0].complete) comecar(); else { novas[0].onload = comecar; novas[0].onerror = comecar; }
    pontos();
  }
  function agendar() { clearTimeout(t); t = setTimeout(proxima, TEMPO); }
  function ir(k) {
    const l = imgs(), nova = l[k]; if (!nova || k === i) return;
    if (!nova.complete || !nova.naturalWidth) { agendar(); return; }   // ainda baixando: tenta na próxima vez
    const velha = l[i];
    if (velha) { velha.classList.remove("on"); setTimeout(() => { if (!velha.classList.contains("on")) velha.classList.remove("zoom", "volta"); }, 1300); }
    nova.classList.remove("zoom", "volta"); void nova.offsetWidth;
    nova.classList.add("on", k % 2 ? "volta" : "zoom");   // uma aproxima, a outra afasta
    i = k; pontos(); agendar();
  }
  function proxima() {
    if (!el || !el.isConnected) return;
    if (S.view !== "biblioteca" || document.hidden) { agendar(); return; }   // fora da tela: espera
    ir((i + 1) % lista.length);
  }
  // tracinhos embaixo à direita: mostram quantas artes tem, qual está passando e deixam pular pra outra
  function pontos() {
    const p = $("#hero-pontos"); if (!p) return;
    if (lista.length < 2) { p.innerHTML = ""; return; }
    p.innerHTML = lista.map((_, k) => `<i data-arte="${k}" class="${k === i ? "on" : ""}"><b style="animation-duration:${TEMPO}ms"></b></i>`).join("");
  }
  function parar() { clearTimeout(t); t = null; lista = []; pontos(); }
  return { mostrar, parar, ir };
})();
document.addEventListener("click", (e) => { const p = e.target.closest("#hero-pontos [data-arte]"); if (p) Banner.ir(+p.dataset.arte); });

function destaque() {
  const j = S.catalogo.jogos.find((x) => x.id === S.sel);
  if (!j) { Banner.parar(); $("#hero").innerHTML = ""; $("#feature").innerHTML = ""; return; }
  // arte de fundo: as artes largas do jogo trocando sozinhas ou, sem elas, a capa ampliada e borrada com a capa nítida ao lado
  const hero = $("#hero");
  const artes = j.banners && j.banners.length ? j.banners : j.destaque ? [j.destaque] : [];
  // redesenha quando muda o jogo OU as artes dele (o app abre com a lista salva e depois recebe a nova da internet)
  const chave = j.id + "|" + (artes.length ? artes.join("|") : j.capa || "");
  if (hero.dataset.id !== chave) {
    hero.dataset.id = chave;
    if (artes.length) { hero.className = "hero"; Banner.mostrar(hero, artes); }
    else if (j.capa) { Banner.parar(); hero.className = "hero capa"; hero.innerHTML = `<img class="fundo" src="${esc(j.capa)}" alt=""><img class="box" src="${esc(j.capa)}" alt="">`; }
    else { Banner.parar(); hero.className = "hero"; hero.innerHTML = ""; }
  }
  // sem etiquetas em cima do nome: o estado do jogo (atualizar, fora do plano...) já aparece nos botões
  const st = situacao(j), t = S.fila[j.id], ins = S.instalados[j.id];
  const facts = [
    [ins ? "No disco" : "Download", ins ? gb(j.instalado_bytes) : gb(j.baixar_bytes)],
    ["Idioma", (j.idioma || "").replace(/ \(.*\)$/, "")],
    ["Desempenho", fpsCurto(j.fps)],
    ["Ano", j.ano],
    ["Programa", versaoPort(j)],
  ].filter((f) => f[1]);
  let acoes = "", partes = "";
  // botões do jogo instalado: a engrenagem (configurações do jogo, quando ele tem) e os três pontos com o resto
  const extras = `${opcoesVisiveis(j).length ? `<button class="ghost" data-a="opcoes" title="Configurações do jogo: FPS, resolução e tela">${svgAjuste}</button>` : ""}<button class="ghost" data-a="menu" title="Mais opções">${svgMais}</button>`;
  if (!permite("nativos", j.id)) {
    acoes = botaoUpgrade();
  } else if (st === "port") {
    acoes = `<button class="play" disabled>${svgPlay}Atualizando...</button><p class="last" style="margin-left:6px;color:var(--muted);font-size:12.5px;max-width:30ch;line-height:1.4">Baixando a versão nova do programa do jogo. Leva um minuto.</p>`;
  } else if ((st === "instalado" || st === "atualizar") && j.partes && j.partes.length) {
    partes = `${j.partes.map((p, i) =>
      `<button class="parte" data-a="jogar" data-parte="${esc(p.id)}" title="Jogar ${esc(p.nome + (p.sub ? ": " + p.sub : ""))}"><span class="n">${i + 1}</span><span class="tx"><b>${esc(p.nome)}</b><small>${esc(p.sub || "")}</small></span>${svgPlay}</button>`).join("")}${extras}`;
    acoes = (st === "atualizar" ? `<button class="second up" data-a="instalar">Atualizar</button>` : "") +
      (st !== "atualizar" && portNovo(j) ? `<button class="second up" data-a="atualizarPort" title="Versão ${esc(curtaTag(portNovo(j)))} do programa que roda o jogo">Atualizar programa</button>` : "");
  } else if (st === "instalado" || st === "atualizar") {
    acoes = `<button class="play" data-a="jogar">${svgPlay}Jogar</button>` +
      (st === "atualizar" ? `<button class="second up" data-a="instalar">Atualizar</button>` : "") +
      (st !== "atualizar" && portNovo(j) ? `<button class="second up" data-a="atualizarPort" title="Versão ${esc(curtaTag(portNovo(j)))} do programa que roda o jogo">Atualizar programa</button>` : "") +
      extras;
  } else if (st === "baixando" || st === "fila" || st === "pausado") {
    acoes = (st === "pausado" ? `<button class="play" data-a="continuar">${svgPlay}Continuar</button>` : `<button class="second" data-a="pausar">${svgPausa}Pausar</button>`) +
      `<div class="prog"><div class="bar ${st === "pausado" ? "pause" : ""}"><i style="width:${pct(t)}%"></i></div><div class="nums"><span>${st === "fila" ? "Na fila" : gb(t.baixado) + " de " + gb(t.total)}</span><em>${st === "baixando" ? andamento(t) : st === "pausado" ? "Pausado" : "Começa em instantes"}</em></div></div>`;
  } else if (st === "erro") {
    acoes = `<button class="play" data-a="continuar">${svgPlay}Tentar de novo</button><button class="second" data-a="cancelar">Cancelar</button>`;
  } else {
    acoes = `<button class="play" data-a="instalar">${svgBaixar}Instalar <small>${gb(j.baixar_bytes)}</small></button>`;
  }
  // tamanho fixo: o nome numa caixa de altura fixa, a descrição (ou o erro do download) sempre em 2 linhas
  const texto = st === "erro" ? t.erro : j.descricao || "";
  $("#feature").innerHTML = `
    <h1><b class="nm">${esc(j.nome)}</b>${j.subtitulo ? `<span>${esc(j.subtitulo)}</span>` : ""}</h1>
    <p class="lede${st === "erro" ? " erro" : ""}" title="${esc(texto)}">${esc(texto)}</p>
    <dl class="facts">${facts.map((f) => `<div class="fact"><dt>${f[0]}</dt><dd>${esc(f[1])}</dd></div>`).join("")}</dl>
    <div class="actions${partes ? " tem-partes" : ""}" id="acoes">${partes}${acoes}<button class="ghost fav-bt${Fav.tem(j.id) ? " on" : ""}" data-a="favorito" title="${Fav.tem(j.id) ? "Tirar dos favoritos" : "Favoritar: o jogo vai pra frente da biblioteca"}">${svgEstrela(Fav.tem(j.id))}</button><button class="second req-bt" data-a="requisitos" title="O que o PC precisa pra rodar o jogo">${svgPc}Requisitos</button></div>`;
  encaixarTitulo();
}
// o nome do jogo tem que caber na caixa do título (1 linha com o subtítulo, ou 2 linhas): se não couber, a letra diminui
const tamTitulo = new Map();
function encaixarTitulo() {
  const h = document.querySelector("#feature h1"), n = h && h.querySelector(".nm"); if (!n || !h.clientHeight) return;
  n.style.fontSize = "";
  const chave = n.textContent + "|" + h.children.length + "|" + h.clientWidth + "|" + getComputedStyle(h).fontSize;
  if (tamTitulo.has(chave)) { n.style.fontSize = tamTitulo.get(chave); return; }
  const cabe = () => h.lastElementChild.getBoundingClientRect().bottom - n.getBoundingClientRect().top <= h.clientHeight + 0.5 && n.scrollWidth <= n.clientWidth + 1;
  let fs = parseFloat(getComputedStyle(n).fontSize); const min = fs * 0.45;
  while (!cabe() && fs > min) { fs -= 1; n.style.fontSize = fs + "px"; }
  tamTitulo.set(chave, n.style.fontSize);
}
addEventListener("resize", () => encaixarTitulo());
if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { tamTitulo.clear(); encaixarTitulo(); });
// monta o som com o app parado (sons.js aquecer): o primeiro som não trava a tela
(window.requestIdleCallback || ((f) => setTimeout(f, 1500)))(() => { if (typeof Sons !== "undefined" && Sons.aquecer) Sons.aquecer(); }, { timeout: 4000 });

function dock() {
  const t = Object.values(S.fila).find((x) => x.fase === "baixando") || Object.values(S.fila).find((x) => x.fase === "pausado" || x.fase === "fila");
  const d = $("#dock");
  document.body.classList.toggle("com-dock", !!t && S.view !== "downloads");   // (as dicas do controle sobem pra cima da barra)
  if (!t || S.view === "downloads") { d.classList.add("hidden"); return; }
  const j = S.catalogo.jogos.find((x) => x.id === t.id) || { nome: t.id };
  const outros = Object.values(S.fila).filter((x) => x !== t && ["fila", "pausado"].includes(x.fase)).length;
  d.classList.remove("hidden");
  d.innerHTML = `<div class="thumb">${capa(j)}</div>
    <div class="what" data-id="${esc(t.id)}"><b>${t.fase === "pausado" ? "Pausado" : t.fase === "fila" ? "Na fila" : "Baixando"} ${esc(j.nome)}</b><span>${outros ? outros + " na fila depois" : "Pode fechar o Overbox, ele continua depois"}</span></div>
    <div class="track"><div class="bar ${t.fase === "pausado" ? "pause" : ""}"><i style="width:${pct(t)}%"></i></div><div class="nums"><span>${t.total ? gb(t.baixado) + " de " + gb(t.total) : "Preparando"}</span><em>${t.fase === "baixando" ? andamento(t) : ""}</em></div></div>
    ${t.fase === "pausado" ? `<button class="btn" data-id="${esc(t.id)}" data-a="continuar">${svgPlay}Continuar</button>` : `<button class="btn" data-id="${esc(t.id)}" data-a="pausar">${svgPausa}Pausar</button>`}`;
}

function downloads() {
  const lista = Object.values(S.fila).filter((t) => ["fila", "baixando", "pausado", "erro"].includes(t.fase));
  $("#dl-list").innerHTML = lista.length ? lista.map((t) => {
    const j = S.catalogo.jogos.find((x) => x.id === t.id) || { nome: t.id };
    const txt = t.fase === "erro" ? `<em style="color:var(--bad)">${esc(t.erro)}</em>` : t.fase === "baixando" ? `<em>${andamento(t)}</em>` : `<em>${t.fase === "pausado" ? "Pausado" : "Na fila"}</em>`;
    const bt = t.fase === "baixando" ? `<button class="btn" data-id="${esc(t.id)}" data-a="pausar">Pausar</button>` : `<button class="btn prim" data-id="${esc(t.id)}" data-a="continuar">${t.fase === "erro" ? "Tentar de novo" : "Continuar"}</button>`;
    return `<div class="row"><div class="mini">${capa(j)}</div><div class="info"><b>${esc(j.nome)}</b><div class="bar ${t.fase !== "baixando" ? "pause" : ""}"><i style="width:${pct(t)}%"></i></div><div class="nums"><span>${t.total ? gb(t.baixado) + " de " + gb(t.total) : "Preparando"}</span>${txt}</div></div><div class="acts">${bt}<button class="btn bad" data-id="${esc(t.id)}" data-a="cancelar">Cancelar</button></div></div>`;
  }).join("") : `<p class="vazio">Nenhum download agora. Escolha um jogo na biblioteca e clique em Instalar.</p>`;
}

function ajustes() {
  sonsUI();
  $("#pasta").textContent = S.pasta;
  $("#livre").textContent = S.livre ? `Espaço livre nesse disco: ${gb(S.livre)}.` : "";
  $("#cat-info").textContent = `${S.catalogo.jogos.length} jogos no catálogo. A lista é atualizada sozinha sempre que o Overbox abre.`;
}

// ---------- icones ----------
const svgPlay = `<svg width="16" height="16" viewBox="0 0 16 16"><path d="M4 2.5v11l9-5.5z" fill="currentColor"/></svg>`;
const svgPausa = `<svg width="14" height="14" viewBox="0 0 14 14" fill="currentColor"><rect x="3" y="2.5" width="2.6" height="9" rx="1"/><rect x="8.4" y="2.5" width="2.6" height="9" rx="1"/></svg>`;
const svgBaixar = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v11"/><path d="M7.5 10.5L12 15l4.5-4.5"/><path d="M5 19.5h14"/></svg>`;
const svgPasta = `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M3.5 7.5A1.5 1.5 0 0 1 5 6h4.2l2 2.2H19a1.5 1.5 0 0 1 1.5 1.5v7.8A1.5 1.5 0 0 1 19 19H5a1.5 1.5 0 0 1-1.5-1.5z"/></svg>`;
// engrenagem: configuracoes do jogo (FPS, resolucao, tela)
const svgAjuste = `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`;
const svgMais = `<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><circle cx="5.5" cy="12" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="18.5" cy="12" r="1.8"/></svg>`;
const svgCheck = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7.5 3v5.5c0 4.3-3.1 8-7.5 9.5-4.4-1.5-7.5-5.2-7.5-9.5V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/></svg>`;
const svgLixo = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13"/></svg>`;
const svgVoltar = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 14L4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/></svg>`;
const svgPc = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4.5" width="18" height="12" rx="1.8"/><path d="M9 20h6M12 16.5V20"/></svg>`;
const svgAviso = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 3.5L2.5 20h19z" stroke-linejoin="round"/><path d="M12 10v4.5M12 17.2v.3"/></svg>`;

// ---------- interacao ----------
function irPara(v) {
  setTimeout(topoSolido, 0);
  S.view = v;
  document.body.dataset.view = v;   // o topo (logo + busca) só aparece na Biblioteca; as outras abas têm o título delas
  document.querySelectorAll(".nav").forEach((n) => n.classList.toggle("on", n.dataset.view === v));
  document.querySelectorAll(".view").forEach((x) => x.classList.toggle("hidden", x.id !== "v-" + v));
  $("#crumb").textContent = { biblioteca: "Biblioteca", retro: "Retrô", downloads: "Downloads", ajustes: "Configurações", suporte: "Suporte" }[v];
  $("#busca").placeholder = "Buscar na biblioteca";
  render();
  if (v === "retro" && (typeof Retro !== "undefined")) Retro.entrar();
  if (v === "ajustes") enviar("retroDisco");
}

// sons dos cliques (mouse, Enter ou o confirmar do controle). Troca de aba, a Retrô e as opções de som tocam os delas.
document.addEventListener("click", (e) => {
  const el = e.target.closest("button, .card, .contact, [data-a], [data-f], [data-link]");
  if (!el || el.disabled || el.closest(".nav, #v-retro, #aj-sons .seg, #ver-abertura, #ver-entrada, #ouvir-sons, #d-l .disco")) return;
  if (el.dataset.a === "jogar" && typeof Entrada !== "undefined") return;   // (a entrada no jogo toca o som dela)
  if (el.dataset.a === "instalar" || el.dataset.a === "continuar" || el.dataset.a === "favorito") return;   // (baixar: quando o download começa; favorito: o dele)
  som(el.dataset.a === "jogar" ? "jogar" : el.matches("#m-nao, #o-nao, [data-fechar]") ? "voltar" : "ok");
}, true);

// ---------- sons e abertura (Configurações) ----------
function sonsUI() {
  const p = $("#aj-sons"); if (!p) return;
  if (typeof Sons === "undefined") { p.classList.add("hidden"); return; }
  const ab = typeof Abertura === "undefined" ? "som" : !Abertura.ligada ? "off" : Sons.aberturaSom ? "som" : "mudo";
  const v = { modo: Sons.modo, volume: String(Sons.volume), abertura: ab };
  p.querySelectorAll(".seg[data-pref]").forEach((s) => s.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.v === v[s.dataset.pref])));
  p.querySelectorAll("[data-cat]").forEach((b) => b.classList.toggle("on", Sons.categoria(b.dataset.cat)));
  p.querySelectorAll(".so-com-som").forEach((o) => o.classList.toggle("apagado", Sons.modo === "nenhum"));
  const ouvir = $("#ouvir-sons"); if (ouvir) ouvir.disabled = Sons.modo === "nenhum";   // (o botão saiu da tela; fica se voltar)
}
document.addEventListener("click", (e) => {
  if (typeof Sons === "undefined") return;
  const c = e.target.closest("#aj-sons [data-cat]");
  // mexer no volume ou nos tipos com os sons desligados religa os sons (no último estilo usado)
  const religar = () => { if (Sons.modo === "nenhum") Sons.modo = Sons.ultimoModo; };
  if (c) { Sons.categoria(c.dataset.cat, !Sons.categoria(c.dataset.cat)); if (Sons.categoria(c.dataset.cat)) religar(); sonsUI(); som("ok"); return; }
  if (e.target.closest("#ouvir-sons")) { Sons.demo(); return; }
  if (e.target.closest("#ver-abertura")) { if (typeof Abertura !== "undefined") Abertura.tocar(true); return; }
  const b = e.target.closest("#aj-sons .seg[data-pref] button"); if (!b) return;
  const p = b.parentElement.dataset.pref, v = b.dataset.v;
  if (p === "modo") Sons.modo = v;
  else if (p === "volume") { Sons.volume = +v; religar(); }
  else if (p === "abertura") { if (typeof Abertura !== "undefined") Abertura.ligada = v !== "off"; Sons.aberturaSom = v === "som"; }
  sonsUI();
  // ouve na hora como ficou (no volume, um som que dá pra ouvir no moderno, que não tem som de clique)
  if (p === "modo") { if (v !== "nenhum") Sons.demo(v, true); } else som(p === "volume" ? "pronto" : "ok");
});

let toastT;
function toast(txt) { const t = $("#toast"); t.textContent = txt; t.classList.remove("hidden"); clearTimeout(toastT); toastT = setTimeout(() => t.classList.add("hidden"), 4500); }

function confirmar(titulo, texto, ok, rotulo) {
  $("#m-t").textContent = titulo; $("#m-p").textContent = texto; $("#m-sim").textContent = rotulo || "Confirmar";
  $("#modal").classList.remove("hidden");
  $("#m-sim").onclick = () => { $("#modal").classList.add("hidden"); ok(); };
  $("#m-nao").onclick = () => $("#modal").classList.add("hidden");
}

// opção com "app_min" (ex: "0.7.4") só aparece pra quem tem o programa nessa versão ou mais nova: o programa antigo
// não sabe gravar nela (JSON por dentro de objetos, número em JSON) e o jogo ignoraria o valor
function versaoMinOk(min) {
  if (!min) return true;
  const a = String(S.versao).split(".").map(Number), b = String(min).split(".").map(Number);
  for (let i = 0; i < Math.max(a.length, b.length); i++) { const x = a[i] || 0, y = b[i] || 0; if (x !== y) return x > y; }
  return true;
}
function opcoesVisiveis(j) { return j && j.opcoes ? j.opcoes.filter((op) => versaoMinOk(op.app_min)) : []; }

// configuracoes do jogo: cada opcao do catalogo vira uma fileira de botoes; salvar manda os valores pro programa gravar
function abrirOpcoes(id, valores) {
  const j = S.catalogo.jogos.find((x) => x.id === id); if (!j || !opcoesVisiveis(j).length) return;
  const esc2 = (v) => esc(String(v));
  $("#o-sub").textContent = j.nome + (j.subtitulo ? " " + j.subtitulo : "");
  // opções em grupos (campo "grupo" do catálogo, na ordem em que aparecem; sem grupo = um bloco sem título)
  const grupos = [];
  opcoesVisiveis(j).forEach((op) => { const g = op.grupo || ""; let gr = grupos.find((x) => x.nome === g); if (!gr) grupos.push(gr = { nome: g, ops: [] }); gr.ops.push(op); });
  const opcao = (op) => {
    const largo = op.valores.length >= 5 || op.valores.reduce((s, [, r]) => s + String(r).length, 0) > 30;   // comprida: a linha toda
    return `<div class="op${largo ? " largo" : ""}" data-op="${esc2(op.id)}"><div class="op-n">${esc2(op.nome)}${op.dica ? `<small>${esc2(op.dica)}</small>` : ""}</div><div class="seg">${op.valores.map(([v, r]) =>
      `<button class="${String(valores[op.id] ?? op.padrao) === String(v) ? "on" : ""}" data-v="${esc2(v)}">${esc2(r)}</button>`).join("")}</div></div>`;
  };
  $("#o-l").innerHTML = grupos.map((g) => `<div class="o-g">${g.nome ? `<div class="o-gt">${esc2(g.nome)}</div>` : ""}${g.ops.map(opcao).join("")}</div>`).join("");
  // configurações completas: o atalho do jogo abre a tela do próprio port (parte "config") usando a pasta do Overbox.
  // Só aparece pra quem já tem o pacote com o atalho que entende isso (config_completa.desde_versao).
  const cc = j.config_completa, ins = S.instalados[id];
  const temCc = !!(cc && ins && (ins.versao || 1) >= (cc.desde_versao || 1));
  $("#o-port").classList.toggle("hidden", !temCc);
  if (temCc) {
    $("#o-port-t").textContent = cc.titulo || "Mais configurações";
    $("#o-port-x").textContent = cc.texto || "Ficam nas configurações completas do programa do jogo, em inglês. O que mudar lá vale aqui também.";
    $("#o-port-b").onclick = () => { $("#opc").classList.add("hidden"); enviar("jogar", { id, parte: "config" }); };
  }
  $("#opc .o-corpo").scrollTop = 0;
  $("#opc").classList.remove("hidden");
  $("#o-sim").onclick = () => {
    const out = {}; document.querySelectorAll("#o-l .op").forEach((o) => { const b = o.querySelector("button.on"); if (b) out[o.dataset.op] = b.dataset.v; });
    $("#opc").classList.add("hidden"); enviar("salvarOpcoes", { id, valores: out });
  };
  $("#o-nao").onclick = () => $("#opc").classList.add("hidden");
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("#o-l .seg button"); if (!b) return;
  b.parentElement.querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b));
});

const svgSteam = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="15.5" cy="9.5" r="2.5"/><circle cx="9" cy="15.5" r="2"/><path d="M10.8 14.3l2.6-3.1M3.6 13.2l3.6 1.6"/></svg>`;
function fecharMenu() { $("#menu-pop").classList.add("hidden"); }
function acao(a, id) {
  if (a !== "menu") fecharMenu();
  const j = S.catalogo.jogos.find((x) => x.id === id);
  if (a === "jogar") {
    const parte = arguments[2] || "";
    const pn = j && j.partes ? (j.partes.find((p) => p.id === parte) || {}).nome : "";
    if (typeof Entrada !== "undefined") {
      // o portal sai do botão que foi apertado
      const b = document.activeElement && document.activeElement.dataset && document.activeElement.dataset.a === "jogar" ? document.activeElement : document.querySelector(parte ? `#acoes [data-parte="${CSS.escape(parte)}"]` : '#acoes [data-a="jogar"]');
      const r = b ? b.getBoundingClientRect() : null;
      Entrada.abrir({ id, nome: pn || (j ? j.nome : ""), sub: pn ? (j ? j.nome : "") : (j && j.subtitulo) || "", arte: j ? (j.banners && j.banners[0]) || j.destaque || j.capa : "",
        x: r ? r.left + r.width / 2 : null, y: r ? r.top + r.height / 2 : null, controles: j && j.controles });
    } else toast("Abrindo " + (pn || (j ? j.nome : "o jogo")) + "...");
    // 1ª vez neste jogo: segura na tela de Carregando pra ler o "Como jogar" (se voltar antes, não abre)
    if (typeof Entrada !== "undefined" && j && j.controles && primeiraVez("j:" + id)) setTimeout(() => { if (Entrada.ativa) enviar("jogar", { id, parte }); }, ESPERA_COMO_JOGAR);
    else enviar("jogar", { id, parte });
  }
  else if (a === "upgrade") upgrade();
  else if (a === "steam") confirmar("Adicionar " + (j ? j.nome : "o jogo") + " à Steam?",
    "O jogo aparece na sua biblioteca da Steam com capa e fundo, e abre pelo Overbox. Se a Steam estiver aberta, ela fecha e abre de novo sozinha pra mostrar o jogo.",
    () => { toast("Pondo na Steam..."); enviar("steam", { id }); }, "Adicionar");
  else if (a === "instalar") {
    // jogo novo: pergunta em qual HD instalar (se o PC tiver mais de um). Atualizar/verificar usa a pasta de sempre.
    if (S.instalados[id]) enviar("instalar", { id }); else enviar("discos", { id });
  }
  else if (a === "pausar" || a === "continuar" || a === "pasta") enviar(a, { id });
  else if (a === "cancelar") confirmar("Cancelar download?", "O que já foi baixado deste jogo fica guardado, mas ele sai da fila.", () => enviar("cancelar", { id }), "Cancelar download");
  else if (a === "atualizarPort") enviar("atualizarPort", { id });
  else if (a === "opcoes") enviar("opcoes", { id });
  else if (a === "requisitos") requisitos(id);
  else if (a === "favorito") favoritar(id);
  else if (a === "voltarPort") confirmar("Voltar a versão do programa?", "O programa que roda o jogo volta para a versão anterior, que ficou guardada. Use se o jogo começou a dar problema depois da última atualização. Seus saves não mudam.", () => enviar("voltarPort", { id }), "Voltar versão");
  else if (a === "desinstalar") confirmar("Desinstalar " + (j ? j.nome : "") + "?", "Os arquivos do jogo serão apagados deste PC. Os saves que ficam na pasta do jogo também. Dá para instalar de novo quando quiser.", () => enviar("desinstalar", { id }), "Desinstalar");
  else if (a === "menu") {
    // o menu fica fora do destaque (que e redesenhado a cada segundo durante um download) e por cima de tudo
    const pop = $("#menu-pop");
    if (!pop.classList.contains("hidden")) { fecharMenu(); return; }
    const r = document.querySelector('#acoes [data-a="menu"]').getBoundingClientRect();
    const jj = S.catalogo.jogos.find((x) => x.id === id);
    // as configurações do jogo ficam só na engrenagem; aqui vai o resto
    pop.innerHTML = `<button data-a="steam" data-id="${esc(id)}">${svgSteam}Adicionar à Steam</button><button data-a="pasta" data-id="${esc(id)}">${svgPasta}Abrir pasta do jogo</button><button data-a="instalar" data-id="${esc(id)}">${svgCheck}Verificar arquivos</button>${jj && jj.port ? `<button data-a="voltarPort" data-id="${esc(id)}">${svgVoltar}Voltar versão do programa</button>` : ""}<button class="bad" data-a="desinstalar" data-id="${esc(id)}">${svgLixo}Desinstalar</button>`;
    pop.style.left = r.left + "px"; pop.style.top = r.bottom + 8 + "px";
    pop.classList.remove("hidden");
  }
}

document.addEventListener("click", (e) => {
  if ((typeof Retro !== "undefined") && Retro.clique(e)) return;
  if (!e.target.closest("#menu-pop") && !e.target.closest('[data-a="menu"]')) fecharMenu();
  const nav = e.target.closest(".nav");
  if (nav) {
    // clicar na Retrô estando dentro de um console volta pra escolha de consoles
    if (nav.dataset.view === "retro" && S.view === "retro" && typeof Retro !== "undefined") { som("voltar"); Retro.inicio(); return; }
    const trocou = nav.dataset.view !== S.view;
    irPara(nav.dataset.view);
    if (trocou) som("aba");   // depois de trocar: no Misto, entrar na Retrô já toca o som retrô
    return;
  }
  if (e.target.closest("#conta-rail")) { irPara("ajustes"); $("#v-ajustes").scrollTo({ top: 0, behavior: "smooth" }); return; }
  const f = e.target.closest("[data-f]"); if (f) { S.filtro = f.dataset.f; render(); return; }
  const lk = e.target.closest("[data-link]"); if (lk) { enviar("link", { url: lk.dataset.link }); return; }
  const b = e.target.closest("[data-a]");
  if (b) { acao(b.dataset.a, b.dataset.id || S.sel, b.dataset.parte || ""); return; }
  const md = e.target.closest("[data-modo]"); if (md) { mudarModo(md.dataset.modo); return; }
  const c = e.target.closest(".card");
  if (c) {
    if (!modoFileira()) { S.sel = c.dataset.id; render(); $("#v-biblioteca").scrollTo({ top: 0, behavior: "smooth" }); return; }
    if (e.detail === 0 && c.dataset.id === S.sel) { abrirDaFileira(); return; }   // (fileira: Enter numa capa já escolhida = A do controle)
    S.sel = c.dataset.id; render(); return;
  }
  const w = e.target.closest(".dock .what"); if (w) { S.sel = w.dataset.id; irPara("biblioteca"); return; }
  if (!e.target.closest(".menu")) fecharMenu();
});
document.addEventListener("dblclick", (e) => {
  const c = e.target.closest(".card"); if (!c || !S.instalados[c.dataset.id]) return;
  const j = S.catalogo.jogos.find((x) => x.id === c.dataset.id);
  if (j && j.partes && j.partes.length) { S.sel = j.id; render(); return; }   // colecao: escolhe qual no destaque
  acao("jogar", c.dataset.id);
});
$("#busca").addEventListener("input", (e) => {
  S.busca = e.target.value; if (S.view !== "biblioteca") irPara("biblioteca"); else render();
});
document.addEventListener("keydown", (e) => {
  if (e.ctrlKey && e.key.toLowerCase() === "k") {
    e.preventDefault();
    // a Retrô tem a busca dela (no meio da tela); nas outras abas, Ctrl K leva pra busca da Biblioteca
    if (S.view === "retro" && typeof Retro !== "undefined") Retro.focarBusca();
    else { if (S.view !== "biblioteca") irPara("biblioteca"); $("#busca").focus(); }
    return;
  }
  if (e.key === "Escape" && (typeof Retro !== "undefined") && Retro.fecharFicha()) return;
  if (e.key === "Escape") {
    const algo = ["#modal", "#opc", "#discos", "#reqs", "#menu-pop"].some((s) => !$(s).classList.contains("hidden"));
    $("#modal").classList.add("hidden"); $("#opc").classList.add("hidden"); $("#discos").classList.add("hidden"); $("#reqs").classList.add("hidden"); fecharMenu();
    if (algo) som("voltar");
  }
});
document.querySelectorAll(".view").forEach((v) => v.addEventListener("scroll", () => { fecharMenu(); topoSolido(); }));
// a barra do topo fica por cima da tela: quando rola, ganha fundo pra o logo e a busca não sumirem nas capas
function topoSolido() { const v = document.querySelector(".view:not(.hidden)"); document.querySelector(".top").classList.toggle("solida", !!v && v.scrollTop > 12); }
window.addEventListener("resize", () => { if (!new URLSearchParams(location.search).get("menu")) fecharMenu(); });   // a captura de tela do navegador de teste dispara resize
$("#trocar-pasta").onclick = () => enviar("escolherPasta");
$("#retro-apagar").onclick = () => confirmar("Apagar todos os jogos retrô?", "Todos os jogos retrô baixados e o emulador saem do PC. Seus saves continuam guardados e dá pra baixar de novo quando quiser.", () => enviar("retroApagarTudo"), "Apagar tudo");
$("#recarregar").onclick = () => { enviar("recarregar"); toast("Procurando jogos novos..."); };

// ---------- mensagens do programa ----------
// ---------- conta (licença) ----------
const COMPRAR = "";   // link do checkout do Overbox Avançado (quando existir)
const MOTIVO = {
  nao_encontrado: "Não achamos uma compra com esse email. Confira se é o mesmo email que você usou na compra.",
  inativa: "Essa compra foi cancelada ou reembolsada. Se acha que é engano, fale com o suporte.",
  outro_pc: "Esse email já está ativo em outro PC. Fale com o suporte pra liberar a troca de PC.",
  rede: "Não conseguimos falar com o servidor. Confira sua internet e tente de novo.",
  email_invalido: "Digite um email válido.",
  sem_pc: "Não conseguimos identificar este PC. Fale com o suporte.",
};
// o plano libera? tipo "nativos" (id do jogo) ou "retro" (id do console). Sem regras = tudo.
function permite(tipo, id) {
  const r = S.conta && S.conta.regras; if (!r || r[tipo] === undefined || r[tipo] === null) return true;
  return r[tipo] === "todos" || (Array.isArray(r[tipo]) && r[tipo].includes(id));
}
function botaoUpgrade() {
  const up = S.conta && S.conta.upgrade;
  return up && up.checkout ? `<button class="play" data-a="upgrade">${svgPlay}Liberar no ${esc(up.nome)}</button>`
    : `<p class="fora">Esse jogo não está no seu plano.</p>`;
}
function upgrade() { const up = S.conta && S.conta.upgrade; if (up && up.checkout) enviar("link", { url: up.checkout }); }
function contaUI() {
  const m = S.conta || {};
  $("#conta-email").textContent = m.email || "";
  $("#conta-plano").textContent = (m.plano_nome || "Overbox Avançado") + (m.expira_em ? ", até " + new Date(m.expira_em).toLocaleDateString("pt-BR") : "") +
    (m.offline ? ". Sem internet agora: o Overbox continua liberado por alguns dias." : ".");
  const b = $("#conta-upgrade"), up = m.upgrade;
  b.classList.toggle("hidden", !(up && up.checkout)); if (up) b.textContent = "Mudar pro " + up.nome;
  const r = $("#conta-rail"); if (r) r.title = "Sua conta: " + (m.email || "");
}
function licenca(m) {
  S.conta = m;
  const tela = $("#login"), erro = $("#lg-erro"), btn = $("#lg-btn");
  btn.disabled = false; btn.textContent = "Entrar";
  if (m.ok) {
    tela.classList.add("hidden");
    contaUI();
    if (S.catalogo) render();
    if (typeof Retro !== "undefined" && S.view === "retro") Retro.render();
    return;
  }
  tela.classList.remove("hidden");
  $("#lg-checando").classList.add("hidden"); $("#lg-entrar").classList.remove("hidden");
  if (m.email && !$("#lg-email").value) $("#lg-email").value = m.email;
  erro.textContent = MOTIVO[m.motivo] || (m.motivo ? "Não deu pra entrar (" + m.motivo + "). Fale com o suporte." : "");
  erro.classList.toggle("hidden", !erro.textContent);
  if (typeof Controle === "undefined" || !Controle.usando) $("#lg-email").focus();
}
$("#lg-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const email = $("#lg-email").value.trim();
  if (!email) { $("#lg-email").focus(); return; }
  const btn = $("#lg-btn"); btn.disabled = true; btn.textContent = "Entrando...";
  $("#lg-erro").classList.add("hidden");
  enviar("entrar", { email });
});
if (COMPRAR) { const b = $("#lg-comprar"); b.dataset.link = COMPRAR; b.classList.remove("hidden"); }
$("#conta-upgrade").onclick = upgrade;
$("#sair-conta").onclick = () => confirmar("Sair da conta?", "Pra usar o Overbox de novo neste PC, é só entrar com o mesmo email.", () => enviar("sairConta"), "Sair");

// ---------- em qual HD instalar ----------
function escolherDisco(m) {
  const j = S.catalogo.jogos.find((x) => x.id === m.id); if (!j) return;
  const lista = m.lista || [];
  if (lista.length <= 1) { enviar("instalar", { id: m.id }); return; }   // um HD só: instala direto
  const precisa = (j.instalado_bytes || 0) + 2 * 1073741824;   // instalado + folga pros arquivos temporários
  $("#d-sub").textContent = j.nome + " ocupa " + gb(j.instalado_bytes || 0) + " depois de instalado.";
  $("#d-l").innerHTML = lista.map((d) => {
    const cabe = d.livre >= precisa;
    const nome = d.raiz.replace(/\\$/, "") + (d.nome ? " " + d.nome : "");
    return `<button class="disco ${d.padrao ? "padrao" : ""}" data-base="${esc(d.base)}" ${cabe ? "" : "disabled"}>
      <span class="d-n">${esc(nome)}${d.padrao ? " <small>padrão</small>" : ""}</span>
      <span class="d-barra"><i style="width:${Math.min(100, Math.round(100 * (d.total - d.livre) / Math.max(1, d.total)))}%"></i></span>
      <span class="d-l">${cabe ? gb(d.livre) + " livres de " + gb(d.total) : "Sem espaço: só " + gb(d.livre) + " livres"}</span>
      <span class="d-p">${esc(d.base)}</span></button>`;
  }).join("");
  $("#discos").dataset.id = m.id;
  $("#discos").classList.remove("hidden");
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("#d-l .disco"); if (!b || b.disabled) return;
  $("#discos").classList.add("hidden");
  enviar("instalar", { id: $("#discos").dataset.id, base: b.dataset.base });
});

function receber(m) {
  if (m.tipo === "licenca") { licenca(m); return; }
  if (m.tipo === "discos") { escolherDisco(m); return; }
  if (m.tipo === "pad") { if (typeof Controle !== "undefined") Controle.recebeuNativo(m); return; }
  if (m.tipo === "jogo") { if (typeof Entrada !== "undefined") Entrada.recebeu(m); return; }
  if (m.tipo === "pausa") { if (typeof Pausa !== "undefined") Pausa.recebeu(m); return; }   // menu por cima do jogo retrô (pausa.js)
  if (m.tipo === "controles") { if (typeof Controle !== "undefined") Controle.recebeuControles(m); return; }
  if (m.tipo === "steam") { toast(m.texto); return; }
  if (m.tipo === "foraDoPlano") {
    const up = S.conta && S.conta.upgrade;
    if (up && up.checkout) confirmar("Esse jogo não está no seu plano", "Ele faz parte do " + up.nome + ". Quer ver como liberar?", upgrade, "Ver o " + up.nome);
    else toast("Esse jogo não está no seu plano.");
    return;
  }
  if ((typeof Retro !== "undefined") && Retro.receber(m)) return;
  if (m.tipo === "estado") {
    S.catalogo = m.catalogo && m.catalogo.jogos ? m.catalogo : { jogos: [] };
    S.offline = !!(m.catalogo && m.catalogo.offline);
    S.atualizandoPort = m.atualizandoPort || [];
    S.instalados = m.instalados || {}; S.pasta = m.pasta || ""; S.livre = m.livre || 0; S.versao = m.versao || S.versao;
    // a fila da tela é a do programa: o que não veio no estado some (nada de download fantasma)
    S.fila = {};
    (m.fila || []).forEach((t) => { if (["fila", "baixando", "pausado", "erro"].includes(t.fase)) S.fila[t.id] = t; });
    render();
  } else if (m.tipo === "progresso") {
    const antes = S.fila[m.id];
    S.fila[m.id] = m;
    if (m.fase === "erro" && !(antes && antes.fase === "erro")) som("erro");
    const ativo = (f) => f === "fila" || f === "baixando";
    if (ativo(m.fase) && !(antes && ativo(antes.fase))) som("baixar");   // começou (instalar, atualizar, continuar ou tentar de novo)
    if (m.fase === "pronto") som("pronto");
    if (m.fase === "pronto") { const j = S.catalogo.jogos.find((x) => x.id === m.id); toast((j ? j.nome : "Jogo") + " instalado. É só clicar em Jogar."); }
    if (m.fase === "cancelado" || m.fase === "pronto") delete S.fila[m.id];
    render();
  } else if (m.tipo === "aviso") toast(m.texto);
  else if (m.tipo === "opcoes") abrirOpcoes(m.id, m.valores || {});
}
if (ponte) ponte.addEventListener("message", (e) => receber(e.data));

// ---------- modo de exemplo (fora do programa) ----------
function demo(m) {
  if (m.cmd === "opcoes") { const j = S.catalogo.jogos.find((x) => x.id === m.id); const v = {}; (j.opcoes || []).forEach((o) => v[o.id] = o.padrao); setTimeout(() => receber({ tipo: "opcoes", id: m.id, valores: v }), 50); return; }
  if (m.cmd === "salvarOpcoes") { receber({ tipo: "aviso", texto: "Configurações salvas. Valem na próxima vez que o jogo abrir." }); return; }
  if (m.cmd === "iniciar") {
    const base = "capas/";
    receber({ tipo: "estado", versao: "0.1", pasta: "D:\\Overbox\\Jogos", livre: 412 * 1073741824, instalados: { gow3: { versao: 3, port_tag: "windows-v2.2.0", port_disponivel: "windows-v2.4.1" }, black: { versao: 1 }, uncharted: { versao: 1 } },
      fila: [{ id: "bloodborne", fase: "baixando", baixado: 13 * 1073741824, total: 31063000000, velocidade: 25800000 }],
      catalogo: { jogos: [
        { id: "gow3", nome: "God of War III", subtitulo: "Remastered", plataforma: "PS4", tipo: "Port nativo", genero: "Ação", ano: 2015, idioma: "Português (menus e áudio)", fps: "120 FPS", descricao: "Kratos contra o Olimpo, rodando direto no processador do PC, sem emulador. Abre em tela cheia e em português.", baixar_bytes: 21934000000, instalado_bytes: 33800000000, versao: 3, capa: base + "c_gow3.jpg", destaque: base + "hero_gow3.jpg", port: { repo: "FelipePrado0/gow3_pc", tag_pacote: "windows-v2.2.0" }, opcoes: [{"id": "tela", "nome": "Modo de tela", "valores": [["borderless", "Tela cheia"], ["fullscreen", "Tela cheia exclusiva"], ["windowed", "Janela"]], "padrao": "borderless", "onde": [{"tipo": "ini", "arquivo": "gow3-windows/gow3.ini", "chave": "display_mode"}]}, {"id": "fps", "nome": "FPS do jogo", "valores": [["60", "60"], ["120", "120"], ["240", "240"]], "padrao": "120", "onde": [{"tipo": "ini", "arquivo": "gow3-windows/gow3.ini", "chave": "engine_fps"}]}, {"id": "limite", "nome": "Limite de FPS", "valores": [["30", "30"], ["60", "60"], ["120", "120"], ["240", "240"], ["0", "Sem limite"]], "padrao": "0", "onde": [{"tipo": "ini", "arquivo": "gow3-windows/gow3.ini", "chave": "fps_limit"}], "dica": "Segura o FPS num valor fixo. Ajuda a deixar o jogo mais estável em PC mais fraco."}, {"id": "res", "nome": "Resolução", "valores": [["480p", "480p"], ["720p", "720p"], ["native", "1080p"], ["1440p", "1440p"], ["1800p", "1800p"], ["4K", "4K"]], "padrao": "native", "onde": [{"tipo": "ini", "arquivo": "gow3-windows/gow3.ini", "chave": "render_resolution"}], "dica": "Resolução menor deixa o jogo mais leve."}, {"id": "vsync", "nome": "VSync", "valores": [["1", "Ligado"], ["0", "Desligado"]], "padrao": "1", "onde": [{"tipo": "ini", "arquivo": "gow3-windows/gow3.ini", "chave": "vsync"}]}, {"id": "mostrar_fps", "nome": "Mostrar FPS na tela", "valores": [["1", "Ligado"], ["0", "Desligado"]], "padrao": "0", "onde": [{"tipo": "ini", "arquivo": "gow3-windows/gow3.ini", "chave": "show_fps"}]}] },
        { id: "bloodborne", nome: "Bloodborne", plataforma: "PS4", tipo: "Port nativo", genero: "Ação e RPG", ano: 2015, idioma: "Português (texto e dublagem)", fps: "60 FPS ou mais", requisito: "Pede uns 8 GB de memória livre para abrir", descricao: "Yharnam, caçadores e pesadelos, rodando nativo no PC em tela cheia e dublado em português.", baixar_bytes: 31063000000, instalado_bytes: 31718000000, versao: 1, capa: base + "c_bloodborne.jpg" },
        { id: "uncharted", nome: "Uncharted", subtitulo: "Coleção Nathan Drake", plataforma: "PS4", tipo: "Port nativo", genero: "Ação e aventura", ano: 2015, idioma: "Português", fps: "60 ou 120 FPS", descricao: "A trilogia de Nathan Drake remasterizada, rodando direto no PC. Escolha por qual aventura começar.", baixar_bytes: 50000000000, instalado_bytes: 64000000000, versao: 1, capa: base + "c_uncharted.jpg", destaque: base + "hero_uncharted.jpg", partes: [{ id: "u1", nome: "Uncharted", sub: "Drake's Fortune" }, { id: "u2", nome: "Uncharted 2", sub: "Among Thieves" }, { id: "u3", nome: "Uncharted 3", sub: "Drake's Deception" }] },
        { id: "black", nome: "Black", plataforma: "Xbox", tipo: "Port nativo", genero: "Tiro", ano: 2006, idioma: "Português (legendas)", fps: "60 FPS", descricao: "O tiroteio mais destrutivo da sua época, rodando direto no PC a 60 FPS e legendado em português.", baixar_bytes: 1190000000, instalado_bytes: 1630000000, versao: 1, capa: base + "n_black.jpg", destaque: base + "h_black.jpg" },
        { id: "dbzbt3", nome: "Dragon Ball Z Budokai Tenkaichi 3", plataforma: "PS2", tipo: "Port nativo", genero: "Luta", ano: 2007, idioma: "Inglês", fps: "60 FPS", descricao: "O clássico de luta de Dragon Ball com mais de 150 personagens, rodando nativo no PC em tela cheia e widescreen.", baixar_bytes: 1943000000, instalado_bytes: 2920000000, versao: 1, capa: base + "n_dbzbt3.jpg", destaque: base + "h_dbzbt3.jpg" },
        { id: "mc3", nome: "Midnight Club 3", subtitulo: "DUB Edition Remix", plataforma: "Xbox", tipo: "Recompilação", genero: "Corrida", ano: 2005, idioma: "Inglês", fps: "60 FPS", descricao: "Rachas pelas ruas de San Diego, Atlanta e Detroit, recompilado para rodar direto no PC.", baixar_bytes: 3586000000, instalado_bytes: 4907000000, versao: 1, capa: base + "n_mc3.jpg", destaque: base + "h_mc3.jpg" },
        { id: "infamous", nome: "inFAMOUS Second Son", plataforma: "PS4", tipo: "Port nativo", genero: "Ação", ano: 2014, idioma: "Português", fps: "60 FPS", descricao: "Delsin Rowe e seus poderes de fumaça e neon por Seattle, rodando nativo no PC.", baixar_bytes: 24000000000, instalado_bytes: 30000000000, versao: 1, capa: base + "c_infamous.jpg", destaque: base + "hero_infamous.jpg" },
        { id: "downpour", nome: "Silent Hill", subtitulo: "Downpour", plataforma: "Xbox 360", tipo: "Recompilação", genero: "Terror", ano: 2012, idioma: "Português", fps: "60 FPS", descricao: "Murphy Pendleton preso em Silent Hill, recompilado para rodar direto no PC.", baixar_bytes: 4490000000, instalado_bytes: 4620000000, versao: 1, capa: base + "n_downpour.jpg", destaque: base + "h_downpour.jpg" },
      ] } });
    const v = new URLSearchParams(location.search).get("view"); if (v) irPara(v);
    const s = new URLSearchParams(location.search).get("sel"); if (s) { S.sel = s; render(); }
    // ?menu=1 abre o menu dos tres pontos e simula um download andando (pra conferir o visual)
    if (new URLSearchParams(location.search).get("opc")) setTimeout(() => acao("opcoes", S.sel), 800);
    if (new URLSearchParams(location.search).get("menu")) { setTimeout(() => acao("menu", S.sel), 1200); setInterval(() => { S.fila.bloodborne.baixado += 50000000; render(); }, 300); }
  }
}

enviar("iniciar");
enviar("licenca");
