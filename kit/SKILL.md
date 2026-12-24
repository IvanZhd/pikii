---
name: pik-slides
description: Build or restyle a ПИК.ИИ (Samara University lab) presentation in the lab's brand from this kit — PowerPoint layouts, colours, type scale, chart and scheme rules, and a check. Use when asked for a ПИК.ИИ deck, slides for a ПИК.ИИ meeting, or slides "in the ПИК.ИИ style".
---

# ПИК.ИИ slides

The kit folder holds the template, sample slides, the brand book and a working python-pptx example. The deck
must look like one series with the meeting poster: navy text, light-blue cards, one orange accent, dense pages.

## Files

- `pikii-slides.pptx` — open this, not a blank deck: it carries every layout. Its sample slides are removed in code.
- `pikii-template.potx` — the same layouts as a template, for PowerPoint users.
- `example_python_pptx.py` — tested builder: drops the samples, adds slides by layout, fills title and body,
  puts a picture in the body box, writes speaker notes. Start from it.
- `pikii-brandbook.pdf` — the full rules. `../brand/tokens.json` — exact colours and sizes (in a release ZIP: `tokens.json`).

## Layouts (python-pptx: `{l.name: l for l in prs.slide_layouts}`; title = `shapes.title`, body = `placeholders[1]`)

| Layout | Use | Body |
| --- | --- | --- |
| `Cover` | First slide. Title in CAPITALS typed as text; body = subtitle in two short paragraphs | The poster parts (badge, questions, speaker, date) are in the layout: change them in Slide Master or rebuild with `event.json` |
| `Talk content` | Content without a section label | Text, table or one picture |
| `01 Раздел` … `05 Раздел` | Content inside a part of the meeting (orange section label) | One full-width panel picture, or short text |
| `Big number` | One strong fact: title is the number («59 из 100») | One line of explanation |
| `Section` | One sentence: the main idea of a part | none |
| `Closing` | Motto «Технологии меняются. Люди остаются.» | Invitation to questions |

Body box on content layouts: x 0.6 in, y 1.32 in, 12.13 × 5.73 in. A panel picture is 12.1 × 5.25 in, 16 : 7.

## Rules (from the brand book)

1. Title is a conclusion, not a topic: «Код пишется быстрее, отвечаем за него по-прежнему», not «Скорость разработки». At most about 58 characters at 26 pt.
2. Dense: one panel per slide with two or three charts or a screenshot plus a scheme. No near-empty slides, no decorative pictures. Real things only: real UI, real folders, real numbers.
3. Every number has a source in the speaker notes; the same number is identical on every slide.
4. Colours (hex): text `092B48`/`14324D`, grey `546F83`, cards `F0F7FA` (no outline), card accent bar `087CA6`, hairlines `D3E4EC`. Orange `FF7800` only for marks (underline, bullet, badge); orange data accent `E86C00`, one per chart; small orange text `C25400`.
5. Type: Inter. Title 26 pt Bold, text 16, captions 12, section label 11 Bold capitals; in charts 9–14 pt; code and technology names never below 8.5 pt. Text never shrinks to fit — shorten it.
6. Charts: start grey, colour only the data the title talks about; no chart title, frame, axes or gridlines; label data directly; bars from zero; vector (SVG) in true proportions.
7. Schemes: each node = component (bold) + what it does (grey) + real technology names as monospace chips; one highlighted navy node; parallel parts side by side, steps top to bottom.
8. Russian typography: «ёлочки», em dash «—», ranges «3–4», decimal comma «59,4%», space in thousands «10 127», round as people speak.

Matplotlib start for a chart in the brand:

```python
plt.rcParams.update({'font.family': 'Inter', 'font.size': 10, 'text.color': '#14324D',
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False,
                     'axes.grid': False, 'svg.fonttype': 'path'})
GREY, ACCENT, NAVY = '#546F83', '#E86C00', '#092B48'   # bars grey, the one that matters ACCENT
```

## Check before handing over

1. Render to PDF (PowerPoint, Keynote or LibreOffice) and look at every page next to the poster.
2. No text overflows its box; nothing sits outside the 0.6 in side margins.
3. One orange accent per slide; every number has a note; the title of each slide reads as a conclusion.
4. Run the brand check on the exported PDF and on the PPTX; both must report 0 findings:

   ```
   uv run pikii.py check deck.pdf deck.pptx --json      # in the pikii repository: uv run tools/pikii.py …
   ```

   It checks page size, fonts, sizes, colours, contrast against what is drawn behind the text, margins,
   picture proportions and headline length. Each finding has `slide`, `kind`, `message` and `fix`:
   apply the fix, export again, check again until the list is empty. `uv run pikii.py rules` prints
   the whole brand (tokens.json and this file) as JSON. Without uv: `pip install pymupdf`, then `python3 pikii.py`.

## Запрос для чата (copy into ChatGPT, Claude, DeepSeek or GigaChat)

```
Ты готовишь слайды для встречи лаборатории ПИК.ИИ (Самарский университет; слушатели — студенты,
молодые специалисты, школьники). Тема: <тема>. Длительность: <минут>. Материалы ниже.

Верни список слайдов. Для каждого:
1. Макет: Cover, Talk content, 01 Раздел…05 Раздел, Big number, Section или Closing.
2. Заголовок — вывод, а не тема, до 58 знаков.
3. Содержание: что именно на слайде — какой график (по каким данным, что выделено оранжевым),
   какой скриншот, какая схема (узлы: компонент — что делает — технологии), или короткий текст.
4. Заметка: источник каждой цифры и что сказать вслух (2–3 предложения).

Правила: один слайд — одна мысль; плотно, без пустых слайдов; только реальные данные из материалов,
ничего не придумывай — если цифры нет, напиши «нужна цифра»; русская типографика («ёлочки», «—»,
десятичная запятая); простой язык, термин при первом появлении поясни.

Материалы:
<вставьте тексты, цифры, ссылки>
```
