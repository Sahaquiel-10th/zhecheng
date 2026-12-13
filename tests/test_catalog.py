"""Check the public catalog independently of the original private PDF."""
from hashlib import sha256
import json
from pathlib import Path
import re
import unittest

DIST = Path(__file__).resolve().parents[1] / "dist"
DATA = (DIST / "products.js").read_text(encoding="utf-8")
PRODUCTS = json.loads(DATA.split(" = ", 1)[1].rstrip(";\n"))
BY_ID = {p["id"]: p for p in PRODUCTS}


class CatalogTests(unittest.TestCase):
    def test_public_ids_and_catalog_order(self):
        self.assertEqual(len(PRODUCTS), 54)
        self.assertEqual(set(BY_ID), set(range(1, 58)) - {7, 16, 17})
        ids = [p["id"] for p in PRODUCTS]
        for restored in (23, 33):
            self.assertEqual(ids.index(restored), ids.index(restored - 1) + 1)
            self.assertIsNone(BY_ID[restored]["sourcePage"])
        pages = [n for n in range(2, 56) if n not in (31, 49, 50)] + [15]
        self.assertEqual([p["sourcePage"] for p in PRODUCTS if p["id"] not in (23, 33)], sorted(pages))
        self.assertEqual([p["id"] for p in PRODUCTS if p["name"].endswith("·浙里城光")], [3, 2])
        self.assertEqual([BY_ID[i]["material"] for i in (3, 2)], ["黄铜", "木质"])
        self.assertEqual(len({p["shortName"] for p in PRODUCTS}), len(PRODUCTS))
        self.assertFalse(any(p["barcodes"] for p in PRODUCTS if p["id"] >= 40))

    def test_restored_products(self):
        for key, name, category, spec, material, craft, price, barcode in [
            (23, "印象明信片（套装）", "纸笔书香", "15×10.5cm", "白卡纸", "印刷", "20元/套", "6979917240288"),
            (33, "中秋礼盒（茶叶、月饼）", "节令礼遇", "13.5×44.6×13cm", "木质礼盒", "烫金", "199元", "6979917240387"),
        ]:
            p = BY_ID[key]
            self.assertEqual(p["name"], "浙城文创·" + name)
            self.assertEqual(p["shortName"], name)
            self.assertEqual(p["brand"], "浙城有礼")
            self.assertEqual((p["category"], p["spec"], p["material"], p["craft"]), (category, spec, material, craft))
            self.assertEqual(p["price"], price)
            self.assertEqual(p["barcodes"], [barcode])
        self.assertEqual(len(BY_ID[22]["images"]), 3)
        self.assertEqual(BY_ID[23]["images"], BY_ID[22]["images"])
        self.assertEqual(BY_ID[33]["images"], [{"full": "assets/image42.webp", "thumb": "assets/image42-thumb.webp"}])
        # Original Mid-Autumn gift box photo and thumbnail from 95a4f94.
        for path, digest in [
            ("assets/image42.webp", "568eef4147225bbc548267bd4818fb56a4b7f7361d7f5fb96b5d1adf4285b4a0"),
            ("assets/image42-thumb.webp", "cd139838d8a84246e974dee3348603c269218521a37d18e5f04b7c461d01b319"),
        ]:
            self.assertEqual(sha256((DIST / path).read_bytes()).hexdigest(), digest)

    def test_prices_and_variants(self):
        for p in PRODUCTS:
            self.assertEqual(float(p["price"].split("元")[0]), p["priceValue"])
        for key, price in {22: "8.8元/张", 28: "29元/个", 32: "5元/张",
                           42: "35元/个", 18: "45元/套（三片）"}.items():
            self.assertEqual(BY_ID[key]["price"], price)
        self.assertEqual([(BY_ID[i]["spec"], BY_ID[i]["price"]) for i in (11, 12)],
                         [("500ml", "75元"), ("300ml", "69元")])

    def test_gallery_files_and_page_coverage(self):
        files = set()
        for p in PRODUCTS:
            if p["id"] in (23, 33):
                continue  # Checked separately in test_restored_products.
            pages = set()
            for image in p["images"]:
                self.assertEqual(image["thumb"], image["full"].replace(".webp", "-thumb.webp"))
                pages.add(int(re.search(r"-p(\d+)-", image["full"])[1]))
                for path in (image["full"], image["thumb"]):
                    self.assertNotIn(path, files)
                    files.add(path)
                    with (DIST / path).open("rb") as f:
                        self.assertEqual(f.read(12)[8:], b"WEBP")
            self.assertEqual(pages, {42: {30, 31}, 39: {48, 49, 50}}.get(p["id"], {p["sourcePage"]}))
        self.assertEqual(len(files), 230)
        self.assertEqual(files, {p.relative_to(DIST).as_posix() for p in DIST.glob("assets/catalog-1211-*.webp")})
