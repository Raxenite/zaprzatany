"""Generate original-size and responsive WebP files for Jekyll."""

import base64
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageFilter, ImageOps

CONVERTIBLE = {".png", ".jpg", ".jpeg"}
IMAGE_SUFFIXES = CONVERTIBLE | {".webp"}
RESPONSIVE_WIDTHS = (320, 640, 960, 1600)
RESPONSIVE_QUALITY = 96
PLACEHOLDER_SIZE = 32


def convert_images(directory, destination):
    sources = sorted(
        path for path in directory.rglob("*")
        if path.is_file() and path.suffix.lower() in CONVERTIBLE
    )
    targets = set()
    # Refuse ambiguous names before overwriting an existing WebP asset.
    for source in sources:
        target = source.with_suffix(".webp")
        if target in targets or target.exists():
            raise ValueError(f"WebP filename collision: {source} -> {target}")
        targets.add(target)

    for source in sources:
        target = destination / source.relative_to(directory).with_suffix(".webp")
        target.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(source) as image:
            if getattr(image, "is_animated", False):
                raise ValueError(f"Animated image is unsupported; provide WebP: {source}")
            image = ImageOps.exif_transpose(image)
            if image.mode not in {"RGB", "RGBA"}:
                has_alpha = "A" in image.getbands() or "transparency" in image.info
                image = image.convert("RGBA" if has_alpha else "RGB")
            image.save(
                target,
                "WEBP",
                lossless=source.suffix.lower() == ".png",
                quality=82,
                method=6,
            )
    print(f"Converted {len(sources)} PNG/JPEG images to WebP.")


def placeholder_data_url(image):
    preview = ImageOps.exif_transpose(image)
    has_alpha = "A" in preview.getbands() or "transparency" in preview.info
    preview = preview.convert("RGBA" if has_alpha else "RGB")
    preview.thumbnail((PLACEHOLDER_SIZE, PLACEHOLDER_SIZE), Image.Resampling.LANCZOS)
    preview = preview.filter(ImageFilter.GaussianBlur(1))
    with BytesIO() as data:
        preview.save(data, "WEBP", quality=45)
        encoded = base64.b64encode(data.getvalue()).decode("ascii")
    return f"data:image/webp;base64,{encoded}"


def responsive_images(directory, destination=None):
    manifest = {}
    generated = 0
    for source in sorted(directory.rglob("*")):
        suffix = source.suffix.lower()
        if not source.is_file() or suffix not in IMAGE_SUFFIXES:
            continue

        relative = source.relative_to(directory)
        converted = relative.with_suffix(".webp") if suffix in CONVERTIBLE else relative
        original_url = f"/assets/images/{converted.as_posix()}"
        with Image.open(source) as image:
            if getattr(image, "is_animated", False):
                continue

            width, height = image.size
            if image.getexif().get(274) in (5, 6, 7, 8):
                width, height = height, width

            variants = []
            if destination is not None and width > RESPONSIVE_WIDTHS[0]:
                image = ImageOps.exif_transpose(image)
                has_alpha = "A" in image.getbands() or "transparency" in image.info
                image = image.convert("RGBA" if has_alpha else "RGB")

            for variant_width in RESPONSIVE_WIDTHS:
                if variant_width >= width:
                    break

                variant = converted.with_name(f"{converted.stem}-{variant_width}w.webp")
                variants.append({
                    "url": f"/assets/responsive-images/{variant.as_posix()}",
                    "width": variant_width,
                })
                if destination is not None:
                    target = destination / variant
                    target.parent.mkdir(parents=True, exist_ok=True)
                    variant_height = max(1, round(height * variant_width / width))
                    resized = image.resize((variant_width, variant_height), Image.Resampling.LANCZOS)
                    resized.save(target, "WEBP", quality=RESPONSIVE_QUALITY, method=6,
                                 icc_profile=image.info.get("icc_profile"))
                    generated += 1

            if width <= RESPONSIVE_WIDTHS[-1]:
                variants.append({"url": original_url, "width": width})

            manifest[original_url] = {
                "width": width,
                "height": height,
                "variants": variants,
                "src": min(variants, key=lambda variant: abs(variant["width"] - 640))["url"],
            }
            if destination is None and len(variants) > 1:
                manifest[original_url]["placeholder"] = placeholder_data_url(image)

    if destination is not None:
        print(f"Generated {generated} responsive WebP files.")
    return manifest


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    if sys.argv[2] == "--manifest":
        print(json.dumps(responsive_images(directory)))
    else:
        convert_images(directory, Path(sys.argv[2]))
        responsive_images(directory, Path(sys.argv[3]))
