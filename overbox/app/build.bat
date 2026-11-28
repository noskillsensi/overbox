@echo off
rem Compila o Overbox com o compilador de C# que ja vem no Windows. Saida na pasta dist (exe + dlls do WebView2 + ui).
rem O nucleo do DualSense (controle de Xbox virtual nos jogos que pedem) vem do OverPad: ..\..\overpad\nucleo
cd /d "%~dp0"
if not exist dist mkdir dist
copy /y bin\*.dll dist\ >nul
copy /y pasta.ico dist\ >nul
set N=..\..\overpad\nucleo
"%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /win32icon:overbox.ico /out:dist\Overbox.exe /reference:bin\Microsoft.Web.WebView2.Core.dll /reference:bin\Microsoft.Web.WebView2.WinForms.dll /reference:System.Windows.Forms.dll /reference:System.Drawing.dll /reference:System.Web.Extensions.dll /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll /reference:System.Net.Http.dll Overbox.cs Retro.cs Licenca.cs Steam.cs Controles.cs WebViewProprio.cs Jogo.cs Pausa.cs TelaCheia.cs PastaIcone.cs ControleXbox.cs %N%\Hid.cs %N%\DualSense.cs %N%\Gatilhos.cs %N%\ViGEm.cs %N%\Perfil.cs %N%\Tradutor.cs
if errorlevel 1 exit /b 1
robocopy ..\ui dist\ui /mir /xd capas /xf previa.html /njh /njs /nfl /ndl >nul
exit /b 0
