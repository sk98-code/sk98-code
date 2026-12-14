import sys
from multiprocessing import Pool
from PIL import Image
import film
def one(i):
    sh=film.SHOTS[i]; n=int(round(sh["dur"]*film.FPS))
    im=film.render_frame(sh, int(n*0.55)); im.save(f"out/still_{i:02d}.png"); return i
if __name__=="__main__":
    with Pool(4) as p: p.map(one, range(len(film.SHOTS)))
    ims=[Image.open(f"out/still_{i:02d}.png").resize((270,480)) for i in range(len(film.SHOTS))]
    cs=Image.new("RGB",(270*6,480*2),"black")
    for i,im in enumerate(ims): cs.paste(im,((i%6)*270,(i//6)*480))
    cs.save("out/contact_sheet.png")
