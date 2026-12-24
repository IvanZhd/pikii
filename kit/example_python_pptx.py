"""Build a ПИК.ИИ deck from this kit with python-pptx:
    uv run --with python-pptx python example_python_pptx.py OUT.pptx
Every slide type is used once; replace the calls at the bottom with your content."""
import os, sys
from pptx import Presentation

KIT = os.path.dirname(os.path.abspath(__file__)) + '/'   # this kit folder
prs = Presentation(KIT + 'pikii-slides.pptx')
# 1. Remove the sample slides, keep the layouts.
ids = prs.slides._sldIdLst
for sid in list(ids):
    prs.part.drop_rel(sid.rId); ids.remove(sid)
layout = {l.name: l for l in prs.slide_layouts}

def slide(name, title, text=None, picture=None, note=None):
    s = prs.slides.add_slide(layout[name])
    s.shapes.title.text = title
    if text is not None or picture:
        body = s.placeholders[1]
        if picture:  # the picture takes the body's box; keep its own proportions
            box = (body.left, body.top, body.width, body.height)
            body._element.getparent().remove(body._element)
            pic = s.shapes.add_picture(picture, box[0], box[1], width=box[2])
            if pic.height > box[3]:
                ratio = box[3] / pic.height
                pic.height, pic.width = box[3], int(pic.width * ratio)
        else:
            body.text_frame.text = text[0]
            for line in text[1:]:
                body.text_frame.add_paragraph().text = line
    if note:
        s.notes_slide.notes_text_frame.text = note
    return s

slide('Cover', 'ИИ В ИНЖЕНЕРИИ', ['Как ИИ меняет работу инженера', 'на реальных проектах'])
slide('01 Раздел', 'Код пишется быстрее, отвечаем за него по-прежнему', ['Первый пункт', 'Второй пункт'])
slide('02 Раздел', 'Пример: картинка панели на месте текста', picture=KIT + 'photo-placeholder.png', note='Источник: пример.')
slide('Big number', '59 из 100', ['Одна строка пояснения.'], note='Источник: OpenAI, 23 фев. 2026.')
slide('Section', 'Главная мысль части одной фразой.')
slide('Closing', 'Технологии меняются. Люди остаются.', ['Вопросы — в чат встречи.'])
prs.save(sys.argv[1] if len(sys.argv) > 1 else 'example.pptx')
print(len(prs.slides), 'slides')
