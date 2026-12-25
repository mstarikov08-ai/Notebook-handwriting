# Notebook handwriting

Turn Russian, English, Hanzi and tone-marked pinyin into blue ballpoint notes. Download the [offline handwriting page](https://github.com/mstarikov08-ai/Notebook-handwriting/releases/latest/download/notebook-handwriting.html) for any chat app, or install the [Agent Skill ZIP](https://github.com/mstarikov08-ai/Notebook-handwriting/releases/latest/download/notebook-handwriting.zip) to generate files directly in an assistant with Python.

![Russian and English cursive, Chinese characters and pinyin written in blue on a square grid](.agents/skills/notebook-handwriting/assets/style.png)

[Full A4 page](examples/page-001.png) · [Print the PDF](examples/print.pdf) · [Read the input](examples/sample.txt) · [Compare 12 corrections](examples/scratch-outs.png)

## Choose your assistant

### Gemini chat, ChatGPT and other chat apps

1. Copy the [reusable prompt](prompt.txt) into your chat or the instructions for a [custom Gemini Gem](https://support.google.com/gemini/answer/15146780?hl=en). Ask for the text you want, including pinyin if needed.
2. Download [notebook-handwriting.html](https://github.com/mstarikov08-ai/Notebook-handwriting/releases/latest/download/notebook-handwriting.html) once. Open the saved file in a current browser. Replace the sample with your assistant’s text.
3. Choose plain or squared paper and A4 or US Letter. **Rewrite** varies the strokes. **Save PDF** exports all pages. **Save page as PNG** exports the selected page at 300 dpi.

The browser file works offline. It includes the same letter paths and Chinese stroke data as the skill, with its own pen simulation. It writes pinyin as pasted. Automatic readings, scratch-outs and reproducible numeric seeds are available in Python. The chat prompt alone prepares text when the assistant cannot run code.

### Claude

- **Claude chat** — Enable code execution and upload [notebook-handwriting.zip](https://github.com/mstarikov08-ai/Notebook-handwriting/releases/latest/download/notebook-handwriting.zip) as a [custom skill](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills). Use the release file, which contains one skill folder. GitHub’s source archive contains the entire project.
- **Claude Code** — Open a clone of this repository and type `/notebook-handwriting` followed by your request. For personal use across projects, extract the ZIP into `~/.claude/skills/` so [Claude Code](https://code.claude.com/docs/en/skills) can find `~/.claude/skills/notebook-handwriting/SKILL.md`. This also works on systems that do not preserve the repository’s symbolic link.

### Gemini CLI

Open this repository as a trusted workspace or install the skill across projects with the [Gemini CLI skills command](https://geminicli.com/docs/cli/skills/).

```sh
gemini skills install https://github.com/mstarikov08-ai/Notebook-handwriting.git --path .agents/skills/notebook-handwriting
gemini skills list
```

Ask Gemini to use the notebook-handwriting skill and supply your note.

### Codex and other agents

Open the repository in Codex and use `$notebook-handwriting`. For personal use, extract the ZIP into `~/.agents/skills/`. Other Agent Skills clients can use the same [skill folder](.agents/skills/notebook-handwriting). If your assistant supports Python attachments, give it the ZIP and ask it to extract the folder and follow `SKILL.md`.

### Try a request

> Use Notebook handwriting to write «Доброе утро», “Good morning” and 早上好 on separate lines. Add pinyin below the Chinese. Use clean squared A4 paper and return a PDF.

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

For a vector PDF without any package installs, run the following command directly from the repository root. Supply any desired pinyin in the text itself. This mode uses a smoother stroke and produces only a PDF.

```sh
python3 .agents/skills/notebook-handwriting/scripts/render.py examples/sample.txt --out output/vector --pdf-only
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

Rebuild the release ZIP and HTML in `dist/` with `python tools/package.py`. Run the tests with `python -m unittest discover -s tests -v`.
