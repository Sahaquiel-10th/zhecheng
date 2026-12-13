"""Extract the 2026-12-11 catalog's product photos to a staging folder.

Usage: python3 scripts/extract_pdf_photos.py CATALOG.pdf OUTPUT_DIR
Requires PyMuPDF and Pillow with WebP support. Outputs assets/ and images.json.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
import pymupdf


SOURCE_SHA256 = "ec138fe8da629e8520eb69f006ad2637cc5487d30861666b90413dfa7db97aab"

# The first item on each page is the cover photo. An integer is a PDF image
# object. Five numbers isolate a panel of a single embedded photo (pixels).
# Four numbers render a group of objects in the original page layout (points).
PHOTOS = {
    2: [13, 12],
    3: [(31, 1389, 4, 2996, 1228), (31, 0, 5, 1380, 1223), (31, 3003, 0, 3915, 1218)],
    4: [35],
    5: [38, 39],
    6: [43, 42],
    7: [46, 47],
    8: [51, 50],
    9: [54, 55],
    10: [59, 58],
    11: [(24, 109, 391, 377), (24, 109, 954, 378), 62],
    12: [80, 81],
    13: [84, 85],
    14: [89, 88],
    15: [94, 93, 92],
    16: [97, 98],
    17: [101, 102],
    18: [105, 106],
    19: [109],
    20: [(117, 0, 0, 750, 638), (117, 750, 0, 1500, 638)],
    21: [120, 121],
    22: [125, 124],
    23: [130, 131, 128],
    24: [136, 135],
    25: [139, 140],
    26: [145, 146, 143],
    27: [(7, 77, 480, 442), (480, 77, 953, 442)],
    28: [170, (50, 70, 910, 466)],
    29: [174, 175],
    30: [(179, 63, 16, 1025, 791), (179, 1071, 16, 1947, 790)],
    31: [(26, 65, 931, 536)],
    32: [(187, 1050, 36, 1907, 791), (187, 60, 36, 1017, 791)],
    33: [190, 191],
    # The final artwork covers an earlier version of the left-hand gift box.
    34: [(23.6, 122.3, 463.3, 452), (476, 123, 711, 453), (729, 124, 923, 453), 196],
    35: [205, 206],
    36: [210, 211],
    37: [216, 214, 215],
    38: [221, 219, 220],
    39: [224, 225],
    40: [228, 229],
    41: [232],
    42: [(37, 80, 526, 453), (538, 76, 893, 453)],
    43: [243, 241],
    44: [247, 246, 248],
    45: [251, (525, 106, 896, 434)],
    46: [263, (376, 92, 874, 457)],
    47: [268, 267],
    48: [271, (624, 93, 863, 449)],
    49: [(11, 84, 952, 520)],
    50: [(33, 88, 927, 505)],
    51: [297, 296, 294, 293, (20, 88, 932, 435)],
    52: [300],
    53: [306, 304],
    54: [309, 310, 311],
    55: [314, 315],
}


def extract(page, source):
    if isinstance(source, tuple) and len(source) == 4:
        clip = pymupdf.Rect(source)
        scale = min(4.5, 2400 / max(clip.width, clip.height))
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)

    xref = source if isinstance(source, int) else source[0]
    if xref not in {image[0] for image in page.get_images()}:
        raise ValueError(f"Image {xref} does not belong to page {page.number + 1}")
    data = page.parent.extract_image(xref)
    im = Image.open(BytesIO(data["image"])).convert("RGB")
    if data["smask"]:
        mask = page.parent.extract_image(data["smask"])
        alpha = Image.open(BytesIO(mask["image"])).convert("L")
        im = Image.composite(im, Image.new("RGB", im.size, "white"), alpha)
    return im if isinstance(source, int) else im.crop(source[1:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if sha256(args.pdf.read_bytes()).hexdigest() != SOURCE_SHA256:
        parser.error("PDF differs from the 12.11 edition. Review page numbers, image IDs and panel coordinates.")
    (args.output / "assets").mkdir(parents=True, exist_ok=True)
    manifest = {}
    with pymupdf.open(args.pdf) as doc:
        for number, sources in PHOTOS.items():
            page = doc[number - 1]
            manifest[number] = []
            for index, source in enumerate(sources, start=1):
                im = extract(page, source)
                stem = f"assets/catalog-1211-p{number:02}-{index}"
                paths = {"full": stem + ".webp", "thumb": stem + "-thumb.webp"}
                max_size = 2400 if isinstance(source, tuple) and len(source) == 4 else 1800
                for key, size, quality in (("full", max_size, 88), ("thumb", 640, 81)):
                    im.thumbnail((size, size), Image.Resampling.LANCZOS)
                    im.save(args.output / paths[key], "WEBP", quality=quality)
                manifest[number].append(paths)
    (args.output / "images.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"{len(manifest)} pages, {sum(map(len, manifest.values()))} photos and thumbnails")


if __name__ == "__main__":
    main()
