# CRC de um jogo de PS2 do jeito do PCSX2 (XOR das palavras de 32 bits do executavel apontado no SYSTEM.CNF).
# E o nome do arquivo .pnach que o emulador procura em cheats_ws. Uso: python crc_ps2.py <iso ou bin>
import struct, sys

def setores(f, bin2352):
    tam, ini = (2352, 24) if bin2352 else (2048, 0)
    def ler(lba, n):
        out = b''
        for i in range(n):
            f.seek((lba + i) * tam + ini); out += f.read(2048)
        return out
    return ler

def achar(ler, dir_lba, dir_tam, nome):
    d = ler(dir_lba, (dir_tam + 2047) // 2048); i = 0
    while i < len(d):
        n = d[i]
        if n == 0: i = (i // 2048 + 1) * 2048; continue
        lba, tam = struct.unpack('<I', d[i + 2:i + 6])[0], struct.unpack('<I', d[i + 10:i + 14])[0]
        nm = d[i + 33:i + 33 + d[i + 32]].decode('latin1').split(';')[0]
        if nm.upper() == nome.upper(): return lba, tam
        i += n
    return None

def crc(caminho):
    f = open(caminho, 'rb'); bin2352 = caminho.lower().endswith('.bin')
    ler = setores(f, bin2352)
    pvd = ler(16, 1); root = pvd[156:190]
    rl, rt = struct.unpack('<I', root[2:6])[0], struct.unpack('<I', root[10:14])[0]
    lba, tam = achar(ler, rl, rt, 'SYSTEM.CNF')
    cnf = ler(lba, (tam + 2047) // 2048)[:tam].decode('latin1')
    elf = cnf.split('cdrom0:\\')[1].split(';')[0].strip()
    lba, tam = achar(ler, rl, rt, elf)
    dados = ler(lba, (tam + 2047) // 2048)[:tam]
    c = 0
    for (w,) in struct.iter_unpack('<I', dados[:len(dados) // 4 * 4]): c ^= w
    return elf, '%08X' % c

if __name__ == '__main__':
    for a in sys.argv[1:]: print(crc(a), a)
