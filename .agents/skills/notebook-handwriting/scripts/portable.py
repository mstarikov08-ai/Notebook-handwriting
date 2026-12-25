"""Small vector PDF backend for Python runtimes without third-party packages."""

from pathlib import Path
from zlib import compress

from hand import MM


def content(strokes, paper, background, curve):
    width, height = paper
    scale = 72 / (25.4 * MM)
    ops = [f"{scale} 0 0 {-scale} 0 {height * 72 / 25.4} cm", "1 J 1 j"]
    if background == "grid":
        ops.append("0.65 0.816 0.87 RG 0.5 w")
        right, base = ((int(mm // 5) - 2) * 5 * MM for mm in paper)
        for x in range(10, int(width // 5) * 5 - 9, 5):
            ops.append(f"{x * MM} {10 * MM} m {x * MM} {base} l S")
        for y in range(10, int(height // 5) * 5 - 9, 5):
            ops.append(f"{10 * MM} {y * MM} m {right} {y * MM} l S")
    ops.append("0.17 0.21 0.49 RG")
    for stroke in strokes:
        path = iter(curve(stroke.points))
        x, y = next(path)
        ops.append(f"{0.83 * stroke.weight:.3f} w {x:.2f} {y:.2f} m")
        ops.extend(f"{x:.2f} {y:.2f} l" for x, y in path)
        ops.append("S")
    return compress("\n".join(ops).encode("ascii"))


def write_pdf(path: Path, pages, paper, background, curve):
    # All streams contain drawing commands only. No font or text encoding needed.
    width, height = (mm * 72 / 25.4 for mm in paper)
    offsets = {}
    kids = []
    with path.open("xb") as file:

        def record(num, body):
            offsets[num] = file.tell()
            file.write(f"{num} 0 obj\n".encode() + body + b"\nendobj\n")

        file.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        record(1, b"<< /Type /Catalog /Pages 2 0 R >>")
        for index, strokes in enumerate(pages):
            num = 3 + 2 * index
            kids.append(f"{num} 0 R")
            record(
                num,
                (
                    f"<< /Type /Page /Parent 2 0 R /Resources << >> "
                    f"/MediaBox [0 0 {width:.4f} {height:.4f}] /Contents {num + 1} 0 R >>"
                ).encode(),
            )
            stream = content(strokes, paper, background, curve)
            record(
                num + 1,
                f"<< /Filter /FlateDecode /Length {len(stream)} >>\nstream\n".encode()
                + stream
                + b"\nendstream",
            )
        record(
            2,
            f"<< /Type /Pages /Count {len(kids)} /Kids [{' '.join(kids)}] >>".encode(),
        )
        start = file.tell()
        size = len(offsets) + 1
        file.write(f"xref\n0 {size}\n0000000000 65535 f \n".encode())
        for i in range(1, size):
            file.write(f"{offsets[i]:010} 00000 n \n".encode())
        file.write(
            f"trailer\n<< /Size {size} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()
        )
    return len(kids)
