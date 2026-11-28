# Overbox

App de Windows que funciona como uma central de jogos: o cliente escolhe o jogo, o Overbox baixa, instala e abre, no teclado ou no controle, com modo TV.

## Estrutura

| Pasta | O que tem |
|---|---|
| `overbox/app/` | O app em C# (.NET Framework 4, WinForms + WebView2). `Overbox.cs` é a janela, o catálogo e o download dos jogos do catálogo principal (pacotes em partes); `Retro.cs` é a aba Retrô (RetroArch); `Licenca.cs`, `Jogo.cs`, `Pausa.cs`, `Steam.cs`, `Controles.cs`, `TelaCheia.cs`. |
| `overbox/ui/` | A interface (HTML, CSS e JS) que roda dentro do WebView2. `retro.js` é a tela do Retrô. |
| `overbox/retro/` | Scripts que montam o catálogo do Retrô (`montar_catalogo.py`, `finalizar.py`), baixam capas e mídia, traduzem descrições e sobem tudo. `novos_archive.py` soma jogos vindos do archive.org. |
| `overbox/archive/` | `baixar_archive.py`: lista, filtra e baixa itens do archive.org em partes paralelas (resumível). |
| `overbox/backend/` | Tabelas e funções do Supabase (licenças, pedidos, pré-venda), a função que libera a licença quando o checkout avisa a compra, e o painel de admin. |
| `overbox/*.py` | Adicionar jogos ao catálogo, opções e controles por jogo, artes e publicação (`publicar_app.py`, `publicar_catalogo.py`, `publicar_novos.py`). |
| `empacotamento/jogos-nativos/` | Montagem dos pacotes dos jogos, envio pro armazenamento e conferência (`empacotar.py`, `subir_r2.py`, `ferramentas/`). |

## Compilar o app

```
cd overbox\app
build.bat
```
Usa o `csc.exe` que já vem no Windows. Precisa das DLLs do WebView2 em `overbox\app\bin\` e do núcleo do controle em `..\..\overpad\nucleo\` (fora deste repositório). Sai em `overbox\app\dist\`.

## Configuração que não está no repositório

- `.r2` (JSON com `conta`, `bucket`, `chave`, `segredo`): acesso ao armazenamento, lido pelos scripts de envio.
- Variáveis do Supabase e o token do webhook: configurados no próprio Supabase.

## Retrô: jogos do archive.org

Um jogo do catálogo do Retrô pode ter `"u"` (URL completa do arquivo) e `"z": true` (é um .zip a extrair; `"a"` diz o arquivo que abre). O app baixa em até 6 partes ao mesmo tempo e cai no download simples se o servidor não aceitar Range.
