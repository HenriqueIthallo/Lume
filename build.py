"""Rebuild from a reviewed source folder. Never includes directories or wildcards."""
import zipfile,hashlib,re
from pathlib import Path
root=Path(__file__).resolve().parent
release=(root/'releases.py').read_bytes()
names=re.search(br'^FILES="([^"]+)"',release,re.M)[1].decode().split()
assert len(names)==len(set(names)) and all('/' not in n and '\\' not in n and not n.startswith('.') for n in names)
assert all((root/n).is_file() and not (root/n).is_symlink() for n in names)
sources={n:(root/n).read_bytes() for n in names}
assert re.search(br"^VERSION='([^']+)'",release,re.M)[1]==sources['VERSION'].strip()
sources['releases.py']=re.sub(br"^STAMP='[^']+'",b"STAMP='REPLACE_AT_BUILD'",release,flags=re.M)
digest=hashlib.sha256()
for name,block in sources.items():
    digest.update(name.encode()+b'\0'+hashlib.sha256(block).digest())
sources['releases.py']=sources['releases.py'].replace(b"STAMP='REPLACE_AT_BUILD'",("STAMP='"+digest.hexdigest()+"'").encode(),1)
out=Path('Lume-3.zip')
if out.is_symlink(): raise ValueError('Destino inseguro.')
with zipfile.ZipFile(out,'w') as z:
    for name,raw in sources.items():
        meta=zipfile.ZipInfo(name,(2026,1,1,0,0,0))
        meta.external_attr=0o600<<16
        z.writestr(meta,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
print(out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
