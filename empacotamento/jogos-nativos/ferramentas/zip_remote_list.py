# Lists a remote zip's entries using HTTP Range requests only (central directory), no full download.
import sys, io, zipfile, urllib.request
class RF(io.RawIOBase):
    def __init__(s, url):
        r = urllib.request.urlopen(urllib.request.Request(url, method='HEAD', headers={'User-Agent':'Mozilla/5.0'}))
        s.url = r.geturl(); s.size = int(r.headers['Content-Length']); s.pos = 0; s.cache = {}
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.pos
    def seek(s, off, wh=0):
        s.pos = off if wh == 0 else s.pos + off if wh == 1 else s.size + off
        return s.pos
    def read(s, n=-1):
        if n < 0: n = s.size - s.pos
        if n == 0 or s.pos >= s.size: return b''
        end = min(s.size, s.pos + n) - 1
        req = urllib.request.Request(s.url, headers={'User-Agent':'Mozilla/5.0', 'Range': f'bytes={s.pos}-{end}'})
        d = urllib.request.urlopen(req).read()
        s.pos += len(d); return d
f = RF(sys.argv[1])
print('size', f.size)
z = zipfile.ZipFile(f)
for i in z.infolist():
    print(f'{i.file_size:>12}  {i.filename}')
