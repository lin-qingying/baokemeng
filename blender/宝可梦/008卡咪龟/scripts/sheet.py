from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import math,sys
D=Path(__file__).resolve().parent.parent;R=D/'renders'
def panel(canvas,file,box):
 im=Image.open(file).convert('RGBA');bg=Image.new('RGBA',im.size,(239,241,244,255));bg.alpha_composite(im);bg=bg.convert('RGB');bg.thumbnail((box[2],box[3]),Image.Resampling.LANCZOS);canvas.paste(bg,(int(box[0]+(box[2]-bg.width)/2),int(box[1]+(box[3]-bg.height)/2)))
def sheet(out,files,size=280,n=3):
 m=Image.new('RGB',(n*size,math.ceil(len(files)/n)*size),'#eff1f4')
 for i,x in enumerate(files):panel(m,x,((i%n)*size,(i//n)*size,size,size))
 m.save(out)
if __name__=='__main__':
 if len(sys.argv)>1:sheet(D/'work'/'inspect.jpg',[D/'references'/x for x in ['home.png','scale2.png','pro-back.png']]+[R/('008-卡咪龟-裸彩'+x+'.png') for x in ['斜前','侧面','背面']]);sys.exit()
 for key in ['裸彩','灰模']:
  sheet(R/('008-卡咪龟-'+key+'四视图.png'),[R/('008-卡咪龟-'+key+x+'.png') for x in ['斜前','正面','侧面','背面']],520,2)
  sheet(R/('008-卡咪龟-'+key+'局部.png'),[R/('008-卡咪龟-'+key+x+'.png') for x in ['颜面耳鳍','前掌与蹼趾','卷尾与背壳']],490,3)
