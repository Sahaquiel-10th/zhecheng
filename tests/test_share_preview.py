"""The catalog's share information must be readable without JavaScript."""
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import urlsplit


DIST = Path(__file__).resolve().parents[1] / "dist"


class PreviewParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = {}
        self.title = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta":
            for key in ("name", "property", "itemprop"):
                if key in attrs:
                    self.fields[(key, attrs[key])] = attrs["content"]
        elif tag == "link" and attrs.get("rel") == "image_src":
            self.fields[("rel", "image_src")] = attrs["href"]

    def handle_data(self, data):
        if self.lasttag == "title":
            self.title += data.strip()


class SharePreviewTests(unittest.TestCase):
    def test_static_preview(self):
        parser = PreviewParser()
        parser.feed((DIST / "index.html").read_text(encoding="utf-8").split("</head>")[0])
        fields = parser.fields
        self.assertEqual(parser.title, "城院文创清单 · 浙城有礼")
        self.assertEqual(fields["property", "og:title"], parser.title)
        self.assertEqual(fields["itemprop", "name"], parser.title)
        description = fields["name", "description"]
        self.assertTrue(description.strip())
        self.assertEqual(fields["property", "og:description"], description)
        self.assertEqual(fields["itemprop", "description"], description)
        image = fields["property", "og:image"]
        self.assertEqual(fields["itemprop", "image"], image)
        self.assertEqual(fields["rel", "image_src"], image)
        url = urlsplit(image)
        self.assertEqual((url.scheme, url.netloc), ("https", "zhecheng.aiarrival.cn"))
        self.assertEqual(fields["property", "og:image:type"], "image/jpeg")
        self.assertTrue((DIST / url.path.lstrip("/")).read_bytes().startswith(b"\xff\xd8\xff"))
