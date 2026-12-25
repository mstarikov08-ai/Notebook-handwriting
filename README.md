# Notebook handwriting

A [Codex skill](.agents/skills/notebook-handwriting/SKILL.md) for writing Russian, English and Chinese notes in blue ballpoint. It draws joined cursive, simplified and traditional Hanzi, and tone-marked pinyin. Each run produces a print-ready PDF and one 300 dpi PNG per page. Everything runs locally after setup.

![Russian and English cursive, Chinese characters and pinyin written in blue on a square grid](.agents/skills/notebook-handwriting/assets/style.png)

[Full A4 page](examples/page-001.png) · [Print the PDF](examples/print.pdf) · [Read the input](examples/sample.txt) · [Compare 12 corrections](examples/scratch-outs.png)

## Use in Codex

Open this repository in Codex and start a new chat. Try one of these prompts.

- `$notebook-handwriting Напиши в клетку без исправлений «У окна лежит открытая тетрадь».`
- `$notebook-handwriting Write notes.txt on plain Letter paper with one crossed-out start.`
- `$notebook-handwriting Write 绿茶, 銀行 and 女儿 on separate lines, each followed by its pinyin. Use squared paper and no corrections.`

To use the skill across projects, copy the complete [notebook-handwriting folder](.agents/skills/notebook-handwriting), including its assets, into `~/.agents/skills/` and start a new session.

## Run locally

From the repository root, use Python 3.10 or later. These commands reproduce the example on A4 paper.

```sh
python3 -m venv .venv
. .venv/bin/activate
skill=.agents/skills/notebook-handwriting
python -m pip install -r "$skill/requirements.txt"
python "$skill/scripts/render.py" examples/sample.txt --out output/sample \
  --seed 17 --background grid --pinyin both --mistakes once
```

Open `output/sample/print.pdf` and print in colour at actual size. Use a fresh output directory for each run. Omit the seed for new handwriting. Save the reported seed and reuse it with the same input, settings, code and package versions to recreate a page.

| Option | What it does |
| --- | --- |
| `--paper a4` or `letter` | Select A4 (default) or US Letter. |
| `--background plain` or `grid` | Use white paper (default) or pale blue 5 mm squares. |
| `--mistakes off` | Keep a clean copy. Recommended for vocabulary drills. |
| `--mistakes once` | Cross out a short start and write the full word beside it if space permits. |
| `--mistakes occasional` | Default. About one false start per 70 eligible words. These need at least four initial letters. Hanzi are excluded. |

## Chinese and pinyin

The default `--pinyin off` writes your text as supplied, including existing tone marks. Choose `--pinyin both` to follow each line containing Hanzi with a Mandarin reading, or `--pinyin only` to replace the Hanzi. The reading uses spaces between syllables and preserves other text on the same line. Short, separate lines work best for vocabulary.

| Input | Added reading |
| --- | --- |
| 绿茶 | lǜ chá |
| 銀行 | yín háng |
| 女儿 | nǚ ér |
| 拼音 | pīn yīn |

Check readings before printing, especially names, neutral tones and characters with multiple pronunciations. Preview them with

```sh
python "$skill/scripts/render.py" examples/sample.txt --pinyin both --preview-text
```

For precise readings or word grouping, put the Hanzi and your own pinyin directly in the input, such as `女儿  nǚ'ér`, and leave automatic conversion off. The renderer accepts UTF-8 plain text, honours newlines, collapses horizontal whitespace and wraps Chinese between characters. It reports unsupported characters and overlong words before writing pages.

## How the pen works

The Russian paths in [pen.py](.agents/skills/notebook-handwriting/scripts/pen.py) approximate five photographed notebook pages. The slant, spacing, pressure, joins and loop lengths vary. The sample above was rendered with the skill. The source photos are excluded. English and pinyin letterforms are inferred. Hanzi use a smaller lean to keep dense characters readable.

The skill bundles 9,574 character and radical entries from [Make Me a Hanzi](https://github.com/skishore/makemeahanzi) under the [Arphic Public License](.agents/skills/notebook-handwriting/assets/hanzi/APL/english/ARPHICPL.TXT). See the [data notice](.agents/skills/notebook-handwriting/assets/hanzi/NOTICE.md) for provenance and modifications. Some rare characters are missing. [pypinyin](https://github.com/mozillazg/python-pinyin) supplies readings. [OpenCC](https://github.com/yichen0831/opencc-python) converts traditional characters for dictionary lookup only.

Run the tests with `python -m unittest discover -s tests -v`.
