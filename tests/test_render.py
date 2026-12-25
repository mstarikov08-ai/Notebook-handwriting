import random
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageChops

SCRIPTS = (
    Path(__file__).resolve().parents[1] / ".agents/skills/notebook-handwriting/scripts"
)
sys.path.insert(0, str(SCRIPTS))
import hand
import render
from pen import FORMS


class Writing(unittest.TestCase):
    def test_letters(self):
        chars = "abcdefghijklmnopqrstuvwxyzабвгдеёжзийклмнопрстуфхцчшщъыьэюяāáǎàēéěèīíǐìōóǒòūúǔùüǖǘǚǜ"
        self.assertFalse(
            set(chars + chars.upper() + "0123456789。，、！：；？《》") - FORMS.keys()
        )
        for forms in FORMS.values():
            self.assertTrue(forms)
            for form in forms:
                self.assertGreater(form.advance, 0)
                self.assertTrue(all(len(p) >= 2 for p in form.paths))
                if form.entry is not None:
                    self.assertLess(form.entry, len(form.paths[0]))

    def test_hanzi(self):
        strokes = hand.hanzi()
        self.assertTrue(set("汉字漢字中文银行銀行茶龍學習") <= strokes.keys())
        self.assertEqual(len(strokes), 9574)
        for c, paths in strokes.items():
            self.assertTrue(paths and all(len(p) >= 2 for p in paths), c)
        for c in "北京龍学":
            self.assertEqual(len(hand.ideograph(c, random.Random(1))), len(strokes[c]))

    def test_readings(self):
        words = "Привет\n银行\n銀行\n音樂\n绿茶\nHello"
        self.assertEqual(
            hand.prepare(words, "only"),
            ["Привет", "yín háng", "yín háng", "yīn yuè", "lǜ chá", "Hello"],
        )
        self.assertEqual(
            hand.prepare("中文！\nEnglish", "both"),
            ["中文！", "zhōng wén！", "English"],
        )
        self.assertEqual(hand.prepare("AI汉字42", "only"), ["AI hàn zì 42"])
        self.assertEqual(
            hand.prepare("Nǐ hǎo!\n綠茶 lu\u0308\u0300chá", "off"),
            ["Nǐ hǎo!", "綠茶 lǜchá"],
        )

    def test_diacritics(self):
        forms = hand.prepare("письмо́ nǚ'ér m̄ ǚ ǜ ē", "off")
        rows, count = hand.layout(forms, 550, random.Random(1), "off")
        self.assertEqual(len(rows), 1)
        self.assertEqual(count, 0)
        self.assertEqual(len(FORMS["ǜ"][0].paths), 4)
        self.assertEqual(len(FORMS["ī"][0].paths), 2)
        for seed in range(10):
            strokes = hand.cursive("lǜ", random.Random(seed))
            self.assertGreater(
                hand.extent(strokes[-3:])[0], hand.extent(strokes[:1])[1]
            )

    def test_wrap(self):
        self.assertEqual(
            [w for w, _ in hand.groups("我读《书》。")], ["我", "读", "《书》。"]
        )
        text = "他学习中文，今天读《春天》。" * 10
        rows, _ = hand.layout([text], 140, random.Random(5), "off")
        self.assertGreater(len(rows), 10)
        self.assertEqual(
            sum(map(len, rows)),
            sum(len(hand.shape(c, random.Random(1))[1]) for c in text),
        )

    def test_seed_and_corrections(self):
        def draw(mode, seed=10):
            return hand.layout(["словарь"], 560, random.Random(seed), mode)

        clean, _ = draw("off")
        corrected, count = draw("once")
        self.assertEqual(count, 1)
        self.assertEqual(draw("once"), draw("once"))
        self.assertNotEqual(clean, draw("off", 12)[0])
        split = len(corrected[0]) - len(clean[0])
        marks, full = corrected[0][:split], corrected[0][split:]
        self.assertGreaterEqual(hand.extent(full)[0] - hand.extent(marks)[1], 9.99)
        dx = hand.extent(full)[0]
        self.assertEqual([s.shift(dx) for s in clean[0]], full)
        self.assertEqual(hand.layout(["汉字"], 560, random.Random(2), "once")[1], 0)
        self.assertEqual(
            hand.layout(["word " * 210], 560, random.Random(2), "occasional")[1], 3
        )

    def test_invalid_input_writes_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / "pages"
            for bad in [" ", "你好📝", "\u0301", "a" * 140]:
                with self.assertRaises(ValueError):
                    render.render(bad, out, 1)
                self.assertFalse(out.exists())

    def test_bounds_and_pagination(self):
        for seed in range(4):
            rng = random.Random(seed)
            paper = render.PAPER["letter"]
            lines = ["Ǚ 汉字 English бу́квы ǜ" * 3] * 35
            rows, _ = hand.layout(lines, (paper[0] - 34) * hand.MM, rng, "occasional")
            pages = list(render.pages(rows, paper, rng))
            self.assertGreater(len(pages), 1)
            for page in pages:
                for stroke in page:
                    for x, y in stroke.points:
                        self.assertTrue(10 * hand.MM < x < (paper[0] - 10) * hand.MM)
                        self.assertTrue(10 * hand.MM < y < (paper[1] - 10) * hand.MM)

    def test_print(self):
        for paper, dims, background in [
            ("a4", (2480, 3508), "plain"),
            ("letter", (2550, 3300), "grid"),
        ]:
            with tempfile.TemporaryDirectory() as out:
                files, count = render.render(
                    "Вода water 水 shuǐ\n" + "云\n" * 27,
                    out,
                    17,
                    paper,
                    background,
                    "off",
                )
                self.assertEqual(len(files), 2)
                self.assertEqual(count, 0)
                for path in files:
                    with Image.open(path) as im:
                        self.assertEqual(im.size, dims)
                        self.assertAlmostEqual(im.info["dpi"][0], 300, places=1)
                        bbox = ImageChops.difference(
                            im, Image.new("RGB", dims, "white")
                        ).getbbox()
                        self.assertGreater(min(bbox[:2]), 100)
                        self.assertLess(bbox[2], dims[0] - 100)
                        self.assertLess(bbox[3], dims[1] - 100)
                        self.assertEqual(
                            im.getpixel((118, 140)) == (255, 255, 255),
                            background == "plain",
                        )
                pdf = (Path(out) / "print.pdf").read_bytes()
                self.assertTrue(pdf.startswith(b"%PDF-"))
                self.assertIn(b"/Count 2", pdf)
                with self.assertRaisesRegex(ValueError, "fresh"):
                    render.render("Test", out, 2)


if __name__ == "__main__":
    unittest.main()
