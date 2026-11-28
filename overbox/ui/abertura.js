// Abertura do Overbox (uns 2,4 s, junto com o som de assinatura): uma linha verde corta a tela, as letras de OVERBOX
// sobem de dentro dela, "GAMES" aparece embaixo e a tela sai com um corte reto pra cima.
// Fica no <head> do index.html: a tela da abertura já está por cima no primeiro quadro, então nada do app pisca antes.
// Qualquer tecla, clique ou botão do controle pula. Dá pra desligar em Configurações (localStorage "overbox_abertura" = "0").
"use strict";
const Abertura = (() => {
  let el = null, fim = null;
  const ligada = () => { try { return localStorage.getItem("overbox_abertura") !== "0"; } catch (e) { return true; } };
  const CSS = `
#abertura{position:fixed;inset:0;z-index:300;overflow:hidden}
#abertura .ab-fundo{position:absolute;inset:0;background:#07080a;display:grid;place-items:center}
#abertura .ab-centro{display:flex;flex-direction:column;align-items:center}
#abertura .ab-marca{display:flex;font:400 clamp(72px,10vw,150px)/1.04 Anton,Impact,sans-serif;letter-spacing:.005em;color:#eef1f4;overflow:hidden;padding:0 .05em}
#abertura .ab-marca i{display:inline-block;font-style:normal;transform:translateY(108%)}
#abertura .ab-marca .g i{color:#00ff41}
#abertura .ab-linha{position:fixed;left:0;width:100%;height:3px;background:#00ff41;transform:translateX(-100%);will-change:transform}
#abertura .ab-games{margin-top:16px;font:600 clamp(11px,1.15vw,16px) Manrope,"Segoe UI",sans-serif;letter-spacing:.7em;padding-left:.7em;color:#b9c0c8;opacity:0}
#abertura.vai .ab-marca i{animation:ab-sobe .56s cubic-bezier(.2,.85,.25,1) forwards}
#abertura.vai .ab-linha{animation:ab-corta 1.25s cubic-bezier(.55,0,.2,1) .05s forwards}
#abertura.vai .ab-games{animation:ab-games .5s ease-out 1.02s forwards}
#abertura.sai{animation:ab-sai .5s cubic-bezier(.7,0,.3,1) forwards}
#abertura.sai .ab-fundo{animation:ab-fica .5s cubic-bezier(.7,0,.3,1) forwards}
#abertura.sai .ab-centro{animation:ab-sobe-sai .5s cubic-bezier(.7,0,.3,1) forwards}
#abertura.sai-ja{animation:ab-some .2s ease-out forwards}
@keyframes ab-sobe{to{transform:none}}
@keyframes ab-corta{0%{transform:translateX(-100%)}34%{transform:none}62%,100%{transform:translateX(100%)}}
@keyframes ab-games{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@keyframes ab-sai{to{transform:translateY(-100%)}}
@keyframes ab-fica{to{transform:translateY(100%)}}
@keyframes ab-sobe-sai{to{transform:translateY(-14px);opacity:.5}}
@keyframes ab-some{to{opacity:0}}
@media (prefers-reduced-motion:reduce){#abertura *{animation:none!important;transform:none!important;opacity:1!important}}`;

  function tocar(forcar) {   // forcar: o "Ver a abertura agora" das Configurações, mesmo com ela desligada
    if (el || (!forcar && !ligada())) return false;
    const st = document.createElement("style"); st.id = "ab-css"; st.textContent = CSS; document.head.appendChild(st);
    const letras = (s, d0) => [...s].map((ch, i) => `<i style="animation-delay:${(d0 + i * 0.055).toFixed(3)}s">${ch}</i>`).join("");
    el = document.createElement("div"); el.id = "abertura"; el.setAttribute("aria-hidden", "true");
    el.innerHTML = `<div class="ab-fundo"><div class="ab-centro"><div class="ab-marca"><span class="w">${letras("OVER", 0.4)}</span><span class="g">${letras("BOX", 0.62)}</span></div><div class="ab-games">GAMES</div></div></div><div class="ab-linha"></div>`;
    (document.body || document.documentElement).appendChild(el);   // no <head> o body ainda não existe: entra direto no <html>, por cima de tudo
    addEventListener("keydown", pular, true); addEventListener("pointerdown", pular, true);
    // começa quando a fonte do logo (no máximo 400 ms) e o som (no máximo 300 ms) estiverem prontos; imagem e som no mesmo quadro
    const ate = (p, ms) => Promise.race([p, new Promise((r) => setTimeout(r, ms))]);
    const fonte = document.fonts && document.fonts.load ? document.fonts.load('400 120px "Anton"') : null;
    const som = typeof Sons !== "undefined" && Sons.preparar ? Sons.preparar() : null;
    const pagina = window.__ABERTURA_ESPERA || null;   // (prévias: a página de teste carrega 3 MB de exemplo antes)
    Promise.all([ate(fonte, 400), ate(som, 300), ate(pagina, 1500)]).catch(() => {}).then(() => requestAnimationFrame(comecar));
    return true;
  }
  function comecar() {
    if (!el) return;
    const m = el.querySelector(".ab-marca").getBoundingClientRect();
    el.querySelector(".ab-linha").style.top = Math.round(m.bottom - 3) + "px";   // a linha passa rente à base das letras
    el.classList.add("vai");
    if (typeof Sons !== "undefined") Sons.tocar("inicio");
    document.dispatchEvent(new CustomEvent("abertura-inicio"));
    fim = setTimeout(() => sair(false), 1950);
  }
  function sair(rapido) {
    if (!el) return;
    clearTimeout(fim);
    const e = el; el = null;
    e.classList.add(rapido ? "sai-ja" : "sai");
    if (rapido && typeof Sons !== "undefined" && Sons.calar) Sons.calar();
    removeEventListener("keydown", pular, true); removeEventListener("pointerdown", pular, true);
    setTimeout(() => { e.remove(); const s = document.getElementById("ab-css"); if (s) s.remove(); document.dispatchEvent(new CustomEvent("abertura-fim")); }, rapido ? 220 : 520);
  }
  function pular(ev) { if (!el) return; sair(true); if (ev && ev.preventDefault) { ev.preventDefault(); ev.stopPropagation(); } }

  // toca sozinha assim que o arquivo carrega (a página pode pedir pra não tocar com window.__SEM_ABERTURA)
  if (!window.__SEM_ABERTURA) { try { tocar(); } catch (e) { if (el) { el.remove(); el = null; } } }

  return {
    tocar, pular: () => pular(),
    get ativa() { return !!el; },
    get ligada() { return ligada(); }, set ligada(v) { try { localStorage.setItem("overbox_abertura", v ? "1" : "0"); } catch (e) {} },
  };
})();
