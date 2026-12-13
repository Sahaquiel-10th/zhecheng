"""Check the public catalog independently of the original private PDF."""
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
        self.assertEqual(len(PRODUCTS), 52)
        self.assertEqual(set(BY_ID), set(range(1, 58)) - {7, 16, 17, 23, 33})
        pages = [n for n in range(2, 56) if n not in (31, 49, 50)] + [15]
        self.assertEqual([p["sourcePage"] for p in PRODUCTS], sorted(pages))
        self.assertEqual([p["id"] for p in PRODUCTS if p["name"].endswith("·浙里城光")], [3, 2])
        self.assertEqual([BY_ID[i]["material"] for i in (3, 2)], ["黄铜", "木质"])
        self.assertEqual(len({p["shortName"] for p in PRODUCTS}), len(PRODUCTS))
        self.assertFalse(any(p["barcodes"] for p in PRODUCTS if p["id"] >= 40))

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
