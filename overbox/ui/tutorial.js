// Tutorial do Overbox: boas-vindas no primeiro acesso, tour guiado (destaca cada parte do app),
// mini tour da Retrô na primeira visita e o botão "?" com a explicação de cada botão da tela.
// Funciona com mouse, teclado e controle. Mostra 1 vez por pessoa (guardado no navegador do app).
const Tutorial = (() => {
  const CHAVE = { boas: "overbox_boasvindas_v1", tour: "overbox_tour_v1", retro: "overbox_tour_retro_v1", retroJogos: "overbox_tour_retro2_v1" };
  const visto = (k) => { try { return localStorage.getItem(k) === "1"; } catch { return false; } };
  const marcar = (k) => { try { localStorage.setItem(k, "1"); } catch {} };
  const q = (s) => document.querySelector(s);
  const ehControle = () => typeof Controle !== "undefined" && Controle.usando;
  const bt = (a) => (typeof Controle !== "undefined" ? Controle.dica(a) : "");

  // ---------- montagem ----------
  const raiz = document.createElement("div");
  raiz.innerHTML = `
    <div class="tt-boas hidden" id="tt-boas"><div class="tt-caixa">
      <div class="tt-marca">OVER<b>BOX</b></div>
      <p class="tt-selo hidden" id="tt-selo">Overbox Selecionados</p>
      <h2 id="tt-boas-h">Bem-vindo ao Overbox</h2>
      <div class="tt-grato hidden" id="tt-grato">
        <p>Você está entre as primeiras pessoas a receber o Overbox, antes de ele chegar ao público.</p>
        <p>Somos muito gratos por toda a parceria até aqui. Foi caminhando junto com pessoas como você que a Overise chegou onde está, e essa versão é o nosso jeito de agradecer.</p>
        <p>Essa entrega é totalmente gratuita, feita com carinho pela equipe da Overise. Se algo não funcionar ou se tiver alguma ideia, fale com a gente: sua opinião vai ajudar a deixar o Overbox pronto pra todo mundo.</p>
      </div>
      <p class="tt-lead">Jogos de console rodando direto no seu PC. Na <b>Biblioteca</b> ficam os ports nativos e na aba <b>Retrô</b> milhares de clássicos de 20 consoles.</p>
      <div class="tt-modos">
        <div class="tt-modo"><span class="tt-ic">${icone("mouse")}</span><b>Mouse e teclado</b><p>Clique em tudo normalmente. As setas e o Enter também navegam.</p></div>
        <div class="tt-modo"><span class="tt-ic">${icone("controle")}</span><b>Controle</b><p>Xbox, PlayStation, Nintendo ou genérico. O Overbox reconhece sozinho e mostra os botões do seu controle.</p></div>
        <div class="tt-modo"><span class="tt-ic">${icone("ajuda")}</span><b>Ajuda</b><p>A interrogação na barra da esquerda explica cada botão da tela em que você estiver.</p></div>
      </div>
      <div class="tt-fim"><button class="btn" data-fechar data-tt="pular-boas">Agora não</button><button class="btn prim" data-tt="tour">Fazer o tour rápido</button></div>
    </div></div>

    <div class="tt-tour hidden" id="tt-tour">
      <div class="tt-luz" id="tt-luz"></div>
      <div class="tt-balao" id="tt-balao" role="dialog" aria-live="polite">
        <p class="tt-passo" id="tt-passo"></p>
        <h3 id="tt-titulo"></h3>
        <div class="tt-texto" id="tt-texto"></div>
        <div class="tt-fim"><button class="tt-pular" data-fechar data-tt="pular">Pular tutorial</button><span class="tt-esp"></span><button class="btn" data-tt="voltar" id="tt-voltar">Voltar</button><button class="btn prim" data-tt="proximo" id="tt-proximo">Próximo</button></div>
      </div>
    </div>

    <div class="tt-ajuda hidden" id="tt-ajuda"><div class="tt-gaveta" role="dialog">
      <div class="tt-topo"><h2>Ajuda</h2><button class="btn" data-fechar data-tt="fechar-ajuda">Fechar</button></div>
      <div class="tt-abas" id="tt-abas"></div>
      <div class="tt-corpo" id="tt-corpo"></div>
      <div class="tt-rodape"><button class="btn" data-tt="refazer">Refazer o tour</button><button class="btn" data-link="https://wa.me/5568999215897">Falar com o suporte</button></div>
    </div></div>`;
  document.body.appendChild(raiz);

  // botão de ajuda fica na barra da esquerda (index.html)
  const bAjuda = q("#tt-btn-ajuda"); if (bAjuda) bAjuda.addEventListener("click", () => abrirAjuda());

  function icone(n) {
    const s = (d) => `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
    if (n === "mouse") return s('<rect x="6.5" y="3.5" width="11" height="17" rx="5.5"/><path d="M12 7v3"/>');
    if (n === "controle") return s('<path d="M7 8h10a4 4 0 0 1 4 4v1.5a3 3 0 0 1-5.4 1.8L14.5 14h-5l-1.1 1.3A3 3 0 0 1 3 13.5V12a4 4 0 0 1 4-4z"/><path d="M7.5 10.5v3M6 12h3"/>');
    return s('<circle cx="12" cy="12" r="8.5"/><path d="M9.6 9.4a2.5 2.5 0 0 1 4.8.9c0 1.7-2.4 2.2-2.4 3.7"/><circle cx="12" cy="17" r=".6" fill="currentColor"/>');
  }

  // ---------- passos do tour ----------
  const ir = (v) => () => { if (S.view !== v) irPara(v); };
  const TOUR = [
    { alvo: '.nav[data-view="biblioteca"]', antes: ir("biblioteca"), t: "Biblioteca", x: "Os jogos nativos: ports de console que rodam direto no PC, em tela cheia e com desempenho de verdade." },
    { alvo: "#grid", antes: ir("biblioteca"), t: "Escolha um jogo", x: "Clique numa capa pra ver o jogo em destaque lá em cima. O estado aparece embaixo de cada capa: Instalar, Baixando ou Instalado." },
    { alvo: "#feature", antes: ir("biblioteca"), t: "Instalar e jogar", x: "Aqui ficam os botões do jogo escolhido: <b>Instalar</b>, depois <b>Jogar</b>. A <b>engrenagem</b> muda FPS, resolução e tela, e os <b>três pontos</b> têm o resto: pôr na Steam, abrir a pasta, verificar e desinstalar." },
    { alvo: '.nav[data-view="retro"]', t: "Retrô", x: "Milhares de clássicos de 20 consoles. O jogo baixa na hora em que você clica em Jogar, em poucos segundos." },
    { alvo: '.nav[data-view="downloads"]', t: "Downloads", x: "Acompanhe o que está baixando. Dá pra pausar e continuar depois sem perder nada." },
    { alvo: '.nav[data-view="ajustes"]', t: "Configurações", x: "Sua conta, a pasta onde os jogos ficam e o espaço que os jogos retrô ocupam." },
    { alvo: '.nav[data-view="suporte"]', t: "Suporte", x: "Algum jogo não abriu? Fale com a equipe pelo WhatsApp ou entre no Discord." },
    { alvo: "#conta-rail", t: "Sua conta", x: "O ícone de pessoa mostra seu email e plano. É por aqui que você sai da conta." },
    { alvo: ".search", t: "Busca", x: "Ache qualquer jogo da biblioteca pelo nome. Atalho: <b>Ctrl K</b>. A aba Retrô tem a busca dela, no meio da tela." },
    { alvo: "#tt-btn-ajuda", t: "Ajuda sempre à mão", x: "Ficou em dúvida sobre algum botão? Clique na <b>interrogação</b>: ela explica tudo o que tem na tela em que você estiver. Atalho: <b>F1</b>." },
    { alvo: null, t: "Joga com controle?", x: () => `Pode usar o controle no app inteiro, o Overbox reconhece sozinho se é de Xbox, PlayStation ou Nintendo.
      <div class="tt-tab">${linhasControle(true)}</div>` },
  ];
  const TOUR_RETRO = [
    { alvo: ".rt-pn.meio", t: "Escolha o console", x: () => `Use <b>← →</b> ${ehControle() ? "ou o direcional" : ""} pra passar pelos consoles e <b>Enter</b> ${ehControle() ? "(" + bt("ok") + ")" : ""} pra abrir. Os primeiros juntam jogos de todos: Recentes, Baixados e Em português.` },
    { alvo: ".rt-legenda", t: "Quantos jogos tem", x: "Aqui aparece o nome do console, quantos jogos ele tem e quantos estão em português." },
    { alvo: ".rt-topo .rt-busca", t: "Busca", x: "Procure qualquer jogo retrô pelo nome, entre todos os consoles. Atalho: <b>Ctrl K</b>. Dentro de um console, a busca fica embaixo do nome dele e procura só ali." },
  ];
  const TOUR_RETRO_JOGOS = [
    { alvo: ".rt-lista", t: "Roda de jogos", x: () => `Use <b>↑ ↓</b> ${ehControle() ? "ou o direcional" : "ou a rodinha do mouse"} pra escolher. O jogo do meio é o escolhido.` },
    { alvo: ".rt-acoes", t: "Jogar", x: () => `<b>Jogar</b> baixa e abre o jogo. Na primeira vez baixa também o emulador, depois é na hora.<br><b>Configurações</b> muda a imagem (nítida, suave ou TV antiga), o formato e a resolução desse console${ehControle() ? ", atalho " + bt("x") : ""}.<br><b>Apagar do PC</b> tira o jogo do PC. O save fica guardado.` },
    { alvo: ".rt-filtros", t: "Filtros", x: "Mostre só os jogos em português ou só os que já estão no seu PC." },
    { alvo: ".rt-dica-sair", t: "Pra sair do jogo", x: () => `No teclado é <b>Esc</b>. No controle, aperte ${ehControle() ? Controle.sairTxt() : "Start + Select"} juntos. Seu progresso fica no save do próprio jogo, igual no console.` },
  ];

  // ---------- motor do tour ----------
  let passos = [], i = 0, chaveAtual = "", alvoAtual = null;
  function iniciar(lista, chave) {
    if (!lista.length) return;
    passos = lista; i = 0; chaveAtual = chave;
    q("#tt-tour").classList.remove("hidden");
    mostrar();
  }
  function visivel(el) { if (!el) return false; const r = el.getBoundingClientRect(); return r.width > 4 && r.height > 4 && !el.closest(".hidden"); }
  function mostrar() {
    const p = passos[i];
    if (p.antes) p.antes();
    // espera a tela desenhar antes de medir o elemento
    setTimeout(() => {
      let el = p.alvo ? q(p.alvo) : null;
      if (p.alvo && !visivel(el)) { if (i < passos.length - 1) { i++; mostrar(); } else fechar(true); return; }   // não está na tela: pula
      alvoAtual = el;
      if (el) el.scrollIntoView({ block: "nearest" });
      q("#tt-passo").textContent = `${i + 1} de ${passos.length}`;
      q("#tt-titulo").textContent = p.t;
      q("#tt-texto").innerHTML = typeof p.x === "function" ? p.x() : p.x;
      q("#tt-voltar").classList.toggle("hidden", i === 0);
      q("#tt-proximo").textContent = i === passos.length - 1 ? "Concluir" : "Próximo";
      q("#tt-balao").classList.toggle("largo", !p.alvo);
      posicionar();
      q("#tt-proximo").focus({ preventScroll: true });
    }, p.antes ? 220 : 30);
  }
  function posicionar() {
    const luz = q("#tt-luz"), balao = q("#tt-balao"), el = alvoAtual;
    const W = innerWidth, H = innerHeight, m = 8;
    if (!el) {   // passo sem alvo: balão no meio
      luz.style.cssText = `left:${W / 2}px;top:${H / 2}px;width:0;height:0`;
      balao.style.left = Math.max(16, (W - balao.offsetWidth) / 2) + "px"; balao.style.top = Math.max(16, (H - balao.offsetHeight) / 2) + "px";
      return;
    }
    const r = el.getBoundingClientRect();
    luz.style.cssText = `left:${r.left - m}px;top:${r.top - m}px;width:${r.width + m * 2}px;height:${r.height + m * 2}px`;
    const bw = balao.offsetWidth, bh = balao.offsetHeight, g = 18;
    let x, y;
    if (r.right + g + bw < W - 16) { x = r.right + g; y = r.top + r.height / 2 - bh / 2; }          // à direita
    else if (r.bottom + g + bh < H - 16) { x = r.left + r.width / 2 - bw / 2; y = r.bottom + g; }  // embaixo
    else if (r.top - g - bh > 16) { x = r.left + r.width / 2 - bw / 2; y = r.top - g - bh; }       // em cima
    else { x = r.left - g - bw; y = r.top + r.height / 2 - bh / 2; }                             // à esquerda
    balao.style.left = Math.min(Math.max(16, x), W - bw - 16) + "px";
    balao.style.top = Math.min(Math.max(16, y), H - bh - 16) + "px";
  }
  function fechar(terminou) {
    q("#tt-tour").classList.add("hidden");
    if (chaveAtual) marcar(chaveAtual);
    if (terminou && chaveAtual === CHAVE.tour && typeof toast === "function") toast("Pronto! Se precisar, a interrogação na barra da esquerda explica cada botão.");
    chaveAtual = ""; alvoAtual = null;
  }
  addEventListener("resize", () => { if (!q("#tt-tour").classList.contains("hidden")) posicionar(); });

  // ---------- ajuda ----------
  const AJUDA = {
    biblioteca: ["Biblioteca", [
      ["Capas", "Clique numa capa pra ver o jogo em destaque. Clique duas vezes num jogo instalado pra jogar direto."],
      ["Filtros", "Todos, Switch, PS4... mostram só os jogos de um console."],
      ["Instalar", "Baixa o jogo pro seu PC. O tamanho do download aparece no botão. Se o PC tiver mais de um HD, o Overbox pergunta em qual instalar e mostra o espaço livre de cada um."],
      ["Jogar", "Abre o jogo em tela cheia."],
      ["Pausar e Continuar", "Pausa o download e continua de onde parou, mesmo depois de fechar o Overbox."],
      ["Atualizar", "Aparece quando sai uma versão nova do jogo."],
      ["Atualizar programa", "Baixa a versão nova do programa que roda o jogo. Os saves não mudam."],
      ["Engrenagem", "Configurações do jogo: FPS, resolução e tela. Valem na próxima vez que o jogo abrir."],
      ["Três pontos (...)", "Adicionar à Steam (o jogo aparece na sua biblioteca da Steam com capa e fundo e abre pelo Overbox), abrir a pasta do jogo, verificar arquivos (conserta jogo que não abre), voltar a versão do programa e desinstalar."],
      ["Busca", "Ache qualquer jogo da biblioteca pelo nome. Atalho: Ctrl K."],
    ]],
    retro: ["Retrô", [
      ["Consoles", "Passe com as setas ← → e abra com Enter. Recentes, Baixados e Em português juntam jogos de todos os consoles."],
      ["Busca", "Na escolha de consoles, a busca do meio procura em todos os jogos retrô. Dentro de um console, ela fica embaixo do nome e procura só nele. Atalho: Ctrl K."],
      ["Voltar", "O \"< Retrô\" no canto (ou Esc) volta pra escolha de consoles."],
      ["Roda de jogos", "Escolha o jogo com ↑ ↓ ou a rodinha do mouse. Clique duas vezes pra jogar direto."],
      ["Jogar", "Baixa o jogo (poucos segundos) e abre. Na primeira vez baixa também o emulador."],
      ["Configurações", "Imagem (nítida, suave ou TV antiga), formato da tela, resolução e FPS. Valem pra todos os jogos daquele console."],
      ["Apagar do PC", "Tira o jogo do PC pra liberar espaço. O save continua guardado."],
      ["Cancelar", "Para o download do jogo."],
      ["Outras versões", "O mesmo jogo em outro idioma ou região, quando existe."],
      ["Filtros", "Em português mostra só os traduzidos. No PC mostra só os que você já baixou."],
      ["Sair do jogo", "Esc no teclado ou Start + Select juntos no controle. Volta direto pro Overbox."],
      ["Menu do emulador", "No controle, aperte L3 + R3 (os dois analógicos) pra abrir o menu: salvar e carregar estado, trocar disco e mais."],
    ]],
    downloads: ["Downloads", [
      ["Lista", "Tudo que está baixando ou na fila, com a velocidade e o tempo que falta."],
      ["Pausar e Continuar", "Pausa e continua de onde parou."],
      ["Cancelar", "Tira o jogo da fila. O que já baixou fica guardado se você instalar de novo."],
    ]],
    ajustes: ["Configurações", [
      ["Conta", "Seu email e plano. Sair da conta desconecta este PC (é só entrar de novo com o mesmo email)."],
      ["Pasta dos jogos", "Onde os próximos jogos vão ser instalados. Os que já estão instalados continuam onde estão."],
      ["Jogos retrô", "Quanto espaço os jogos retrô e o emulador ocupam, e o botão pra apagar todos de uma vez. Os saves ficam guardados."],
      ["Catálogo", "Procurar jogos novos atualiza a lista na hora. Ela também se atualiza sozinha sempre que o Overbox abre."],
    ]],
    suporte: ["Suporte", [
      ["WhatsApp", "Fale com a equipe. Mande o nome do jogo e um print do problema."],
      ["Discord", "Comunidade, novidades e os jogos que estão chegando."],
    ]],
  };
  function linhasControle(soAtual) {
    const L = [
      ["Andar", "Direcional ou analógico", "Direcional ou analógico", "Direcional ou analógico", "Setas"],
      ["Confirmar", "A", "✕", "A", "Enter"],
      ["Voltar", "B", "○", "B", "Esc"],
      ["Trocar de aba", "LB / RB", "L1 / R1", "L / R", "Clique na barra"],
      ["Configurações (Retrô)", "X", "□", "Y", ""],
      ["Apagar do PC (Retrô)", "Y", "△", "X", ""],
      ["Sair do jogo", "View + Menu", "Share + Options", "− e +", "Esc"],
      ["Menu do emulador", "L3 + R3", "L3 + R3", "L3 + R3", "F1"],
    ];
    const tipo = typeof Controle !== "undefined" ? Controle.tipo : "xbox";
    const col = { xbox: 1, ps: 2, nintendo: 3 }[tipo] || 1;
    if (soAtual) return `<table><tbody>${L.map((l) => `<tr><td>${l[0]}</td><td><b>${l[col]}</b></td></tr>`).join("")}</tbody></table>`;
    return `<table><thead><tr><th></th><th class="${col === 1 ? "on" : ""}">Xbox</th><th class="${col === 2 ? "on" : ""}">PlayStation</th><th class="${col === 3 ? "on" : ""}">Nintendo</th><th>Teclado</th></tr></thead><tbody>${L.map((l) => `<tr><td>${l[0]}</td>${l.slice(1).map((c, k) => `<td class="${k + 1 === col ? "on" : ""}">${c}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  }
  let abaAjuda = "";
  function abrirAjuda(aba) {
    abaAjuda = aba || (AJUDA[S.view] ? S.view : "biblioteca");
    desenharAjuda();
    q("#tt-ajuda").classList.remove("hidden");
  }
  function desenharAjuda() {
    const abas = [...Object.keys(AJUDA), "controle"];
    q("#tt-abas").innerHTML = abas.map((k) => `<button class="${k === abaAjuda ? "on" : ""}" data-tt-aba="${k}">${k === "controle" ? "Controle" : AJUDA[k][0]}${k === S.view ? " <small>esta tela</small>" : ""}</button>`).join("");
    if (abaAjuda === "controle") {
      q("#tt-corpo").innerHTML = `<p class="tt-intro">O Overbox funciona inteiro com controle e reconhece sozinho qual é o seu. ${ehControle() ? "Agora está usando um controle de <b>" + ({ xbox: "Xbox", ps: "PlayStation", nintendo: "Nintendo" }[Controle.tipo]) + "</b>." : "Conecte um controle e mexa nele: as dicas da tela mudam pros botões dele."}</p><div class="tt-tab larga">${linhasControle(false)}</div><p class="tt-intro">Dentro dos jogos, o emulador também já reconhece o controle e configura os botões sozinho.</p>`;
    } else {
      const [, itens] = AJUDA[abaAjuda];
      q("#tt-corpo").innerHTML = `<dl>${itens.map(([n, d]) => `<div class="tt-item"><dt>${n}</dt><dd>${d}</dd></div>`).join("")}</dl>`;
    }
  }
  function fecharAjuda() { q("#tt-ajuda").classList.add("hidden"); }

  // ---------- cliques e teclas ----------
  document.addEventListener("click", (e) => {
    const a = e.target.closest("[data-tt-aba]"); if (a) { abaAjuda = a.dataset.ttAba; desenharAjuda(); return; }
    const b = e.target.closest("[data-tt]"); if (!b) return;
    const k = b.dataset.tt;
    if (k === "tour") { q("#tt-boas").classList.add("hidden"); marcar(CHAVE.boas); iniciar(TOUR, CHAVE.tour); }
    else if (k === "pular-boas") { q("#tt-boas").classList.add("hidden"); marcar(CHAVE.boas); marcar(CHAVE.tour); if (typeof toast === "function") toast("Quando quiser, a interrogação na barra da esquerda tem o tour e a explicação de cada botão."); }
    else if (k === "proximo") { if (i < passos.length - 1) { i++; mostrar(); } else fechar(true); }
    else if (k === "voltar") { if (i > 0) { i--; mostrar(); } }
    else if (k === "pular") fechar(false);
    else if (k === "fechar-ajuda") fecharAjuda();
    else if (k === "refazer") { fecharAjuda(); iniciar(TOUR, CHAVE.tour); }
  }, true);
  document.addEventListener("keydown", (e) => {
    const tour = !q("#tt-tour").classList.contains("hidden");
    if (tour) {
      if (e.key === "Escape") fechar(false);
      else if (e.key === "ArrowRight" || e.key === "Enter") { if (document.activeElement && document.activeElement.closest("#tt-balao") && e.key === "Enter") return; q("#tt-proximo").click(); }
      else if (e.key === "ArrowLeft") { if (i > 0) { i--; mostrar(); } }
      else return;
      e.preventDefault(); e.stopImmediatePropagation(); return;
    }
    if (!q("#tt-ajuda").classList.contains("hidden") && e.key === "Escape") { fecharAjuda(); e.stopImmediatePropagation(); return; }
    if (!q("#tt-boas").classList.contains("hidden") && e.key === "Escape") { q('[data-tt="pular-boas"]').click(); e.stopImmediatePropagation(); return; }
    if (e.key === "F1") { e.preventDefault(); abrirAjuda(); }
  }, true);

  // ---------- quando mostrar ----------
  const algoAberto = () => [...document.querySelectorAll(".modal:not(.hidden), #login:not(.hidden), #tt-boas:not(.hidden), #tt-tour:not(.hidden), #tt-ajuda:not(.hidden)")].length > 0;
  setInterval(() => {
    if (algoAberto() || !S.conta || !S.conta.ok) return;
    if (!visto(CHAVE.boas)) {
      const sel = S.conta.plano === "selecionados";
      q("#tt-selo").classList.toggle("hidden", !sel); q("#tt-grato").classList.toggle("hidden", !sel);
      q("#tt-boas-h").textContent = sel ? "Obrigado por estar com a gente" : "Bem-vindo ao Overbox";
      q("#tt-boas").classList.remove("hidden"); setTimeout(() => { const b = q('[data-tt="tour"]'); if (b) b.focus({ preventScroll: true }); }, 50); return; }
    if (S.view === "retro" && typeof Retro !== "undefined") {
      if (Retro.R.tela === "consoles" && !visto(CHAVE.retro) && q(".rt-pn.meio")) iniciar(TOUR_RETRO, CHAVE.retro);
      else if (Retro.R.tela === "jogos" && !visto(CHAVE.retroJogos) && q(".rt-lista .lg.sel")) iniciar(TOUR_RETRO_JOGOS, CHAVE.retroJogos);
    }
  }, 700);

  return { abrirAjuda, tour: () => iniciar(TOUR, CHAVE.tour) };
})();
