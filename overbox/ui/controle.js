// Controle no Overbox inteiro: reconhece qual controle está ligado (Xbox, PlayStation, Nintendo ou genérico),
// mostra os botões com os nomes certos e navega por qualquer tela (direcional/analógico anda, confirmar/voltar,
// LB/RB troca de aba). Só reage com o Overbox em foco (com o jogo aberto o foco é do emulador).
const Controle = (() => {
  const NOME = { xbox: "Xbox", ps: "PlayStation", nintendo: "Nintendo" };
  // nome de cada botão em cada controle. ok/voltar já seguem o costume de cada um (no Nintendo o A, da direita, confirma)
  const ROT = {
    xbox: { ok: "A", voltar: "B", x: "X", y: "Y", lb: "LB", rb: "RB", sair: "View + Menu" },
    ps: { ok: "✕", voltar: "○", x: "□", y: "△", lb: "L1", rb: "R1", sair: "Share + Options" },
    nintendo: { ok: "A", voltar: "B", x: "Y", y: "X", lb: "L", rb: "R", sair: "− e +" },
  };
  const TECLADO = { ok: "Enter", voltar: "Esc", x: "", y: "", lb: "", rb: "", sair: "Esc", cb: "↑ ↓", ed: "← →" };
  let tipo = "xbox", usando = false, chave = null;

  function detectar(id) {
    id = (id || "").toLowerCase();
    if (/xbox|xinput|045e/.test(id)) return "xbox";   // primeiro: o "Xbox Wireless Controller" também tem "wireless controller" no nome
    if (/054c|dualsense|dualshock|playstation|ps4|ps5|wireless controller/.test(id)) return "ps";
    if (/057e|nintendo|pro controller|joy-con|switch/.test(id)) return "nintendo";
    return "xbox";
  }
  // rótulo de um botão pra mostrar nas dicas (teclado ou controle, conforme o que a pessoa está usando)
  function dica(acao) {
    let t;
    if (usando) t = acao === "cb" ? "↑ ↓" : acao === "ed" ? "← →" : ROT[tipo][acao];
    else t = TECLADO[acao];
    if (!t) return "";
    return `<b class="bt bt-${usando ? tipo : "kb"} bt-${acao}" data-dica="${acao}">${t}</b>`;
  }
  function trocarModo(gp, novoTipo) {
    const mudou = gp !== usando || novoTipo !== tipo;
    usando = gp; tipo = novoTipo || tipo;
    document.body.classList.toggle("gp", gp);
    if (mudou) document.dispatchEvent(new CustomEvent("controle"));
  }
  // ---------- aviso de controle conectado ----------
  // Desenho do controle de verdade no estilo das telas de controle da Steam (DualSense, Xbox ou Switch Pro). A luz dele
  // (barra de luz, botão Xbox, luzes de jogador) pisca enquanto "conecta" e fica acesa, como no controle de verdade.
  const ARTE = {
    ps: () => "<svg viewBox=\"-12 -12 1024 704\" class=\"ctl ctl-ps\"><path class=\"corpo\" d=\"M500 7C473.3 7 446.7 7.3 420 8C393.3 8.7 360 9.2 340 11C320 12.8 311.3 18.2 300 19C288.7 19.8 282 16.8 272 16C262 15.2 252 13.3 240 14C228 14.7 215 17 200 20C185 23 163.3 28 150 32C136.7 36 128.3 38.8 120 44C111.7 49.2 106.3 54.5 100 63C93.7 71.5 88 81.3 82 95C76 108.7 69.5 127.5 64 145C58.5 162.5 54 182.5 49 200C44 217.5 38.7 233.3 34 250C29.3 266.7 24.7 283.3 21 300C17.3 316.7 14.3 333.3 12 350C9.7 366.7 8 383.3 7 400C6 416.7 5.8 433.3 6 450C6.2 466.7 7 485 8 500C9 515 10.3 527.5 12 540C13.7 552.5 15.5 563.8 18 575C20.5 586.2 23.2 597.7 27 607C30.8 616.3 35.2 623.8 41 631C46.8 638.2 53.8 644.5 62 650C70.2 655.5 80.7 660.2 90 664C99.3 667.8 109.8 671.2 118 673C126.2 674.8 133.3 676.7 139 675C144.7 673.3 147.7 670.5 152 663C156.3 655.5 160.3 642.2 165 630C169.7 617.8 174.8 604.2 180 590C185.2 575.8 191 559.2 196 545C201 530.8 205.8 516.7 210 505C214.2 493.3 216.7 484.3 221 475C225.3 465.7 229.7 456 236 449C242.3 442 249.7 436.7 259 433C268.3 429.3 275.2 427.5 292 427C308.8 426.5 337 429.2 360 430C383 430.8 406.7 431.7 430 432C453.3 432.3 476.7 432 500 432C523.3 432 546.7 432.3 570 432C593.3 431.7 617 430.8 640 430C663 429.2 691.2 426.5 708 427C724.8 427.5 731.7 429.3 741 433C750.3 436.7 757.7 442 764 449C770.3 456 774.7 465.7 779 475C783.3 484.3 785.8 493.3 790 505C794.2 516.7 799 530.8 804 545C809 559.2 814.8 575.8 820 590C825.2 604.2 830.3 617.8 835 630C839.7 642.2 843.7 655.5 848 663C852.3 670.5 855.3 673.3 861 675C866.7 676.7 873.8 674.8 882 673C890.2 671.2 900.7 667.8 910 664C919.3 660.2 929.8 655.5 938 650C946.2 644.5 953.2 638.2 959 631C964.8 623.8 969.2 616.3 973 607C976.8 597.7 979.5 586.2 982 575C984.5 563.8 986.3 552.5 988 540C989.7 527.5 991 515 992 500C993 485 993.8 466.7 994 450C994.2 433.3 994 416.7 993 400C992 383.3 990.3 366.7 988 350C985.7 333.3 982.7 316.7 979 300C975.3 283.3 970.7 266.7 966 250C961.3 233.3 956 217.5 951 200C946 182.5 941.5 162.5 936 145C930.5 127.5 924 108.7 918 95C912 81.3 906.3 71.5 900 63C893.7 54.5 888.3 49.2 880 44C871.7 38.8 863.3 36 850 32C836.7 28 815 23 800 20C785 17 772 14.7 760 14C748 13.3 738 15.2 728 16C718 16.8 711.3 19.8 700 19C688.7 18.2 680 12.8 660 11C640 9.2 606.7 8.7 580 8C553.3 7.3 526.7 7 500 7Z\"/><path class=\"l\" d=\"M96 64L98 49Q104 37 121 30Q176 14 250 9Q262 9 263 18\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M904 64L902 49Q896 37 879 30Q824 14 750 9Q738 9 737 18\" vector-effect=\"non-scaling-stroke\"/><path class=\"luz\" d=\"M289 32L309 162\" vector-effect=\"non-scaling-stroke\"/><path class=\"luz\" d=\"M711 32L691 162\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M312 12H688Q700 12 700.5 24L681 158Q674 206 630 212H370Q326 206 319 158L299.5 24Q300 12 312 12Z\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M277 24C279.3 35 286.2 69 291 90C295.8 111 302.7 134 306 150C309.3 166 312.2 172.2 311 186C309.8 199.8 306.2 217.2 299 233C291.8 248.8 278.2 265.5 268 281C257.8 296.5 247.5 310.2 238 326C228.5 341.8 219.2 359.3 211 376C202.8 392.7 196.2 408.5 189 426C181.8 443.5 174.8 462 168 481C161.2 500 154.8 520.2 148 540C141.2 559.8 134 582.5 127 600C120 617.5 111.7 633.7 106 645C100.3 656.3 95.2 664.2 93 668\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M723 24C720.7 35 713.8 69 709 90C704.2 111 697.3 134 694 150C690.7 166 687.8 172.2 689 186C690.2 199.8 693.8 217.2 701 233C708.2 248.8 721.8 265.5 732 281C742.2 296.5 752.5 310.2 762 326C771.5 341.8 780.8 359.3 789 376C797.2 392.7 803.8 408.5 811 426C818.2 443.5 825.2 462 832 481C838.8 500 845.2 520.2 852 540C858.8 559.8 866 582.5 873 600C880 617.5 888.3 633.7 894 645C899.7 656.3 904.8 664.2 907 668\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M227 468C224.3 474.2 216.2 492.2 211 505C205.8 517.8 201.3 530.8 196 545C190.7 559.2 184.8 575.2 179 590C173.2 604.8 166.3 620.8 161 634C155.7 647.2 149.3 663.2 147 669\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M773 468C775.7 474.2 783.8 492.2 789 505C794.2 517.8 798.7 530.8 804 545C809.3 559.2 815.2 575.2 821 590C826.8 604.8 833.7 620.8 839 634C844.3 647.2 850.7 663.2 853 669\" vector-effect=\"non-scaling-stroke\"/><rect class=\"l\" x=\"257\" y=\"44\" width=\"22\" height=\"46\" rx=\"11\" transform=\"rotate(-9 268 67)\" vector-effect=\"non-scaling-stroke\"/><rect class=\"l\" x=\"721\" y=\"44\" width=\"22\" height=\"46\" rx=\"11\" transform=\"rotate(9 732 67)\" vector-effect=\"non-scaling-stroke\"/><g transform=\"rotate(0 188 178)\"><path class=\"l\" d=\"M168 93H208Q216 93 216 101V140L188 166L160 140V101Q160 93 168 93Z\" vector-effect=\"non-scaling-stroke\"/><path class=\"d\" d=\"M177 118H199L188 106Z\"/></g><g transform=\"rotate(90 188 178)\"><path class=\"l\" d=\"M168 93H208Q216 93 216 101V140L188 166L160 140V101Q160 93 168 93Z\" vector-effect=\"non-scaling-stroke\"/><path class=\"d\" d=\"M177 118H199L188 106Z\"/></g><g transform=\"rotate(180 188 178)\"><path class=\"l\" d=\"M168 93H208Q216 93 216 101V140L188 166L160 140V101Q160 93 168 93Z\" vector-effect=\"non-scaling-stroke\"/><path class=\"d\" d=\"M177 118H199L188 106Z\"/></g><g transform=\"rotate(270 188 178)\"><path class=\"l\" d=\"M168 93H208Q216 93 216 101V140L188 166L160 140V101Q160 93 168 93Z\" vector-effect=\"non-scaling-stroke\"/><path class=\"d\" d=\"M177 118H199L188 106Z\"/></g><circle class=\"l\" cx=\"818\" cy=\"112\" r=\"31\" vector-effect=\"non-scaling-stroke\"/><path class=\"sb\" d=\"M818 96L836 126H800Z\" stroke=\"#2fd0c9\" stroke-linejoin=\"round\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"885\" cy=\"180\" r=\"31\" vector-effect=\"non-scaling-stroke\"/><circle class=\"sb\" cx=\"885\" cy=\"180\" r=\"15.5\" stroke=\"#f47c86\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"818\" cy=\"248\" r=\"31\" vector-effect=\"non-scaling-stroke\"/><path class=\"sb\" d=\"M804 234L832 262M832 234L804 262\" stroke=\"#8fa8ee\" stroke-linecap=\"round\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"751\" cy=\"180\" r=\"31\" vector-effect=\"non-scaling-stroke\"/><rect class=\"sb\" x=\"735\" y=\"164\" width=\"32\" height=\"32\" stroke=\"#e3a6dd\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"338\" cy=\"316\" r=\"68\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"338\" cy=\"316\" r=\"55\" vector-effect=\"non-scaling-stroke\"/><circle class=\"c\" cx=\"338\" cy=\"316\" r=\"37\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"662\" cy=\"316\" r=\"68\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"662\" cy=\"316\" r=\"55\" vector-effect=\"non-scaling-stroke\"/><circle class=\"c\" cx=\"662\" cy=\"316\" r=\"37\" vector-effect=\"non-scaling-stroke\"/><path class=\"logo\" transform=\"translate(452 270) scale(4)\" d=\"M8.984 2.596v17.547l3.915 1.261V6.688c0-.69.304-1.151.794-.991.636.18.76.814.76 1.505v5.875c2.441 1.193 4.362-.002 4.362-3.152 0-3.237-1.126-4.675-4.438-5.827-1.307-.448-3.728-1.186-5.39-1.502zm4.656 16.241l6.296-2.275c.715-.258.826-.625.246-.818-.586-.192-1.637-.139-2.357.123l-4.205 1.5V14.98l.24-.085s1.201-.42 2.913-.615c1.696-.18 3.785.03 5.437.661 1.848.601 2.04 1.472 1.576 2.072-.465.6-1.622 1.036-1.622 1.036l-8.544 3.107V18.86zM1.807 18.6c-1.9-.545-2.214-1.668-1.352-2.32.801-.586 2.16-1.052 2.16-1.052l5.615-2.013v2.313L4.205 17c-.705.271-.825.632-.239.826.586.195 1.637.15 2.343-.12L8.247 17v2.074c-.12.03-.256.044-.39.073-1.939.331-3.996.196-6.038-.479z\"/><rect class=\"l\" x=\"477\" y=\"369\" width=\"47\" height=\"10\" rx=\"5\" vector-effect=\"non-scaling-stroke\"/><path class=\"c\" d=\"M500 7C473.3 7 446.7 7.3 420 8C393.3 8.7 360 9.2 340 11C320 12.8 311.3 18.2 300 19C288.7 19.8 282 16.8 272 16C262 15.2 252 13.3 240 14C228 14.7 215 17 200 20C185 23 163.3 28 150 32C136.7 36 128.3 38.8 120 44C111.7 49.2 106.3 54.5 100 63C93.7 71.5 88 81.3 82 95C76 108.7 69.5 127.5 64 145C58.5 162.5 54 182.5 49 200C44 217.5 38.7 233.3 34 250C29.3 266.7 24.7 283.3 21 300C17.3 316.7 14.3 333.3 12 350C9.7 366.7 8 383.3 7 400C6 416.7 5.8 433.3 6 450C6.2 466.7 7 485 8 500C9 515 10.3 527.5 12 540C13.7 552.5 15.5 563.8 18 575C20.5 586.2 23.2 597.7 27 607C30.8 616.3 35.2 623.8 41 631C46.8 638.2 53.8 644.5 62 650C70.2 655.5 80.7 660.2 90 664C99.3 667.8 109.8 671.2 118 673C126.2 674.8 133.3 676.7 139 675C144.7 673.3 147.7 670.5 152 663C156.3 655.5 160.3 642.2 165 630C169.7 617.8 174.8 604.2 180 590C185.2 575.8 191 559.2 196 545C201 530.8 205.8 516.7 210 505C214.2 493.3 216.7 484.3 221 475C225.3 465.7 229.7 456 236 449C242.3 442 249.7 436.7 259 433C268.3 429.3 275.2 427.5 292 427C308.8 426.5 337 429.2 360 430C383 430.8 406.7 431.7 430 432C453.3 432.3 476.7 432 500 432C523.3 432 546.7 432.3 570 432C593.3 431.7 617 430.8 640 430C663 429.2 691.2 426.5 708 427C724.8 427.5 731.7 429.3 741 433C750.3 436.7 757.7 442 764 449C770.3 456 774.7 465.7 779 475C783.3 484.3 785.8 493.3 790 505C794.2 516.7 799 530.8 804 545C809 559.2 814.8 575.8 820 590C825.2 604.2 830.3 617.8 835 630C839.7 642.2 843.7 655.5 848 663C852.3 670.5 855.3 673.3 861 675C866.7 676.7 873.8 674.8 882 673C890.2 671.2 900.7 667.8 910 664C919.3 660.2 929.8 655.5 938 650C946.2 644.5 953.2 638.2 959 631C964.8 623.8 969.2 616.3 973 607C976.8 597.7 979.5 586.2 982 575C984.5 563.8 986.3 552.5 988 540C989.7 527.5 991 515 992 500C993 485 993.8 466.7 994 450C994.2 433.3 994 416.7 993 400C992 383.3 990.3 366.7 988 350C985.7 333.3 982.7 316.7 979 300C975.3 283.3 970.7 266.7 966 250C961.3 233.3 956 217.5 951 200C946 182.5 941.5 162.5 936 145C930.5 127.5 924 108.7 918 95C912 81.3 906.3 71.5 900 63C893.7 54.5 888.3 49.2 880 44C871.7 38.8 863.3 36 850 32C836.7 28 815 23 800 20C785 17 772 14.7 760 14C748 13.3 738 15.2 728 16C718 16.8 711.3 19.8 700 19C688.7 18.2 680 12.8 660 11C640 9.2 606.7 8.7 580 8C553.3 7.3 526.7 7 500 7Z\" vector-effect=\"non-scaling-stroke\"/></svg>",
    xbox: () => "<svg viewBox=\"-12 -12 1024 727\" class=\"ctl ctl-xbox\"><path class=\"corpo\" d=\"M500 28C473.3 28 443 28.2 420 28C397 27.8 375 28.7 362 27C349 25.3 350.3 21 342 18C333.7 15 322.8 10.3 312 9C301.2 7.7 287.3 8.7 277 10C266.7 11.3 262 12.7 250 17C238 21.3 218.7 29.2 205 36C191.3 42.8 176.8 50 168 58C159.2 66 157 76.8 152 84C147 91.2 144.8 90 138 101C131.2 112 118.7 133.5 111 150C103.3 166.5 98.2 183.3 92 200C85.8 216.7 79.7 233.3 74 250C68.3 266.7 63.2 283.3 58 300C52.8 316.7 47.7 333.3 43 350C38.3 366.7 34 383.3 30 400C26 416.7 22.2 433.3 19 450C15.8 466.7 12.8 483.3 11 500C9.2 516.7 8.3 536.3 8 550C7.7 563.7 8 571.2 9 582C10 592.8 11.5 604.5 14 615C16.5 625.5 19.7 636.2 24 645C28.3 653.8 33.8 661.5 40 668C46.2 674.5 52.5 679.7 61 684C69.5 688.3 80.3 692.2 91 694C101.7 695.8 115.3 696.8 125 695C134.7 693.2 142.2 689.7 149 683C155.8 676.3 160 665.2 166 655C172 644.8 178.5 632.8 185 622C191.5 611.2 198.2 599.7 205 590C211.8 580.3 218.5 572 226 564C233.5 556 241.7 549.2 250 542C258.3 534.8 267.3 526.5 276 521C284.7 515.5 289.7 512 302 509C314.3 506 328.7 504 350 503C371.3 502 405 503 430 503C455 503 476.7 503 500 503C523.3 503 545 503 570 503C595 503 628.7 502 650 503C671.3 504 685.7 506 698 509C710.3 512 715.3 515.5 724 521C732.7 526.5 741.7 534.8 750 542C758.3 549.2 766.5 556 774 564C781.5 572 788.2 580.3 795 590C801.8 599.7 808.5 611.2 815 622C821.5 632.8 828 644.8 834 655C840 665.2 844.2 676.3 851 683C857.8 689.7 865.3 693.2 875 695C884.7 696.8 898.3 695.8 909 694C919.7 692.2 930.5 688.3 939 684C947.5 679.7 953.8 674.5 960 668C966.2 661.5 971.7 653.8 976 645C980.3 636.2 983.5 625.5 986 615C988.5 604.5 990 592.8 991 582C992 571.2 992.3 563.7 992 550C991.7 536.3 990.8 516.7 989 500C987.2 483.3 984.2 466.7 981 450C977.8 433.3 974 416.7 970 400C966 383.3 961.7 366.7 957 350C952.3 333.3 947.2 316.7 942 300C936.8 283.3 931.7 266.7 926 250C920.3 233.3 914.2 216.7 908 200C901.8 183.3 896.7 166.5 889 150C881.3 133.5 868.8 112 862 101C855.2 90 853 91.2 848 84C843 76.8 840.8 66 832 58C823.2 50 808.7 42.8 795 36C781.3 29.2 762 21.3 750 17C738 12.7 733.3 11.3 723 10C712.7 8.7 698.8 7.7 688 9C677.2 10.3 666.3 15 658 18C649.7 21 651 25.3 638 27C625 28.7 603 27.8 580 28C557 28.2 526.7 28 500 28Z\"/><path class=\"l\" d=\"M156 84C156.8 81.7 153.7 75.7 161 70C168.3 64.3 183.2 57.5 200 50C216.8 42.5 244.8 31 262 25C279.2 19 290.5 15.2 303 14C315.5 12.8 328.8 15.3 337 18C345.2 20.7 349.5 28 352 30\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M844 84C843.2 81.7 846.3 75.7 839 70C831.7 64.3 816.8 57.5 800 50C783.2 42.5 755.2 31 738 25C720.8 19 709.5 15.2 697 14C684.5 12.8 671.2 15.3 663 18C654.8 20.7 650.5 28 648 30\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M158 82C165.8 78.3 187.7 66.3 205 60C222.3 53.7 245.7 47.2 262 44C278.3 40.8 291.7 37.2 303 41C314.3 44.8 320.5 55.8 330 67C339.5 78.2 349.7 96.5 360 108C370.3 119.5 379 129.5 392 136C405 142.5 420 145 438 147C456 149 479.3 148 500 148C520.7 148 544 149 562 147C580 145 595 142.5 608 136C621 129.5 629.7 119.5 640 108C650.3 96.5 660.5 78.2 670 67C679.5 55.8 685.7 44.8 697 41C708.3 37.2 721.7 40.8 738 44C754.3 47.2 777.7 53.7 795 60C812.3 66.3 834.2 78.3 842 82\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M362 44H638\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"500\" cy=\"95\" r=\"50\" vector-effect=\"non-scaling-stroke\"/><path class=\"luz\" transform=\"translate(458 53) scale(3.5)\" d=\"M4.102 21.033C6.211 22.881 8.977 24 12 24c3.026 0 5.789-1.119 7.902-2.967 1.877-1.912-4.316-8.709-7.902-11.417-3.582 2.708-9.779 9.505-7.898 11.417zm11.16-14.406c2.5 2.961 7.484 10.313 6.076 12.912C23.002 17.48 24 14.861 24 12.004c0-3.34-1.365-6.362-3.57-8.536 0 0-.027-.022-.082-.042-.063-.022-.152-.045-.281-.045-.592 0-1.985.434-4.805 3.246zM3.654 3.426c-.057.02-.082.041-.086.042C1.365 5.642 0 8.664 0 12.004c0 2.854.998 5.473 2.661 7.533-1.401-2.605 3.579-9.951 6.08-12.91-2.82-2.813-4.216-3.245-4.806-3.245-.131 0-.223.021-.281.046v-.002zM12 3.551S9.055 1.828 6.755 1.746c-.903-.033-1.454.295-1.521.339C7.379.646 9.659 0 11.984 0H12c2.334 0 4.605.646 6.766 2.085-.068-.046-.615-.372-1.52-.339C14.946 1.828 12 3.545 12 3.545v.006z\"/><circle class=\"l\" cx=\"245\" cy=\"193\" r=\"72\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"245\" cy=\"193\" r=\"60\" vector-effect=\"non-scaling-stroke\"/><circle class=\"c\" cx=\"245\" cy=\"193\" r=\"38\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"428\" cy=\"193\" r=\"21\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"573\" cy=\"193\" r=\"21\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"367\" cy=\"357\" r=\"83\" vector-effect=\"non-scaling-stroke\"/><path class=\"c\" d=\"M351 286H383Q392 286 392 295V333H430Q439 333 439 342V372Q439 381 430 381H392V419Q392 428 383 428H351Q342 428 342 419V381H304Q295 381 295 372V342Q295 333 304 333H342V295Q342 286 351 286Z\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"633\" cy=\"345\" r=\"72\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"633\" cy=\"345\" r=\"60\" vector-effect=\"non-scaling-stroke\"/><circle class=\"c\" cx=\"633\" cy=\"345\" r=\"38\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"762\" cy=\"130\" r=\"34\" vector-effect=\"non-scaling-stroke\"/><text class=\"lt\" x=\"762\" y=\"146\">Y</text><circle class=\"l\" cx=\"690\" cy=\"195\" r=\"34\" vector-effect=\"non-scaling-stroke\"/><text class=\"lt\" x=\"690\" y=\"211\">X</text><circle class=\"l\" cx=\"828\" cy=\"195\" r=\"34\" vector-effect=\"non-scaling-stroke\"/><text class=\"lt\" x=\"828\" y=\"211\">B</text><circle class=\"l\" cx=\"762\" cy=\"262\" r=\"34\" vector-effect=\"non-scaling-stroke\"/><text class=\"lt\" x=\"762\" y=\"278\">A</text><path class=\"c\" d=\"M500 28C473.3 28 443 28.2 420 28C397 27.8 375 28.7 362 27C349 25.3 350.3 21 342 18C333.7 15 322.8 10.3 312 9C301.2 7.7 287.3 8.7 277 10C266.7 11.3 262 12.7 250 17C238 21.3 218.7 29.2 205 36C191.3 42.8 176.8 50 168 58C159.2 66 157 76.8 152 84C147 91.2 144.8 90 138 101C131.2 112 118.7 133.5 111 150C103.3 166.5 98.2 183.3 92 200C85.8 216.7 79.7 233.3 74 250C68.3 266.7 63.2 283.3 58 300C52.8 316.7 47.7 333.3 43 350C38.3 366.7 34 383.3 30 400C26 416.7 22.2 433.3 19 450C15.8 466.7 12.8 483.3 11 500C9.2 516.7 8.3 536.3 8 550C7.7 563.7 8 571.2 9 582C10 592.8 11.5 604.5 14 615C16.5 625.5 19.7 636.2 24 645C28.3 653.8 33.8 661.5 40 668C46.2 674.5 52.5 679.7 61 684C69.5 688.3 80.3 692.2 91 694C101.7 695.8 115.3 696.8 125 695C134.7 693.2 142.2 689.7 149 683C155.8 676.3 160 665.2 166 655C172 644.8 178.5 632.8 185 622C191.5 611.2 198.2 599.7 205 590C211.8 580.3 218.5 572 226 564C233.5 556 241.7 549.2 250 542C258.3 534.8 267.3 526.5 276 521C284.7 515.5 289.7 512 302 509C314.3 506 328.7 504 350 503C371.3 502 405 503 430 503C455 503 476.7 503 500 503C523.3 503 545 503 570 503C595 503 628.7 502 650 503C671.3 504 685.7 506 698 509C710.3 512 715.3 515.5 724 521C732.7 526.5 741.7 534.8 750 542C758.3 549.2 766.5 556 774 564C781.5 572 788.2 580.3 795 590C801.8 599.7 808.5 611.2 815 622C821.5 632.8 828 644.8 834 655C840 665.2 844.2 676.3 851 683C857.8 689.7 865.3 693.2 875 695C884.7 696.8 898.3 695.8 909 694C919.7 692.2 930.5 688.3 939 684C947.5 679.7 953.8 674.5 960 668C966.2 661.5 971.7 653.8 976 645C980.3 636.2 983.5 625.5 986 615C988.5 604.5 990 592.8 991 582C992 571.2 992.3 563.7 992 550C991.7 536.3 990.8 516.7 989 500C987.2 483.3 984.2 466.7 981 450C977.8 433.3 974 416.7 970 400C966 383.3 961.7 366.7 957 350C952.3 333.3 947.2 316.7 942 300C936.8 283.3 931.7 266.7 926 250C920.3 233.3 914.2 216.7 908 200C901.8 183.3 896.7 166.5 889 150C881.3 133.5 868.8 112 862 101C855.2 90 853 91.2 848 84C843 76.8 840.8 66 832 58C823.2 50 808.7 42.8 795 36C781.3 29.2 762 21.3 750 17C738 12.7 733.3 11.3 723 10C712.7 8.7 698.8 7.7 688 9C677.2 10.3 666.3 15 658 18C649.7 21 651 25.3 638 27C625 28.7 603 27.8 580 28C557 28.2 526.7 28 500 28Z\" vector-effect=\"non-scaling-stroke\"/></svg>",
    nintendo: () => "<svg viewBox=\"-12 -12 1024 726\" class=\"ctl ctl-nintendo\"><path class=\"corpo\" d=\"M500 20C466.7 20 428 21.2 400 21C372 20.8 346.3 20.8 332 19C317.7 17.2 321 12 314 10C307 8 300.7 7 290 7C279.3 7 265 7.8 250 10C235 12.2 216.7 14.7 200 20C183.3 25.3 162.5 34.2 150 42C137.5 49.8 133.2 57.3 125 67C116.8 76.7 107.7 90.2 101 100C94.3 109.8 88.8 117.7 85 126C81.2 134.3 80.5 141.8 78 150C75.5 158.2 72.3 166.7 70 175C67.7 183.3 66.2 191.7 64 200C61.8 208.3 59.2 216.7 57 225C54.8 233.3 53.8 237.5 51 250C48.2 262.5 43.3 283.3 40 300C36.7 316.7 33.8 333.3 31 350C28.2 366.7 25.5 383.3 23 400C20.5 416.7 18 433.3 16 450C14 466.7 12.3 483.3 11 500C9.7 516.7 8.7 537.5 8 550C7.3 562.5 7 566.7 7 575C7 583.3 7.3 591.7 8 600C8.7 608.3 9 616.7 11 625C13 633.3 15.5 641.7 20 650C24.5 658.3 31.3 668.3 38 675C44.7 681.7 51.3 686.3 60 690C68.7 693.7 80 696.3 90 697C100 697.7 111.5 696.3 120 694C128.5 691.7 134.3 688.3 141 683C147.7 677.7 153.8 670.5 160 662C166.2 653.5 172 642.3 178 632C184 621.7 189.8 611.7 196 600C202.2 588.3 208.8 573.7 215 562C221.2 550.3 227 538.8 233 530C239 521.2 244.5 514.5 251 509C257.5 503.5 263.8 499.5 272 497C280.2 494.5 275.3 494.7 300 494C324.7 493.3 386.7 493.2 420 493C453.3 492.8 473.3 493 500 493C526.7 493 546.7 492.8 580 493C613.3 493.2 675.3 493.3 700 494C724.7 494.7 719.8 494.5 728 497C736.2 499.5 742.5 503.5 749 509C755.5 514.5 761 521.2 767 530C773 538.8 778.8 550.3 785 562C791.2 573.7 797.8 588.3 804 600C810.2 611.7 816 621.7 822 632C828 642.3 833.8 653.5 840 662C846.2 670.5 852.3 677.7 859 683C865.7 688.3 871.5 691.7 880 694C888.5 696.3 900 697.7 910 697C920 696.3 931.3 693.7 940 690C948.7 686.3 955.3 681.7 962 675C968.7 668.3 975.5 658.3 980 650C984.5 641.7 987 633.3 989 625C991 616.7 991.3 608.3 992 600C992.7 591.7 993 583.3 993 575C993 566.7 992.7 562.5 992 550C991.3 537.5 990.3 516.7 989 500C987.7 483.3 986 466.7 984 450C982 433.3 979.5 416.7 977 400C974.5 383.3 971.8 366.7 969 350C966.2 333.3 963.3 316.7 960 300C956.7 283.3 951.8 262.5 949 250C946.2 237.5 945.2 233.3 943 225C940.8 216.7 938.2 208.3 936 200C933.8 191.7 932.3 183.3 930 175C927.7 166.7 924.5 158.2 922 150C919.5 141.8 918.8 134.3 915 126C911.2 117.7 905.7 109.8 899 100C892.3 90.2 883.2 76.7 875 67C866.8 57.3 862.5 49.8 850 42C837.5 34.2 816.7 25.3 800 20C783.3 14.7 765 12.2 750 10C735 7.8 720.7 7 710 7C699.3 7 693 8 686 10C679 12 682.3 17.2 668 19C653.7 20.8 628 20.8 600 21C572 21.2 533.3 20 500 20Z\"/><path class=\"l\" d=\"M86 112C93.3 106.7 111 89.7 130 80C149 70.3 171.7 60 200 54C228.3 48 266.7 46.3 300 44C333.3 41.7 366.7 40.8 400 40C433.3 39.2 466.7 39 500 39C533.3 39 566.7 39.2 600 40C633.3 40.8 666.7 41.7 700 44C733.3 46.3 771.7 48 800 54C828.3 60 851 70.3 870 80C889 89.7 906.7 106.7 914 112\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M100 99C103.3 95.2 106.7 86.5 120 76C133.3 65.5 156.7 46.2 180 36C203.3 25.8 239 19 260 15C281 11 296.3 11.3 306 12C315.7 12.7 316 17.8 318 19\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M900 99C896.7 95.2 893.3 86.5 880 76C866.7 65.5 843.3 46.2 820 36C796.7 25.8 761 19 740 15C719 11 703.7 11.3 694 12C684.3 12.7 684 17.8 682 19\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M52 228C60 239.5 83.7 273.7 100 297C116.3 320.3 133.3 345.5 150 368C166.7 390.5 182.5 410.8 200 432C217.5 453.2 245.8 484.5 255 495\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M948 228C940 239.5 916.3 273.7 900 297C883.7 320.3 866.7 345.5 850 368C833.3 390.5 817.5 410.8 800 432C782.5 453.2 754.2 484.5 745 495\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"222\" cy=\"212\" r=\"93\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"222\" cy=\"212\" r=\"82\" vector-effect=\"non-scaling-stroke\"/><circle class=\"c\" cx=\"222\" cy=\"212\" r=\"55\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"222\" cy=\"212\" r=\"40\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"630\" cy=\"348\" r=\"93\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"630\" cy=\"348\" r=\"82\" vector-effect=\"non-scaling-stroke\"/><circle class=\"c\" cx=\"630\" cy=\"348\" r=\"55\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"630\" cy=\"348\" r=\"40\" vector-effect=\"non-scaling-stroke\"/><path class=\"l\" d=\"M335 280H355Q363 280 363 288V330H405Q413 330 413 338V358Q413 366 405 366H363V408Q363 416 355 416H335Q327 416 327 408V366H285Q277 366 277 358V338Q277 330 285 330H327V288Q327 280 335 280Z\" vector-effect=\"non-scaling-stroke\"/><path class=\"d\" d=\"M339 305H351L345 294Z M339 391H351L345 402Z M302 342V354L291 348Z M388 342V354L399 348Z\"/><circle class=\"l\" cx=\"763\" cy=\"143\" r=\"34\" vector-effect=\"non-scaling-stroke\"/><text class=\"lt fina\" x=\"763\" y=\"156\">X</text><circle class=\"l\" cx=\"685\" cy=\"211\" r=\"34\" vector-effect=\"non-scaling-stroke\"/><text class=\"lt fina\" x=\"685\" y=\"224\">Y</text><circle class=\"l\" cx=\"840\" cy=\"211\" r=\"34\" vector-effect=\"non-scaling-stroke\"/><text class=\"lt fina\" x=\"840\" y=\"224\">A</text><circle class=\"l\" cx=\"763\" cy=\"276\" r=\"34\" vector-effect=\"non-scaling-stroke\"/><text class=\"lt fina\" x=\"763\" y=\"289\">B</text><path class=\"logo\" transform=\"translate(461 54) scale(3.2)\" d=\"M14.176 24h3.674c3.376 0 6.15-2.774 6.15-6.15V6.15C24 2.775 21.226 0 17.85 0H14.1c-.074 0-.15.074-.15.15v23.7c-.001.076.075.15.226.15zm4.574-13.199c1.351 0 2.399 1.125 2.399 2.398 0 1.352-1.125 2.4-2.399 2.4-1.35 0-2.4-1.049-2.4-2.4-.075-1.349 1.05-2.398 2.4-2.398zM11.4 0H6.15C2.775 0 0 2.775 0 6.15v11.7C0 21.226 2.775 24 6.15 24h5.25c.074 0 .15-.074.15-.149V.15c.001-.076-.075-.15-.15-.15zM9.676 22.051H6.15c-2.326 0-4.201-1.875-4.201-4.201V6.15c0-2.326 1.875-4.201 4.201-4.201H9.6l.076 20.102zM3.75 7.199c0 1.275.975 2.25 2.25 2.25s2.25-.975 2.25-2.25c0-1.273-.975-2.25-2.25-2.25s-2.25.977-2.25 2.25z\"/><circle class=\"l\" cx=\"377\" cy=\"133\" r=\"20\" vector-effect=\"non-scaling-stroke\"/><path class=\"c\" d=\"M366 133H388\" stroke-linecap=\"round\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"623\" cy=\"133\" r=\"20\" vector-effect=\"non-scaling-stroke\"/><path class=\"c\" d=\"M612 133H634M623 122V144\" stroke-linecap=\"round\" vector-effect=\"non-scaling-stroke\"/><rect class=\"l\" x=\"410\" y=\"193\" width=\"36\" height=\"36\" rx=\"6\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"428\" cy=\"211\" r=\"12\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"568\" cy=\"211\" r=\"27\" vector-effect=\"non-scaling-stroke\"/><circle class=\"l\" cx=\"568\" cy=\"211\" r=\"19\" vector-effect=\"non-scaling-stroke\"/><path class=\"d\" d=\"M558 212L568 203L578 212V221H572V215H564V221H558Z\"/><rect class=\"luz l1\" x=\"448\" y=\"470\" width=\"22\" height=\"7\" rx=\"3.5\"/><rect class=\"luz l2\" x=\"474\" y=\"470\" width=\"22\" height=\"7\" rx=\"3.5\"/><rect class=\"luz l3\" x=\"504\" y=\"470\" width=\"22\" height=\"7\" rx=\"3.5\"/><rect class=\"luz l4\" x=\"530\" y=\"470\" width=\"22\" height=\"7\" rx=\"3.5\"/><path class=\"c\" d=\"M500 20C466.7 20 428 21.2 400 21C372 20.8 346.3 20.8 332 19C317.7 17.2 321 12 314 10C307 8 300.7 7 290 7C279.3 7 265 7.8 250 10C235 12.2 216.7 14.7 200 20C183.3 25.3 162.5 34.2 150 42C137.5 49.8 133.2 57.3 125 67C116.8 76.7 107.7 90.2 101 100C94.3 109.8 88.8 117.7 85 126C81.2 134.3 80.5 141.8 78 150C75.5 158.2 72.3 166.7 70 175C67.7 183.3 66.2 191.7 64 200C61.8 208.3 59.2 216.7 57 225C54.8 233.3 53.8 237.5 51 250C48.2 262.5 43.3 283.3 40 300C36.7 316.7 33.8 333.3 31 350C28.2 366.7 25.5 383.3 23 400C20.5 416.7 18 433.3 16 450C14 466.7 12.3 483.3 11 500C9.7 516.7 8.7 537.5 8 550C7.3 562.5 7 566.7 7 575C7 583.3 7.3 591.7 8 600C8.7 608.3 9 616.7 11 625C13 633.3 15.5 641.7 20 650C24.5 658.3 31.3 668.3 38 675C44.7 681.7 51.3 686.3 60 690C68.7 693.7 80 696.3 90 697C100 697.7 111.5 696.3 120 694C128.5 691.7 134.3 688.3 141 683C147.7 677.7 153.8 670.5 160 662C166.2 653.5 172 642.3 178 632C184 621.7 189.8 611.7 196 600C202.2 588.3 208.8 573.7 215 562C221.2 550.3 227 538.8 233 530C239 521.2 244.5 514.5 251 509C257.5 503.5 263.8 499.5 272 497C280.2 494.5 275.3 494.7 300 494C324.7 493.3 386.7 493.2 420 493C453.3 492.8 473.3 493 500 493C526.7 493 546.7 492.8 580 493C613.3 493.2 675.3 493.3 700 494C724.7 494.7 719.8 494.5 728 497C736.2 499.5 742.5 503.5 749 509C755.5 514.5 761 521.2 767 530C773 538.8 778.8 550.3 785 562C791.2 573.7 797.8 588.3 804 600C810.2 611.7 816 621.7 822 632C828 642.3 833.8 653.5 840 662C846.2 670.5 852.3 677.7 859 683C865.7 688.3 871.5 691.7 880 694C888.5 696.3 900 697.7 910 697C920 696.3 931.3 693.7 940 690C948.7 686.3 955.3 681.7 962 675C968.7 668.3 975.5 658.3 980 650C984.5 641.7 987 633.3 989 625C991 616.7 991.3 608.3 992 600C992.7 591.7 993 583.3 993 575C993 566.7 992.7 562.5 992 550C991.3 537.5 990.3 516.7 989 500C987.7 483.3 986 466.7 984 450C982 433.3 979.5 416.7 977 400C974.5 383.3 971.8 366.7 969 350C966.2 333.3 963.3 316.7 960 300C956.7 283.3 951.8 262.5 949 250C946.2 237.5 945.2 233.3 943 225C940.8 216.7 938.2 208.3 936 200C933.8 191.7 932.3 183.3 930 175C927.7 166.7 924.5 158.2 922 150C919.5 141.8 918.8 134.3 915 126C911.2 117.7 905.7 109.8 899 100C892.3 90.2 883.2 76.7 875 67C866.8 57.3 862.5 49.8 850 42C837.5 34.2 816.7 25.3 800 20C783.3 14.7 765 12.2 750 10C735 7.8 720.7 7 710 7C699.3 7 693 8 686 10C679 12 682.3 17.2 668 19C653.7 20.8 628 20.8 600 21C572 21.2 533.3 20 500 20Z\" vector-effect=\"non-scaling-stroke\"/></svg>",
  };
  const desenho = (t) => (ARTE[t] || ARTE.xbox)();
  // logo da marca ao lado do nome, nítido em qualquer tamanho (Simple Icons, CC0; as marcas são dos seus donos)
  const MARCA = {
    ps: "M8.984 2.596v17.547l3.915 1.261V6.688c0-.69.304-1.151.794-.991.636.18.76.814.76 1.505v5.875c2.441 1.193 4.362-.002 4.362-3.152 0-3.237-1.126-4.675-4.438-5.827-1.307-.448-3.728-1.186-5.39-1.502zm4.656 16.241l6.296-2.275c.715-.258.826-.625.246-.818-.586-.192-1.637-.139-2.357.123l-4.205 1.5V14.98l.24-.085s1.201-.42 2.913-.615c1.696-.18 3.785.03 5.437.661 1.848.601 2.04 1.472 1.576 2.072-.465.6-1.622 1.036-1.622 1.036l-8.544 3.107V18.86zM1.807 18.6c-1.9-.545-2.214-1.668-1.352-2.32.801-.586 2.16-1.052 2.16-1.052l5.615-2.013v2.313L4.205 17c-.705.271-.825.632-.239.826.586.195 1.637.15 2.343-.12L8.247 17v2.074c-.12.03-.256.044-.39.073-1.939.331-3.996.196-6.038-.479z",
    xbox: "M4.102 21.033C6.211 22.881 8.977 24 12 24c3.026 0 5.789-1.119 7.902-2.967 1.877-1.912-4.316-8.709-7.902-11.417-3.582 2.708-9.779 9.505-7.898 11.417zm11.16-14.406c2.5 2.961 7.484 10.313 6.076 12.912C23.002 17.48 24 14.861 24 12.004c0-3.34-1.365-6.362-3.57-8.536 0 0-.027-.022-.082-.042-.063-.022-.152-.045-.281-.045-.592 0-1.985.434-4.805 3.246zM3.654 3.426c-.057.02-.082.041-.086.042C1.365 5.642 0 8.664 0 12.004c0 2.854.998 5.473 2.661 7.533-1.401-2.605 3.579-9.951 6.08-12.91-2.82-2.813-4.216-3.245-4.806-3.245-.131 0-.223.021-.281.046v-.002zM12 3.551S9.055 1.828 6.755 1.746c-.903-.033-1.454.295-1.521.339C7.379.646 9.659 0 11.984 0H12c2.334 0 4.605.646 6.766 2.085-.068-.046-.615-.372-1.52-.339C14.946 1.828 12 3.545 12 3.545v.006z",
    nintendo: "M14.176 24h3.674c3.376 0 6.15-2.774 6.15-6.15V6.15C24 2.775 21.226 0 17.85 0H14.1c-.074 0-.15.074-.15.15v23.7c-.001.076.075.15.226.15zm4.574-13.199c1.351 0 2.399 1.125 2.399 2.398 0 1.352-1.125 2.4-2.399 2.4-1.35 0-2.4-1.049-2.4-2.4-.075-1.349 1.05-2.398 2.4-2.398zM11.4 0H6.15C2.775 0 0 2.775 0 6.15v11.7C0 21.226 2.775 24 6.15 24h5.25c.074 0 .15-.074.15-.149V.15c.001-.076-.075-.15-.15-.15zM9.676 22.051H6.15c-2.326 0-4.201-1.875-4.201-4.201V6.15c0-2.326 1.875-4.201 4.201-4.201H9.6l.076 20.102zM3.75 7.199c0 1.275.975 2.25 2.25 2.25s2.25-.975 2.25-2.25c0-1.273-.975-2.25-2.25-2.25s-2.25.977-2.25 2.25z",
  };
  const marca = (t, generico) => (generico || !MARCA[t] ? "" : `<svg class="ga-marca" viewBox="0 0 24 24" aria-hidden="true"><path d="${MARCA[t]}"/></svg>`);
  const nomeDe = (t, generico) => (generico ? "Controle" : "Controle de " + NOME[t]);
  let avisoT = [], tipoRail = null;
  // ícone na barra lateral enquanto tiver controle ligado
  function iconeRail(t, titulo) {
    const rail = document.getElementById("gp-rail"); if (!rail) return;
    if (!t) { rail.classList.add("hidden"); rail.classList.remove("espera", "entra"); tipoRail = null; return; }
    if (tipoRail !== t) { rail.innerHTML = desenho(t); tipoRail = t; }
    if (titulo) rail.title = titulo;
    rail.classList.remove("hidden");
  }
  // mudo: com jogo ou vídeo em tela cheia na frente (ou o Overbox minimizado) só troca o ícone, sem faixa e sem som
  function avisoConexao(t, ok, generico, mudo) {
    // durante a abertura do Overbox, espera ela acabar
    if (typeof Abertura !== "undefined" && Abertura.ativa) { document.addEventListener("abertura-fim", () => avisoConexao(t, ok, generico, mudo), { once: true }); return; }
    const rail = document.getElementById("gp-rail"), av = document.getElementById("gp-aviso"); if (!rail || !av) return;
    const nome = nomeDe(t, generico);
    if (mudo) { if (ok) { iconeRail(t, nome + " conectado"); rail.classList.remove("espera"); } else iconeRail(null); return; }
    avisoT.forEach(clearTimeout); avisoT = [];
    if (ok) { iconeRail(t, nome + " conectado"); rail.classList.remove("entra"); rail.classList.add("espera"); }
    else iconeRail(null);
    av.className = "gp-aviso" + (ok ? "" : " desc");
    av.innerHTML = `<div class="ga-ico">${desenho(t)}</div><div class="ga-tx"><b>${marca(t, generico)}${ok ? esc(nome) : "Controle desconectado"}</b><span>${ok ? "Conectando..." : "Conecte de novo quando quiser jogar."}</span></div>`;
    // a faixa sai da barra lateral na altura do ícone
    const r = rail.getBoundingClientRect(), h = av.offsetHeight || 88;
    av.style.top = Math.max(12, Math.min(innerHeight - h - 12, (r.height ? r.top + r.height / 2 : innerHeight - 160) - h / 2)) + "px";
    void av.offsetWidth; av.classList.add("vai");
    const som = (n) => { if (typeof Sons !== "undefined") Sons.tocar(n); };
    if (ok) {
      avisoT.push(setTimeout(() => som("conectar"), 1180));   // o "tum" do som cai junto com a luz acendendo de vez
      avisoT.push(setTimeout(() => { av.classList.add("ok"); const s = av.querySelector(".ga-tx span"); if (s) s.textContent = "Conectado"; }, 1450));
    } else som("desconectar");
    avisoT.push(setTimeout(() => {
      av.classList.remove("vai"); av.classList.add("sai");
      if (ok) { rail.classList.remove("espera"); void rail.offsetWidth; rail.classList.add("entra"); }   // recolhe pro ícone da barra lateral
    }, ok ? (typeof TV !== "undefined" && !TV.aberto ? 6000 : 4000) : 2800));
  }
  // ---------- quais controles estão ligados ----------
  // O programa manda a lista ("controles") sempre que ela muda, até com o Overbox atrás de outra janela; o navegador avisa
  // os que ele mesmo enxerga. Junta os dois por tipo: avisa quando chega um tipo novo e quando não sobra nenhum.
  let idsPrograma = [], tiposAntes = [];
  const algumGamepad = () => [...(navigator.getGamepads ? navigator.getGamepads() : [])].some(Boolean);
  // do navegador, só os que o programa não lê (ele já cuida do XInput, do Xbox e dos controles da Sony; o navegador pode
  // continuar mostrando um DualSense já desligado, porque o Windows deixa ele "presente")
  const idsNavegador = () => [...(navigator.getGamepads ? navigator.getGamepads() : [])]
    .filter((g) => g && g.connected && !/054c|dualsense|dualshock|xinput|xbox|045e/i.test(g.id)).map((g) => g.id);
  function presenca(quieto) {
    const ids = idsPrograma.concat(idsNavegador());
    const tipos = [...new Set(ids.map(detectar))];
    const novos = tipos.filter((t) => !tiposAntes.includes(t)), antes = tiposAntes;
    tiposAntes = tipos;
    const mudo = !!quieto || document.hidden;
    if (novos.length) {
      const t = novos[novos.length - 1], id = ids.find((x) => detectar(x) === t) || "";
      avisoConexao(t, true, t === "xbox" && !/xbox|xinput|045e/i.test(id), mudo);
    } else if (antes.length && !tipos.length) {
      avisoConexao(antes[0], false, false, mudo);
      if (usando) trocarModo(false);
    } else if (tipos.length && !tipos.includes(tipoRail)) iconeRail(tipos[0], nomeDe(tipos[0]) + " conectado");
  }
  function recebeuControles(m) { idsPrograma = Array.isArray(m.ids) ? m.ids.filter(Boolean) : []; presenca(m.quieto); }
  addEventListener("gamepadconnected", (e) => { trocarModo(true, detectar(e.gamepad.id)); presenca(false); });
  addEventListener("gamepaddisconnected", () => { if (!algumGamepad() && !nativo) trocarModo(false); presenca(false); });
  addEventListener("mousemove", (e) => { if (usando && (Math.abs(e.movementX) + Math.abs(e.movementY) > 3)) trocarModo(false); });
  addEventListener("keydown", (e) => {
    if (usando) trocarModo(false);
    if (e.key !== "Tab") return;
    const l = candidatos(); if (!l.length) return;
    const a = l.indexOf(document.activeElement);
    if (e.shiftKey && a <= 0) { e.preventDefault(); l[l.length - 1].focus(); }
    else if (!e.shiftKey && (a === -1 ? false : a === l.length - 1)) { e.preventDefault(); l[0].focus(); }
  }, true);

  // ---------- o que dá pra focar na tela ----------
  const SEL = 'button:not([disabled]), a[href], input:not([type=hidden]), select, [tabindex]:not([tabindex="-1"])';
  const visivel = (el) => {
    if (!el.getClientRects().length || el.closest(".hidden")) return false;
    const r = el.getBoundingClientRect();
    if (r.width <= 2 || r.height <= 2 || getComputedStyle(el).visibility === "hidden") return false;
    if (el.closest(".view, .tt-corpo, #o-l, .o-corpo")) return true;   // tela que rola: vale mesmo fora da parte visível
    return r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth;
  };
  function aberto() {   // janela por cima (confirmação, configurações, menu): o controle fica preso nela
    return [...document.querySelectorAll(".modal:not(.hidden), #menu-pop:not(.hidden), #login:not(.hidden), #tt-boas:not(.hidden), #tt-tour:not(.hidden), #tt-ajuda:not(.hidden), #pausa:not(.hidden)")].pop() || null;
  }
  function candidatos(dentro) {
    const raiz = aberto() || dentro || document;
    return [...raiz.querySelectorAll(SEL)].filter(visivel);
  }
  const centro = (r) => [r.left + r.width / 2, r.top + r.height / 2];
  function vizinho(origem, dir, lista) {
    const r = origem.getBoundingClientRect(), [ox, oy] = centro(r);
    let melhor = null, nota = Infinity;
    for (const el of lista) {
      if (el === origem) continue;
      const s = el.getBoundingClientRect(), [x, y] = centro(s);
      let p, q;   // p: distância na direção, q: desvio pro lado
      if (dir === "dir") { if (s.left < r.right - 6 && x <= ox + 4) continue; p = x - ox; q = Math.abs(y - oy); }
      else if (dir === "esq") { if (s.right > r.left + 6 && x >= ox - 4) continue; p = ox - x; q = Math.abs(y - oy); }
      else if (dir === "baixo") { if (s.top < r.bottom - 6 && y <= oy + 4) continue; p = y - oy; q = Math.abs(x - ox); }
      else { if (s.bottom > r.top + 6 && y >= oy - 4) continue; p = oy - y; q = Math.abs(x - ox); }
      if (p <= 0) continue;
      const n = p + q * 2.2;
      if (n < nota) { nota = n; melhor = el; }
    }
    return melhor;
  }
  // guarda "quem" estava focado pra achar de novo quando a tela é redesenhada (a biblioteca redesenha durante downloads)
  const ATR = ["data-view", "data-id", "data-a", "data-f", "data-rf", "data-rconfig", "data-rapagar", "data-rcancelar", "data-rjogar", "data-v", "data-parte"];
  function descrever(el) {
    if (el.id) return "#" + CSS.escape(el.id);
    let s = el.tagName.toLowerCase() + ATR.filter((a) => el.hasAttribute(a)).map((a) => `[${a}="${CSS.escape(el.getAttribute(a))}"]`).join("");
    const op = el.closest("[data-op]"); if (op) s = `[data-op="${CSS.escape(op.dataset.op)}"] ` + s;
    return s;
  }
  function focar(el, mudo) {   // mudo: foco que volta sozinho (fechar janela, voltar pra barra), sem o som de andar
    if (!el) return false;
    if (!mudo && el !== document.activeElement && typeof som === "function") som("mover");
    el.focus({ preventScroll: true });
    // botões do jogo em destaque: sobe a tela inteira (senão o destaque fica cortado pela metade)
    const v = el.closest("#feature") && document.querySelector("#v-biblioteca");
    if (v) v.scrollTo({ top: 0, behavior: "smooth" });
    else if (document.documentElement.classList.contains("modo-fileira") && el.closest("#grid") && typeof alinharFileira === "function") alinharFileira(el, true);
    else el.scrollIntoView({ block: "nearest", inline: "nearest", behavior: "smooth" });
    chave = descrever(el);
    return true;
  }
  const focado = () => { const a = document.activeElement; return a && a !== document.body && visivel(a) ? a : null; };
  const naRetro = () => S.view === "retro" && typeof Retro !== "undefined";
  const noRetroFoco = (el) => el && el.closest("#v-retro");

  function andar(dir) {
    const m = aberto(), atual = focado();
    if (m && (!atual || !m.contains(atual))) return focar(candidatos()[0]);
    if (m && m.id === "pausa" && (dir === "esq" || dir === "dir") && typeof Pausa !== "undefined" && Pausa.lado && Pausa.lado(dir)) return;
    const kRetro = { cima: "ArrowUp", baixo: "ArrowDown", esq: "ArrowLeft", dir: "ArrowRight" }[dir];
    // busca da retrô na escolha de consoles: pra baixo sai dela e volta pro carrossel
    if (!m && naRetro() && atual && atual.classList.contains("rt-busca-in") && Retro.R.tela === "consoles" && dir === "baixo") { atual.blur(); chave = null; return; }
    // aba retrô sem nada focado: a roda/carrossel da retrô cuida; o que ela não usa vira navegação normal
    if (!m && naRetro() && !noRetroFoco(atual) && !(atual && atual.id === "busca")) {
      if (Retro.tecla(kRetro)) return;
      const o = document.querySelector("#v-retro .lg.sel, #v-retro .rt-pn.meio");
      if (o) return focar(vizinho(o, dir, candidatos()));
    }
    if (!atual) {   // nada focado: começa pelo primeiro botão da tela aberta
      const v = document.querySelector(".view:not(.hidden)");
      return focar(candidatos(v)[0] || candidatos()[0]);
    }
    // fileira da biblioteca: da capa pra cima vai direto pro botão principal do jogo; do destaque pra baixo volta pra capa escolhida
    if (!m && document.documentElement.classList.contains("modo-fileira")) {
      if (dir === "cima" && atual.closest("#grid")) { const b = document.querySelector("#feature .parte, #acoes button"); if (b) return focar(b); }
      if (dir === "baixo" && atual.closest("#feature")) { const c = document.querySelector("#grid .card.sel") || document.querySelector("#grid .card"); if (c) return focar(c); }
      if (atual.closest("#grid") && atual.classList.contains("card")) {
        if (dir === "esq" || dir === "dir") {
          const cards = [...document.querySelectorAll("#grid .card")], i = cards.indexOf(atual);
          const n = cards[i + (dir === "dir" ? 1 : -1)]; if (n) return focar(n);
          return;
        }
        if (dir === "baixo") { const d = document.querySelector("#dock:not(.hidden) button"); if (d && visivel(d)) return focar(d); return; }
      }
      // da barra de download pra cima e da barra dos filtros pra baixo: a capa escolhida (não uma capa qualquer)
      if (dir === "cima" && atual.closest("#dock")) { const c = document.querySelector("#grid .card.sel"); if (c) return focar(c); }
      if (dir === "baixo" && atual.closest(".shelf-head")) { const c = document.querySelector("#grid .card.sel") || document.querySelector("#grid .card"); if (c) return focar(c); }
    }
    // painel da retrô: indo pra esquerda sem mais botões, volta pra roda de jogos
    if (naRetro() && !m && atual.closest(".rt-pj") && dir === "esq") {
      const ali = vizinho(atual, dir, candidatos(document.querySelector(".rt-pj")));
      if (!ali) { atual.blur(); chave = null; return; }
    }
    const tela = !m && atual.closest(".view");
    const prox = (tela && vizinho(atual, dir, candidatos(tela))) || vizinho(atual, dir, candidatos());
    if (prox) return focar(prox);
    // chegou na ponta: rola a tela se der
    const v = atual.closest(".view");
    if (v && (dir === "baixo" || dir === "cima")) v.scrollBy({ top: dir === "baixo" ? 260 : -260, behavior: "smooth" });
  }
  function confirmar() {
    const atual = focado(), m = aberto();
    if (!m && naRetro() && !noRetroFoco(atual)) { Retro.tecla("Enter"); return; }
    if (!atual) { andar("baixo"); return; }
    if (atual.tagName === "INPUT" || atual.tagName === "SELECT") { atual.focus(); return; }
    // fileira da biblioteca: com o jogo instalado, A já joga; senão vai pro botão principal do jogo (app.js abrirDaFileira)
    if (document.documentElement.classList.contains("modo-fileira") && atual.classList.contains("card") && atual.closest("#grid") && typeof abrirDaFileira === "function") {
      S.sel = atual.dataset.id; abrirDaFileira();
      const f = focado(); if (f && f !== atual) chave = descrever(f);
      return;
    }
    const card = atual.classList.contains("card");
    atual.click();
    // escolheu um jogo na biblioteca: já leva pro botão principal dele (Jogar/Instalar)
    // (sem rolar de novo: o clique na capa já sobe a tela até o topo, pro jogo aparecer inteiro)
    if (card) setTimeout(() => {
      const b = document.querySelector("#acoes button"); if (!b) return;
      b.focus({ preventScroll: true }); chave = descrever(b);
      const v = document.querySelector("#v-biblioteca"); if (v) v.scrollTo({ top: 0, behavior: "smooth" });
    }, 80);
  }
  function voltar() {
    const m = aberto();
    if (m && m.id === "login") { const a = focado(); if (a) a.blur(); return; }
    if (m) {
      if (m.id === "menu-pop") { som("voltar"); m.classList.add("hidden"); if (chave) { const a = document.querySelector('#acoes [data-a="menu"]'); if (a) focar(a, true); } return; }
      const nao = m.querySelector("#m-nao, #o-nao, [data-fechar]");
      if (nao) nao.click(); else { som("voltar"); m.classList.add("hidden"); }   // (o clique no "não" já toca o voltar)
      setTimeout(() => { const el = chave && document.querySelector(chave); if (el && visivel(el)) focar(el, true); }, 60);
      return;
    }
    const atual = focado();
    if (atual && atual.id === "busca") { atual.blur(); chave = null; som("voltar"); return; }
    if (naRetro()) {
      if (noRetroFoco(atual)) { atual.blur(); chave = null; som("voltar"); return; }
      if (Retro.tecla("Escape")) return;
    }
    if (typeof Retro !== "undefined" && Retro.fecharFicha()) return;
    // no meio de uma tela: volta pra barra da esquerda, na aba atual
    const nav = document.querySelector(".rail .nav.on");
    if (nav && atual !== nav) { som("voltar"); focar(nav, true); }
  }
  function trocarAba(d) {
    const navs = [...document.querySelectorAll(".rail .nav")];
    const i = navs.findIndex((n) => n.classList.contains("on"));
    const n = navs[(i + d + navs.length) % navs.length];
    if (n) { n.click(); document.activeElement && document.activeElement.blur(); chave = null; }
  }
  function atalho(botao) {   // X/Y: atalhos do jogo escolhido na retrô; na Biblioteca o Y/△ favorita o jogo
    if (!aberto() && !naRetro() && botao === "y" && S.view === "biblioteca" && typeof favoritar === "function") {
      const c = focado() && focado().closest("#grid .card"); favoritar(c ? c.dataset.id : S.sel); return;
    }
    if (aberto() || !naRetro()) return;
    const sel = botao === "x" ? "#v-retro [data-rconfig]" : "#v-retro [data-rapagar], #v-retro [data-rcancelar]";
    const b = document.querySelector(sel); if (b && visivel(b)) b.click();
  }

  // ---------- leitura do controle ----------
  const antes = {}; let repete = 0, ultimo = "", captura = null;
  // controle lido direto pelo programa (DualSense por Bluetooth, Xbox pelo XInput): vira um "gamepad" a mais
  let nativo = null;
  function recebeuNativo(m) {
    if (!m.id) { nativo = null; return; }   // (também chega quando o Overbox sai da frente: aqui é só o estado dos botões)
    const pressed = new Set(m.b || []);
    nativo = { id: m.id, connected: true, axes: [m.x || 0, m.y || 0], buttons: Array.from({ length: 17 }, (_, k) => ({ pressed: pressed.has(k) })) };
  }
  // Todo controle que o navegador vê vale (Xbox, PlayStation, genérico), junto com o que o programa lê: o programa sozinho
  // não dá conta de todos (o DualShock 4 por Bluetooth, por exemplo). Só não vale o controle "preso": um da Sony que parou
  // de mandar sinal (desligado, o DualSense continua "presente" no Windows e o navegador fica com o último estado dele, o que
  // empurrava o foco sozinho; ligado, ele manda sinal o tempo todo) ou qualquer um parado há mais de 2 s com botão ou
  // direção "apertados"
  const tsNav = {};
  const daSony = (id) => /054c|dualsense|dualshock/i.test(id);
  function preso(g) {
    const u = tsNav[g.index];
    if (!u || u.ts !== g.timestamp) { tsNav[g.index] = { ts: g.timestamp, quando: Date.now() }; return false; }
    const parado = Date.now() - u.quando;
    if (daSony(g.id) && parado > 600) return true;
    return parado > 2000 && (g.buttons.some((b) => b.pressed) || g.axes.some((a) => Math.abs(a) > 0.5));
  }
  // e só vale depois de ser visto uma vez em repouso (nada apertado, analógico no meio): controle que já chega "apertado"
  // (mapeado errado ou travado) nunca mexe no Overbox
  const repouso = {};
  function valeNav(g) {
    if (!g || !g.connected || preso(g)) return false;
    const k = g.index + "|" + g.id;
    if (!repouso[k]) {
      if (g.buttons.some((b) => b.pressed) || Math.abs(g.axes[0] || 0) > 0.3 || Math.abs(g.axes[1] || 0) > 0.3) return false;
      repouso[k] = true;
    }
    return true;
  }
  setInterval(() => {
    const lista = [...(navigator.getGamepads ? navigator.getGamepads() : [])].filter(valeNav);
    if (nativo) lista.push(nativo);
    if (!lista.length) return;
    // junta todos: botão apertado em qualquer um vale, analógico do que estiver mais inclinado
    const ativo = lista.find((g) => g.buttons.some((b) => b.pressed) || g.axes.some((a) => Math.abs(a) > 0.5)) || lista[0];
    const gp = { id: ativo.id, buttons: [], axes: [0, 0] };
    for (const g of lista) {
      g.buttons.forEach((b, k) => { gp.buttons[k] = { pressed: !!(b.pressed || (gp.buttons[k] && gp.buttons[k].pressed)) }; });
      for (const k of [0, 1]) if (Math.abs(g.axes[k] || 0) > Math.abs(gp.axes[k])) gp.axes[k] = g.axes[k];
    }
    // ao voltar do jogo, não "aperta" o que estava segurado. O controle lido pelo programa já só chega com a janela na frente.
    if (!document.hasFocus() && !nativo) { for (const k in antes) antes[k] = true; return; }
    const t = detectar(gp.id);
    const b = (i) => !!(gp.buttons[i] && gp.buttons[i].pressed);
    const ok = t === "nintendo" ? 1 : 0, vt = t === "nintendo" ? 0 : 1;
    const x = gp.axes[0] || 0, y = gp.axes[1] || 0;
    const dir = b(12) || y < -0.6 ? "cima" : b(13) || y > 0.6 ? "baixo" : b(14) || x < -0.6 ? "esq" : b(15) || x > 0.6 ? "dir" : "";
    const algum = dir || gp.buttons.some((bt) => bt.pressed);
    if (algum && (!usando || t !== tipo)) trocarModo(true, t);
    // escutando um botão (trocar botões no menu de pausa): o próximo botão apertado vai pra quem pediu, sem navegar
    if (captura) {
      let k = -1;
      gp.buttons.forEach((bt, i) => { if (bt.pressed && !antes[i] && i < 12 && k < 0) k = i; antes[i] = !!bt.pressed; });
      ultimo = dir; repete = Date.now() + 380;
      if (k >= 0) { const f = captura; captura = null; f(k, t); }
      return;
    }
    // abertura na tela: qualquer botão só pula ela (e o que estava apertado não "aperta" nada depois)
    if (typeof Abertura !== "undefined" && Abertura.ativa) {
      const novo = gp.buttons.some((bt, k) => bt.pressed && !antes[k]) || (dir && dir !== ultimo);
      gp.buttons.forEach((bt, k) => { antes[k] = !!bt.pressed; }); ultimo = dir; repete = Date.now() + 380;
      if (novo) Abertura.pular();
      return;
    }
    if (typeof Entrada !== "undefined" && Entrada.ativa) {
      const sai = gp.buttons.some((bt, k) => k === vt && bt.pressed && !antes[k]);
      gp.buttons.forEach((bt, k) => { antes[k] = !!bt.pressed; }); ultimo = dir; repete = Date.now() + 380;
      if (sai) Entrada.fechar();
      return;
    }
    const agora = Date.now();
    if (dir && (dir !== ultimo || agora > repete)) { andar(dir); repete = agora + (dir !== ultimo ? 380 : 110); }
    ultimo = dir;
    const apertou = (i) => { const r = b(i) && !antes[i]; antes[i] = b(i); return r; };
    if (apertou(ok)) confirmar();
    if (apertou(vt)) voltar();
    if (apertou(t === "nintendo" ? 3 : 2)) atalho("x");
    if (apertou(t === "nintendo" ? 2 : 3)) atalho("y");
    if (apertou(4)) trocarAba(-1);
    if (apertou(5)) trocarAba(1);
    // abriu uma janela por cima: já foca a primeira opção dela
    const m = aberto();
    if (usando && m && !(focado() && m.contains(focado()))) { const c = candidatos()[0]; if (c) c.focus({ preventScroll: true }); }
    // tela redesenhada e o foco sumiu: devolve pro mesmo botão
    if (usando && chave && !focado() && !(naRetro() && !aberto())) { const el = document.querySelector(chave); if (el && visivel(el)) el.focus({ preventScroll: true }); }
  }, 50);

  // dicas na tela trocam sozinhas quando muda entre teclado e controle
  document.addEventListener("controle", () => {
    document.querySelectorAll("[data-dica]").forEach((el) => { const n = document.createElement("i"); n.innerHTML = dica(el.dataset.dica); const novo = n.firstChild; if (novo) el.replaceWith(novo); else el.textContent = ""; });
    document.querySelectorAll("[data-so-controle]").forEach((el) => el.classList.toggle("hidden", !usando));
  });
  // barrinha de dicas do controle nas telas fora da retrô (a retrô tem a dela)
  let dicasAntes = null;
  setInterval(() => {
    const r = document.getElementById("gp-dicas"); if (!r) return;
    const h = dicasGerais(); if (h !== dicasAntes) { r.innerHTML = h; r.classList.toggle("hidden", !h); dicasAntes = h; }
  }, 250);
  function dicasGerais() {
    if (!usando || S.view === "retro") return "";
    return `<span>${dica("ok")}Selecionar</span><span>${dica("voltar")}Voltar</span>${S.view === "biblioteca" ? `<span>${dica("y")}Favoritar</span>` : ""}<span>${dica("lb")}${dica("rb")}Trocar aba</span>`;
  }
  return { capturar: (f) => { captura = f; }, cancelarCaptura: () => { captura = null; }, desenho, recebeuNativo, recebeuControles, dica, get usando() { return usando; }, get tipo() { return tipo; }, sairTxt: () => usando ? ROT[tipo].sair : "Start + Select" };
})();
