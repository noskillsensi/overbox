# Monta o pacote do RetroArch que o Overbox baixa na primeira vez que alguem joga um retro:
# so o programa, os nucleos (cores) que o catalogo usa, as BIOS que eles pedem e a configuracao do Overbox.
# Saida: motores/retroarch (pasta) e motores/retroarch.zip
import json, os, re, shutil, sys, zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
GP = r'C:\Users\PC\Downloads\GPBOXPC\gpbox'
RA = os.path.join(GP, 'emulators', 'retroarch')
BIOS = os.path.join(GP, 'bios')
DEST = os.path.join(AQUI, 'motores', 'retroarch')

cat = json.load(open(os.path.join(AQUI, 'retro.json'), encoding='utf-8'))
cores = sorted({c['core'] for c in cat['consoles'] if c['motor'] == 'retroarch'})

PULA_RAIZ = {'logs', 'saves', 'states', 'screenshots', 'recordings', 'downloads', 'thumbnails', 'playlists', 'database', 'shaders',
             'overlays', 'assets', 'cheats', 'filters', 'cores', 'system', 'config'}
PULA_ARQ = re.compile(r'^content_.*\.lpl$|^retroarch\.default\.cfg$', re.I)
SISTEMA = ['scph5500.bin', 'scph5501.bin', 'scph5502.bin', 'scph1001.bin', 'bios_CD_U.bin', 'bios_CD_E.bin', 'bios_CD_J.bin',
           'panafz10.bin', 'panafz1.bin', 'goldstar.bin', 'syscard3.pce', '5200.rom', '7800 BIOS (U).rom', 'lynxboot.img',
           'gba_bios.bin', 'STBIOS.bin']
PASTAS_SISTEMA = {'dc': re.compile(r'vmu_save|vulkan_pipeline|\.cache$', re.I), 'neocd': re.compile(r'\.srm$', re.I),
                  'Machines': None, 'Databases': None}

if os.path.exists(DEST): shutil.rmtree(DEST, onerror=lambda f, p, e: (os.chmod(p, 0o666), f(p)))
os.makedirs(DEST)
for f in os.listdir(RA):
    a = os.path.join(RA, f)
    if os.path.isdir(a):
        if f not in PULA_RAIZ: shutil.copytree(a, os.path.join(DEST, f))
    elif not PULA_ARQ.match(f):
        shutil.copy2(a, DEST)
os.makedirs(os.path.join(DEST, 'cores'))
falta = []
for c in cores:
    a = os.path.join(RA, 'cores', c + '_libretro.dll')
    if os.path.exists(a): shutil.copy2(a, os.path.join(DEST, 'cores'))
    else: falta.append(c)
sis = os.path.join(DEST, 'system'); os.makedirs(sis)
for f in SISTEMA:
    if os.path.exists(os.path.join(BIOS, f)): shutil.copy2(os.path.join(BIOS, f), sis)
    else: falta.append(f)
shutil.copy2(os.path.join(BIOS, 'BIOS.col'), os.path.join(sis, 'colecovision.rom'))
shutil.copy2(os.path.join(BIOS, 'coleco.rom'), os.path.join(sis, 'coleco.rom'))
for p, fora in PASTAS_SISTEMA.items():
    shutil.copytree(os.path.join(BIOS, p), os.path.join(sis, p), ignore=(lambda d, fs, fora=fora: [x for x in fs if fora and fora.search(x)]))

# PS2: o nucleo pcsx2 procura a bios em system\pcsx2ios (uso a americana)
os.makedirs(os.path.join(sis, 'pcsx2', 'bios'), exist_ok=True)
for f in ('SCPH-70012_BIOS_V12_USA_200.bin', 'SCPH-70012_BIOS_V12_USA_200.mec', 'SCPH-70012_BIOS_V12_USA_200.nvm'):
    shutil.copyfile(os.path.join(BIOS, f), os.path.join(sis, 'pcsx2', 'bios', f))

# filtro "TV antiga": crt-easymode em glsl (driver gl, consoles 2D) e slang (glcore, consoles 3D com aceleracao)
SH = os.path.join(RA, 'shaders')
for sub, ext in (('shaders_glsl', 'glsl'), ('shaders_slang', 'slang')):
    os.makedirs(os.path.join(DEST, 'shaders', sub, 'shaders'), exist_ok=True)
    shutil.copyfile(os.path.join(SH, sub, 'crt', 'crt-easymode.%sp' % ext), os.path.join(DEST, 'shaders', sub, 'crt-easymode.%sp' % ext))
    shutil.copyfile(os.path.join(SH, sub, 'crt', 'shaders', 'crt-easymode.%s' % ext), os.path.join(DEST, 'shaders', sub, 'shaders', 'crt-easymode.%s' % ext))

# PS2 em 16:9: patches de widescreen (cheats_ws, pelo CRC do jogo) e o modo widescreen ligado nas opcoes do nucleo.
# Versoes traduzidas mudam o CRC: o patch do original vai com o CRC delas (codigo nos mesmos enderecos, conferido)
import zipfile as _z
RES = os.path.join(GP, 'emulators', 'pcsx2', 'resources')
_z.ZipFile(os.path.join(RES, 'cheats_ws.zip')).extractall(os.path.join(sis, 'pcsx2', 'cheats_ws'))
for orig, trad in (('D6385328', '97464644'), ('2F123FD8', '0B82BFF7')):   # God of War dublado, God of War II legendado
    shutil.copyfile(os.path.join(sis, 'pcsx2', 'cheats_ws', orig + '.pnach'), os.path.join(sis, 'pcsx2', 'cheats_ws', trad + '.pnach'))

# na pasta dc do GPBOX o naomi.zip e o awbios.zip estao quebrados (12 bytes): os bons ficam na raiz da bios
for f in ('naomi.zip', 'awbios.zip', 'naomi2.zip'):
    d = os.path.join(sis, 'dc', f)
    if os.path.exists(d): os.chmod(d, 0o666); os.remove(d)
    shutil.copyfile(os.path.join(BIOS, f), d)

# configuracao: a do GPBOX com o que o Overbox precisa por cima (as pastas de saves e da bios vem na hora de abrir, em overbox.cfg)
cfg = open(os.path.join(RA, 'retroarch.cfg'), encoding='utf-8', errors='replace').read()
TROCA = {
    # controle: SDL2 reconhece Xbox, PlayStation e generico e mapeia sozinho (autoconfig); sem botao fixo do GPBOX
    'input_joypad_driver': 'sdl2', 'input_autodetect_enable': 'true', 'input_analog_deadzone': '0.150000',
    'input_enable_hotkey_btn': 'nul', 'input_enable_hotkey_axis': 'nul', 'input_max_users': '4',
    'menu_driver': 'rgui',                      # menu simples: dispensa a pasta assets (140 MB)
    'video_driver': 'gl',                       # o que mais roda em placa de video antiga
    'video_fullscreen': 'true', 'video_windowed_fullscreen': 'true',
    'input_quit_gamepad_combo': '4',            # Start + Select fecha o jogo
    'input_menu_toggle_gamepad_combo': '2',     # L3 + R3 abre o menu
    'quit_press_twice': 'false', 'input_exit_emulator': 'escape', 'input_menu_toggle': 'f1',
    'pause_nonactive': 'false', 'config_save_on_exit': 'false', 'video_aspect_ratio_auto': 'true', 'aspect_ratio_index': '22',
    'menu_show_core_updater': 'false', 'menu_show_online_updater': 'false', 'check_firmware_before_loading': 'false',
    'history_list_enable': 'false', 'input_overlay_enable': 'false', 'video_shader_enable': 'false', 'savestate_auto_save': 'false', 'savestate_auto_load': 'false',
    'libretro_directory': ':\\cores', 'libretro_info_path': ':\\info', 'joypad_autoconfig_dir': ':\\autoconfig',
    'overlay_directory': '', 'log_verbosity': 'false', 'video_font_enable': 'true', 'menu_enable_widgets': 'true',
}
for k, v in TROCA.items():
    linha = '%s = "%s"' % (k, v)
    cfg, n = re.subn(r'^%s = .*$' % re.escape(k), lambda m: linha, cfg, flags=re.M)
    if not n: cfg += '\n' + linha
# botoes/eixos de controle fixos (feitos pro controle do GPBOX) e atalhos no controle: tudo fora; o teclado fica
cfg = re.sub(r'^(input_[a-z0-9_]+_(?:btn|axis)) = .*$', lambda m: '%s = "nul"' % m.group(1), cfg, flags=re.M)
cfg = re.sub(r'^(input_(?:quit|menu_toggle)_gamepad_combo) = .*$', lambda m: m.group(0), cfg, flags=re.M)
open(os.path.join(DEST, 'retroarch.cfg'), 'w', encoding='utf-8').write(cfg)
op = os.path.join(DEST, 'retroarch-core-options.cfg')
o = open(op, encoding='utf-8', errors='replace').read()
for k, v in (('pcsx2_aspect_ratio', '1'), ('pcsx2_enable_widescreen_patches', 'enabled')):
    o, n = re.subn(r'^%s = .*$' % k, '%s = "%s"' % (k, v), o, flags=re.M)
    if not n: o += '\n%s = "%s"' % (k, v)
open(op, 'w', encoding='utf-8').write(o)

for lixo in ('info/core_info.cache',):
    if os.path.exists(os.path.join(DEST, lixo)): os.remove(os.path.join(DEST, lixo))

# nucleos grandes (MAME tem 330 MB) viram pacotes a parte: so baixam quando alguem abre um jogo daquele console
import hashlib
def zipar(zp, arquivos, base):
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for a in arquivos: z.write(a, os.path.relpath(a, base))
    h = hashlib.sha256(open(zp, 'rb').read()).hexdigest()
    return {'arquivo': os.path.basename(zp), 'bytes': os.path.getsize(zp), 'sha256': h}
saida = {}
grandes = [c for c in cores if os.path.getsize(os.path.join(DEST, 'cores', c + '_libretro.dll')) > 20 * 2**20]
tudo = [os.path.join(r, f) for r, _, fs in os.walk(DEST) for f in fs]
grandes_arq = {os.path.join(DEST, 'cores', c + '_libretro.dll') for c in grandes}
saida['retroarch'] = zipar(os.path.join(AQUI, 'motores', 'retroarch.zip'), [a for a in tudo if a not in grandes_arq], DEST)
for c in grandes:
    saida['nucleo_' + c] = zipar(os.path.join(AQUI, 'motores', 'nucleo_%s.zip' % c), [os.path.join(DEST, 'cores', c + '_libretro.dll')], DEST)
json.dump(saida, open(os.path.join(AQUI, 'motores', 'motores.json'), 'w'), indent=1)
print('cores:', len(cores), '| faltando:', falta)
for k, v in saida.items(): print('  %-22s %6.0f MB' % (k, v['bytes'] / 2**20))
