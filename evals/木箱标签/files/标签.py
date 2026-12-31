"""木箱标签：读 箱单.csv，每箱出一张标签图，贴在箱子外面。用法：python 标签.py 输出文件夹"""
import csv, os, sys
from PIL import Image, ImageDraw, ImageFont

W, H = 600, 400
F = lambda s: ImageFont.truetype('msyh.ttc', s)

def draw(row):
    im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im)
    d.rectangle((4, 4, W - 5, H - 5), outline='black', width=4)
    d.text((24, 20), f"箱号 {row['箱号']}", font=F(54), fill='black')
    d.text((24, 110), f"安装顺序 {row['顺序']}", font=F(36), fill='black')
    y = 175
    for part in row['构件'].split(';'):
        d.text((24, y), part, font=F(30), fill='black'); y += 42
    d.text((400, 340), f"共 {len(row['构件'].split(';'))} 件", font=F(30), fill='black')
    return im

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for r in csv.DictReader(open('箱单.csv', encoding='utf-8-sig')):
        draw(r).save(os.path.join(out, f"{r['箱号']}.png"))
