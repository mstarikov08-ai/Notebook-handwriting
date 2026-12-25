---
name: notebook-handwriting
description: Render printable blue cursive in the Notebook handwriting style. Use for notebook-handwriting, наклонный почерк в клетку, handwritten Russian or English notes, or Chinese study sheets with Hanzi and tone-marked pinyin. Exports a PDF and 300 dpi PNG pages.
---

# Notebook handwriting

Use the bundled pen renderer. Work from this skill directory and put the input and output in the user's working area.

1. Save UTF-8 plain text. Preserve the wording, language, case, punctuation, numbering and line breaks. If no text or topic is available, ask what to write. Wrap prose naturally and use explicit lines for lists. Horizontal whitespace collapses. Keep each Chinese example on a separate short line when pairing it with a reading.
2. Use Python 3.10+ with the packages in `requirements.txt`. If needed, create a virtual environment in the working area and run `python -m pip install -r requirements.txt` there with the path to this skill's requirements file.
3. Render to a fresh destination. For a Chinese vocabulary sheet with both writing systems, run

   ```sh
   python scripts/render.py /absolute/path/note.txt --out /absolute/path/pages --background grid --pinyin both --mistakes off
   ```

   - Omit `--pinyin` for faithful transcription, including when the user has supplied both forms. Keep simplified or traditional characters as written. For Hanzi input, `--pinyin both` adds a reading after each Chinese source line and `--pinyin only` replaces Hanzi with readings. Other text on the same line is repeated in paired mode. For word-grouped pinyin or custom pronunciations, write the requested lines explicitly and use the default mode.
   - Review generated readings in context, particularly proper names, neutral tones and characters with multiple readings such as 行, 长 and 都. To inspect them as text, run `python scripts/render.py /absolute/path/note.txt --pinyin both --preview-text`. Correct errors in a separate paired text file and render with `--pinyin off`.
   - Use `--background grid` for the photographed 5 mm square style. The default is white A4. Choose `--paper letter` for US Letter. Use plain paper mode when printing onto a real notebook grid.
   - For clean copy or language drills use `--mistakes off`. Default `occasional` adds about one crossed-out start per 70 eligible alphabetic words. Use `once` for one when a word and its false start fit. Hanzi stay intact. Check the reported count.
   - Record the printed seed. Reuse it with `--seed` and the same environment, input and options to reproduce a page. Otherwise each run varies.
4. Inspect the pages against [the rendered sample](assets/style.png). Check narrow right-leaning joins, tall в, long loops under д, у and з, distinct tone marks, the two dots on ü, legible Hanzi, and the complete word after any correction. Check page breaks and margins. Try another seed if a join obscures a letter. Report unsupported characters or overlong tokens and preserve the original wording.
5. Return the PDF, PNGs, seed and page size. Recommend printing in colour at actual size. The Russian cursive approximates the photographed hand. English and pinyin are inferred, and Hanzi use [bundled stroke data](assets/hanzi/NOTICE.md) with the same pen.
