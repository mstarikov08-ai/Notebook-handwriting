"""Build the portable Agent Skill ZIP and a self-contained offline browser edition."""

import base64
import html
import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".agents/skills/notebook-handwriting"
sys.path.insert(0, str(SKILL / "scripts"))
from pen import FORMS


def build(dest):
    dest.mkdir(exist_ok=True, parents=True)
    data = SKILL / "assets/hanzi"
    browser = ROOT / "browser"
    path = dest / "notebook-handwriting.zip"
    with ZipFile(path, "w") as archive:
        files = [
            SKILL / "SKILL.md",
            SKILL / "requirements.txt",
            SKILL / "agents/openai.yaml",
            SKILL / "assets/style.png",
            *sorted((SKILL / "scripts").glob("*.py")),
            *sorted(data.rglob("*")),
        ]
        for f in files:
            if f.is_file() and not f.name.startswith("."):
                item = ZipInfo(f.relative_to(SKILL.parent).as_posix())
                item.external_attr = 0o100644 << 16
                archive.writestr(item, f.read_bytes(), compress_type=ZIP_DEFLATED)
    notice = (data / "NOTICE.md").read_text(encoding="utf-8")
    license_text = (data / "APL/english/ARPHICPL.TXT").read_text(encoding="utf-8")
    page = (browser / "template.html").read_text(encoding="utf-8")
    page = page.replace("__LICENSE__", html.escape(notice + "\n" + license_text))
    page = page.replace(
        "__FORMS__",
        json.dumps(FORMS, ensure_ascii=False, separators=(",", ":")).replace(
            "<", "\\u003c"
        ),
    )
    page = page.replace(
        "__DATA__",
        base64.b64encode((data / "notebook-medians.json.gz").read_bytes()).decode(),
    )
    page = page.replace("__SCRIPT__", (browser / "app.js").read_text(encoding="utf-8"))
    (dest / "notebook-handwriting.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    build(ROOT / "dist")
