import struct
class Nftr:
    def __init__(s,p):
        s.b=bytearray(open(p,'rb').read()); b=s.b
        s.g=0x10+struct.unpack_from('<I',b,0x14)[0]
        cs,s.w,s.h,s.ts=struct.unpack_from('<IBBH',b,s.g+4); s.tiles=s.g+0x10; s.n=(cs-16)//s.ts
        l=struct.unpack_from('<I',b,0x24)[0]; s.wid=l+8
        s.map={}; o=struct.unpack_from('<I',b,0x28)[0]
        while o and o<len(b):
            f,e,t,nx=struct.unpack_from('<HHII',b,o); q=o+12
            if t==0:
                t0=struct.unpack_from('<H',b,q)[0]
                for i in range(f,e+1): s.map[i]=t0+i-f
            elif t==1:
                for i in range(f,e+1):
                    v=struct.unpack_from('<H',b,q+2*(i-f))[0]
                    if v!=0xffff: s.map[i]=v
            else:
                k=struct.unpack_from('<H',b,q)[0]
                for i in range(k):
                    c,v=struct.unpack_from('<HH',b,q+2+4*i); s.map[c]=v
            o=nx
    def get(s,c):
        i=s.map[c]; t=s.b[s.tiles+i*s.ts:s.tiles+(i+1)*s.ts]
        rows=[[t[(y*s.w+x)//4]>>((3-(y*s.w+x)%4)*2)&3 for x in range(s.w)] for y in range(s.h)]
        return tuple(s.b[s.wid+3*i:s.wid+3*i+3]),rows
    def put(s,c,wid,rows):
        i=s.map[c]; t=bytearray(s.ts)
        for y in range(s.h):
            for x in range(s.w): k=y*s.w+x; t[k//4]|=rows[y][x]<<((3-k%4)*2)
        s.b[s.tiles+i*s.ts:s.tiles+(i+1)*s.ts]=t; s.b[s.wid+3*i:s.wid+3*i+3]=bytes(wid)
