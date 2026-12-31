"""Draws the tile icons as a small font: icons.py <out.nftr>. Letters a-j, 20x20, four shades."""
import math,struct,sys
from PIL import Image,ImageDraw
S=20; N=20*S
def star(d):
    p=[]
    for i in range(10):
        a=-math.pi/2+i*math.pi/5; r=9.4 if i%2==0 else 4.6; p.append((10*S+math.cos(a)*r*S,10.6*S+math.sin(a)*r*S))
    d.polygon(p,fill=255); d.line(p+[p[0],p[1]],fill=255,width=S,joint='curve')
R=lambda d,x0,y0,x1,y1,r,f=255:d.rounded_rectangle((x0*S,y0*S,x1*S-1,y1*S-1),r*S,fill=f)
C=lambda d,x,y,r,f=255:d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S-1,(y+r)*S-1),fill=f)
P=lambda d,p,f=255:d.polygon([(x*S,y*S) for x,y in p],fill=f)
def ds(d):
    R(d,3,1,17,9.6,2); R(d,3,10.4,17,19,2); R(d,6,3,14,8,.6,0); R(d,7,12,13,17,.6,0); C(d,4.9,14.6,.9,0); C(d,15.1,14.6,.9,0)
def gba(d):
    R(d,1,4,19,16,4.5); R(d,6,6,14,13,.8,0); C(d,3.6,9.5,1.1,0); C(d,16.4,9.5,1.1,0)
def hack(d):  # magic wand
    d.line((3*S,17*S,11.5*S,8.5*S),fill=255,width=int(3.4*S)); C(d,3,17,1.7); 
    for x,y,r in((14,6,5.2),(5,5,3),(16,15,3)):
        P(d,[(x,y-r),(x+r*.26,y-r*.26),(x+r,y),(x+r*.26,y+r*.26),(x,y+r),(x-r*.26,y+r*.26),(x-r,y),(x-r*.26,y-r*.26)])
def other(d):  # gamepad
    R(d,1,5,19,15.5,5); C(d,4.4,13.8,3.2); C(d,15.6,13.8,3.2); R(d,4,9,8.6,10.6,.2,0); R(d,5.5,7.5,7.1,12.1,.2,0); C(d,13,11,1,0); C(d,15.4,8.8,1,0)
def tools(d):
    for x,y in((2,2),(11,2),(2,11)): R(d,x,y,x+7,y+7,2)
    R(d,13.5,11,15.5,18,1); R(d,11,13.5,18,15.5,1)
def play(d):
    C(d,10,10,9); P(d,[(7.8,5.8),(7.8,14.2),(14.6,10)],0)
def wifi(d):
    for r in(12.5,8.2): d.arc(((10-r)*S,(16-r)*S,(10+r)*S,(16+r)*S),-133,-47,fill=255,width=int(2.3*S))
    C(d,10,15.2,2.2)
def check(d):
    d.line([(4*S,10.5*S),(8.4*S,14.8*S),(16*S,5.8*S)],fill=255,width=int(2.8*S),joint='curve'); C(d,4,10.5,1.4); C(d,16,5.8,1.4)
ICONS=[star,ds,gba,hack,other,tools,play,wifi,check]
def cells():
    for f in ICONS:
        im=Image.new('L',(N,N)); f(ImageDraw.Draw(im)); px=list(im.resize((20,20),Image.BOX).getdata())
        yield [0 if v<38 else 1 if v<105 else 2 if v<172 else 3 for v in px]
if __name__=='__main__':
    c=list(cells()); n=len(c); ts=100; g=b''
    for px in c:
        t=bytearray(ts)
        for k,v in enumerate(px): t[k//4]|=v<<((3-k%4)*2)
        g+=bytes(t)
    plgc=b'PLGC'+struct.pack('<IBBHBBBB',16+len(g),20,20,ts,18,20,2,0)+g
    w=bytes([0,20,22])*n; w+=b'\0'*(-len(w)%4); hdwc=b'HDWC'+struct.pack('<IHHI',16+len(w),0,n-1,0)+w
    pamc=b'PAMC'+struct.pack('<IHHIIHH',24,97,96+n,0,0,0,0)
    a=0x10+0x1c; b=a+len(plgc); e=b+len(hdwc); size=e+len(pamc)
    fnif=b'FNIF'+struct.pack('<IBBHBBBBIII',0x1c,0,20,0,0,20,22,1,a+8,b+8,e+8)
    open(sys.argv[1],'wb').write(b'RTFN'+struct.pack('<HHIHH',0xfeff,0x100,size,0x10,4)+fnif+plgc+hdwc+pamc)
    from nftr import Nftr
    f=Nftr(sys.argv[1]); assert f.n==n and f.get(98)[0]==(0,20,22)
