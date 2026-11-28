// Entrada no jogo: ao apertar Jogar, um "portal" leva da tela do Overbox pra arte do jogo e fica a tela de "Carregando"
// até a janela do jogo aparecer. Aí o programa minimiza o Overbox (Jogo.cs) e, quando o jogo fecha, ele volta.
// Jeito de entrar: cortina de luz (a linha da abertura corta a tela e abre a arte). Os outros (portal: um círculo sai do
// botão Jogar; mergulho: a arte vem de perto) ficam prontos aqui, mas sem escolha na tela.
"use strict";
const Entrada = (() => {
  const ESTILOS = ["cortina", "portal", "mergulho", "nenhuma"];
  let estilo = "cortina";
  try { localStorage.removeItem("overbox_entrada"); } catch (e) {}
  let el = null, atual = null, demoraT = 0, fimT = 0, demoT = 0;

  function montar() {
    if (el) return el;
    el = document.createElement("div"); el.id = "entrando"; el.setAttribute("aria-live", "polite");
    el.innerHTML = `<div class="en-veu"></div>
      <div class="en-palco"><div class="en-arte"></div><div class="en-escuro"></div>
        <div class="en-tx"><small>Abrindo</small><h2></h2><p class="en-sub"></p><p class="en-st">Carregando o jogo...</p><div class="en-barra"><i></i></div></div>
        <div class="en-dica"></div><div class="en-ctl hidden"></div></div>
      <div class="en-linha"></div>
      <svg class="en-anel" aria-hidden="true"><circle r="0"/></svg>`;
    document.body.appendChild(el);
    return el;
  }
  const dicaVoltar = () => `${typeof Controle !== "undefined" && Controle.usando ? Controle.dica("voltar") : "<b class=\"bt bt-kb\">Esc</b>"}Voltar pro Overbox`;

  // quadro "Como jogar": linhas [tipo, texto] do catálogo (controles_jogos.py); [Tecla] vira a tecla desenhada
  const ICO = {
    teclado: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2.5" y="6" width="19" height="12"/><path d="M6.5 10h1M10 10h1M13.5 10h1M17 10h1M6.5 14h1M16.5 14h1M10 14h4.5"/></svg>',
    trocar: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 7h11M18.5 7h2M3.5 17h4M11.5 17h9"/><rect x="14.5" y="5" width="4" height="4"/><rect x="7.5" y="15" width="4" height="4"/></svg>',
  };
  function quadroControles(c) {
    if (!Array.isArray(c) || !c.length) return "";
    const tx = (s) => esc(s).replace(/\[([^\]]+)\]/g, '<b class="bt">$1</b>');
    return '<b class="en-ctl-tit">Como jogar</b>' + c.map((l) => `<p class="en-ctl-l">${ICO[l[0]] || ICO.teclado}<span>${tx(l[1])}</span></p>`).join("");
  }

  // o = {id, nome, sub, arte (url), pixel (arte de jogo antigo), x, y (de onde sai o portal), demo, controles}
  function abrir(o) {
    const e = montar(); atual = o;
    clearTimeout(demoraT); clearTimeout(fimT); clearTimeout(demoT);
    e.className = ""; void e.offsetWidth;
    e.querySelector(".en-arte").innerHTML = o.arte ? `<img src="${esc(o.arte)}" alt=""${o.pixel ? ' class="px"' : ""}>` : "";
    e.querySelector(".en-tx h2").textContent = o.nome || "";
    e.querySelector(".en-sub").textContent = o.sub || "";
    e.querySelector(".en-st").textContent = "Carregando o jogo...";
    e.querySelector(".en-dica").innerHTML = dicaVoltar();
    const ctl = e.querySelector(".en-ctl"); ctl.innerHTML = quadroControles(o.controles); ctl.classList.toggle("hidden", !ctl.innerHTML);
    const x = o.x != null ? o.x : innerWidth / 2, y = o.y != null ? o.y : innerHeight / 2;
    e.style.setProperty("--x", x + "px"); e.style.setProperty("--y", y + "px");
    const c = e.querySelector(".en-anel circle"); c.setAttribute("cx", x); c.setAttribute("cy", y);
    e.classList.add("ativo", "e-" + estilo);
    if (typeof Sons !== "undefined") Sons.tocar(estilo === "nenhuma" ? "jogar" : "entrar_" + estilo);
    // o programa não deu sinal (não conseguiu abrir o jogo): a tela não fica presa
    if (!o.demo) demoraT = setTimeout(() => { if (atual === o && !o.abrindo) fechar(); }, 15000);
  }
  function fechar() {
    if (!el || !el.classList.contains("ativo")) return;
    clearTimeout(demoraT); clearTimeout(fimT); clearTimeout(demoT);
    el.classList.add("sai"); atual = null;
    setTimeout(() => { if (el.classList.contains("sai")) { el.className = ""; el.querySelector(".en-arte").innerHTML = ""; } }, 380);
  }
  // dados da tela pra um jogo (da biblioteca ou retrô) quando quem avisa é o programa
  function dadosDe(id) {
    const j = typeof S !== "undefined" && S.catalogo ? S.catalogo.jogos.find((x) => x.id === id) : null;
    if (j) return { id, nome: j.nome, sub: j.subtitulo || "", arte: (j.banners && j.banners[0]) || j.destaque || j.capa, controles: j.controles };
    if (typeof Retro !== "undefined" && Retro.entradaDe) { const r = Retro.entradaDe(id); if (r) return r; }
    return { id, nome: "" };
  }
  // mensagens do programa sobre o jogo abrindo (Jogo.cs)
  function recebeu(m) {
    if (m.fase === "abrindo") {
      if (!atual || atual.id !== m.id || !el.classList.contains("ativo")) abrir(dadosDe(m.id));
      atual.abrindo = true; clearTimeout(demoraT);
      demoraT = setTimeout(() => { if (atual && atual.id === m.id) el.querySelector(".en-st").textContent = "Está demorando mais que o normal. Dá pra voltar pro Overbox enquanto isso."; }, 45000);
    } else if (m.fase === "aberto") {
      // a janela do jogo apareceu: o programa minimiza o Overbox; quando ele voltar, a tela já está normal
      if (atual && atual.id === m.id) { el.querySelector(".en-st").textContent = "Pronto!"; fimT = setTimeout(fechar, 900); }
    } else if (m.fase === "fechou" || m.fase === "fechouSemAbrir" || m.fase === "erro") {
      if (atual && atual.id === m.id) fechar();
      if (m.fase === "fechouSemAbrir" && typeof toast === "function") toast("O jogo fechou antes de abrir. Tente de novo; se continuar, fale com o suporte.");
    }
  }
  // prévia (Configurações): mostra a entrada com o jogo escolhido na biblioteca e volta sozinha
  function demo(qual) {
    if (qual) estilo = qual;
    const d = dadosDe(typeof S !== "undefined" ? S.sel : ""); d.demo = true;
    abrir(d); demoT = setTimeout(fechar, 3600);
  }
  addEventListener("keydown", (e) => { if (e.key === "Escape" && el && el.classList.contains("ativo")) { e.preventDefault(); e.stopPropagation(); fechar(); } }, true);
  return { abrir, fechar, recebeu, demo, get ativa() { return !!(el && el.classList.contains("ativo") && !el.classList.contains("sai")); }, get estilo() { return estilo; } };
})();
