// Modo TV do Overbox (como o Big Picture da Steam): o botão do meio do controle (PS, Xbox, Home; botão 16) ou a tecla
// Home entra e sai. É a Biblioteca no modo Fileira, em tela cheia, com a barra lateral (a aba Retrô fica), relógio no
// topo e a barra de botões embaixo (tv.css). Ao sair, volta como estava (grade ou fileira).
// Entrada (própria, diferente da abertura do Overbox; som "tv" do sons.js): a tela escurece, o contorno do controle
// conectado (o desenho do aviso de controle conectado) se desenha dos dois lados ao mesmo tempo com a ponta do traço em
// verde, os detalhes aparecem e a luz acende, "Ligando o modo TV" com uma barra enchendo, e a tela do modo TV se monta
// (barra lateral, arte, título e as capas subindo uma a uma).
// O aviso de controle conectado ganha a linha "Aperte [PS] pra ligar o modo TV" e a barrinha de dicas, "[PS] Modo TV".
"use strict";
const TV = (() => {
  let aberto = false, trocando = false, antes = null, ligouCheia = false;
  const raiz = document.documentElement;
  const PS = "M8.984 2.596v17.547l3.915 1.261V6.688c0-.69.304-1.151.794-.991.636.18.76.814.76 1.505v5.875c2.441 1.193 4.362-.002 4.362-3.152 0-3.237-1.126-4.675-4.438-5.827-1.307-.448-3.728-1.186-5.39-1.502zm4.656 16.241l6.296-2.275c.715-.258.826-.625.246-.818-.586-.192-1.637-.139-2.357.123l-4.205 1.5V14.98l.24-.085s1.201-.42 2.913-.615c1.696-.18 3.785.03 5.437.661 1.848.601 2.04 1.472 1.576 2.072-.465.6-1.622 1.036-1.622 1.036l-8.544 3.107V18.86zM1.807 18.6c-1.9-.545-2.214-1.668-1.352-2.32.801-.586 2.16-1.052 2.16-1.052l5.615-2.013v2.313L4.205 17c-.705.271-.825.632-.239.826.586.195 1.637.15 2.343-.12L8.247 17v2.074c-.12.03-.256.044-.39.073-1.939.331-3.996.196-6.038-.479z";
  const XB = "M4.102 21.033C6.211 22.881 8.977 24 12 24c3.026 0 5.789-1.119 7.902-2.967 1.877-1.912-4.316-8.709-7.902-11.417-3.582 2.708-9.779 9.505-7.898 11.417zm11.16-14.406c2.5 2.961 7.484 10.313 6.076 12.912C23.002 17.48 24 14.861 24 12.004c0-3.34-1.365-6.362-3.57-8.536 0 0-.027-.022-.082-.042-.063-.022-.152-.045-.281-.045-.592 0-1.985.434-4.805 3.246zM3.654 3.426c-.057.02-.082.041-.086.042C1.365 5.642 0 8.664 0 12.004c0 2.854.998 5.473 2.661 7.533-1.401-2.605 3.579-9.951 6.08-12.91-2.82-2.813-4.216-3.245-4.806-3.245-.131 0-.223.021-.281.046v-.002zM12 3.551S9.055 1.828 6.755 1.746c-.903-.033-1.454.295-1.521.339C7.379.646 9.659 0 11.984 0H12c2.334 0 4.605.646 6.766 2.085-.068-.046-.615-.372-1.52-.339C14.946 1.828 12 3.545 12 3.545v.006z";
  const CASA = "M12 3.2l9.3 8.1h-2.8V20h-4.6v-5.6h-3.8V20H5.5v-8.7H2.7z";
  const C = () => (typeof Controle !== "undefined" ? Controle : null);
  const esp = (ms) => new Promise((r) => setTimeout(r, ms));
  const guia = (t, cls) => `<i class="tv-guia${cls ? " " + cls : ""}"><svg viewBox="0 0 24 24"><path d="${t === "ps" ? PS : t === "nintendo" ? CASA : XB}"/></svg></i>`;
  const tipoAgora = () => { const c = C(); return c && c.usando ? c.tipo : null; };

  // ---------- relógio no topo, barra de botões embaixo e as instruções do modo TV ----------
  function montar() {
    if (document.getElementById("tv-base")) return;
    const busca = document.querySelector(".top .search");
    const h = document.createElement("span"); h.id = "tv-hora";
    if (busca) busca.after(h); else document.querySelector(".top").appendChild(h);
    const b = document.createElement("footer"); b.id = "tv-base"; document.body.appendChild(b);
    document.addEventListener("controle", dicas);
    setInterval(() => { if (aberto) relogio(); }, 5000);
  }
  function relogio() { const h = document.getElementById("tv-hora"); if (h) h.textContent = new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" }); }
  function dicas() {
    const b = document.getElementById("tv-base"); if (!b) return;
    const c = C(), d = (a) => (c ? c.dica(a) : ""), t = tipoAgora();
    b.innerHTML = `<span class="tv-d">${d("lb")}${d("rb")}${t ? "Trocar aba" : ""}</span>` +
      `<span class="tv-d">${d("ok")}Selecionar</span><span class="tv-d">${d("voltar")}Voltar</span>` +
      `<span class="tv-d">${t ? guia(t) : '<b class="bt bt-kb">Home</b>'}Sair do modo TV</span>`;
  }
  function instrucoes() {
    // aviso de "controle conectado": quando ele fica "Conectado", entra a linha de como ligar o modo TV
    const av = document.getElementById("gp-aviso");
    if (av) new MutationObserver(() => {
      if (aberto || !av.classList.contains("ok") || av.querySelector(".ga-tv")) return;
      const tx = av.querySelector(".ga-tx"), svg = av.querySelector(".ga-ico svg"); if (!tx) return;
      const t = svg && svg.classList.contains("ctl-ps") ? "ps" : svg && svg.classList.contains("ctl-nintendo") ? "nintendo" : "xbox";
      tx.insertAdjacentHTML("beforeend", `<small class="ga-tv">Aperte ${guia(t, "mini")} pra ligar o modo TV</small>`);
    }).observe(av, { attributes: true, attributeFilter: ["class"], childList: true });
    // aba Retrô no modo TV: "[PS] Sair do modo TV" na barrinha de dicas dela (ela se redesenha a cada tela)
    const vr = document.getElementById("v-retro");
    if (vr) new MutationObserver(() => {
      const tk = vr.querySelector(".rt-teclas"); if (!tk) return;
      const tem = tk.querySelector(".rt-tv");
      if (aberto && !tem) tk.insertAdjacentHTML("beforeend", `<span class="rt-tv">${tipoAgora() ? guia(tipoAgora(), "mini") : "<b>Home</b>"}Sair do modo TV</span>`);
      else if (!aberto && tem) tem.remove();
    }).observe(vr, { childList: true, subtree: true });
    // barrinha de dicas do controle (fora do modo TV): "[PS] Modo TV" no fim
    const gd = document.getElementById("gp-dicas");
    if (gd) new MutationObserver(() => {
      if (!gd.innerHTML || gd.querySelector(".gd-tv")) return;
      gd.insertAdjacentHTML("beforeend", `<span class="gd-tv">${guia(tipoAgora() || "xbox", "mini")}Modo TV</span>`);
    }).observe(gd, { childList: true });
  }

  // ---------- trocar o layout (com a tela coberta) ----------
  const fileira = () => raiz.classList.contains("modo-fileira");
  function redesenhar() {
    if (typeof render === "function") { render.selVisto = null; const g = document.getElementById("grid"); if (g) g.__alvo = null; render(); }
    if (typeof alturaHero === "function") alturaHero();
  }
  function aplicar(tv) {
    if (tv) {
      antes = { fileira: fileira(), view: S.view };
      if (S.view !== "biblioteca" && typeof irPara === "function") irPara("biblioteca");
      raiz.classList.add("modo-tv", "modo-fileira");
    } else {
      raiz.classList.remove("modo-tv");
      if (antes && !antes.fileira) raiz.classList.remove("modo-fileira");
      document.querySelectorAll(".rt-teclas .rt-tv").forEach((e) => e.remove());
    }
    redesenhar(); relogio(); dicas();
    if (tv) {   // a fileira começa no jogo escolhido (encostado na esquerda), não com ele lá no canto
      const g = document.getElementById("grid"), cards = g ? [...g.querySelectorAll(".card")] : [], i = cards.findIndex((c) => c.classList.contains("sel"));
      if (i > 0 && cards.length > 1) { const passo = cards[1].offsetLeft - cards[0].offsetLeft, alvo = Math.min(i * passo, g.scrollWidth - g.clientWidth); g.scrollTo({ left: alvo, behavior: "instant" }); g.__alvo = alvo; }
    }
    // tela cheia: o modo TV ocupa a tela toda. Se o Overbox estava em janela, liga o F11 (tela cheia sem bordas, comando
    // "telaCheia" do programa, que alterna) e desliga de novo ao sair
    const cheia = () => Math.abs(innerWidth - screen.width) <= 2 && Math.abs(innerHeight - screen.height) <= 2;
    if (tv) { ligouCheia = !cheia(); if (ligouCheia) enviar("telaCheia"); }
    else if (ligouCheia) { ligouCheia = false; if (cheia()) enviar("telaCheia"); }
  }
  function focarCapa() {
    const c = document.querySelector("#grid .card.sel") || document.querySelector("#grid .card");
    if (c) { c.focus({ preventScroll: true }); if (typeof alinharFileira === "function") alinharFileira(c, false); }
  }

  // ---------- o controle que vai ser desenhado ----------
  function tipoDe(id) {
    id = (id || "").toLowerCase();
    if (/xbox|xinput|045e/.test(id)) return "xbox";
    if (/054c|dualsense|dualshock|playstation|ps4|ps5|wireless controller/.test(id)) return "ps";
    if (/057e|nintendo|pro controller|joy-con|switch/.test(id)) return "nintendo";
    return id ? "xbox" : null;
  }
  function desenhoControle(id) {   // o que apertou o botão; pelo teclado, o último usado (sem controle ligado: sem desenho)
    const c = C(); if (!c || !c.desenho) return "";
    let t = tipoDe(id);
    if (!t) { const algum = navigator.getGamepads && [...navigator.getGamepads()].some(Boolean); if (!algum && !c.usando) return ""; t = c.tipo || "ps"; }
    return c.desenho(t);
  }
  // prepara o desenho pra ser "desenhado": traço em unidades do desenho (sem vector-effect), o contorno vira 2 metades
  // (cada uma sai do alto e desce por um lado) + 2 pontas verdes que andam junto com o traço
  function preparar(svg) {
    svg.querySelectorAll("[vector-effect]").forEach((e) => e.removeAttribute("vector-effect"));
    const vb = svg.viewBox.baseVal, px = svg.getBoundingClientRect().width || 660, u = vb && vb.width ? vb.width / px : 1.5;
    [["--sw-contorno", 2.6], ["--sw-ponta", 3.6], ["--sw-c", 1.5], ["--sw-l", 1.15]].forEach(([k, v]) => svg.style.setProperty(k, (v * u).toFixed(2)));
    const corpo = svg.querySelector(".corpo"), d = corpo && corpo.getAttribute("d");
    const contorno = d ? [...svg.querySelectorAll("path.c")].find((p) => p.getAttribute("d") === d) : null;
    const det = [...svg.querySelectorAll(".l, .sb, .c")].filter((e) => e !== contorno);
    det.forEach((e) => { let n = 3000; try { n = Math.ceil(e.getTotalLength()) + 2; } catch (x) {} e.style.strokeDasharray = n + " " + n; e.style.strokeDashoffset = n; e._len = n; });
    let partes = null;
    if (contorno) {
      const L = contorno.getTotalLength(), s = Math.min(L * 0.05, 110);
      contorno.style.display = "none";
      const nova = (cls) => { const p = contorno.cloneNode(false); p.removeAttribute("style"); p.setAttribute("class", cls); contorno.after(p); return p; };
      const a = nova("tv-c"), b = nova("tv-c"), pa = nova("tv-ponta"), pb = nova("tv-ponta");
      a.style.strokeDasharray = b.style.strokeDasharray = L + " " + L;
      a.style.strokeDashoffset = L; b.style.strokeDashoffset = -L;
      pa.style.strokeDasharray = pb.style.strokeDasharray = s + " " + (L + s);
      pa.style.strokeDashoffset = s; pb.style.strokeDashoffset = -L;
      partes = { L, s, a, b, pa, pb };
    }
    return { svg, det, partes };
  }
  const T = { traco: 850, curva: "cubic-bezier(.45,0,.2,1)" };
  function animarDesenho(dd) {
    const { svg, det, partes } = dd, D = T.traco, o = { fill: "both" };
    if (partes) {
      const { L, s, a, b, pa, pb } = partes, q = { duration: D, easing: T.curva, fill: "both" };
      a.animate([{ strokeDashoffset: L }, { strokeDashoffset: L / 2 }], q);
      b.animate([{ strokeDashoffset: -L }, { strokeDashoffset: -L / 2 }], q);
      pa.animate([{ strokeDashoffset: s }, { strokeDashoffset: s - L / 2 }], q);
      pb.animate([{ strokeDashoffset: -L }, { strokeDashoffset: -L / 2 }], q);
      [pa, pb].forEach((p) => p.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 200, delay: D - 40, fill: "both" }));
    }
    det.forEach((e, i) => e.animate([{ strokeDashoffset: e._len }, { strokeDashoffset: 0 }], { duration: 420, delay: D - 120 + Math.min(i, 30) * 6, easing: "cubic-bezier(.3,0,.2,1)", ...o }));
    svg.querySelectorAll(".corpo").forEach((e) => e.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 320, delay: D - 60, ...o }));
    svg.querySelectorAll(".d, .lt, .logo").forEach((e) => e.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 260, delay: D + 120, ...o }));
    const ps = svg.classList.contains("ctl-ps"), nt = svg.classList.contains("ctl-nintendo");
    svg.querySelectorAll(nt ? ".luz.l1" : ".luz").forEach((e) => e.animate(ps
      ? [{ opacity: 0, stroke: "#2a3039" }, { opacity: 1, stroke: "#a9cbff", offset: 0.45 }, { opacity: 1, stroke: "#3d8bff" }]
      : nt ? [{ opacity: 0 }, { opacity: 1, fill: "#3ddc84" }]
           : [{ opacity: 0, fill: "#59616d" }, { opacity: 1, fill: "#ffffff", offset: 0.45 }, { opacity: 1, fill: "#e9edf2" }],
      { duration: 520, delay: D + 250, ...o }));
  }

  // ---------- entrar e sair ----------
  async function entrar(id) {
    if (aberto || trocando) return;
    trocando = true; montar();
    const ab = document.createElement("div"); ab.id = "tv-ab";
    ab.innerHTML = `<div class="tv-palco">${desenhoControle(id)}<div class="tv-tx"><b>Ligando o modo TV</b><i class="tv-barra"><u></u></i></div></div>`;
    document.body.appendChild(ab);
    const svg = ab.querySelector("svg.ctl"), dd = svg ? preparar(svg) : null;
    const palco = ab.querySelector(".tv-palco"), tx = ab.querySelector(".tv-tx"), barra = ab.querySelector(".tv-barra u");
    ab.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200, easing: "ease-out", fill: "both" });
    if (typeof Sons !== "undefined") Sons.tocar("tv");
    await esp(200);
    aplicar(true); aberto = true;           // tela já coberta: troca o layout por baixo
    // controle se desenhando (ou, sem controle, só o texto); "Ligando o modo TV" e a barra
    const ini = dd ? T.traco + 150 : 150, barraIni = dd ? T.traco + 300 : 300, barraDur = dd ? 800 : 1650;
    if (dd) animarDesenho(dd);
    tx.animate([{ opacity: 0, translate: "0 12px" }, { opacity: 1, translate: "0 0" }], { duration: 400, delay: ini, easing: "cubic-bezier(.2,.8,.2,1)", fill: "both" });
    barra.animate([{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], { duration: barraDur, delay: barraIni, easing: "cubic-bezier(.45,0,.25,1)", fill: "both" });
    await esp(barraIni + barraDur);
    // sai: o controle e o texto recuam, o fundo some e a tela do modo TV se monta por baixo
    palco.animate([{ opacity: 1, scale: 1 }, { opacity: 0, scale: 0.96 }], { duration: 280, easing: "cubic-bezier(.6,0,.4,1)", fill: "both" });
    await esp(150);
    montarTela();
    ab.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 420, easing: "ease-out", fill: "both" });
    await esp(440); ab.remove();
    focarCapa();
    trocando = false;
  }
  function montarTela() {
    const g = document.getElementById("grid"), gr = g ? g.getBoundingClientRect() : null, cards = g ? [...g.querySelectorAll(".card")] : [];
    let k = 0;
    cards.forEach((c) => { const r = c.getBoundingClientRect(); if (gr && r.right > gr.left && r.left < gr.right) c.style.setProperty("--i", k++); });
    raiz.classList.remove("tv-entra"); void raiz.offsetWidth; raiz.classList.add("tv-entra");
    setTimeout(() => { raiz.classList.remove("tv-entra"); cards.forEach((c) => c.style.removeProperty("--i")); }, 1500);
  }
  async function sair() {
    if (!aberto || trocando) return;
    trocando = true;
    const ab = document.createElement("div"); ab.id = "tv-ab"; document.body.appendChild(ab);
    ab.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 180, easing: "ease-out", fill: "both" });
    if (typeof Sons !== "undefined") Sons.tocar("voltar");
    await esp(190);
    aplicar(false); aberto = false;
    ab.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 280, easing: "ease-out", fill: "both" });
    await esp(300); ab.remove();
    const c = document.querySelector("#grid .card.sel"); if (c && C() && C().usando) c.focus({ preventScroll: true });
    trocando = false;
  }
  const alternar = (id) => (aberto ? sair() : entrar(id));

  // ---------- botão do meio do controle ----------
  // controle que o navegador vê (o .exe de marketing) ...
  const apertado = {};
  setInterval(() => {
    const gps = navigator.getGamepads ? [...navigator.getGamepads()].filter(Boolean) : [];
    for (const g of gps) {
      const b = !!(g.buttons[16] && g.buttons[16].pressed), k = g.index + "|" + g.id;
      if (b && !apertado[k] && document.hasFocus()) alternar(g.id);
      apertado[k] = b;
    }
  }, 50);
  // ... e o controle lido pelo programa do Overbox (mensagem "pad", botão 16 na lista)
  let guiaNativo = false;
  const receber0 = window.receber;
  if (typeof receber0 === "function") window.receber = function (m) {
    if (m && m.tipo === "pad") { const g = (m.b || []).includes(16); if (g && !guiaNativo) alternar(m.id); guiaNativo = g; }
    return receber0.apply(this, arguments);
  };
  // teclado: Home entra/sai (fora de caixa de texto)
  addEventListener("keydown", (e) => {
    if (e.key !== "Home" || (e.target.closest && e.target.closest("input, textarea"))) return;
    if (!aberto && S.view === "retro" && typeof Retro !== "undefined" && Retro.R && Retro.R.tela === "jogos") return;   // (Home = primeiro jogo da lista)
    e.preventDefault(); alternar();
  }, true);

  instrucoes();
  return { entrar, sair, alternar, get aberto() { return aberto; } };
})();
