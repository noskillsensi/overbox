// Menu do Overbox por cima do jogo retrô. O programa (Pausa.cs) pausa o RetroArch quando a pessoa aperta F1 ou
// Select + Start, transforma a janela num painel na esquerda (o jogo fica parado ao lado) e manda {tipo:"pausa"}.
// Telas: menu, controles e as confirmações de reiniciar e sair. Teclado (setas, Enter, Esc), mouse e controle (o
// controle.js trata o #pausa como janela por cima: anda só dentro dele, e o B aperta o botão com data-fechar).
"use strict";
const Pausa = (() => {
  let el = null, d = null, tela = "menu", salvando = false, escutando = null, foco = null, mudou = false;
  const som = (n) => { if (typeof Sons !== "undefined") Sons.tocar(n); };
  const tecla = (s) => esc(s).replace(/\[([^\]]+)\]/g, '<b class="bt">$1</b>');

  function montar() {
    if (el) return el;
    el = document.createElement("div"); el.id = "pausa"; el.className = "hidden";
    el.setAttribute("role", "dialog"); el.setAttribute("aria-label", "Jogo pausado");
    document.body.appendChild(el);
    el.addEventListener("click", (e) => { const b = e.target.closest("[data-pz]"); if (b && !b.disabled) acao(b.dataset.pz, b); });
    return el;
  }
  const op = (a, txt, sub, extra) => `<button class="pz-op${extra && extra.cls ? " " + extra.cls : ""}" data-pz="${a}"${extra && extra.fechar ? " data-fechar" : ""}${extra && extra.off ? " disabled" : ""}>${txt}${sub ? `<small>${sub}</small>` : ""}</button>`;
  function quandoSave(s) { return s && s.existe ? "Salvo " + (s.dia === "hoje" || s.dia === "ontem" ? s.dia : "em " + s.dia) + " às " + s.quando : "Nenhum save ainda"; }

  function desenhar() {
    const s = (d && d.save) || {};
    let corpo = "";
    if (tela === "menu") {
      corpo = op("continuar", "Continuar", "", { cls: "pz-prim", fechar: true })
        + op("salvar", salvando ? "Salvando..." : "Salvar o jogo", s.existe ? "Substitui o save de " + s.dia + " às " + s.quando : "Guarda o ponto exato onde você está")
        + op("carregar", "Carregar o save", quandoSave(s), { off: !s.existe })
        + op("reiniciar", "Reiniciar", "Volta pro começo do jogo")
        + op("imagem", "Imagem", "Filtro, formato da tela, resolução e FPS")
        + op("sair", "Sair do jogo", "Volta pro Overbox", { cls: "pz-sair" });
    } else if (tela === "controles") {
      // trocar teclas e botões: uma linha por botão do console (nome no console, tecla, botão do controle); escolher a
      // linha e apertar a tecla ou o botão novo. Se outro botão já usava, os dois trocam entre si (Retro.trocarTecla)
      const cid = d.cid, bs = Retro.botoesDe(cid), t = Retro.teclasDe(cid), tipo = tipoControle();
      const nomeOuvindo = escutando ? (bs.find((x) => x[0] === escutando) || [, ""])[1] : "";
      corpo = `<p class="pz-tc-ajuda">${escutando ? `Aperte a tecla ou o botão do controle para <b>${esc(nomeOuvindo)}</b>.<br><span>Esc cancela.</span>`
          : "Escolha um botão e aperte a tecla ou o botão do controle que você quer usar nele."}</p>
        <div class="pz-tc-cab"><span>Botão</span><span>Teclado</span><span>Controle</span></div>`
        + bs.map(([fn, nome]) => `<button class="pz-op pz-tc${escutando === fn ? " ouvindo" : ""}" data-pz="tecla" data-fn="${fn}"><span class="pz-tc-n">${esc(nome)}</span>`
          + `<b class="bt">${escutando === fn ? "..." : esc(Retro.nomeTecla(t[fn].k))}</b><b class="bt bt-${tipo}">${escutando === fn ? "..." : esc(Retro.nomeBotao(t[fn].c, tipo))}</b></button>`).join("")
        + `<p class="pz-tc-nota">As mudanças valem para todos os jogos de ${esc((d && d.console) || "este console")} e entram assim que você voltar pro jogo (ele reabre no mesmo ponto).</p>`
        + op("padrao", "Voltar ao padrão", "Teclas e botões como vieram")
        + op("menu", "Voltar", "", { fechar: true });
    } else if (tela === "imagem") {
      // as opções de imagem do console (as mesmas da engrenagem dele): cada uma é uma fileira de botões; ← → trocam
      const o = Retro.opcoesCon(d.cid) || { lista: [], valores: {} };
      corpo = o.lista.map((x) => `<div class="pz-im" data-op="${esc(x.id)}"><button class="pz-op pz-im-n" data-pz="opcao" data-op="${esc(x.id)}">${esc(x.nome)}<small>${esc(x.dica || "")}</small></button><div class="pz-im-v">${x.valores.map(([v, r]) =>
          `<span class="${String(o.valores[x.id]) === String(v) ? "on" : ""}">${esc(r)}</span>`).join("")}</div></div>`).join("")
        + `<p class="pz-tc-nota">Vale para todos os jogos de ${esc((d && d.console) || "este console")}. Entra assim que você voltar pro jogo (ele reabre no mesmo ponto).</p>`
        + op("menu", "Voltar", "", { fechar: true });
    } else if (tela === "sair") {
      corpo = `<p class="pz-pergunta">Sair do jogo?</p><p class="pz-texto">O que não foi salvo se perde.</p>`
        + op("salvarSair", "Salvar e sair", "", { cls: "pz-prim" }) + op("sair2", "Sair sem salvar", "", { cls: "pz-sair" }) + op("menu", "Voltar", "", { fechar: true });
    } else if (tela === "reiniciar") {
      corpo = `<p class="pz-pergunta">Reiniciar o jogo?</p><p class="pz-texto">Volta pro começo. O que não foi salvo se perde.</p>`
        + op("reiniciar2", "Reiniciar", "", { cls: "pz-sair" }) + op("menu", "Voltar", "", { fechar: true });
    }
    const dica = (a, t) => (typeof Controle !== "undefined" ? `<span>${Controle.dica(a)}${t}</span>` : "");
    el.innerHTML = `<div class="pz-topo"><small>Pausado</small><h2>${esc((d && d.nome) || "")}</h2><p>${esc((d && d.console) || "")}</p></div>
      <div class="pz-corpo">${corpo}</div>
      <div class="pz-dicas">${dica("ok", "Escolher")}${dica("voltar", tela === "menu" ? "Continuar" : "Voltar")}</div>`;
    const b = (foco && el.querySelector(`[data-fn="${foco}"]`)) || el.querySelector(".pz-op:not([disabled])"); if (b) b.focus({ preventScroll: true });
    foco = null;
  }
  const tipoControle = () => (typeof Controle !== "undefined" && Controle.tipo) || "xbox";
  // escutar a tecla ou o botão novo de um botão do console
  function escutar(fn) {
    escutando = fn; foco = fn; som("ok"); desenhar();
    if (typeof Controle !== "undefined" && Controle.capturar) Controle.capturar((k) => trocou("c", k));
  }
  function trocou(tipo, valor) {
    if (!escutando) return;
    const fn = escutando; escutando = null;
    if (typeof Controle !== "undefined" && Controle.cancelarCaptura) Controle.cancelarCaptura();
    const outra = Retro.trocarTecla(d.cid, fn, tipo, valor); avisarPrograma();
    som("pronto"); foco = fn; desenhar();
    if (outra && typeof toast === "function") {
      const n = (Retro.botoesDe(d.cid).find((x) => x[0] === outra) || [, ""])[1];
      toast((tipo === "k" ? "A tecla" : "O botão") + " que estava em " + n + " passou pra ele.");
    }
  }
  // a configuração nova vai pro programa na hora; ele aplica quando a pessoa continuar o jogo (Pausa.cs)
  function avisarPrograma() { mudou = true; if (Retro.confDe) enviar("pausa", { acao: "teclasMudaram", conf: Retro.confDe(d.cid) }); }
  // troca o valor de uma opção de imagem (passo +1 / -1, dando a volta) e manda a configuração nova pro programa
  function girarOpcao(id, passo) {
    const o = Retro.opcoesCon(d.cid); if (!o) return;
    const x = o.lista.find((y) => y.id === id); if (!x) return;
    const i = x.valores.findIndex(([v]) => String(v) === String(o.valores[id]));
    const n = x.valores[(i + passo + x.valores.length) % x.valores.length][0];
    Retro.salvarOpcao(d.cid, id, n); avisarPrograma(); som("mover"); foco = null; desenhar();
    const b = el.querySelector(`.pz-im-n[data-op="${CSS.escape(id)}"]`); if (b) b.focus({ preventScroll: true });
  }
  function pararDeEscutar() {
    if (!escutando) return false;
    foco = escutando; escutando = null;
    if (typeof Controle !== "undefined" && Controle.cancelarCaptura) Controle.cancelarCaptura();
    som("voltar"); desenhar(); return true;
  }

  function acao(a, b) {
    if (a === "tecla") { if (escutando === b.dataset.fn) pararDeEscutar(); else escutar(b.dataset.fn); return; }
    if (a === "padrao") { pararDeEscutar(); Retro.teclasPadrao(d.cid); avisarPrograma(); som("pronto"); desenhar(); if (typeof toast === "function") toast("Teclas e botões voltaram ao padrão."); return; }
    if (a === "opcao") { girarOpcao(b.dataset.op, 1); return; }
    if (a === "controles" || a === "imagem" || a === "sair" || a === "reiniciar") { som("ok"); tela = a; desenhar(); return; }
    if (a === "menu") { pararDeEscutar(); som("voltar"); tela = "menu"; desenhar(); return; }
    if (a === "salvar") { if (salvando) return; salvando = true; som("ok"); desenhar(); enviar("pausa", { acao: "salvar" }); return; }
    const real = a === "sair2" ? "sair" : a === "reiniciar2" ? "reiniciar" : a;
    som(real === "continuar" ? "voltar" : "ok");
    enviar("pausa", { acao: real });
  }
  function voltar() {   // Esc no teclado (o B do controle aperta o botão com data-fechar)
    if (tela === "menu") acao("continuar"); else acao("menu");
  }

  function recebeu(m) {
    montar();
    if (m.fase === "abrir") {
      d = m; tela = "menu"; salvando = false; mudou = false;
      el.classList.remove("hidden"); desenhar(); som("aba");
    } else if (m.fase === "fechar") {
      if (escutando) { escutando = null; if (typeof Controle !== "undefined" && Controle.cancelarCaptura) Controle.cancelarCaptura(); }
      el.classList.add("hidden"); tela = "menu";
      if (mudou && typeof toast === "function") toast("Aplicando as mudanças: o jogo volta no mesmo ponto.");
      mudou = false;
    } else if (m.fase === "salvo") {
      salvando = false; if (d) d.save = m.save;
      if (!el.classList.contains("hidden") && tela === "menu") { desenhar(); const b = el.querySelector('[data-pz="salvar"]'); if (b) b.focus({ preventScroll: true }); }
      if (m.ok === false) { som("erro"); if (typeof toast === "function") toast("Não deu pra salvar agora. Tente de novo."); }
      else { som("pronto"); if (typeof toast === "function") toast("Jogo salvo."); }
    }
  }

  // teclado: setas andam entre as opções, Enter escolhe (botão focado), Esc volta/continua
  addEventListener("keydown", (e) => {
    if (!el || el.classList.contains("hidden")) return;
    // com o painel aberto, nenhuma tecla chega no resto do Overbox (o Enter chegava na lista da aba Retrô por trás e abria
    // o jogo de novo); o Enter num botão do painel continua apertando ele (é o padrão do navegador, não um ouvinte)
    e.stopPropagation(); e.stopImmediatePropagation();
    if (escutando) {   // a tecla apertada vira a tecla do botão (Esc cancela; F1, F11 e Esc não podem)
      e.preventDefault(); e.stopPropagation();
      if (e.key === "Escape") { pararDeEscutar(); return; }
      if (e.repeat) return;
      const k = Retro.teclaRA(e);
      if (!k) { if (typeof toast === "function") toast("Essa tecla é do Overbox. Escolha outra."); return; }
      trocou("k", k); return;
    }
    const ops = [...el.querySelectorAll(".pz-op:not([disabled])")];
    const i = ops.indexOf(document.activeElement);
    if ((e.key === "ArrowLeft" || e.key === "ArrowRight") && tela === "imagem" && document.activeElement && document.activeElement.classList.contains("pz-im-n")) {
      e.preventDefault(); girarOpcao(document.activeElement.dataset.op, e.key === "ArrowRight" ? 1 : -1); return;
    }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault(); e.stopPropagation();
      const n = ops[(i + (e.key === "ArrowDown" ? 1 : -1) + ops.length) % ops.length] || ops[0];
      if (n) { n.focus({ preventScroll: true }); som("mover"); }
    } else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); voltar(); }
    else if (e.key === "Enter" && i < 0 && ops[0]) { e.preventDefault(); ops[0].focus(); }
  }, true);

  // direcional pros lados (controle.js): na tela Imagem troca o valor da opção focada
  function lado(dir) {
    const a = document.activeElement;
    if (tela !== "imagem" || !a || !a.classList.contains("pz-im-n")) return false;
    girarOpcao(a.dataset.op, dir === "dir" ? 1 : -1); return true;
  }
  return { lado, recebeu, voltar, get aberta() { return !!(el && !el.classList.contains("hidden")); } };
})();
