"""Build the 12.11 static product data after extract_pdf_photos.py."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

import pymupdf
from extract_pdf_photos import SOURCE_SHA256

ROOT = Path(__file__).resolve().parents[1]
JS_PREFIX = "window.PRODUCTS = "
# A product ID is also a public URL fragment and a key in saved favorites.
# Never reassign a retired ID. Page 15 lists two separately priced sizes.
IDS = {
    2: 1, 3: 5, 4: 19, 5: 40, 6: 8, 7: 10, 8: 3, 9: 20, 10: 21,
    11: 22, 12: 18, 13: 2, 14: 6, 15: (11, 12), 16: 13, 17: 14, 18: 4,
    19: 15, 20: 24, 21: 25, 22: 26, 23: 27, 24: 28, 25: 29, 26: 30,
    27: 31, 28: 32, 29: 41, 30: 42, 32: 43, 33: 44, 34: 45, 35: 46,
    36: 47, 37: 48, 38: 49, 39: 50, 40: 51, 41: 52, 42: 53, 43: 54,
    44: 55, 45: 35, 46: 37, 47: 38, 48: 39, 51: 56, 52: 9, 53: 34,
    54: 36, 55: 57,
}
CATEGORIES = {
    "杯盏茶饮": [2, 15, 16, 17, 21, 38, 42],
    "纸笔书香": [8, 11, 12, 14, 19, 20, 25, 27, 28, 46, 48],
    "生活小景": [3, 6, 7, 13, 24, 29, 33, 40, 41, 43, 45, 47, 52, 54, 55],
    "随身好物": [9, 10, 22, 23, 26, 39, 51, 53],
    "非遗雅作": [4, 18],
    "节令礼遇": [5, 30, 32, 34, 35, 36, 37, 44],
}
CATEGORY = {number: key for key, pages in CATEGORIES.items() for number in pages}
# Page 31 is a full-page picture of the calendar interior. Its covered
# text layer repeats the postcard fields from p.28, including the price.
EXTRA_PAGES = {30: [31], 48: [49, 50]}
DISPLAY_NAMES = {8: "浙里城光（黄铜书签）", 13: "浙里城光（木质夜灯）"}


def parse_page(page):
    text = re.sub(r"\s+", "", page.get_text()).replace("(", "（").replace(")", "）")
    # Only read the title and named product fields. Captions are part of the photos.
    fields = re.split(r"((?:材质|工艺|容量|规格|零售价)：|(?:浙城文创|浙藏礼遇)·)", text)
    data = dict(zip(fields[1::2], fields[2::2]))
    prefix = next(key for key in data if key.endswith("·"))
    name = re.split(r"礼盒内部|翻盖内侧设计", data[prefix])[0]
    name = name.replace("-【师生共创系列】", "（师生共创系列）")
    spec = data.get("规格：", data.get("容量：", ""))
    spec = spec.replace("*cm", "cm").replace("cm*", "*").replace("*", "×")
    spec = spec.replace("mm黑色", "mm 黑色").replace("2w毫安", "2万毫安")
    return {
        "name": prefix + name,
        "shortName": DISPLAY_NAMES.get(page.number + 1, name),
        "brand": "浙藏礼遇" if prefix == "浙藏礼遇·" else "浙城有礼",
        "spec": spec,
        "material": data.get("材质：", ""),
        "craft": data.get("工艺：", ""),
        "price": data["零售价："],
    }


def build(doc, photos, prior):
    products = []
    for page, ids in IDS.items():
        fields = parse_page(doc[page - 1])
        images = [im for n in [page, *EXTRA_PAGES.get(page, [])] for im in photos[str(n)]]
        sizes = fields.pop("spec").split("&")
        prices = fields.pop("price").split("&")
        ids = ids if isinstance(ids, tuple) else (ids,)
        if len(ids) != len(sizes) or len(ids) != len(prices):
            raise ValueError(f"Check variants on page {page}")
        for index, product_id in enumerate(ids):
            item = dict(id=product_id, sourcePage=page, **fields)
            item["spec"] = sizes[index]
            item["price"] = prices[index]
            item["priceValue"] = json.loads(prices[index].split("元")[0])
            item["category"] = CATEGORY[page]
            # No barcodes were supplied in the PDF. Keep only explicitly
            # labelled historical references from the matching workbook rows.
            item["barcodes"] = prior.get(product_id, {}).get("barcodes", [])
            item["images"] = images
            if page == 15:
                item["shortName"] += f"（{sizes[index]}）"
                item["images"] = [images[index]] + (images[2:] if index == 0 else [])
            if page == 8:
                item["alias"] = "四季芳华 廿四节气书签 二十四节气书签"
            products.append(item)
            # These two workbook entries are intentionally outside the PDF.
            # Share the newly generated gallery, not the single card's price or size.
            if product_id == 22:
                products.append(dict(prior[23], images=item["images"]))
            elif product_id == 32:
                products.append(prior[33])
    return products


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("output", type=Path, help="staging directory with images.json")
    args = parser.parse_args()
    if sha256(args.pdf.read_bytes()).hexdigest() != SOURCE_SHA256:
        parser.error("Review page mapping and product IDs before importing a different PDF.")
    old = (ROOT / "dist/products.js").read_text(encoding="utf-8")
    prior = {p["id"]: p for p in json.loads(old[len(JS_PREFIX):].rstrip(";\n"))}
    photos = json.loads((args.output / "images.json").read_text())
    with pymupdf.open(args.pdf) as doc:
        products = build(doc, photos, prior)
    content = JS_PREFIX + json.dumps(products, ensure_ascii=False, indent=2) + ";\n"
    (args.output / "products.js").write_text(content, encoding="utf-8")
    print(f"{len(products)} products, {sum(len(p['images']) for p in products)} image references")


if __name__ == "__main__":
    main()
