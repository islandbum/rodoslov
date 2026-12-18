"""Keep the full spread and create overlapping reading strips without OCR or upload."""
import hashlib
import json
from pathlib import Path

from .routes import ROOT


def strips(source, destination, height, overlap):
    from PIL import Image, ImageOps
    if not 0 <= overlap < height or height < 100 or overlap > height * .75:
        raise ValueError("Высота от 100 пикселей. Перекрытие от 0 до 75% высоты")
    path = Path(source).resolve()
    dest = Path(destination).resolve()
    if dest == ROOT or ROOT in dest.parents:
        raise ValueError("Рабочие изображения храните вне программы")
    with path.open("rb") as file:
        digest = hashlib.sha256()
        for block in iter(lambda: file.read(1024*1024), b""):
            digest.update(block)
        file.seek(0)
        with Image.open(file, formats=["JPEG", "PNG", "TIFF"]) as original:
            if getattr(original, "n_frames", 1) != 1:
                raise ValueError("Разделите многостраничный файл на отдельные снимки")
            image = ImageOps.exif_transpose(original).convert("RGB")
    dest.mkdir(parents=True, mode=0o700, exist_ok=False)
    regions = []
    top = 0
    while top < image.height:
        bottom = min(image.height, top+height)
        name = f"row-{len(regions)+1:03}.png"
        cropped = image.crop((0,top,image.width,bottom))
        cropped.info.clear()
        cropped.save(dest / name)
        regions.append({"file": name, "y_start": top, "y_stop_exclusive": bottom})
        if bottom == image.height:
            break
        top = bottom - overlap
    result = {"material":digest.hexdigest(), "oriented_width":image.width,
              "oriented_height":image.height, "regions":regions}
    (dest/"map.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    return result
