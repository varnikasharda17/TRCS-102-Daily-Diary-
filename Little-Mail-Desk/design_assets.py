"""Generate the raster app icon and coordinated stationery tiles."""
from pathlib import Path
from math import cos, sin, tau

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
SCALE = 3


def wallpaper(name, ink):
    canvas = Image.new("RGBA", (540 * SCALE, 420 * SCALE))
    pen = ImageDraw.Draw(canvas)

    def chain(points, width=1):
        pen.line([(round(x * SCALE), round(y * SCALE)) for x, y in points], fill=ink, width=width * SCALE, joint="curve")

    def rectangle(x, y, w, h, radius):
        pen.rounded_rectangle(tuple(round(n * SCALE) for n in (x, y, x+w, y+h)), radius * SCALE,
                              outline=ink, width=SCALE)

    for x, y in ((33, 55), (276, 173), (451, 329)):
        rectangle(x, y, 32, 22, 4)
        chain([(x+2, y+3), (x+16, y+14), (x+30, y+3)])
    for x, y in ((178, 64), (376, 105), (101, 315)):
        chain([(x, y+13), (x+35, y), (x+24, y+29), (x+17, y+16), (x, y+13)])
        chain([(x+17, y+16), (x+35, y)])
    for x, y in ((470, 38), (221, 326), (73, 188)):
        rectangle(x, y, 24, 30, 3)
        rectangle(x+4, y+4, 16, 22, 2)
        points = [(x+12+5*cos(i*tau/5),y+14+5*sin(i*tau/5)) for i in (0,2,4,1,3,0)]
        chain(points)
    try:
        font = ImageFont.truetype("georgiai.ttf", 19*SCALE)
    except OSError:
        font = ImageFont.load_default(size=16*SCALE)
    for value, x, y in (("@",123,119),("a",326,43),("M",468,195),("e",34,349),("@",341,304),("s",207,226)):
        pen.text((x*SCALE,y*SCALE), value, font=font, fill=ink)
    for x,y in ((22,138),(158,205),(260,114),(398,255),(494,270),(122,384),(303,382),(407,379),(509,111)):
        for offset in (0,5,10):
            pen.ellipse(((x+offset)*SCALE,y*SCALE,(x+offset+1.5)*SCALE,(y+1.5)*SCALE), fill=ink)
    for x, y in ((81, 106), (246, 272), (425, 57), (511, 365)):
        chain([(x-5, y), (x+5, y)])
        chain([(x, y-5), (x, y+5)])
    for x, y in ((143, 261), (399, 183)):
        rectangle(x, y, 21, 26, 3)
        for offset in (7, 12, 17):
            chain([(x+5, y+offset), (x+15, y+offset)])
    canvas.resize((540,420),Image.Resampling.LANCZOS).save(ROOT / f"wallpaper-{name}.png")


def favicon():
    icon = Image.new("RGBA",(192,192))
    pen = ImageDraw.Draw(icon)
    pen.rounded_rectangle((0,0,191,191),54,fill="#733951")
    pen.rounded_rectangle((33,63,159,138),12,outline="#fff3ed",width=8)
    pen.line([(40,74),(96,111),(152,74)],fill="#fff3ed",width=8,joint="curve")
    pen.polygon([(138,94),(168,105),(168,128),(160,149),(138,164),(116,149),(108,128),(108,105)],
                fill="#e7a8bc",outline="#733951",width=5)
    pen.line([(126,126),(135,135),(150,117)],fill="#44263a",width=7,joint="curve")
    icon.resize((64,64),Image.Resampling.LANCZOS).save(ROOT / "favicon.png")


if __name__ == "__main__":
    wallpaper("ivory",(128,62,91,33))
    wallpaper("plum",(244,194,214,32))
    favicon()
