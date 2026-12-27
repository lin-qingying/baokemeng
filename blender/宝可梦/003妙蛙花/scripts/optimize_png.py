"""Re-deflate each PNG stream losslessly, retaining all other chunks and their color information."""
from pathlib import Path
import struct,zlib
D=Path(__file__).resolve().parents[1]
def chunk(k,v):return struct.pack('>I',len(v))+k+v+struct.pack('>I',zlib.crc32(k+v)&0xffffffff)
def optimize(p):
 raw=p.read_bytes()
 if raw[:8]!=b'\x89PNG\r\n\x1a\n':return
 chunks=[];off=8;ids=[]
 while off<len(raw):
  k=struct.unpack_from('>I',raw,off)[0];typ=raw[off+4:off+8];data=raw[off+8:off+8+k];chunks.append((typ,data));off+=12+k
  if typ==b'IDAT':ids.append(data)
 stream=zlib.decompress(b''.join(ids));encoded=zlib.compress(stream,9);assert zlib.decompress(encoded)==stream
 out=[raw[:8]];seen=False
 for typ,data in chunks:
  if typ!=b'IDAT':out.append(chunk(typ,data))
  elif not seen:out.append(chunk(typ,encoded));seen=True
 xx=b''.join(out)
 if len(xx)<len(raw):p.write_bytes(xx);return len(raw)-len(xx)
 return 0
if __name__=='__main__':print('lossless PNG bytes saved:',sum(optimize(p) for p in (D/'renders').glob('*.png')))
