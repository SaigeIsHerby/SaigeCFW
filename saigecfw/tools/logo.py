"""The SaigeCFW emblem: a white S whose top end is a leaf, on a rounded gradient tile."""
import math
from PIL import Image, ImageDraw, ImageFilter
def bez(a,b,c,d,n=60):
    return [tuple((1-t)**3*a[i]+3*(1-t)**2*t*b[i]+3*(1-t)*t*t*c[i]+t**3*d[i] for i in range(2)) for t in (k/n for k in range(n+1))]
def mix(a,b,t): return tuple(round(x+(y-x)*t) for x,y in zip(a,b))
def emblem(size, c1, c2, leaf=(120,240,170), ink=(255,255,255), ss=8, tile=True, bold=1.0, leafscale=1.0):
    """RGBA, size x size with soft edges. c1 top left, c2 bottom right"""
    N=size*ss; k=N/100
    im=Image.new('RGBA',(N,N),(0,0,0,0))
    if tile:
        small=Image.new('RGB',(64,64)); small.putdata([mix(c1,c2,min(1,max(0,(x*.45+y*.85)/82))) for y in range(64) for x in range(64)])
        g=small.resize((N,N),Image.BICUBIC).convert('RGBA'); m=Image.new('L',(N,N),0)
        ImageDraw.Draw(m).rounded_rectangle((0,0,N-1,N-1),24*k,fill=255); im.paste(g,(0,0),m)
    base=im; im=Image.new('RGBA',(N,N),(0,0,0,0)); d=ImageDraw.Draw(im); w=7.6*bold
    s=bez((58,28),(44,20),(26,27),(28,41))+bez((28,41),(30,54),(70,48),(71,63))+bez((71,63),(72,79),(44,84),(29,72))
    for x,y in s: d.ellipse([(x-w)*k,(y-w)*k,(x+w)*k,(y+w)*k],fill=ink+(255,))
    # leaf growing out of the top end of the S
    a=(55,33); L=36*leafscale; ang=math.radians(-34); ux,uy=math.cos(ang),math.sin(ang); nx,ny=-uy,ux
    at=lambda t,o:(a[0]+ux*L*t+nx*o,a[1]+uy*L*t+ny*o)
    def lf(o,grow): 
        W=11*leafscale+grow; g=grow/L
        d=ImageDraw.Draw(im)
        p=bez(at(-g,0),at(.12,W*1.25),at(.72,W*1.25),at(1+g,0))+bez(at(1+g,0),at(.72,-W*1.25),at(.12,-W*1.25),at(-g,0)); d.polygon([(x*k,y*k) for x,y in p],fill=o)
    lf((0,0,0,0),4.2)   # a gap between the S and the leaf
    lf(leaf+(255,),0)
    return Image.alpha_composite(base,im)
def shrink(im,size): return im.convert('RGBa').resize((size,size),Image.LANCZOS if size<20 else Image.BOX).convert('RGBA')
if __name__=='__main__':
    sh=Image.new('RGB',(900,320),(14,16,28)); x=10
    for bold,ls in((1,1),(1.15,1.05),(.9,1.1)):
        e=emblem(256,(60,120,255),(80,40,220),bold=bold,leafscale=ls,ss=4); s=shrink(e,256); sh.paste(s,(x,20),s)
        s=shrink(emblem(32,(60,120,255),(80,40,220),bold=bold,leafscale=ls),32); sh.paste(s,(x,282),s); x+=290
    sh.save('/tmp/logo.png')
