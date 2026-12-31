"""The 32x32 icon for Unlaunch and hiyaCFW, 15 colours: make_icon.py <out.png>. Then use set_banner_icon.py."""
import sys
from PIL import Image
from logo import emblem,shrink
s=shrink(emblem(32,(60,120,255),(80,40,220),bold=1.1,leafscale=1.1),32)
a=s.getchannel('A').point(lambda v:255 if v>=128 else 0)
q=Image.new('RGB',s.size,(70,80,238)); q.paste(s,(0,0),s); q=q.quantize(15,method=Image.MEDIANCUT,dither=Image.Dither.NONE).convert('RGB')
q=q.point(lambda v:(v*31+127)//255*255//31).convert('RGBA'); q.putalpha(a); q.save(sys.argv[1])
