"""Shape words, add optional readings and measure ink before wrapping."""

import gzip
import json
import random
import re
import unicodedata
from functools import cache
from pathlib import Path
from typing import NamedTuple

from pen import FORMS

HAN = r"[⺀-⻿〇㐀-䶿一-鿿]"
OPEN = "《〈【（「“‘"
CLOSE = "。．，、！：；？）》〉】」”’…"
UNITS = re.compile(f"{HAN}|[{OPEN + CLOSE}]|[^⺀-⻿〇㐀-䶿一-鿿{OPEN + CLOSE}\\s]+")
MM = 3.2  # pen units per millimetre


@cache
def hanzi():
    path = Path(__file__).resolve().parents[1] / "assets/hanzi/notebook-medians.json.gz"
    with gzip.open(path, "rt", encoding="utf-8") as src:
        return json.load(src)["strokes"]


@cache
def lookup_converter():
    from opencc import OpenCC

    return OpenCC("t2s")


def reading(line):
    from pypinyin import Style, lazy_pinyin

    def convert(match):
        # Look up phrases like 銀行 through the simplified dictionary.
        # The source line and its glyphs are never converted.
        lookup = lookup_converter().convert(match[0])
        syllables = lazy_pinyin(lookup, style=Style.TONE, strict=True)
        if any(re.search(HAN, item) for item in syllables):
            raise ValueError(f"Supply a manual reading for {match[0]}")
        return " ".join(syllables)

    # Avoid merging an adjacent English word or number into a syllable.
    result = []
    cursor = 0
    for match in re.finditer(HAN + "+", line):
        a, b = match.span()
        result.append(line[cursor:a])
        if a and line[a - 1].isalnum():
            result.append(" ")
        result.append(convert(match))
        if b < len(line) and line[b].isalnum():
            result.append(" ")
        cursor = b
    return "".join(result) + line[cursor:]


def prepare(text, pinyin):
    text = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))
    if not text.strip():
        raise ValueError("The note is empty.")
    result = []
    for line in text.splitlines():
        if pinyin == "both":
            result.append(line)
            if re.search(HAN, line):
                result.append(reading(line))
        else:
            result.append(reading(line) if pinyin == "only" else line)
    for line in result:
        for i, char in enumerate(line):
            if char in EXTRA_MARKS and (
                i == 0 or line[i - 1] not in FORMS or not line[i - 1].isalpha()
            ):
                raise ValueError("A combining accent needs a preceding letter.")
    missing = {
        c
        for c in "".join(result)
        if not c.isspace()
        and c not in EXTRA_MARKS
        and c not in FORMS
        and c not in hanzi()
    }
    if missing:
        raise ValueError("Unsupported characters: " + " ".join(sorted(missing)))
    return result


class Stroke(NamedTuple):
    points: list
    weight: float

    def shift(self, x, y=0):
        return Stroke([(a + x, b + y) for a, b in self.points], self.weight)


def ideograph(c, rng):
    # The source square spans -124..900 with y pointing up. Keep a much
    # smaller lean than in cursive to protect dense enclosures.
    paths = hanzi()[c]
    size = rng.uniform(19.3, 20.6)
    lean = rng.uniform(0.07, 0.17)
    slope = rng.uniform(-0.015, 0.06)
    load = rng.uniform(0.89, 1.04) * max(0.68, 1.01 - 0.014 * len(paths))
    result = []
    for path in paths:
        pts = []
        for x, y in path:
            a = (x - 512) * size / 1024
            b = (y - 388) * size / 1024
            pts.append(
                (
                    10 + a + lean * b + rng.gauss(0, 0.09),
                    -8 - b - slope * a + rng.gauss(0, 0.09),
                )
            )
        result.append(Stroke(pts, load))
    return result


EXTRA_MARKS = {
    "\u0301": ((-2, 0), (2, 3)),
    "\u0300": ((-2, 3), (2, 0)),
    "\u0304": ((-3, 0), (3, 0)),
    "\u030c": ((-3, 2), (0, 0), (3, 2)),
}


def cursive(word, rng):
    """Shear local pen paths around the baseline. Join before adding dots."""
    pen = []
    x = drift = 0
    slant = rng.uniform(0.54, 0.77)
    height = rng.uniform(0.93, 1.07)
    speed = rng.uniform(0.94, 1.07)
    load = rng.uniform(0.89, 1.09)
    mark_x = mark_y = 0
    previous = None
    exit_point = None
    for i, c in enumerate(word):
        if c in EXTRA_MARKS:
            pen.append(
                Stroke([(mark_x + u, mark_y - v) for u, v in EXTRA_MARKS[c]], load)
            )
            continue
        if pen and (
            not c.isalpha()
            or not word[i - 1].isalpha()
            and word[i - 1] not in EXTRA_MARKS
        ):
            x = max(x, max(a for stroke in pen[-4:] for a, b in stroke.points) + 1.4)
        choices = FORMS[c]
        form = rng.choice(choices)
        if form is previous and len(choices) > 1:
            form = rng.choice([f for f in choices if f is not form])
        previous = form
        drift = max(-1.25, min(1.25, 0.68 * drift + rng.gauss(0, 0.47)))
        sy = height * rng.uniform(0.89, 1.1)
        sx = speed * rng.uniform(0.89, 1.1)
        tilt = slant + rng.gauss(0, 0.056)
        if not c.isalpha() or c.isupper():
            tilt *= 0.35 if not c.isalpha() else 0.72
        # A tall preceding loop (especially l in lǜ) must not run through
        # the two dots or the tone. Reserve room above the short letters.
        if pen and c in "āáǎàēéěèīíǐìōóǒòūúǔùüǖǘǚǜёйi":
            right = max(
                (a for s in pen[-4:] for a, b in s.points if b < -11), default=x - 6
            )
            x = max(x, right + 2.7 - sx * (form.advance * 0.48 - 3) - tilt * sy * 9.5)
        deep = rng.uniform(0.8, 1.06)
        high = rng.uniform(0.87, 1.06)
        mark_x = x + sx * form.advance * 0.48 + tilt * sy * 9
        mark_y = drift - sy * (21 if c.isupper() else 17 if c == "ê" else 14)
        paths = []
        for route in form.paths:
            pts = []
            # Tone ticks sit above the vowel, with less shear than a stem.
            accent = (
                route is not form.paths[0]
                and min(y for _, y in route) >= 13
                and c not in "ТTПFZГБI"
            )
            for u, v in route:
                v = sy * (v + max(0, v - 10) * (high - 1) + min(0, v) * (deep - 1))
                pts.append(
                    (
                        x
                        + u * sx
                        + tilt
                        * (min(v, sy * (16 if c.isupper() else 9.5)) if accent else v)
                        + rng.gauss(0, 0.21),
                        drift - v + rng.gauss(0, 0.23),
                    )
                )
            paths.append(pts)
        if exit_point and form.entry is not None and rng.random() < 0.96:
            target = paths[0][form.entry]
            dx, dy = target[0] - exit_point[0], target[1] - exit_point[1]
            if -1.5 < dx < 16 and -14 < dy < 5:
                mid = (
                    exit_point[0] + 0.48 * dx,
                    exit_point[1] + 0.48 * dy + rng.uniform(-0.25, 0.65),
                )
                pen.append(Stroke([exit_point, mid, target], load * 0.82))
        exit_point = paths[0][-1] if c.isalpha() and paths[0][-1][1] > -6 else None
        if exit_point and i == len(word) - 1 and c.islower() and rng.random() < 0.46:
            paths[0].append(
                (
                    exit_point[0] + rng.uniform(1, 4),
                    exit_point[1] + rng.uniform(-1.7, 1),
                )
            )
        pen.extend(Stroke(p, load) for p in paths)
        x += form.advance * sx + rng.uniform(-0.55, 0.48)
        if c.isupper() or not c.isalpha():
            x += 1.3
        if c in "ǖǘǚǜüǕǗǙǛÜ" or (i + 1 < len(word) and word[i + 1] in "дзурфygpj"):
            x += 0.65
    return pen


def extent(strokes):
    xs = [x for stroke in strokes for x, _ in stroke.points]
    return min(xs), max(xs)


def scratch(width, rng):
    """Fast narrow loops across a false start, followed by a return slash."""
    n = max(3, round(width / rng.uniform(6, 9)))
    top = rng.uniform(-14, -10)
    path = []
    for i in range(n):
        x = (i + 0.5) * width / n
        path.extend(
            [
                (x - 4 + rng.uniform(-2, 1), rng.uniform(-2, 3)),
                (x + 4 + rng.uniform(-1, 2), top + rng.uniform(-2, 2)),
                (x + 6, top + 3),
                (x + 1, rng.uniform(-2, 2)),
            ]
        )
    return [
        Stroke(path, 0.92),
        Stroke(
            [
                (width + 2, rng.uniform(-9, -4)),
                (0.43 * width, -5),
                (-1, rng.uniform(-5, 1)),
            ],
            1,
        ),
    ]


def groups(line):
    """Allow breaks between Hanzi, keeping opening and closing marks attached."""
    result = []
    prev_end = 0
    for match in UNITS.finditer(line):
        token = match[0]
        spaced = match.start() > prev_end
        if result and (token[0] in CLOSE or result[-1][0][-1] in OPEN):
            result[-1] = (result[-1][0] + token, result[-1][1])
        else:
            result.append((token, spaced))
        prev_end = match.end()
    return result


def shape(token, rng):
    pieces = re.split("(" + HAN + ")", token)
    strokes = []
    cursor = 0
    for piece in filter(None, pieces):
        if len(piece) == 1 and piece not in FORMS:
            paths = ideograph(piece, rng)
            strokes.extend(p.shift(cursor) for p in paths)
            cursor += 21
        else:
            paths = cursive(piece, rng)
            lo, hi = extent(paths)
            strokes.extend(p.shift(cursor - lo) for p in paths)
            cursor += hi - lo + 2
    return cursor - 1, strokes


def layout(lines, width, rng, mistakes):
    tokens = [groups(line) for line in lines]
    edits = random.Random(rng.getrandbits(64))
    candidates = [
        (i, j)
        for i, line in enumerate(tokens)
        for j, (t, _) in enumerate(line)
        if re.match(r"[^\W\d_]{4}", t) and not re.search(HAN, t)
    ]
    edits.shuffle(candidates)
    quota = {
        "off": 0,
        "once": 1,
        "occasional": int(len(candidates) / 70 + edits.random()),
    }[mistakes]
    additions = {}
    for i, j in candidates:
        if len(additions) >= quota:
            break
        t = tokens[i][j][0]
        prefix = t[: edits.randint(2, 3)]
        length, marks = shape(prefix, edits)
        marks += scratch(length, edits)
        lo, hi = extent(marks)
        additions[i, j] = (hi - lo + 10, [s.shift(-lo) for s in marks])
    rows = []
    count = 0
    for i, line in enumerate(tokens):
        row = []
        x = 0
        for j, (token, spaced) in enumerate(line):
            advance, strokes = shape(token, rng)
            if advance > width:
                raise ValueError(f"Split the overlong word: {token[:60]}")
            if (i, j) in additions:
                dx, marks = additions[i, j]
                if advance + dx <= width:
                    strokes = marks + [p.shift(dx) for p in strokes]
                    advance += dx
                    count += 1
            if row:
                x += rng.uniform(12, 21) if spaced else 1
                if x + advance > width:
                    rows.append(row)
                    row = []
                    x = 0
            row.extend(p.shift(x) for p in strokes)
            x += advance
        rows.append(row)
    return rows, count
