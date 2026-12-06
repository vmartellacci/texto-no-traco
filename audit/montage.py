import sys,glob,os
from PIL import Image, ImageDraw
d,pref,out=sys.argv[1:4]; fs=sorted(glob.glob(f'{d}/{pref}-*.png')); per=int(sys.argv[4]) if len(sys.argv)>4 else 6
ims=[Image.open(f).convert('RGB') for f in fs]; w=300; h=int(w*844/390)
for k in range(0,len(ims),per):
    ch=ims[k:k+per]; sheet=Image.new('RGB',(w*len(ch),h+20),'white'); dr=ImageDraw.Draw(sheet)
    for i,im in enumerate(ch):
        sheet.paste(im.resize((w,int(im.height*w/im.width))).crop((0,0,w,h)),(i*w,20)); dr.text((i*w+4,4),os.path.basename(fs[k+i])[:44],fill='black')
    sheet.save(f'{out}-{k//per+1}.png')
