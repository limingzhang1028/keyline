"""Crate labels: reads packing_list.csv and draws one label per crate. Usage: python label.py OUTPUT_FOLDER"""
import csv, os, sys
from PIL import Image, ImageDraw, ImageFont

W, H = 600, 400
F = lambda size: ImageFont.load_default(size)

def draw(row):
    im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im)
    d.rectangle((4, 4, W - 5, H - 5), outline='black', width=4)
    d.text((24, 20), f"Crate {row['crate']}", font=F(54), fill='black')
    d.text((24, 110), f"Installation order {row['order']}", font=F(36), fill='black')
    y = 175
    for part in row['parts'].split(';'):
        d.text((24, y), part, font=F(30), fill='black'); y += 42
    d.text((430, 340), f"{len(row['parts'].split(';'))} parts", font=F(30), fill='black')
    return im

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for r in csv.DictReader(open('packing_list.csv', encoding='utf-8')):
        draw(r).save(os.path.join(out, f"{r['crate']}.png"))
