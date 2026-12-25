import base64
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from package import SKILL, build


class Portable(unittest.TestCase):
    def test_zip_in_restricted_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build(root)
            with ZipFile(root / "notebook-handwriting.zip") as z:
                self.assertIsNone(z.testzip())
                self.assertTrue(
                    all(
                        n.startswith("notebook-handwriting/") and "__pycache__" not in n
                        for n in z.namelist()
                    )
                )
                self.assertIn("notebook-handwriting/SKILL.md", z.namelist())
                self.assertIn(
                    "notebook-handwriting/assets/hanzi/APL/english/ARPHICPL.TXT",
                    z.namelist(),
                )
                z.extractall(root)
            skill = root / "notebook-handwriting"
            note = root / "my note.txt"
            note.write_text(
                "Слова\nHello\n銀行 yín háng\n绿茶 lǜchá\n" * 8, encoding="utf-8"
            )
            dest = root / "print job"
            command = [
                sys.executable,
                "-S",
                str(skill / "scripts/render.py"),
                str(note),
                "--out",
                str(dest),
                "--pdf-only",
                "--background",
                "grid",
                "--seed",
                "3",
            ]
            done = subprocess.run(command, cwd=root, capture_output=True, check=True)
            self.assertIn(b"Seed 3", done.stdout)
            self.assertEqual(list(dest.iterdir()), [dest / "print.pdf"])
            pdf = (dest / "print.pdf").read_bytes()
            self.assertTrue(pdf.startswith(b"%PDF-"))
            self.assertIn(b"/Count 2", pdf)
            offset = int(pdf.split(b"startxref\n")[-1].splitlines()[0])
            self.assertTrue(pdf[offset:].startswith(b"xref\n"))
            self.assertNotEqual(
                subprocess.run(
                    command, cwd=root, capture_output=True, check=False
                ).returncode,
                0,
            )

    def test_browser_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            build(Path(tmp))
            html = (Path(tmp) / "notebook-handwriting.html").read_text(encoding="utf-8")
            data = re.search(r'id="hanzi">([^<]+)</script>', html)[1]
            self.assertEqual(
                base64.b64decode(data),
                (SKILL / "assets/hanzi/notebook-medians.json.gz").read_bytes(),
            )
            self.assertIn("ARPHIC PUBLIC LICENSE", html)
            self.assertNotIn("<script src=", html)
            self.assertNotIn("__SCRIPT__", html)
