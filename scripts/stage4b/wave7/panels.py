"""Compose closed and open nominal model comparison sheets from render.py PNGs."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser()
parser.add_argument("render_directory", type=Path)
args = parser.parse_args()
dest = args.render_directory
views = [
    ('01-front-closed','FRONT / CLOSED'),
    ('02-side-closed','SIDE / CLOSED'),
    ('03-top-closed','TOP / CLOSED'),
    ('04-iso-closed','OBLIQUE / CLOSED'),
    ('05-iso-open-45','OBLIQUE / 45° + 45°'),
    ('06-top-asymmetric','TOP / LEFT 30° + RIGHT 60°'),
    ('07-iso-open-90','OBLIQUE / 90° + 90°'),
]


def font(size, bold=False):
    font_name = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    return ImageFont.truetype(font_name, size)


def panel(name, rows):
    image = Image.new('RGB',(1660,164+len(rows)*584),'#f5f1e7')
    draw = ImageDraw.Draw(image)
    draw.text((48,28),'WEST GATE  /  HORIZONTAL COMPARISON',font=font(39,True),fill='#202a32')
    draw.text((48,84),'Same scale · nominal digital models · actual GLB parts',font=font(23),fill='#40505e')
    for x, title in [(40,'D1 BASELINE  /  4,600 mm centres'),(853,'D4200 COMPARISON  /  4,200 mm centres')]:
        draw.rounded_rectangle((x,122,x+767,164),radius=8,fill='#263241')
        draw.text((x+15,130),title,font=font(21,True),fill='#fff5e0')
    for i, (key, title) in enumerate(rows):
        y=181+i*584
        draw.text((48,y),title,font=font(23,True),fill='#273847')
        for x, variant in [(40,'D1'),(853,'D4200')]:
            with Image.open(dest/'views'/f'{key}-{variant}.png') as src:
                view = src.convert('RGB').resize((767,537), Image.Resampling.LANCZOS)
                image.paste(view,(x,y+30))
    with (dest/name).open('xb') as output:
        image.save(output,format="PNG")


panel('closed-comparison.png',views[:4])
panel('opening-comparison.png',views[4:])
