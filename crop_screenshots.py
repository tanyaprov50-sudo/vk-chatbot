"""Обрезка скриншотов VK — оставляет только окно чата с ботом."""
from pathlib import Path
from PIL import Image

INPUT_DIR = Path(r"E:\OpenCode\скрины")
OUTPUT_DIR = Path(r"E:\OpenCode\intensiv_Prompt\ChatBot\vk_chatbot\screenshots")
OUTPUT_DIR.mkdir(exist_ok=True)

# Координаты окна чата VK (1920x1080) — только сообщения + ввод
CROP = (555, 125, 1060, 760)  # left, top, right, bottom

for f in sorted(INPUT_DIR.glob("*.png")):
    img = Image.open(f)
    cropped = img.crop(CROP)
    out = OUTPUT_DIR / f.name
    cropped.save(out, quality=95)
    print(f"{f.name} -> {out.name} ({cropped.size[0]}x{cropped.size[1]})")

print(f"\nГотово! {len(list(INPUT_DIR.glob('*.png')))} скриншотов в {OUTPUT_DIR}")
