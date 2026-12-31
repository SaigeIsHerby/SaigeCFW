"""Puts a modern Latin/Greek/Cyrillic alphabet into the menu's two fonts; every other character stays.
mkfont.py <family folder> <weight small> <weight large> <in dir> <out dir>"""
import sys,os,io
from PIL import Image,ImageDraw,ImageFont
from fontTools.ttLib import TTFont
from nftr import Nftr
SS=16
class Face:
    def __init__(s,fam,weight,cap,xh,base,h,w,squeeze=1.0):
        s.fs=[]
        name=os.path.basename(fam)
        for sub in('latin','latin-ext','greek','cyrillic','cyrillic-ext','vietnamese'):
            p=f'{fam}/package/files/{name}-{sub}-{weight}-normal.woff2'
            if not os.path.exists(p): continue
            t=TTFont(p); t.flavor=None; b=io.BytesIO(); t.save(b); s.fs.append((set(t.getBestCmap()),b.getvalue()))
        t=TTFont(io.BytesIO(s.fs[0][1])); em=t['head'].unitsPerEm; o=t['OS/2']; s.capu=o.sCapHeight/em; s.xhu=o.sxHeight/em
        s.size=cap/s.capu; s.cap,s.xh,s.base,s.h,s.w,s.sq=cap,xh,base,h,w,squeeze
        s.fonts=[(c,ImageFont.truetype(io.BytesIO(b),round(s.size*SS),layout_engine=ImageFont.Layout.BASIC)) for c,b in s.fs]
    def glyph(s,ch,digitw=None):
        f=next((f for c,f in s.fonts if ord(ch) in c),None)
        if f is None: return None
        W,H=40*SS,40*SS; B=26*SS
        im=Image.new('L',(W,H)); ImageDraw.Draw(im).text((10*SS,B),ch,font=f,fill=255,anchor='ls')
        bb=im.getbbox(); adv=f.getlength(ch)/SS*s.sq
        # stretch so that small letters and capitals end on whole pixels
        realx=s.size*s.xhu
        out=Image.new('L',(W,s.h*SS))
        def band(y0,y1,Y0,Y1): # heights above baseline (px): source y0..y1 -> Y0..Y1
            if Y1<=Y0: return
            c=im.resize((W,round((Y1-Y0)*SS)),Image.BOX,box=(0,B-y1*SS,W,B-y0*SS)); out.paste(c,(0,round((s.base-Y1)*SS)))
        band(0,realx,0,s.xh); band(realx,s.cap,s.xh,s.cap); top=s.base-s.cap
        band(s.cap,s.cap+top,s.cap,s.cap+top); d=s.h-s.base; band(-d,0,-d,0)
        if not bb: return (0,0,max(1,round(adv))),[[0]*s.w for _ in range(s.h)]
        if s.sq!=1: out=out.resize((round(W*s.sq),out.height),Image.BOX)
        l=out.getbbox()
        if not l: return None
        l0=l[0]; width=(l[2]-l[0])/SS
        best=None
        for ph in range(0,SS,2):
            c=out.crop((l0-ph,0,l0-ph+s.w*SS,s.h*SS)).resize((s.w,s.h),Image.BOX); px=list(c.getdata())
            score=sum(v*v for v in px)
            if width+ph/SS>s.w: continue
            if best is None or score>best[0]*1.01: best=(score,ph,px)
        if best is None: c=out.crop((l0,0,l[2],s.h*SS)).resize((s.w,s.h),Image.BOX); best=(0,0,list(c.getdata())); width=s.w
        q=[0 if v<38 else 1 if v<105 else 2 if v<172 else 3 for v in best[2]]
        rows=[q[y*s.w:(y+1)*s.w] for y in range(s.h)]
        used=max((x for r in rows for x,v in enumerate(r) if v),default=0)+1
        solid=max((x for r in rows for x,v in enumerate(r) if v>1),default=0)+1
        lsb=l0/SS-10*s.sq; rsb=adv-lsb-width
        left=min(1,max(0,round(lsb-best[1]/SS+.2))); a=round(left+best[1]/SS+width+rsb-.1)
        a=max(a,left+solid)
        return (left,used,a),rows
KEEP=set()
def convert(fam,ws,wl,src,dst,sizes=((9,7,12,1.0),(11,8,14,1.0))):
    os.makedirs(dst,exist_ok=True)
    for name,wt,(cap,xh,base,sq) in(('small',ws,sizes[0]),('large',wl,sizes[1])):
        n=Nftr(f'{src}/{name}.nftr'); F=Face(fam,wt,cap,xh,base,n.h,n.w,sq); k=0
        dw=max(F.glyph(c)[0][2] for c in '0123456789')
        for c in sorted(n.map):
            if not(0x21<=c<0x530 or 0x1e00<=c<0x2027 or 0x2030<=c<0x2070) or 0x300<=c<0x370: continue
            g=F.glyph(chr(c))
            if g is None: continue
            w,r=g
            if 0x30<=c<=0x39: w=(w[0] if dw-w[2]<2 else w[0]+(dw-w[2])//2,w[1],dw)
            n.put(c,w,r); k+=1
        open(f'{dst}/{name}.nftr','wb').write(n.b); print(name,k)
def draw(n,im,x,y,s,pal,align='l'):
    s=[c if ord(c) in n.map else "?" for c in s]; W=sum(n.get(ord(c))[0][2] for c in s)
    if align=='c': x-=W//2
    if align=='r': x-=W
    p=im.load()
    for c in s:
        w,r=n.get(ord(c))
        for j,row in enumerate(r):
            for i,v in enumerate(row):
                if v and 0<=x+w[0]+i<im.width and 0<=y+j<im.height: p[x+w[0]+i,y+j]=pal[v]
        x+=w[2]
    return W
if __name__=='__main__': convert(sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4],sys.argv[5])
