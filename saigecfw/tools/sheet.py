from PIL import Image,ImageDraw,ImageFont
import io
from fontTools.ttLib import TTFont
def F(n,w=800):
    t=TTFont(f'nunito/nunito-latin-{w}-normal.woff2'); t.flavor=None; b=io.BytesIO(); t.save(b); b.seek(0); return ImageFont.truetype(b,n)
crop=lambda f:Image.open(f'/tmp/{f}.png').convert('RGB').crop((0,20,256,404))
def sheet(items,cols,out):
    rows=-(-len(items)//cols); im=Image.new('RGB',(20+cols*276,20+rows*430),(17,18,24)); d=ImageDraw.Draw(im)
    for i,(n,f) in enumerate(items):
        x,y=20+i%cols*276,14+i//cols*430; d.text((x+128,y),n,font=F(22),fill='white',anchor='ma'); im.paste(crop(f),(x,y+34))
    im.save(out,optimize=True)
P='/mnt/project-files/themes/'
sheet([(t+(' (today\'s look)' if t=='SaigeCFW' else ''),'F_'+t) for t in 'SaigeCFW Aurora Sage Sunset Sakura Daylight Carbon'.split()]+[('Press Y to choose','A_p')],4,P+'preview-themes.png')
sheet([('Your games','L_Sunset'),('SELECT menu','D_s'),('Settings (Daylight)','m2'),('Start screen','m1')],4,P+'preview-screens.png')
