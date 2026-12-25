"""Write a UTF-8 note as blue ballpoint PNG pages and a printable PDF."""

import argparse
import math
import random
from itertools import pairwise
from pathlib import Path

from hand import MM, Stroke, layout, prepare
from portable import write_pdf

PAPER = {"a4": (210, 297), "letter": (215.9, 279.4)}
DPI = 300
SCALE = DPI * 2 / (25.4 * MM)
GRID = 5 * MM


def pages(rows, paper, rng):
    height = paper[1]
    limit = (height - 12) * MM
    baseline = 5 * GRID
    occupied = {}
    page = []
    for row in rows:
        if not row:
            baseline += 2 * GRID
            continue
        left = rng.uniform(15, 18) * MM
        phase = rng.random() * math.tau
        slope = rng.uniform(-0.003, 0.003)

        def adjust(x, y, left=left, slope=slope, phase=phase):
            return left + x, y + slope * x + 0.74 * math.sin(
                phase + x / 47
            ) + 0.32 * math.sin(x / 12 + phase)

        adjusted = []
        for s in row:
            points = [adjust(x, y) for x, y in s.points]
            adjusted.append(Stroke(points, s.weight))
        # Reserve vertical clearance per narrow strip including the segments
        # between points. A low loop only affects the lettering beneath it.
        top, bottom = {}, {}
        for stroke in adjusted:
            for (x, y), (xx, yy) in pairwise(stroke.points):
                for k in range(int(min(x, xx) // 4), int(max(x, xx) // 4) + 1):
                    top[k] = min(top.get(k, 0), y, yy)
                    bottom[k] = max(bottom.get(k, 0), y, yy)
        if any(occupied.get(k, 0) + 2.5 > baseline + y for k, y in top.items()):
            baseline += GRID
        if baseline + max(bottom.values()) > limit:
            if page:
                yield page
            page = []
            occupied = {}
            baseline = 5 * GRID
        occupied.update({k: baseline + v for k, v in bottom.items()})
        page.extend(s.shift(0, baseline) for s in adjusted)
        baseline += 2 * GRID
    if page:
        yield page


def curve(points):
    """Round corners using local quadratic arcs and preserve sharp reversals."""
    start = points[0]
    yield start
    for a, b, c in zip(points, points[1:], points[2:]):
        lengths = math.dist(a, b) * math.dist(b, c)
        dot = (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1])
        f = 0.09 if dot < -0.68 * lengths else 0.42
        p = (b[0] + f * (a[0] - b[0]), b[1] + f * (a[1] - b[1]))
        q = (b[0] + f * (c[0] - b[0]), b[1] + f * (c[1] - b[1]))
        yield p
        for i in range(1, 7):
            t = i / 6
            yield tuple(
                (1 - t) ** 2 * u + 2 * t * (1 - t) * v + t * t * w
                for u, v, w in zip(p, b, q)
            )
    yield points[-1]


def draw_stroke(mask, stroke, rng):
    from PIL import Image, ImageChops, ImageDraw

    pts = list(curve(stroke.points))
    x0 = int(min(x for x, y in pts) * SCALE) - 12
    y0 = int(min(y for x, y in pts) * SCALE) - 12
    x1 = int(max(x for x, y in pts) * SCALE) + 13
    y1 = int(max(y for x, y in pts) * SCALE) + 13
    patch = Image.new("L", (x1 - x0, y1 - y0))
    draw = ImageDraw.Draw(patch)
    load = rng.uniform(0.9, 1.08)
    length = sum(math.dist(a, b) for a, b in pairwise(pts))
    progress = 0
    last = None
    phase = rng.uniform(0, math.tau)
    for a, b in pairwise(pts):
        span = math.dist(a, b)
        n = max(1, math.ceil(span * 2.7))
        for i in range(n + 1):
            t = i / n
            d = progress + span * t
            wobble = 0.105 * math.sin(0.84 * d + phase) + 0.055 * math.cos(1.7 * d)
            x = round((a[0] + t * (b[0] - a[0]) + wobble) * SCALE) - x0
            y = (
                round((a[1] + t * (b[1] - a[1]) + 0.065 * math.sin(phase + d)) * SCALE)
                - y0
            )
            load = 0.90 * load + 0.1 + rng.uniform(-0.057, 0.057)
            fade = min(1, 0.62 + min(d, length - d) / 3) if length > 4 else 1
            strength = load * stroke.weight * fade * (1.09 if b[1] > a[1] else 0.92)
            r = max(0.8, 0.41 * SCALE * strength)
            level = min(255, int(222 * strength) + rng.randint(-10, 10))
            if last:
                draw.line([last, (x, y)], level, width=round(r * 2))
            draw.ellipse((x - r, y - r, x + r, y + r), level)
            last = (x, y)
        progress += span
    box = x0, y0, x1, y1
    old = mask.crop(box)
    mask.paste(
        Image.blend(
            ImageChops.lighter(old, patch), ImageChops.screen(old, patch), 0.38
        ),
        box,
    )


def sheet(strokes, paper, rng, background):
    from PIL import Image, ImageDraw

    dims = tuple(round(mm * DPI / 25.4) for mm in paper)
    ink = Image.new("L", tuple(2 * v for v in dims))
    for stroke in strokes:
        draw_stroke(ink, stroke, rng)
    ink = ink.resize(dims, Image.Resampling.LANCZOS)
    # Paper tooth interrupts the dark core of a ballpoint stroke.
    pixels = bytearray(ink.tobytes())
    for i, alpha in enumerate(pixels):
        if alpha > 28:
            pixels[i] = min(255, round(alpha * rng.uniform(0.84, 1.13)))
    ink = Image.frombytes("L", dims, bytes(pixels))
    paper_image = Image.new("RGB", dims, "white")
    if background == "grid":
        draw = ImageDraw.Draw(paper_image)
        step = DPI * 5 / 25.4
        for axis in (0, 1):
            for i in range(2, math.floor(paper[axis] / 5) - 1):
                line = [
                    (round(i * step), round(2 * step)),
                    (round(i * step), round((int(paper[1 - axis] / 5) - 2) * step)),
                ]
                draw.line(
                    line if axis == 0 else [(v, u) for u, v in line],
                    (166, 208, 222),
                    width=2,
                )
    paper_image.paste((32, 42, 113), (0, 0, *dims), ink)
    return paper_image


def render(
    text,
    out,
    seed,
    paper="a4",
    background="plain",
    mistakes="occasional",
    pinyin="off",
    pdf_only=False,
):
    lines = prepare(text, pinyin)
    size = PAPER[paper]
    rng = random.Random(seed)
    rows, count = layout(lines, (size[0] - 34) * MM, rng, mistakes)
    out = Path(out)
    pdf = out / "print.pdf"
    if pdf.exists() or any(out.glob("page-*.png")):
        raise ValueError("Choose a fresh output directory to avoid overwriting pages.")
    out.mkdir(parents=True, exist_ok=True)
    if pdf_only:
        rng.getrandbits(64)  # Keep the same line placement as the raster backend.
        write_pdf(pdf, pages(rows, size, rng), size, background, curve)
        return [], count
    from reportlab.pdfgen.canvas import Canvas

    physical = tuple(mm * 72 / 25.4 for mm in size)
    doc = Canvas(str(pdf), pagesize=physical, invariant=True)
    doc.setTitle("Notebook handwriting")
    paths = []
    ink = random.Random(rng.getrandbits(64))
    for index, strokes in enumerate(pages(rows, size, rng), 1):
        path = out / f"page-{index:03d}.png"
        sheet(strokes, size, ink, background).save(path, dpi=(DPI, DPI))
        doc.drawImage(str(path), 0, 0, *physical)
        doc.showPage()
        paths.append(path)
    doc.save()
    return paths, count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--preview-text",
        action="store_true",
        help="Print the prepared text for review without rendering.",
    )
    parser.add_argument(
        "--pdf-only",
        action="store_true",
        help="Draw a vector PDF without Pillow or ReportLab. Supply pinyin directly for a dependency-free run.",
    )
    parser.add_argument("--paper", choices=PAPER, default="a4")
    parser.add_argument(
        "--seed", type=int, default=random.SystemRandom().getrandbits(48)
    )
    parser.add_argument("--background", choices=("grid", "plain"), default="plain")
    parser.add_argument(
        "--mistakes", choices=("off", "once", "occasional"), default="occasional"
    )
    parser.add_argument(
        "--pinyin",
        choices=("off", "both", "only"),
        default="off",
        help="Keep input as written (off), add a reading after each Chinese line (both), or replace Hanzi with readings (only).",
    )
    args = vars(parser.parse_args())
    try:
        text = args.pop("input").read_text(encoding="utf-8-sig")
        if args.pop("preview_text"):
            print(*prepare(text, args["pinyin"]), sep="\n")
            return
        if args["out"] is None:
            parser.error("--out is required when rendering")
        paths, count = render(text, **args)
    except ModuleNotFoundError as error:
        parser.error(
            f"Missing {error.name}. Install requirements.txt or supply the readings in the input and run --pdf-only --pinyin off."
        )
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(
        f"Seed {args['seed']} | {len(paths)} PNG page(s) | {count} correction(s) | {args['out'] / 'print.pdf'}"
    )


if __name__ == "__main__":
    main()
