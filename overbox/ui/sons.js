// Sons do Overbox: feitos aqui mesmo com o sintetizador do navegador (Web Audio), sem arquivo e sem direitos de terceiros.
// Estilos: "moderno" (inspirado nos menus dos consoles atuais da Sony: suave, com ar e espaço, quase sem melodia) e
// "retro" (onda quadrada, como os menus dos consoles de 8 bits). Cada ação do app toca um som curto: Sons.tocar("ok").
// Configurações > Sons e abertura (localStorage "overbox_sons"): ligados ou desligados, volume e se a abertura tem som. O estilo
// é sempre o moderno, menos dentro da aba Retrô, que toca o 8 bits (o antigo "Misto"; a escolha saiu da tela).
"use strict";
const Sons = (() => {
  let ctx = null, mestre = null, sala = null, eco = null;   // sala: eco curto e abafado (retrô); eco: reverb de sala clara (moderno)
  let fx = null;                                              // o efeito do estilo que está tocando
  const P = { modo: "moderno", ultimo: "moderno", volume: 0.7, cats: { navegar: true, confirmar: true, abas: true, baixar: true, jogar: true, avisos: true, controle: true }, aberturaSom: true };
  try {
    const s = JSON.parse(localStorage.getItem("overbox_sons") || "{}");
    if (s.modo === "nenhum" || s.ligado === false) P.modo = "nenhum";   // (Retrô e Misto antigos viram o padrão)
    if (typeof s.volume === "number") P.volume = s.volume;
    if (typeof s.aberturaSom === "boolean") P.aberturaSom = s.aberturaSom;
  } catch (e) {}
  const salvar = () => { try { localStorage.setItem("overbox_sons", JSON.stringify(P)); } catch (e) {} };
  const MODOS = ["moderno", "retro", "misto", "nenhum"];
  // tipo de cada som (pra ligar e desligar por tipo nas Configurações)
  const CAT = { mover: "navegar", roda: "navegar", ok: "confirmar", voltar: "confirmar", aba: "abas", baixar: "baixar", jogar: "jogar", pronto: "avisos", erro: "avisos", conectar: "controle", desconectar: "controle",
    entrar_cortina: "jogar", entrar_portal: "jogar", entrar_mergulho: "jogar" };

  // monta a saída num contexto de áudio: volume geral (com um limitador leve no fim) + os efeitos dos dois estilos
  function montar(c) {
    const m = c.createGain(); m.gain.value = P.volume;
    const lim = c.createDynamicsCompressor();
    lim.threshold.value = -8; lim.knee.value = 6; lim.ratio.value = 6; lim.attack.value = 0.003; lim.release.value = 0.2;
    m.connect(lim); lim.connect(c.destination);
    // retrô: eco curto e abafado
    const s = c.createDelay(0.5); s.delayTime.value = 0.085;
    const volta = c.createGain(); volta.gain.value = 0.3;
    const abafa = c.createBiquadFilter(); abafa.type = "lowpass"; abafa.frequency.value = 2400;
    const saida = c.createGain(); saida.gain.value = 0.25;
    s.connect(abafa); abafa.connect(volta); volta.connect(s); abafa.connect(saida); saida.connect(m);
    // moderno: sala grande e clara (a resposta é gerada aqui), com 20 ms antes de começar
    const pre = c.createDelay(0.1); pre.delayTime.value = 0.02;
    const conv = c.createConvolver(); conv.buffer = resposta(c, 2.4);
    const molhado = c.createGain(); molhado.gain.value = 0.4;
    const escuro = c.createBiquadFilter(); escuro.type = "lowpass"; escuro.frequency.value = 4200; escuro.Q.value = 0.5;   // sala sem chiado
    pre.connect(conv); conv.connect(escuro); escuro.connect(molhado); molhado.connect(m);
    return [m, s, pre];
  }
  // resposta da sala: ruído estéreo que cai devagar e vai ficando mais abafado (como o som numa sala de verdade)
  function resposta(c, seg) {
    const n = Math.floor(c.sampleRate * seg), b = c.createBuffer(2, n, c.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const x = b.getChannelData(ch); let lp = 0;
      for (let i = 0; i < n; i++) {
        const k = i / n;
        lp += (Math.random() * 2 - 1 - lp) * (0.75 - 0.6 * k);
        x[i] = lp * Math.pow(1 - k, 3.4);
      }
    }
    return b;
  }
  function audio() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return null;
      ctx = new AC(); [mestre, sala, eco] = montar(ctx);
    }
    if (ctx.state === "suspended") ctx.resume().catch(() => {});
    return ctx;
  }
  const N = (m) => 440 * Math.pow(2, (m - 69) / 12);   // nota MIDI -> Hz (60 = Dó central)

  // ---------- peças do retrô ----------
  // uma nota: frequência, quando (s), duração, forma da onda, volume, ataque, frequência final (deslize)
  function nota(f, t, d, forma, v, ataque, ate) {
    const c = audio(); if (!c) return;
    const o = c.createOscillator(), g = c.createGain(), t0 = c.currentTime + t;
    o.type = forma || "sine";
    o.frequency.setValueAtTime(f, t0);
    if (ate) o.frequency.exponentialRampToValueAtTime(ate, t0 + d * 0.9);
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(v || 0.2, t0 + (ataque || 0.004));
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
    o.connect(g); g.connect(mestre); g.connect(fx || sala);
    o.start(t0); o.stop(t0 + d + 0.05);
  }

  // ---------- peças do moderno ----------
  // liga um som no volume geral (podendo ir mais pra um lado: pan -1 a 1) e manda um pouco pro efeito do estilo
  function rota(c, no, pan, envio) {
    let n = no;
    if (pan && c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = pan; n.connect(p); n = p; }
    n.connect(mestre);
    if (fx && envio > 0) { const e = c.createGain(); e.gain.value = envio; n.connect(e); e.connect(fx); }
  }
  function ruido(c) {   // 2 s de ruído, feito uma vez por contexto
    if (!c._ruido) {
      const n = c.sampleRate * 2, b = c.createBuffer(1, n, c.sampleRate), x = b.getChannelData(0);
      for (let i = 0; i < n; i++) x[i] = Math.random() * 2 - 1;
      c._ruido = b;
    }
    return c._ruido;
  }
  // tom: uma senoide macia (com um pouco da oitava pra ter corpo); pode escorregar de tom e ir mais pra um lado
  function tom(f, t, d, v, o) {
    o = o || {};
    const c = audio(); if (!c) return;
    const t0 = c.currentTime + t, env = c.createGain();
    env.gain.setValueAtTime(0.0001, t0); env.gain.exponentialRampToValueAtTime(v, t0 + (o.ataque || 0.006)); env.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
    rota(c, env, o.pan || 0, o.envio == null ? 0.55 : o.envio);
    [[1, 1], [2, o.oitava == null ? 0.12 : o.oitava]].forEach(([mult, g]) => {
      if (!g) return;
      const os = c.createOscillator(), gg = c.createGain(); os.type = "sine"; gg.gain.value = g;
      os.frequency.setValueAtTime(f * mult, t0);
      if (o.ate) os.frequency.exponentialRampToValueAtTime(o.ate * mult, t0 + d * 0.7);
      os.connect(gg); gg.connect(env); os.start(t0); os.stop(t0 + d + 0.05);
    });
  }
  // bolha: uma senoide que desliza de tom bem rápido e some (o "plip" dos menus de console atuais)
  function bolha(de, ate, t, d, v, o) {
    o = o || {};
    const c = audio(); if (!c) return;
    const t0 = c.currentTime + t, env = c.createGain();
    env.gain.setValueAtTime(0.0001, t0); env.gain.exponentialRampToValueAtTime(v, t0 + (o.ataque || 0.003)); env.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
    rota(c, env, o.pan || 0, o.envio == null ? 0.3 : o.envio);
    [[1, 1], [2, o.h2 == null ? 0.12 : o.h2]].forEach(([mult, g]) => {
      if (!g) return;
      const os = c.createOscillator(), gg = c.createGain(); os.type = "sine"; gg.gain.value = g;
      os.frequency.setValueAtTime(de * mult, t0); os.frequency.exponentialRampToValueAtTime(ate * mult, t0 + (o.deslize || 0.03));
      os.connect(gg); gg.connect(env); os.start(t0); os.stop(t0 + d + 0.05);
    });
  }
  // toque: um estalo curtinho e oco (alguns milissegundos de ruído filtrado), como tocar de leve numa superfície
  function toque(t, v, f, o) {
    o = o || {};
    const c = audio(); if (!c) return;
    const s = c.createBufferSource(), fl = c.createBiquadFilter(), lp = c.createBiquadFilter(), g = c.createGain(), t0 = c.currentTime + t, d = o.d || 0.018;
    s.buffer = ruido(c); fl.type = "bandpass"; fl.frequency.value = f; fl.Q.value = o.q || 1.6;
    lp.type = "lowpass"; lp.frequency.value = o.teto || f * 1.5; lp.Q.value = 0.5;   // corta o chiado agudo que o ruído deixa passar
    g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(v, t0 + 0.0015); g.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
    s.connect(fl); fl.connect(lp); lp.connect(g); rota(c, g, o.pan || 0, o.envio == null ? 0.12 : o.envio);
    s.start(t0, Math.random() * 1.5, d + 0.01);
  }
  // sopro: ar passando, um ruído filtrado que varre de uma frequência a outra (pode atravessar de um lado pro outro)
  function sopro(t, d, v, de, ate, o) {
    o = o || {};
    const c = audio(); if (!c) return;
    const s = c.createBufferSource(), fl = c.createBiquadFilter(), g = c.createGain(), t0 = c.currentTime + t;
    s.buffer = ruido(c); fl.type = "bandpass"; fl.Q.value = o.q || 0.9;
    fl.frequency.setValueAtTime(de, t0); fl.frequency.exponentialRampToValueAtTime(ate, t0 + d);
    g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(v, t0 + d * (o.pico || 0.6)); g.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
    s.connect(fl); fl.connect(g);
    if (o.panDe != null && c.createStereoPanner) {
      const p = c.createStereoPanner(); p.pan.setValueAtTime(o.panDe, t0); p.pan.linearRampToValueAtTime(o.panAte, t0 + d);
      g.connect(p); rota(c, p, 0, o.envio == null ? 0.6 : o.envio);
    } else rota(c, g, o.pan || 0, o.envio == null ? 0.6 : o.envio);
    s.start(t0, Math.random() * 0.3, Math.min(1.9, d + 0.02));
  }
  // ar: o brilho bem agudo de ar, que cresce e some
  function ar(t, d, v, o) {
    o = o || {};
    const c = audio(); if (!c) return;
    const s = c.createBufferSource(), fl = c.createBiquadFilter(), g = c.createGain(), t0 = c.currentTime + t;
    s.buffer = ruido(c); fl.type = "highpass"; fl.frequency.value = o.corte || 7000;
    g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(v, t0 + d * (o.pico || 0.4)); g.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
    s.connect(fl); fl.connect(g); rota(c, g, o.pan || 0, o.envio == null ? 0.7 : o.envio);
    s.start(t0, Math.random() * 0.3, Math.min(1.9, d + 0.02));
  }
  // camada: vozes de dente de serra levemente desafinadas, abertas nos dois lados, com um filtro que abre devagar
  function camada(notas, t, d, v, o) {
    o = o || {};
    const c = audio(); if (!c) return;
    const t0 = c.currentTime + t, fl = c.createBiquadFilter(), env = c.createGain();
    fl.type = "lowpass"; fl.Q.value = 0.6;
    fl.frequency.setValueAtTime(o.de || 300, t0);
    fl.frequency.exponentialRampToValueAtTime(o.ate || 2400, t0 + (o.abre || d * 0.5));
    fl.frequency.exponentialRampToValueAtTime(o.fim || 800, t0 + d);
    env.gain.setValueAtTime(0.0001, t0); env.gain.exponentialRampToValueAtTime(v, t0 + (o.ataque || 0.25));
    env.gain.setValueAtTime(v, t0 + d * 0.5); env.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
    fl.connect(env); rota(c, env, 0, o.envio == null ? 0.55 : o.envio);
    notas.forEach((m, i) => [-1, 1].forEach((lado) => {
      const os = c.createOscillator();
      os.type = "sawtooth"; os.frequency.value = N(m); os.detune.value = lado * 8 + (i % 2 ? 3 : -3);
      if (c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = lado * 0.5; os.connect(p); p.connect(fl); } else os.connect(fl);
      os.start(t0); os.stop(t0 + d + 0.05);
    }));
  }
  // grave: um "tum" macio que cai de tom (o impacto)
  function grave(t, d, v, de, ate) {
    const c = audio(); if (!c) return;
    const o = c.createOscillator(), g = c.createGain(), t0 = c.currentTime + t;
    o.type = "sine"; o.frequency.setValueAtTime(de, t0); o.frequency.exponentialRampToValueAtTime(ate, t0 + d * 0.8);
    g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(v, t0 + 0.015); g.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
    o.connect(g); rota(c, g, 0, 0.08); o.start(t0); o.stop(t0 + d + 0.05);
  }

  const ESTILOS = {
    // inspirado nos consoles atuais da Sony e feito a partir da abertura do Overbox: cada som é uma miniatura dela
    // (ar que sobe, um "tum" grave, o acorde que floresce e o brilho tremulando), com sala grande
    moderno: {
      // andar, roda e o clique de confirmar: sem som no moderno (ela preferiu assim; o retrô continua com os dele)
      // voltar: o ar descendo, um "tum" leve e duas notas mais graves
      voltar: () => {
        sopro(0, 0.2, 0.045, 1500, 350, { pico: 0.2 });
        toque(0.02, 0.1, 160, { q: 0.8, d: 0.06, envio: 0.25 });
        tom(N(67), 0.02, 0.4, 0.055, { ataque: 0.012, oitava: 0.12, pan: 0.15 });
        tom(N(62), 0.03, 0.45, 0.045, { ataque: 0.012, oitava: 0.12, pan: -0.15 });
      },
      // trocar de aba: um prato ao contrário curtinho, atravessando de um lado pro outro, que termina num "tum"
      aba: () => {
        ar(0, 0.2, 0.005, { corte: 2000, pico: 0.95, envio: 0.5 });
        sopro(0, 0.2, 0.04, 350, 1500, { pico: 0.9, panDe: -0.6, panAte: 0.6 });
        toque(0.19, 0.14, 190, { q: 0.8, d: 0.08, envio: 0.35 });
        tom(N(72), 0.19, 0.45, 0.04, { ataque: 0.015, oitava: 0.1, pan: 0.3 });
      },
      // baixar (o download começou): o ar descendo como se o jogo entrasse na biblioteca, um "tum" e duas notas subindo
      baixar: () => {
        sopro(0, 0.32, 0.05, 3200, 450, { pico: 0.35 });
        toque(0.26, 0.16, 170, { q: 0.8, d: 0.09, envio: 0.35 });
        grave(0.26, 0.4, 0.06, 110, 60);
        tom(N(67), 0.28, 0.5, 0.05, { ataque: 0.014, oitava: 0.12, pan: -0.15 });
        tom(N(72), 0.36, 0.75, 0.055, { ataque: 0.014, oitava: 0.1, pan: 0.15 });
        tom(N(84), 0.4, 0.7, 0.006, { ataque: 0.08, oitava: 0, pan: -0.3, envio: 0.9 });
        tom(N(84) * 1.003, 0.4, 0.7, 0.006, { ataque: 0.08, oitava: 0, pan: 0.3, envio: 0.9 });
      },
      // abrir um jogo: a abertura em miniatura (subida, impacto, acorde que floresce e o brilho)
      jogar: () => {
        ar(0, 0.5, 0.045, { corte: 3000, pico: 0.96, envio: 0.5 });
        sopro(0.05, 0.45, 0.04, 300, 7000, { pico: 0.95 });
        grave(0.49, 0.8, 0.2, 80, 34);
        toque(0.49, 0.28, 180, { q: 0.7, d: 0.11, envio: 0.4 });
        camada([48, 55, 62], 0.45, 1.6, 0.018, { de: 300, ate: 2200, abre: 0.4, fim: 500, ataque: 0.15 });
        [[72, 0.045, 0], [79, 0.036, 0.25], [86, 0.028, -0.25], [88, 0.022, 0.4]].forEach(([m, v, pan], i) => tom(N(m), 0.49 + i * 0.012, 1.6, v, { ataque: 0.025, oitava: 0.1, pan }));
        tom(N(96), 0.52, 1.4, 0.011, { ataque: 0.15, oitava: 0, pan: -0.3, envio: 0.9 });
        tom(N(96) * 1.003, 0.52, 1.4, 0.011, { ataque: 0.15, oitava: 0, pan: 0.3, envio: 0.9 });
        ar(0.52, 1.0, 0.012, { corte: 8000, pico: 0.25 });
      },
      // download concluído: o acorde da abertura florescendo (uma oitava abaixo), sem o impacto
      pronto: () => {
        ar(0, 0.22, 0.01, { corte: 2500, pico: 0.9 });
        [[72, 0.07, -0.2], [79, 0.05, 0.2], [84, 0.03, 0]].forEach(([m, v, pan], i) => tom(N(m), 0.2 + i * 0.03, 1.2, v, { ataque: 0.02, oitava: 0.12, pan }));
        tom(N(91), 0.3, 1.0, 0.006, { ataque: 0.1, oitava: 0, pan: -0.3, envio: 0.9 });
        tom(N(91) * 1.003, 0.3, 1.0, 0.006, { ataque: 0.1, oitava: 0, pan: 0.3, envio: 0.9 });
      },
      // erro: o "tum" da abertura, abafado, duas vezes, com notas escuras
      erro: () => {
        grave(0, 0.3, 0.075, 90, 50);
        toque(0, 0.12, 170, { q: 0.8, d: 0.08, envio: 0.25 });
        tom(N(55), 0.005, 0.25, 0.05, { oitava: 0.25, envio: 0.25 });
        grave(0.16, 0.35, 0.065, 80, 45);
        toque(0.16, 0.1, 150, { q: 0.8, d: 0.09, envio: 0.25 });
        tom(N(53), 0.165, 0.35, 0.045, { oitava: 0.25, envio: 0.25 });
      },
      // controle conectou: o ar subindo (o controle "acordando"), um "tum" leve quando a luz acende e duas notas abrindo
      conectar: () => {
        sopro(0, 0.3, 0.045, 500, 4000, { pico: 0.9, panDe: -0.5, panAte: 0.3 });
        ar(0.04, 0.26, 0.008, { corte: 3000, pico: 0.95, envio: 0.5 });
        toque(0.27, 0.18, 200, { q: 0.8, d: 0.08, envio: 0.35 });
        tom(N(67), 0.27, 0.55, 0.066, { ataque: 0.012, oitava: 0.12, pan: -0.2 });
        tom(N(74), 0.33, 0.8, 0.074, { ataque: 0.012, oitava: 0.1, pan: 0.2 });
        tom(N(86), 0.36, 0.9, 0.008, { ataque: 0.08, oitava: 0, pan: -0.3, envio: 0.9 });
        tom(N(86) * 1.003, 0.36, 0.9, 0.008, { ataque: 0.08, oitava: 0, pan: 0.3, envio: 0.9 });
      },
      // controle desconectou: o mesmo ao contrário (ar descendo e as duas notas caindo)
      desconectar: () => {
        sopro(0, 0.26, 0.042, 2600, 400, { pico: 0.3 });
        toque(0.02, 0.12, 160, { q: 0.8, d: 0.07, envio: 0.25 });
        tom(N(74), 0.02, 0.35, 0.05, { ataque: 0.012, oitava: 0.12, pan: 0.15 });
        tom(N(67), 0.11, 0.5, 0.044, { ataque: 0.012, oitava: 0.12, pan: -0.15 });
      },
      // entrar no jogo, cortina de luz: o ar crescendo enquanto a linha corta a tela e o impacto quando a arte abre (0,36 s)
      entrar_cortina: () => {
        ar(0, 0.36, 0.04, { corte: 3000, pico: 0.97, envio: 0.5 });
        sopro(0.02, 0.34, 0.04, 300, 6000, { pico: 0.95, panDe: -0.5, panAte: 0.5 });
        grave(0.36, 0.9, 0.2, 80, 34);
        toque(0.36, 0.26, 180, { q: 0.7, d: 0.11, envio: 0.4 });
        camada([48, 55, 62], 0.32, 1.8, 0.018, { de: 300, ate: 2200, abre: 0.5, fim: 500, ataque: 0.15 });
        [[72, 0.045, 0], [79, 0.036, 0.25], [86, 0.028, -0.25], [88, 0.022, 0.4]].forEach(([m, v, pan], i) => tom(N(m), 0.36 + i * 0.012, 1.8, v, { ataque: 0.025, oitava: 0.1, pan }));
        tom(N(96), 0.4, 1.6, 0.011, { ataque: 0.15, oitava: 0, pan: -0.3, envio: 0.9 });
        tom(N(96) * 1.003, 0.4, 1.6, 0.011, { ataque: 0.15, oitava: 0, pan: 0.3, envio: 0.9 });
        ar(0.4, 1.2, 0.012, { corte: 8000, pico: 0.25 });
      },
      // portal: dois sopros girando de um lado pro outro, um "vuuum" grave subindo e o impacto quando o círculo engole a tela
      entrar_portal: () => {
        sopro(0, 0.55, 0.035, 200, 5000, { pico: 0.9, panDe: -0.8, panAte: 0.8 });
        sopro(0.08, 0.5, 0.03, 300, 6500, { pico: 0.9, panDe: 0.8, panAte: -0.8 });
        tom(N(36), 0, 0.6, 0.05, { ataque: 0.3, oitava: 0.3, ate: N(48), envio: 0.3 });
        ar(0.1, 0.48, 0.03, { corte: 4000, pico: 0.95, envio: 0.6 });
        grave(0.55, 1.0, 0.2, 70, 30);
        toque(0.55, 0.24, 160, { q: 0.7, d: 0.12, envio: 0.5 });
        camada([43, 50, 55, 62], 0.5, 2.0, 0.02, { de: 250, ate: 2600, abre: 0.6, fim: 450, ataque: 0.2 });
        [[71, 0.04, -0.3], [78, 0.034, 0.3], [83, 0.026, 0], [90, 0.018, -0.4]].forEach(([m, v, pan], i) => tom(N(m), 0.55 + i * 0.02, 2.0, v, { ataque: 0.03, oitava: 0.1, pan }));
        tom(N(95), 0.6, 1.8, 0.01, { ataque: 0.2, oitava: 0, pan: -0.4, envio: 0.9 });
        tom(N(95) * 1.004, 0.6, 1.8, 0.01, { ataque: 0.2, oitava: 0, pan: 0.4, envio: 0.9 });
      },
      // mergulho: o ar correndo cada vez mais forte, o impacto quando a arte chega (0,7 s) e o ar se fechando depois
      entrar_mergulho: () => {
        ar(0, 0.7, 0.05, { corte: 2500, pico: 0.98, envio: 0.5 });
        sopro(0, 0.7, 0.05, 250, 8000, { pico: 0.97 });
        tom(N(55), 0.05, 0.7, 0.03, { ataque: 0.5, oitava: 0.2, ate: N(67), envio: 0.4 });
        grave(0.7, 1.1, 0.24, 90, 28);
        toque(0.7, 0.3, 150, { q: 0.6, d: 0.14, envio: 0.5 });
        sopro(0.72, 0.9, 0.03, 4000, 300, { pico: 0.15 });
        camada([36, 43, 48, 55], 0.68, 2.2, 0.022, { de: 200, ate: 1800, abre: 0.7, fim: 380, ataque: 0.25 });
        [[67, 0.045, 0], [74, 0.036, 0.25], [79, 0.028, -0.25], [86, 0.02, 0.35]].forEach(([m, v, pan], i) => tom(N(m), 0.72 + i * 0.015, 2.0, v, { ataque: 0.03, oitava: 0.1, pan }));
      },
      // modo TV ligando (Overbox Marketing, tv.js): o ar correndo enquanto o contorno do controle se desenha, um toque quando
      // ele fecha (1,05 s), um tom grave que sobe como um aparelho ligando quando a luz acende (1,25 s; nada das notas do
      // "controle conectado", que ela ouvia como o controle conectando de novo), o ar subindo com a barra e, quando a tela
      // do modo TV se monta (2,3 s), um "tum" leve e um acorde de Fá que sobe nota por nota
      tv: () => {
        sopro(0.05, 1.0, 0.03, 260, 2600, { pico: 0.85, panDe: -0.45, panAte: 0.45 });
        ar(0.12, 0.92, 0.006, { corte: 5200, pico: 0.9, envio: 0.6 });
        toque(1.03, 0.13, 220, { q: 0.8, d: 0.07, envio: 0.35 });
        tom(N(48), 1.2, 0.75, 0.05, { ataque: 0.07, oitava: 0.35, ate: N(60), envio: 0.4 });
        ar(1.22, 0.6, 0.008, { corte: 6500, pico: 0.3, envio: 0.7 });
        tom(N(93), 1.3, 0.95, 0.006, { ataque: 0.12, oitava: 0, pan: -0.3, envio: 0.9 });
        tom(N(93) * 1.003, 1.3, 0.95, 0.006, { ataque: 0.12, oitava: 0, pan: 0.3, envio: 0.9 });
        sopro(1.85, 0.48, 0.034, 380, 5200, { pico: 0.92 });
        grave(2.32, 0.6, 0.1, 95, 46);
        toque(2.32, 0.2, 190, { q: 0.8, d: 0.09, envio: 0.4 });
        camada([41, 48, 53], 2.24, 1.5, 0.012, { de: 300, ate: 2100, abre: 0.35, fim: 500, ataque: 0.12 });
        [[65, 0.042, -0.25], [69, 0.036, 0.25], [72, 0.031, 0], [76, 0.027, 0.35]].forEach(([m, v, pan], i) => tom(N(m), 2.32 + i * 0.055, 1.35, v, { ataque: 0.02, oitava: 0.1, pan }));
        tom(N(88), 2.5, 1.1, 0.006, { ataque: 0.12, oitava: 0, pan: -0.3, envio: 0.9 });
        tom(N(88) * 1.003, 2.5, 1.1, 0.006, { ataque: 0.12, oitava: 0, pan: 0.3, envio: 0.9 });
      },
      // abertura (a assinatura do Overbox, em qualquer estilo), no ritmo da animação: um ar agudo que cresce como um prato
      // ao contrário enquanto a linha corta e as letras sobem, um impacto grave quando o logo fecha, um acorde que floresce
      // com um brilho tremulando em cima no "GAMES" e o ar descendo quando a tela sobe
      inicio: () => {
        ar(0, 0.98, 0.05, { corte: 3000, pico: 0.97, envio: 0.5 });
        sopro(0.1, 0.85, 0.045, 300, 7000, { pico: 0.95 });
        camada([36, 43, 48, 55, 62], 0, 2.8, 0.022, { de: 180, ate: 1800, abre: 1.0, fim: 400, ataque: 0.8 });
        grave(0.97, 0.9, 0.22, 80, 34);
        toque(0.97, 0.3, 180, { q: 0.7, d: 0.12, envio: 0.4 });
        [[72, 0.05, 0], [79, 0.04, 0.25], [86, 0.032, -0.25], [88, 0.026, 0.4]].forEach(([m, v, pan], i) => tom(N(m), 0.97 + i * 0.012, 2.0, v, { ataque: 0.03, oitava: 0.1, pan }));
        tom(N(96), 1.0, 1.8, 0.012, { ataque: 0.2, oitava: 0, pan: -0.3, envio: 0.9 });
        tom(N(96) * 1.003, 1.0, 1.8, 0.012, { ataque: 0.2, oitava: 0, pan: 0.3, envio: 0.9 });   // (um pouco desafinado: tremula)
        ar(1.0, 1.4, 0.014, { corte: 8000, pico: 0.25 });
        sopro(1.92, 0.5, 0.045, 3200, 380, { pico: 0.35 });
      },
    },
    // 8 bits: onda quadrada e deslizes, como os menus dos consoles antigos
    retro: {
      mover: () => nota(N(84), 0, 0.035, "square", 0.04, 0.001),
      roda: () => nota(N(96), 0, 0.022, "square", 0.025, 0.001),
      ok: () => { nota(N(76), 0, 0.06, "square", 0.07, 0.001); nota(N(83), 0.06, 0.12, "square", 0.07, 0.001); },
      voltar: () => nota(N(79), 0, 0.12, "square", 0.06, 0.001, N(67)),
      aba: () => nota(N(60), 0, 0.12, "square", 0.05, 0.001, N(72)),
      baixar: () => {
        [84, 79, 76, 72].forEach((m, i) => nota(N(m), i * 0.045, 0.06, "square", 0.055, 0.001));
        nota(N(72), 0.22, 0.08, "square", 0.06, 0.001); nota(N(79), 0.3, 0.22, "square", 0.06, 0.001);
      },
      jogar: () => {
        [60, 64, 67, 72, 67, 72, 76, 79].forEach((m, i) => nota(N(m), i * 0.055, 0.07, "square", 0.06, 0.001));
        nota(N(84), 0.45, 0.45, "square", 0.06, 0.001); nota(N(72), 0.45, 0.45, "triangle", 0.12, 0.001);
      },
      pronto: () => [72, 79, 84, 88].forEach((m, i) => nota(N(m), i * 0.08, 0.1 + (i === 3 ? 0.25 : 0), "square", 0.06, 0.001)),
      erro: () => { nota(N(45), 0, 0.12, "square", 0.07, 0.001); nota(N(44), 0.13, 0.2, "square", 0.07, 0.001); },
      conectar: () => { [67, 74].forEach((m, i) => nota(N(m), i * 0.07, 0.07, "square", 0.055, 0.001)); nota(N(79), 0.14, 0.2, "square", 0.055, 0.001); },
      desconectar: () => { nota(N(79), 0, 0.07, "square", 0.05, 0.001); nota(N(72), 0.08, 0.18, "square", 0.05, 0.001, N(60)); },
    },
  };
  const efeitoDe = (estilo) => (estilo === "retro" ? sala : eco);
  // estilo de agora: no misto, o retrô só dentro da aba Retrô
  // sempre como o antigo Misto: 8 bits só dentro da aba Retrô (o Moderno não tem som de clique nem de andar, a Retrô ficava muda)
  const estiloAgora = () => (typeof S !== "undefined" && S.view === "retro" ? "retro" : "moderno");

  let ultimo = {}, somAbertura = null, tocado = "";   // tocado: o último som e o estilo dele (pra conferir)
  function tocar(nome) {
    if (P.modo === "nenhum") return;
    if (nome === "inicio" ? !P.aberturaSom : CAT[nome] && P.cats[CAT[nome]] === false) return;
    const est = nome === "inicio" || nome === "tv" ? "moderno" : estiloAgora(), s = ESTILOS[est][nome] || (nome.startsWith("entrar_") ? ESTILOS[est].jogar : null); if (!s) return;   // (a abertura é a assinatura: sempre a moderna)
    const agora = performance.now();   // sons de navegação repetidos não embolam (segurar o direcional)
    if ((nome === "mover" || nome === "roda") && agora - (ultimo[nome] || 0) < 45) return;
    ultimo[nome] = agora;
    const c = audio(); if (!c) return;
    if (c.state === "running") { tocarJa(s, nome, est); return; }
    // som ainda travado: toca só se destravar na hora; nunca guarda pra tocar tudo junto depois
    c.resume().then(() => { if (performance.now() - agora < 200) tocarJa(s, nome, est); }).catch(() => {});
  }
  function tocarJa(s, nome, est) {
    const efeito = efeitoDe(est); tocado = nome + ":" + est;
    if (nome !== "inicio") { fx = efeito; try { s(); } catch (e) {} finally { fx = null; } return; }
    // a abertura vai num volume próprio, pra poder sumir na hora se pularem
    const sub = ctx.createGain(), subFx = ctx.createGain(); sub.connect(mestre); subFx.connect(efeito);
    const antes = mestre; mestre = sub; fx = subFx;
    try { s(); } catch (e) {} finally { mestre = antes; fx = null; }
    somAbertura = [sub, subFx];
  }
  // "Ouvir os sons" das Configurações: uma sequência como se a pessoa usasse o app (curto: confirmar + abrir jogo).
  // No misto: primeiro o moderno (Biblioteca), depois o retrô (como fica dentro da aba Retrô).
  function demo(modo, curto) {
    modo = modo || (P.modo === "nenhum" ? P.ultimo : P.modo);
    const um = (est, t0, lista) => lista.map(([n, t]) => [n, t0 + t, est]);
    const LONGA = [["mover", 0], ["mover", 0.16], ["mover", 0.32], ["ok", 0.65], ["aba", 1.25], ["roda", 1.85], ["roda", 1.95], ["roda", 2.05], ["roda", 2.15], ["voltar", 2.55], ["baixar", 3.1], ["jogar", 4.0], ["pronto", 5.9], ["conectar", 7.4]];
    const seq = modo === "misto"
      ? (curto ? um("moderno", 0, [["ok", 0]]).concat(um("retro", 0.55, [["ok", 0], ["jogar", 0.3]]))
               : um("moderno", 0, [["mover", 0], ["mover", 0.16], ["ok", 0.5], ["aba", 1.05]]).concat(um("retro", 1.75, [["roda", 0], ["roda", 0.1], ["roda", 0.2], ["ok", 0.55], ["voltar", 1.0], ["jogar", 1.5]])))
      : um(modo === "retro" ? "retro" : "moderno", 0, curto ? [["ok", 0], ["jogar", 0.35]] : LONGA);
    const c = audio(); if (!c) return;
    const vai = () => seq.forEach(([n, t, est]) => { if (ESTILOS[est][n]) setTimeout(() => tocarJa(ESTILOS[est][n], n, est), t * 1000); });
    if (c.state === "running") vai(); else c.resume().then(vai).catch(() => {});
  }
  function calar() {   // some com o som da abertura em ~0,15 s
    if (!somAbertura || !ctx) return;
    somAbertura.forEach((g) => g.gain.setTargetAtTime(0.0001, ctx.currentTime, 0.04));
    somAbertura = null;
  }
  // monta o áudio e o eco com o app parado: a primeira vez leva uns 120 ms (gera a "sala" do eco) e, sem isso, o primeiro
  // som (trocar de aba, de modo...) travava a tela bem na hora da animação
  function aquecer() { if (P.modo !== "nenhum") audio(); }
  // cria o áudio cedo (a abertura espera ele): resolve quando o som estiver liberado pra tocar
  function preparar() {
    if (P.modo === "nenhum" || !P.aberturaSom) return Promise.resolve();
    const c = audio(); if (!c || c.state === "running") return Promise.resolve();
    return new Promise((r) => c.addEventListener("statechange", () => { if (c.state === "running") r(); }));
  }
  // qualquer clique/tecla destrava o som (o navegador só deixa tocar depois de uma interação)
  ["pointerdown", "keydown"].forEach((ev) => addEventListener(ev, () => { if (ctx && ctx.state === "suspended") ctx.resume(); }, { capture: true, passive: true }));

  // gera um som num arquivo WAV (pra prévias em vídeo e pra medir o volume): devolve o WAV em base64
  async function renderizar(nome, estilo, segundos) {
    const OAC = window.OfflineAudioContext || window.webkitOfflineAudioContext;
    const sr = 44100, off = new OAC(2, Math.ceil(sr * (segundos || 3)), sr);
    const antes = [ctx, mestre, sala, eco];
    ctx = off; [mestre, sala, eco] = montar(off); fx = efeitoDe(estilo);
    try { ((ESTILOS[estilo] || ESTILOS.moderno)[nome] || ESTILOS.moderno[nome])(); } finally { [ctx, mestre, sala, eco] = antes; fx = null; }
    const buf = await off.startRendering();
    const n = buf.length, canais = [buf.getChannelData(0), buf.getChannelData(1)];
    const dv = new DataView(new ArrayBuffer(44 + n * 4));
    const txt = (o, s) => { for (let i = 0; i < s.length; i++) dv.setUint8(o + i, s.charCodeAt(i)); };
    txt(0, "RIFF"); dv.setUint32(4, 36 + n * 4, true); txt(8, "WAVE"); txt(12, "fmt "); dv.setUint32(16, 16, true);
    dv.setUint16(20, 1, true); dv.setUint16(22, 2, true); dv.setUint32(24, sr, true); dv.setUint32(28, sr * 4, true);
    dv.setUint16(32, 4, true); dv.setUint16(34, 16, true); txt(36, "data"); dv.setUint32(40, n * 4, true);
    for (let i = 0, o = 44; i < n; i++) for (const ch of canais) { dv.setInt16(o, Math.max(-1, Math.min(1, ch[i])) * 32767, true); o += 2; }
    let bin = ""; const b = new Uint8Array(dv.buffer);
    for (let i = 0; i < b.length; i += 32768) bin += String.fromCharCode.apply(null, b.subarray(i, i + 32768));
    return btoa(bin);
  }

  return {
    tocar, demo, renderizar, preparar, calar, aquecer,
    get modo() { return P.modo; }, set modo(v) { if (MODOS.includes(v)) { P.modo = v; if (v !== "nenhum") P.ultimo = v; salvar(); } },
    get ultimoModo() { return P.ultimo || "moderno"; },
    get tocado() { return tocado; },   // o último modo com som (pra religar)
    get volume() { return P.volume; }, set volume(v) { P.volume = Math.max(0, Math.min(1, +v)); if (mestre) mestre.gain.value = P.volume; salvar(); },
    categoria(nome, v) { if (v === undefined) return P.cats[nome] !== false; P.cats[nome] = !!v; salvar(); },
    get aberturaSom() { return P.aberturaSom; }, set aberturaSom(v) { P.aberturaSom = !!v; salvar(); },
    // (compatibilidade com a versão anterior)
    get ligado() { return P.modo !== "nenhum"; }, set ligado(v) { P.modo = v ? (P.modo === "nenhum" ? "moderno" : P.modo) : "nenhum"; salvar(); },
    get estilo() { return estiloAgora(); }, set estilo(v) { if (v === "moderno" || v === "retro") { P.modo = v; salvar(); } },
    estilos: Object.keys(ESTILOS),
  };
})();
