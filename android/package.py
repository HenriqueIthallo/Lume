"""Digest an aligned unsigned APK or insert a detached APK v2 signature."""
import struct, hashlib, base64, sys, zipfile
from pathlib import Path
def u32(n):return struct.pack('<I',n)
def parts(raw):
    pos=raw.rfind(b'PK\x05\x06',-65557)
    assert pos>=0 and pos+22+int.from_bytes(raw[pos+20:pos+22],'little')==len(raw)
    size,offset=struct.unpack_from('<II',raw,pos+12)
    assert offset+size==pos and raw[offset:offset+4]==b'PK\x01\x02' and raw[offset-16:offset]!=b'APK Sig Block 42'
    return raw[:offset],raw[offset:pos],raw[pos:]
def digest(raw):
    blocks=[]
    for area in parts(raw):
        for n in range(0,len(area),1048576):
            chunk=area[n:n+1048576]
            blocks.append(hashlib.sha256(b'\xa5'+u32(len(chunk))+chunk).digest())
    return hashlib.sha256(b'\x5a'+u32(len(blocks))+b''.join(blocks)).digest()
def assemble(raw,block):
    body,cd,end=parts(raw)
    assert block[-16:]==b'APK Sig Block 42' and digest(raw) in block
    return body+block+cd+end[:16]+u32(len(body)+len(block))+end[20:]
if __name__=='__main__':
    src=Path(sys.argv[1])
    raw=src.read_bytes()
    with zipfile.ZipFile(src) as apk:
        assert apk.testzip() is None
        assert apk.read('assets/Lume-3.zip')==Path('Lume-3.zip').read_bytes()
        assert any(n.startswith('lib/arm64-v8a/libpython') for n in apk.namelist())
    print('LUME_V2='+digest(raw).hex(),flush=True)
    if len(sys.argv)>2:
        block=base64.b64decode(Path(sys.argv[2]).read_text())
        Path('Lume.apk').write_bytes(assemble(raw,block))
