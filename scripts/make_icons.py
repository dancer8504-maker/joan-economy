"""Generate deterministic opaque PNG icons with standard library only."""
import struct, zlib
from pathlib import Path
def chunk(t,d):
    return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xffffffff)
def icon(size):
    rows=[]
    for y in range(size):
        row=bytearray([0])
        for x in range(size):
            a,b=x/size,y/size
            c=(16,36,60)
            for left,top in ((.23,.58),(.43,.43),(.63,.27)):
                if left<=a<left+.13 and top<=b<.77: c=(90,190,215)
            row.extend(c)
        rows.append(row)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(rows)))+chunk(b"IEND",b"")
if __name__=="__main__":
    import sys
    folder=Path(sys.argv[1] if len(sys.argv)>1 else ".")
    folder.mkdir(parents=True,exist_ok=True)
    for size in (192,512):
        (folder/f"icon-{size}.png").write_bytes(icon(size))
