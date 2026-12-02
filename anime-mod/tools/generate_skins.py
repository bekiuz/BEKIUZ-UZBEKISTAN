#!/usr/bin/env python3
"""Generate original 64x64 pixel-art Minecraft skins for the BEKIUZ anime roster."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "generated" / "resources" / "assets" / "bekiuz_anime" / "textures" / "entity"
SKINS = {
    "yuji_itadori": ((226, 183, 145), (92, 48, 38), (177, 44, 49), (45, 45, 54), (40, 30, 25)),
    "satoru_gojo": ((238, 202, 177), (225, 231, 240), (28, 34, 52), (31, 43, 65), (45, 85, 150)),
    "megumi_fushiguro": ((224, 184, 153), (35, 38, 48), (30, 37, 55), (27, 35, 48), (35, 55, 75)),
    "nobara_kugisaki": ((238, 195, 165), (165, 93, 48), (35, 38, 48), (43, 46, 57), (170, 112, 48)),
    "ryomen_sukuna": ((218, 166, 137), (48, 34, 35), (108, 35, 42), (54, 34, 39), (165, 62, 67)),
    "sung_jinwoo": ((220, 183, 160), (22, 28, 43), (25, 32, 51), (23, 29, 45), (68, 76, 112)),
    "cha_haein": ((239, 201, 177), (221, 190, 151), (38, 46, 66), (40, 49, 66), (171, 178, 194)),
    "igris": ((175, 48, 54), (44, 34, 43), (83, 33, 46), (63, 37, 48), (143, 48, 60)),
    "beru": ((119, 94, 129), (52, 36, 67), (49, 41, 72), (39, 37, 68), (107, 71, 141)),
    "naruto_uzumaki": ((240, 194, 153), (232, 169, 70), (45, 76, 130), (39, 68, 120), (224, 116, 39)),
    "sasuke_uchiha": ((224, 187, 162), (36, 40, 52), (50, 55, 70), (40, 44, 59), (88, 94, 125)),
    "tanjiro_kamado": ((232, 190, 159), (42, 47, 54), (34, 87, 75), (30, 73, 65), (42, 112, 94)),
    "nezuko_kamado": ((242, 205, 183), (46, 31, 36), (127, 48, 69), (69, 39, 54), (165, 78, 108)),
    "luffy": ((237, 190, 155), (43, 35, 31), (170, 48, 43), (49, 74, 119), (190, 57, 48)),
    "zoro": ((211, 173, 144), (44, 101, 68), (36, 52, 47), (39, 53, 49), (73, 119, 82)),
    "nami": ((241, 202, 173), (224, 143, 66), (49, 99, 132), (46, 85, 117), (222, 154, 73)),
    "blackbeard": ((174, 127, 97), (35, 27, 25), (66, 43, 37), (48, 35, 32), (105, 69, 53)),
    "deku": ((231, 190, 159), (52, 89, 68), (48, 91, 66), (38, 69, 57), (83, 145, 91)),
    "bakugo": ((235, 190, 157), (211, 190, 151), (48, 44, 48), (44, 42, 49), (184, 71, 45)),
    "shigaraki": ((211, 180, 161), (190, 185, 177), (47, 49, 58), (40, 42, 51), (118, 120, 130)),
}

def rect(draw, box, color):
    draw.rectangle(box, fill=tuple(color) + (255,))

def make_skin(name, palette):
    skin, hair, shirt, pants, accent = palette
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Head base: front, sides, back, top and bottom faces.
    rect(d, (8, 8, 15, 15), skin)
    rect(d, (0, 8, 7, 15), tuple(max(0, c - 18) for c in skin))
    rect(d, (16, 8, 23, 15), tuple(max(0, c - 12) for c in skin))
    rect(d, (24, 8, 31, 15), tuple(max(0, c - 24) for c in skin))
    rect(d, (8, 0, 15, 7), hair)
    rect(d, (8, 16, 15, 23), tuple(max(0, c - 20) for c in skin))

    # Hairline, eyes, brows and mouth on the front face.
    rect(d, (8, 8, 15, 10), hair)
    rect(d, (9, 11, 10, 11), (35, 45, 65))
    rect(d, (13, 11, 14, 11), (35, 45, 65))
    rect(d, (10, 13, 13, 13), (132, 70, 67))
    rect(d, (8, 14, 15, 15), tuple(max(0, c - 10) for c in skin))

    # Head overlay gives each character a different hair silhouette.
    rect(d, (40, 8, 47, 10), hair)
    rect(d, (40, 0, 47, 1), tuple(min(255, c + 18) for c in hair))
    rect(d, (40, 11, 41, 13), hair)
    rect(d, (46, 11, 47, 13), hair)
    if name in {"satoru_gojo", "yuji_itadori", "naruto_uzumaki", "tanjiro_kamado", "deku"}:
        rect(d, (41, 8, 42, 9), tuple(min(255, c + 28) for c in hair))
        rect(d, (44, 8, 45, 9), tuple(min(255, c + 28) for c in hair))
    if name in {"ryomen_sukuna", "sung_jinwoo", "sasuke_uchiha", "shigaraki"}:
        rect(d, (42, 8, 45, 8), tuple(max(0, c - 20) for c in hair))

    # Torso and its outer jacket/coat layer.
    rect(d, (20, 20, 27, 31), shirt)
    rect(d, (16, 20, 19, 31), tuple(max(0, c - 16) for c in shirt))
    rect(d, (28, 20, 31, 31), tuple(max(0, c - 12) for c in shirt))
    rect(d, (32, 20, 39, 31), tuple(max(0, c - 22) for c in shirt))
    rect(d, (20, 36, 27, 47), tuple(min(255, c + 15) for c in shirt))
    rect(d, (21, 22, 21, 30), accent)
    rect(d, (26, 22, 26, 30), accent)

    # Arms and sleeves.
    rect(d, (44, 20, 47, 31), shirt)
    rect(d, (40, 20, 43, 31), tuple(max(0, c - 15) for c in shirt))
    rect(d, (36, 52, 39, 63), tuple(max(0, c - 10) for c in shirt))
    rect(d, (44, 36, 47, 47), tuple(min(255, c + 12) for c in shirt))
    rect(d, (44, 28, 47, 31), skin)
    rect(d, (36, 60, 39, 63), skin)

    # Trousers and boots.
    rect(d, (4, 20, 7, 31), pants)
    rect(d, (8, 20, 11, 31), tuple(max(0, c - 12) for c in pants))
    rect(d, (20, 52, 23, 63), pants)
    rect(d, (4, 36, 7, 47), tuple(max(0, c - 18) for c in pants))
    rect(d, (4, 29, 7, 31), (39, 37, 42))
    rect(d, (20, 61, 23, 63), (39, 37, 42))

    img.save(OUT / f"{name}.png")

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, palette in SKINS.items():
        make_skin(name, palette)
    print(f"Generated {len(SKINS)} original character skin textures in {OUT}")

if __name__ == "__main__":
    main()
