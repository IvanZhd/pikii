"""Draw the visual brand book pages from brand/tokens.json: brandbook_panels.py OUT_DIR

Each page is one panel (12.1 x 5.25 in, the body of a content slide) rendered by headless Chrome at 2.5x.
1 in = 100 px here, so a style of N pt is drawn at N * 100 / 72 px: the specimens are true slide size.
Every colour, size and spacing comes from tokens.json; reference pictures are real (brand/visual/src).
"""
import html, json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOK = json.load(open(ROOT / 'brand' / 'tokens.json', encoding='utf-8'))
C = {k: '#' + v['hex'] for k, v in TOK['color'].items() if isinstance(v, dict)}
ST = TOK['text_styles']
COMP = TOK['components']
SRC = ROOT / 'brand' / 'visual' / 'src'
FONTS = Path.home() / 'Repo' / 'leodoc' / 'assets' / 'fonts'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
W, H = 1210, 525
e = html.escape
NAMES = {'night': 'Ночь', 'navy': 'Тёмно-синий', 'blue': 'Сине-бирюзовый', 'orange': 'Оранжевый афиши',
         'orange_deep': 'Оранжевый данных', 'orange_text': 'Оранжевый текста', 'ink': 'Текст', 'grey': 'Серый',
         'line': 'Линия', 'surface': 'Карточка', 'surface_2': 'Карточка малая', 'white': 'Белый',
         'on_dark_dim': 'Светлый на ночном', 'teal_light': 'Разделитель на ночном'}
ROLE = {'night': 'заголовки, полоса даты, финал; тёмный цвет афиши', 'blue': 'полосы карточек, ссылки, второй акцент',
        'orange': 'только знаки: подчёркивание, плашка, маркер', 'surface': 'карточки и панели, без обводки',
        'navy': 'выделенный узел схемы', 'orange_deep': 'один выделенный столбец, большая цифра',
        'orange_text': 'мелкий оранжевый текст: метки', 'ink': 'основной текст', 'grey': 'подписи, остальные данные',
        'line': 'тонкие линии и таблицы', 'surface_2': 'полоса девиза, малые карточки', 'teal_light': 'разделители на ночном'}
WEIGHT = {400: 'Regular', 500: 'Medium', 600: 'SemiBold', 700: 'Bold'}


def px(pt):
    return pt * 100 / 72


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def num(x, d=1):
    return f'{x:.{d}f}'.replace('.', ',')


def css(s, scale=1.0):
    """CSS for a named text style at true slide size (times scale)."""
    fam = 'Menlo,monospace' if 'Menlo' in s['font'] else 'Inter'
    return (f"font-family:{fam};font-weight:{s['weight']};font-size:{px(s['size_pt']) * scale:.1f}px;"
            f"line-height:{s['line']};color:{C[s['color']]};{'font-style:italic;' if s['italic'] else ''}")


def spec(s):
    w = WEIGHT[s['weight']] + (' Italic' if s['italic'] else '')
    font = 'Mono' if 'Menlo' in s['font'] else s['font']
    return f"{font} {w} · {num(s['size_pt'], 1 if s['size_pt'] % 1 else 0)} пт / {num(s['line'], 2).rstrip('0').rstrip(',')} · {NAMES[s['color']]}"


def head(t, extra=''):
    return f'<div class="ph" style="{extra}">{e(t)}</div>'


def img(name):
    return f'file://{(SRC / name).resolve()}'


BASE = f'''
@font-face{{font-family:Inter;src:url(file://{FONTS}/Inter-Regular.ttf);font-weight:400}}
@font-face{{font-family:Inter;src:url(file://{FONTS}/Inter-SemiBold.ttf);font-weight:600}}
@font-face{{font-family:Inter;src:url(file://{FONTS}/Inter-Bold.ttf);font-weight:700}}
@font-face{{font-family:Inter;src:url(file://{FONTS}/Inter-BoldItalic.ttf);font-weight:700;font-style:italic}}
*{{box-sizing:border-box}} html,body{{margin:0;background:#fff}}
body{{width:{W}px;height:{H}px;overflow:hidden;font-family:Inter;color:{C["ink"]};font-size:{px(9.5):.1f}px}}
.ph{{font-weight:600;font-size:{px(11):.1f}px;color:{C["night"]};padding-bottom:5px;border-bottom:1px solid {C["line"]};margin-bottom:10px}}
.card{{background:{C["surface"]};border-radius:{COMP["card"]["radius"] * 100:.0f}px;padding:{COMP["card"]["padding"] * 100:.0f}px}}
.bar{{border-left:5px solid {C["blue"]}}}
.g{{color:{C["grey"]}}} .s{{font-size:{px(8.6):.1f}px;color:{C["grey"]}}}
.mono{{font-family:Menlo,monospace}}
.ok{{color:{C["code_add"]};font-weight:600}} .no{{color:{C["code_del"]};font-weight:600}}
.mk{{position:absolute;width:22px;height:22px;border-radius:50%;background:{C["orange"]};color:#fff;font:700 12px/22px Inter;
  text-align:center;box-shadow:0 0 0 2px #fff}}
.chip{{display:inline-block;font:500 {px(8.6):.1f}px/1.15 Menlo,monospace;color:{C["navy"]};background:#fff;
  border:1px solid {C["line"]};border-radius:4px;padding:1px 5px;margin:2px 3px 0 0}}
'''


def render(body, out, extra_css=''):
    page = f'<!doctype html><html><head><meta charset="utf-8"><style>{BASE}{extra_css}</style></head><body>{body}</body></html>'
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'p.html'
        p.write_text(page, encoding='utf-8')
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=2.5',
                        f'--window-size={W},{H}', '--allow-file-access-from-files', f'--screenshot={Path(out).resolve()}',
                        f'file://{p}'], check=True, capture_output=True)


# ------------------------------------------------------------------ pages

def p_poster():
    """The poster sets the style: the same seven marks on the poster and on the cover slide."""
    pw = int(H * 2400 / 3300)
    marks_p = [(.22, .05), (.8, .05), (.35, .205), (.27, .36), (.77, .4), (.5, .775), (.3, .975)]
    marks_s = [(.14, .08), (.86, .08), (.28, .37), (.33, .62), (.82, .4), (.55, .83), (.33, .93)]
    names = ['Логотип', 'Плашка встречи', 'Оранжевое подчёркивание', 'Карточка с вопросами', 'Фото спикера', 'Полоса даты', 'Полоса девиза']
    sh = H - 110; sw = sh * 16 // 9
    mp = ''.join(f'<div class="mk" style="left:{x * pw - 11:.0f}px;top:{y * H - 11:.0f}px">{i + 1}</div>' for i, (x, y) in enumerate(marks_p))
    ms = ''.join(f'<div class="mk" style="left:{x * sw - 11:.0f}px;top:{y * sh - 11:.0f}px">{i + 1}</div>' for i, (x, y) in enumerate(marks_s))
    leg = ''.join(f'<div><b style="color:{C["orange"]}">{i + 1}</b> {e(n)}</div>' for i, n in enumerate(names))
    return f'''<div style="display:flex;gap:40px">
<div style="position:relative;width:{pw}px;height:{H}px"><img src="{img("poster.png")}" style="width:{pw}px;height:{H}px;border-radius:6px;box-shadow:0 0 0 1px {C["line"]}">{mp}</div>
<div style="width:{sw}px">{head("Афиша → обложка презентации: те же семь знаков")}
<div style="position:relative;width:{sw}px;height:{sh}px"><img src="{img("talk-1.png")}" style="width:{sw}px;border-radius:6px;box-shadow:0 0 0 1px {C["line"]}">{ms}</div>
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:4px 14px;margin-top:10px;font-size:{px(9.5):.1f}px">{leg}</div></div></div>'''


def p_palette():
    """Palette: four main colours big, the rest as a row; role, HEX and contrast from the tokens."""
    col = TOK['color']

    def sw(k, big):
        h = C[k]; r = ratio(h, '#FFFFFF'); dark = lum(h) < .3
        hgt = 150 if big else 62
        lab = f'<div style="position:absolute;left:12px;bottom:10px;color:{"#fff" if dark else C["night"]};font:600 {px(11 if big else 9):.0f}px Inter">{NAMES[k]}</div>'
        return (f'<div><div style="position:relative;height:{hgt}px;background:{h};border-radius:10px;box-shadow:inset 0 0 0 1px rgba(0,0,0,.06)">{lab}</div>'
                f'<div style="margin-top:5px;font:600 {px(9.5):.0f}px Inter;color:{C["night"]}">{h.upper()} <span class="g" style="font-weight:400">· {num(r)} : 1</span></div>'
                f'<div class="s" style="margin-top:1px;line-height:1.25">{e(ROLE[k])}</div></div>')
    main = ''.join(sw(k, True) for k in ('night', 'blue', 'orange', 'surface'))
    rest = ''.join(sw(k, False) for k in ('navy', 'orange_deep', 'orange_text', 'ink', 'grey', 'line', 'surface_2', 'teal_light'))
    parts = [('white', 60, 'фон 60%'), ('surface', 18, 'карточки 18%'), ('night', 13, 'текст 13%'), ('blue', 6, 'данные 6%'), ('orange', 3, '')]
    bar = ''.join(f'<div style="flex:{v};background:{C[k]};height:30px;{"box-shadow:inset 0 0 0 1px " + C["line"] if k == "white" else ""}"></div>' for k, v, _ in parts)
    lab = ''.join(f'<div style="flex:{v};font-size:{px(8.6):.0f}px;color:{C["grey"]};padding-top:4px;white-space:nowrap">{l}</div>' for k, v, l in parts)
    return f'''{head("Четыре главных цвета афиши и восемь служебных")}
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:18px">{main}</div>
<div style="display:grid;grid-template-columns:repeat(8,1fr);gap:12px;margin-top:16px">{rest}</div>
<div style="margin-top:14px;display:flex;gap:16px;align-items:flex-start"><div style="width:190px;font:600 {px(9.5):.0f}px Inter;color:{C["night"]};padding-top:7px">Доля на слайде, ориентир</div>
<div style="flex:1"><div style="display:flex;border-radius:6px;overflow:hidden">{bar}</div><div style="display:flex">{lab}</div></div><div style="width:150px;font-size:{px(8.6):.0f}px;color:{C['orange_text']};padding-top:7px">оранжевый — 3%, один акцент</div></div>'''


def p_contrast():
    """Contrast: every text colour on every background, measured (WCAG 2)."""
    texts = ['night', 'ink', 'navy', 'blue', 'grey', 'orange_text', 'orange_deep', 'orange', 'white', 'on_dark_dim']
    bgs = ['white', 'surface', 'night', 'orange']
    t, l = TOK['checks']['contrast_text'], TOK['checks']['contrast_large']
    rows = ''
    for k in texts:
        cells = ''
        for b in bgs:
            r = ratio(C[k], C[b]); mark = ('<span class="ok">текст</span>' if r >= t else '<span class="ok">крупный</span>' if r >= l else '<span class="no">нет</span>')
            cells += (f'<td style="background:{C[b]};padding:4px 10px"><span style="color:{C[k]};font:700 {px(14):.0f}px Inter">Аа</span>'
                      f' <span style="font:600 11px Inter;color:{C["white"] if lum(C[b]) < .3 else C["night"]}">{num(r)}</span></td><td style="padding:0 10px;font-size:11px">{mark}</td>')
        rows += f'<tr><td style="padding:3px 12px 3px 0;font:600 11px Inter;color:{C["night"]};white-space:nowrap">{NAMES[k]}</td>{cells}</tr>'
    hdr = ''.join(f'<th colspan="2" style="text-align:left;font:600 11px Inter;color:{C["grey"]};padding:0 10px 6px">на {NAMES[b].lower()}</th>' for b in bgs)
    return f'''<div style="display:flex;gap:36px"><div>{head("Контраст: каждый цвет текста на каждом фоне")}
<table style="border-collapse:separate;border-spacing:0 3px"><tr><th></th>{hdr}</tr>{rows}</table></div>
<div style="width:250px;padding-top:38px"><div class="card bar" style="margin-bottom:12px"><b style="color:{C["night"]};font-size:{px(11):.0f}px">{num(t)} : 1</b><div class="s">обычный текст — «текст»</div></div>
<div class="card bar" style="margin-bottom:12px"><b style="color:{C["night"]};font-size:{px(11):.0f}px">{num(l)} : 1</b><div class="s">текст от 18 пт и знаки графиков — «крупный»</div></div>
<div class="card" style="border-left:5px solid {C["orange"]}"><b style="color:{C["night"]};font-size:{px(11):.0f}px">Оранжевый афиши</b><div class="s">на белом — только знак: подчёркивание, маркер, плашка. Текстом — только на ночном.</div></div></div></div>'''


def p_fonts():
    """Inter specimen: weights, Cyrillic, digits, mono."""
    weights = [(400, False, 'Regular', 'текст, подписи'), (600, False, 'SemiBold', 'графики и панели'), (700, False, 'Bold', 'заголовки, цифры, вопросы'), (700, True, 'Bold Italic', 'только девиз')]
    wl = ''.join(f'<div style="display:flex;align-items:baseline;gap:16px;padding:6px 0;border-bottom:1px solid {C["line"]}"><span style="width:330px;white-space:nowrap;font:{"italic " if it else ""}{w} {px(19):.0f}px Inter;color:{C["night"]}">Технологии меняются</span>'
                 f'<b style="width:100px;font:600 12px Inter;color:{C["night"]}">{n} {w}</b><span class="g" style="font-size:12px">{u}</span></div>' for w, it, n, u in weights)
    return f'''<div style="display:flex;gap:40px"><div style="width:330px">{head("Шрифт: Inter")}
<div style="font:700 150px/1 Inter;color:{C["night"]};letter-spacing:-.02em">Аа</div>
<div style="font:400 {px(10):.0f}px/1.5 Inter;color:{C["ink"]};margin-top:12px">АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ<br>абвгдеёжзийклмнопрстуфхцчшщъыьэюя<br>0123456789 · 10 127 · 59,4% · 3–4 · «ёлочки» — тире</div>
<div class="s" style="margin-top:12px;line-height:1.4">Открытая лицензия OFL, полная кириллица. LeoDoc встраивает Inter в PPTX и PDF — слайды одинаковы везде.</div></div>
<div style="flex:1">{head("Четыре начертания — у каждого своя работа")}{wl}
<div style="margin-top:18px">{head("Моноширинный — для технологий, кода и путей")}
<div style="font:500 {px(12):.0f}px Menlo,monospace;color:{C["navy"]}">Rust · pulldown-cmark · JSON-lines RPC · Typst 0.15</div>
<div style="margin-top:8px"><span class="chip">GTK 4</span><span class="chip">libadwaita</span><span class="chip">vLLM</span><span class="chip">RTX 5090 32 ГБ</span>
<span class="s" style="margin-left:8px">плашка: Menlo 8,6 пт, не мельче 8,5</span></div></div></div></div>'''


def ladder(keys, group, title):
    rows = ''
    samples = {'cover_title': 'ЗА ПРЕДЕЛАМИ', 'closing_title': 'Люди остаются.', 'statement': 'Одна мысль — одна фраза.',
               'big_number': '59 из 100', 'slide_title': 'Заголовок — это вывод', 'speaker_name': 'Имя Фамилия',
               'lead': 'Одна строка пояснения к цифре', 'band': '9 января 2027', 'motto': 'Технологии меняются.',
               'body': 'Текст слайда и таблиц', 'cover_subtitle': 'Подзаголовок обложки', 'cover_question': 'Вопрос встречи?',
               'badge': 'ВТОРАЯ ВСТРЕЧА', 'caption': 'Подпись и примечание', 'section_label': '03 ТЕХНИЧЕСКИЙ РАЗБОР',
               'speaker_role': 'Должность, организация'}
    for k in keys:
        s = ST[group][k]
        bg = C['night'] if s['color'] == 'white' else C['orange'] if k == 'badge' else 'transparent'
        pad = 'padding:2px 10px;border-radius:3px;' if bg != 'transparent' else ''
        rows += (f'<div style="display:flex;align-items:center;gap:20px;border-bottom:1px solid {C["line"]};padding:3px 0">'
                 f'<div style="width:640px;white-space:nowrap;overflow:hidden"><span style="{css(s)}{pad}background:{bg};display:inline-block">{e(samples[k])}</span></div>'
                 f'<div style="flex:1"><div style="font:600 11px Inter;color:{C["night"]}">{e(s["use"])}</div>'
                 f'<div class="s">{e(spec(s))}{" · " + e(s["case"]) if s["case"] != "как в тексте" else ""}</div></div></div>')
    return head(title) + rows


def p_styles_large():
    return ladder(['big_number', 'cover_title', 'closing_title', 'statement', 'slide_title'], 'slide',
                  'Стили слайда, крупные — в натуральную величину')


def p_styles_text():
    return ladder(['lead', 'band', 'motto', 'body', 'cover_question', 'badge', 'caption', 'section_label', 'speaker_role'], 'slide',
                  'Стили слайда, текстовые — в натуральную величину')


def p_styles_panel():
    keys = ['panel_head', 'kpi_value', 'kpi_label', 'chart_label', 'chart_value', 'axis', 'node_title', 'node_sub', 'code', 'point', 'status']
    samples = {'panel_head': 'Коммиты по месяцам', 'kpi_value': '1 337', 'kpi_label': 'тестовых функций', 'chart_label': 'ai-session-recovery',
               'chart_value': '2 221', 'axis': 'май  июн  июл', 'node_title': 'Ядро', 'node_sub': 'разбор, модель, бренд',
               'code': 'pulldown-cmark', 'point': '• Word не правят руками', 'status': 'Выпуск 2026.12.20'}
    rows = ''.join(f'<div style="display:flex;align-items:center;gap:14px;border-bottom:1px solid {C["line"]};padding:3px 0">'
                   f'<div style="width:190px;white-space:nowrap"><span style="{css(ST["panel"][k])}">{e(samples[k])}</span></div>'
                   f'<div style="flex:1"><span style="font:600 10.5px Inter;color:{C["night"]}">{e(ST["panel"][k]["use"])}</span> '
                   f'<span class="s">{e(spec(ST["panel"][k]))}</span></div></div>' for k in keys)
    kpi = ''.join(f'<div><div style="{css(ST["panel"]["kpi_value"])}{"color:" + C["orange_deep"] if i == 0 else ""}">{v}</div><div style="{css(ST["panel"]["kpi_label"])}">{l}</div></div>'
                  for i, (v, l) in enumerate([('3 месяца', '916 коммитов'), ('134 тыс.', 'строк'), ('1 337', 'тестов'), ('79', 'спецификаций')]))
    node = (f'<div style="background:{C["surface"]};border-radius:7px;padding:3px 9px 4px"><div style="display:flex;justify-content:space-between">'
            f'<span style="{css(ST["panel"]["node_title"])}">Ядро</span><span style="{css(ST["panel"]["node_sub"])}">разбор, модель, бренд, шаблон</span></div>'
            f'<span class="chip">Rust</span><span class="chip">pulldown-cmark</span><span class="chip">JSON-lines RPC</span></div>')
    return f'''<div style="display:flex;gap:36px"><div style="width:700px">{head("Стили панелей и графиков — в натуральную величину")}{rows}</div>
<div style="flex:1">{head("Так они работают вместе")}<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px 12px">{kpi}</div>
<div style="margin-top:16px">{node}</div><div style="text-align:center;color:{C["grey"]};font-size:8px">↓</div>
<div style="background:{C["navy"]};border-radius:7px;padding:3px 9px 4px"><div style="display:flex;justify-content:space-between"><span style="{css(ST["panel"]["node_title"])}color:#fff">Проверка</span>
<span style="{css(ST["panel"]["node_sub"])}color:{C["on_dark_dim"]}">переполнение — ошибка</span></div><span class="chip" style="background:{C["night"]};border-color:{C["night"]};color:{C["on_dark_dim"]}">PyMuPDF</span></div>
<div class="s" style="margin-top:14px;line-height:1.45">Панели рисуются 1 : 1 в дюймах, поэтому кегль в панели — это кегль на слайде. Текст панели не крупнее текста слайда (16 пт), код и технологии не мельче 8,5 пт.</div></div></div>'''


def p_title_anatomy():
    """Title block measured on a slide drawn at 0.6 scale."""
    k = 0.6 * 100; sw, sh = 13.333 * k, 7.5 * k; tb = COMP['title_block']; m = TOK['slide']['margin_in']
    def y(v): return v * k
    def x(v): return v * k
    lab = ST['slide']['section_label']; tit = ST['slide']['slide_title']
    dim = lambda x1, y1, x2, y2, t: (f'<div style="position:absolute;left:{x1}px;top:{y1}px;width:{max(x2 - x1, 1)}px;height:{max(y2 - y1, 1)}px;'
                                      f'border:{"0" if x2 - x1 > 2 else "0"};background:{C["orange"]}33"></div>'
                                      f'<div style="position:absolute;left:{x2 + 4}px;top:{(y1 + y2) / 2 - 7}px;font:600 10px Inter;color:{C["orange_text"]};white-space:nowrap">{t}</div>')
    slide = (f'<div style="position:relative;width:{sw}px;height:{sh}px;box-shadow:0 0 0 1px {C["line"]};border-radius:4px;overflow:hidden;background:#fff">'
             f'<div style="position:absolute;left:{x(m["side"])}px;top:0;width:{sw - 2 * x(m["side"])}px;height:{sh}px;background:repeating-linear-gradient(90deg,{C["surface"]} 0 1px,transparent 1px 100%)"></div>'
             f'<div style="position:absolute;left:{x(m["side"])}px;top:{y(tb["label_top"]) + 1}px;width:{x(tb["accent_bar"][0])}px;height:{y(tb["accent_bar"][1])}px;background:{C["orange"]}"></div>'
             f'<div style="position:absolute;left:{x(m["side"] + tb["label_indent"])}px;top:{y(tb["label_top"])}px;{css(lab, .6)}text-transform:uppercase">03 Технический разбор</div>'
             f'<div style="position:absolute;left:{x(m["side"])}px;top:{y(tb["title_top"])}px;{css(tit, .6)}">Заголовок — это вывод, а не тема</div>'
             f'<div style="position:absolute;left:{x(m["side"])}px;top:{y(tb["body_top"])}px;width:{x(12.1)}px;height:{y(5.25)}px;background:{C["surface"]};border-radius:6px;'
             f'display:flex;align-items:center;justify-content:center;color:{C["grey"]};font-size:12px">панель 12,1 × 5,25 дюйма</div>'
             f'<img src="file://{(ROOT / "brand" / "pik-logo.png").resolve()}" style="position:absolute;left:{sw - x(m["side"]) - x(1)}px;top:{sh - y(COMP["logo"]["corner_from_bottom"])}px;width:{x(1)}px">'
             f'<div style="position:absolute;left:0;top:0;width:{x(m["side"])}px;height:{sh}px;background:{C["orange"]}14"></div>'
             f'<div style="position:absolute;right:0;top:0;width:{x(m["side"])}px;height:{sh}px;background:{C["orange"]}14"></div></div>')
    rows = [('Поле сбоку', f'{num(m["side"])} дюйма'), ('Поле сверху и снизу', f'{num(m["top"], 2)} дюйма'),
            ('Метка раздела', f'верх {num(tb["label_top"], 2)} · отступ {num(tb["label_indent"], 2)} от полосы'),
            ('Оранжевая полоса', f'{num(tb["accent_bar"][0], 2)} × {num(tb["accent_bar"][1], 2)} дюйма'),
            ('Заголовок', f'верх {num(tb["title_top"], 2)} · Inter Bold 26 пт · до 58 знаков'),
            ('Тело слайда', f'с {num(tb["body_top"], 2)} дюйма · 12,1 × 5,25'), ('Малый логотип', 'ширина 1 дюйм, в правом нижнем углу, в поле')]
    lst = ''.join(f'<div style="display:flex;justify-content:space-between;gap:10px;border-bottom:1px solid {C["line"]};padding:5px 0"><b style="font:600 11px Inter;color:{C["night"]}">{a}</b><span class="g" style="font-size:11px;text-align:right">{b}</span></div>' for a, b in rows)
    return f'<div style="display:flex;gap:30px"><div>{head("Шапка слайда в масштабе 0,6")}{slide}</div><div style="flex:1">{head("Размеры")}{lst}</div></div>'


def p_grid():
    """12-column grid, three layouts, the 8 pt spacing scale."""
    g = TOK['slide']; k = 26
    def slide(spans, label):
        cols = ''.join(f'<div style="flex:{s};background:{C["surface"]};border-radius:3px;height:{4.2 * k}px;display:flex;align-items:center;justify-content:center;color:{C["grey"]};font-size:11px">{s}</div>' for s in spans)
        return (f'<div><div style="width:{13.333 * k}px;height:{7.5 * k}px;box-shadow:0 0 0 1px {C["line"]};border-radius:4px;padding:{g["margin_in"]["top"] * k + 0.85 * k}px {g["margin_in"]["side"] * k}px 0;position:relative">'
                f'<div style="position:absolute;left:{g["margin_in"]["side"] * k}px;top:{g["margin_in"]["top"] * k + 12}px;width:{6 * k}px;height:9px;background:{C["night"]};border-radius:2px"></div>'
                f'<div style="display:flex;gap:{g["grid"]["gutter_in"] * k}px">{cols}</div></div><div style="font:600 11px Inter;color:{C["night"]};margin-top:5px">{label}</div></div>')
    sc = ''.join(f'<div style="display:flex;align-items:center;gap:10px;margin:4px 0"><div style="flex:none;width:{px(v)}px;height:{px(v)}px;background:{C["blue"]};border-radius:2px"></div><span style="font:600 11px Inter;color:{C["night"]};white-space:nowrap">{v} пт</span>'
                 f'<span class="s">{u}</span></div>' for v, u in zip(g['spacing_pt'], ['внутри группы', 'между строками блока', 'между карточками', 'между группами', 'между панелями', 'крупные разрывы']))
    full = ''.join(f'<div style="flex:1;background:{C["orange"]}22;height:{7.5 * k - 2 * g["margin_in"]["top"] * k}px"></div>' for _ in range(12))
    grid = (f'<div><div style="width:{13.333 * k}px;height:{7.5 * k}px;box-shadow:0 0 0 1px {C["line"]};border-radius:4px;padding:{g["margin_in"]["top"] * k}px {g["margin_in"]["side"] * k}px">'
            f'<div style="display:flex;gap:{g["grid"]["gutter_in"] * k}px">{full}</div></div><div style="font:600 11px Inter;color:{C["night"]};margin-top:5px">12 колонок, промежуток {num(g["grid"]["gutter_in"], 2)} дюйма, поля {num(g["margin_in"]["side"])} и {num(g["margin_in"]["top"], 2)}</div></div>')
    return (f'{head("Сетка: 12 колонок и шаг 8 пт")}<div style="display:flex;gap:26px;align-items:flex-start">'
            f'<div style="display:grid;grid-template-columns:auto auto;gap:14px 22px">{grid}{slide([12], "12: панель на всю ширину")}{slide([7, 5], "7 + 5: интерфейс и схема")}{slide([4, 4, 4], "4 + 4 + 4: три графика")}</div>'
            f'<div style="width:260px">{head("Отступы", "margin-top:0")}{sc}</div></div>')


def p_marks():
    """Poster marks with their sizes."""
    cm = COMP; k = 52
    def tile(title, inner, note):
        return f'<div class="card" style="padding:12px;display:flex;flex-direction:column;gap:8px"><div style="height:86px;display:flex;align-items:center">{inner}</div><b style="font:600 11px Inter;color:{C["night"]}">{title}</b><div class="s" style="line-height:1.35">{note}</div></div>'
    tiles = [
        tile('Подчёркивание', f'<div><div style="{css(ST["slide"]["slide_title"], .7)}">ЗА ПРЕДЕЛАМИ</div><div style="width:{cm["underline"]["cover"][0] * k * .7}px;height:4px;background:{C["orange"]};margin-top:6px"></div></div>', 'обложка и финал 5,8 × 0,055 дюйма; утверждение 1,4 × 0,06'),
        tile('Метка раздела', f'<div style="display:flex;align-items:center;gap:7px"><div style="width:5px;height:15px;background:{C["orange"]}"></div><span style="{css(ST["slide"]["section_label"])}">03 ТЕХНИЧЕСКИЙ РАЗБОР</span></div>', 'полоса 0,05 × 0,15 дюйма; текст Bold 11 пт, заглавные'),
        tile('Карточка', f'<div class="card bar" style="width:100%"><b style="font:600 12px Inter;color:{C["night"]}">AGENTS.md</b><div style="font:600 11px Inter;color:{C["blue"]}">31 строка, 15 правил</div></div>', 'фон «Карточка», скругление 0,12, отступ 0,16, слева полоса 0,05 сине-бирюзовая, без обводки'),
        tile('Маркер', f'<div style="display:flex;gap:10px;align-items:flex-start"><span style="color:{C["orange"]};font-size:17px;line-height:1">●</span><span style="{css(ST["slide"]["cover_question"], .85)}">Как одному человеку быть инженером?</span></div>', 'оранжевый круг перед вопросом или пунктом'),
        tile('Плашка', f'<div style="background:{C["orange"]};padding:12px 20px;{css(ST["slide"]["badge"])}">ВТОРАЯ ВСТРЕЧА</div>', 'прямоугольник оранжевый, высота 0,5 дюйма, Bold 16 пт белым, заглавные'),
        tile('Полоса даты', f'<div style="background:{C["night"]};width:100%;padding:12px 14px;display:flex;gap:14px;{css(ST["slide"]["band"], .8)}"><span>9 января</span><span style="border-left:2px solid {C["teal_light"]};padding-left:12px">13:00</span></div>', 'ночная, высота 0,62 дюйма; разделители 0,02 цвета «Разделитель»'),
        tile('Полоса девиза', f'<div style="background:{C["surface_2"]};width:100%;padding:14px;{css(ST["slide"]["motto"], .8)}">Технологии меняются.</div>', 'светлая, высота 0,9 дюйма; девиз Bold Italic 18 пт, хэштег справа'),
        tile('Фото спикера', f'<img src="{img("../../../kit/photo-placeholder.png")}" style="height:86px;border-radius:4px">', 'скругление 4,5 % стороны, вшито в картинку (шаблон понимает только прямоугольники)'),
    ]
    return f'{head("Знаки афиши: восемь элементов, из которых собирается всё")}<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:14px">{"".join(tiles)}</div>'


def bars_svg(w, h, vals, labels, brand):
    n = len(vals); vmax = max(vals); gap = w / n * .3; bw = (w - gap * (n - 1)) / n
    out = []
    if not brand:
        pal = ['#4472C4', '#ED7D31', '#A5A5A5', '#FFC000', '#5B9BD5', '#70AD47', '#264478', '#9E480E']
        for i in range(5):
            yy = 20 + (h - 40) * i / 4
            out.append(f'<line x1="30" x2="{w}" y1="{yy}" y2="{yy}" stroke="#D9D9D9"/>')
            out.append(f'<text x="0" y="{yy + 4}" font-size="10" fill="#595959">{int(vmax * (4 - i) / 4)}</text>')
    for i, v in enumerate(vals):
        x0 = (30 if not brand else 0) + i * ((w - (30 if not brand else 0)) / n); bwi = (w - (30 if not brand else 0)) / n * .7
        bh = (h - 40) * v / vmax; y0 = h - 20 - bh
        col = (pal[i % len(pal)] if not brand else (C['orange_deep'] if v == vmax else C['grey']))
        out.append(f'<rect x="{x0}" y="{y0}" width="{bwi}" height="{bh}" fill="{col}" rx="{0 if not brand else 2}"/>')
        if brand:
            out.append(f'<text x="{x0 + bwi / 2}" y="{y0 - 5}" font-size="{px(9.5):.0f}" font-weight="600" fill="{C["night"]}" text-anchor="middle">{f"{v:,}".replace(",", " ")}</text>')
        out.append(f'<text x="{x0 + bwi / 2}" y="{h - 5}" font-size="{px(8.5):.0f}" fill="{C["grey"] if brand else "#595959"}" text-anchor="middle">{labels[i]}</text>')
    return f'<svg width="{w}" height="{h}" font-family="Inter">{"".join(out)}</svg>'


def p_charts():
    vals = [1295, 1220, 1049, 53, 2221, 1977, 1515, 776]; lab = ['май', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек']
    bad = (f'<div style="font:700 15px Calibri,Arial;color:#404040;text-align:center;margin-bottom:4px">Коммиты по месяцам</div>{bars_svg(520, 300, vals, lab, False)}'
           f'<div style="display:flex;gap:10px;justify-content:center;font:11px Arial;color:#595959;margin-top:4px">' +
           ''.join(f'<span><i style="display:inline-block;width:9px;height:9px;background:{c}"></i> {l}</span>' for c, l in zip(['#4472C4', '#ED7D31', '#A5A5A5', '#FFC000'], lab[:4])) + ' …</div>')
    good = bars_svg(520, 320, vals, lab, True)
    li = lambda ok, t: f'<div style="margin:3px 0;font-size:11px"><span class="{"ok" if ok else "no"}">{"да" if ok else "нет"}</span> {t}</div>'
    return f'''<div style="display:flex;gap:30px"><div style="width:540px">{head("Как получается по умолчанию")}{bad}
{li(False, "название внутри графика, легенда, сетка, ось значений")}{li(False, "восемь цветов — глазу не за что зацепиться")}</div>
<div style="width:540px">{head("По брендбуку: вывод — в заголовке, «В сентябре — пик»")}{good}
{li(True, "начинаем с серого, оранжевым — только то, о чём говорим")}{li(True, "значения прямо у столбцов; нет рамки, осей и сетки; столбцы от нуля")}</div></div>'''


def p_chart_types():
    k = 150
    hb = ''.join(f'<div style="display:flex;align-items:center;gap:6px;margin:5px 0"><span style="width:44px;font-size:10px">{l}</span><div style="height:12px;width:{v}px;background:{C["orange_deep"] if i == 1 else C["grey"]};border-radius:2px"></div><b style="font-size:10px;color:{C["night"]}">{v}</b></div>' for i, (l, v) in enumerate([('A', 70), ('B', 118), ('C', 52), ('D', 34)]))
    waf = ''.join(f'<i style="display:block;width:11px;height:11px;border-radius:2px;background:{C["orange_deep"] if i < 59 else C["surface"]}"></i>' for i in range(100))
    import math
    r = 52; circ = 2 * math.pi * r
    donut = (f'<svg width="{k}" height="{k}"><circle cx="75" cy="75" r="{r}" fill="none" stroke="{C["surface"]}" stroke-width="18"/>'
             f'<circle cx="75" cy="75" r="{r}" fill="none" stroke="{C["orange_deep"]}" stroke-width="18" stroke-dasharray="{circ * .65} {circ}" transform="rotate(-90 75 75)"/>'
             f'<text x="75" y="81" text-anchor="middle" font-family="Inter" font-weight="600" font-size="20" fill="{C["night"]}">65%</text></svg>')
    pts = [(0, 110), (40, 104), (80, 96), (120, 70), (160, 20)]
    line = (f'<svg width="170" height="{k}"><polyline points="{" ".join(f"{x + 5},{y + 15}" for x, y in pts)}" fill="none" stroke="{C["blue"]}" stroke-width="2.5"/>'
            + ''.join(f'<circle cx="{x + 5}" cy="{y + 15}" r="3.5" fill="{C["night"]}"/>' for x, y in pts) +
            f'<text x="165" y="28" text-anchor="end" font-family="Inter" font-weight="600" font-size="12" fill="{C["night"]}">~40 ч</text></svg>')
    flow = ''.join(f'<div style="background:{C["navy"] if i == 1 else C["surface"]};color:{"#fff" if i == 1 else C["night"]};border-radius:6px;padding:5px 9px;font:600 11px Inter;margin-bottom:{"0" if i == 2 else "12px"};position:relative">{t}'
                   + ('' if i == 2 else f'<span style="position:absolute;left:50%;bottom:-13px;color:{C["grey"]};font-size:9px">↓</span>') + '</div>' for i, t in enumerate(['Задача', 'Проверка', 'Выпуск']))
    cells = [('Сравнение', 'горизонтальные столбцы, выделен один', f'<div>{hb}</div>'), ('Доля', 'квадраты 10 × 10 — «59 из 100»', f'<div style="display:grid;grid-template-columns:repeat(10,11px);gap:2px">{waf}</div>'),
             ('Доля одного целого', 'кольцо с цифрой в центре', donut), ('Динамика', 'линия с точками, подпись у последней', line), ('Процесс', 'схема сверху вниз, один выделенный узел', f'<div style="width:150px">{flow}</div>')]
    return head('Тип графика выбирают по смыслу (визуальный словарь Financial Times)') + '<div style="display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:16px">' + ''.join(
        f'<div class="card" style="display:flex;flex-direction:column;gap:8px;height:300px"><div style="height:190px;display:flex;align-items:center;justify-content:center">{v}</div>'
        f'<b style="font:600 12px Inter;color:{C["night"]}">{a}</b><div class="s" style="line-height:1.35">{b}</div></div>' for a, b, v in cells) + '</div>'


def p_scheme():
    s = 2.0
    node = (f'<div style="position:relative;width:{520}px;margin-left:16px"><div style="background:{C["surface"]};border-radius:{7 * s}px;padding:{3 * s}px {9 * s}px {4 * s}px">'
            f'<div style="display:flex;justify-content:space-between;align-items:baseline"><span style="{css(ST["panel"]["node_title"], s)}">Ядро</span><span style="{css(ST["panel"]["node_sub"], s)}">разбор, модель, бренд</span></div>'
            f'<div style="margin-top:{2 * s}px">' + ''.join(f'<span style="display:inline-block;font:500 {px(8.6) * s:.0f}px/1.15 Menlo,monospace;color:{C["navy"]};background:#fff;border:{s}px solid {C["line"]};border-radius:{4 * s}px;padding:{s}px {5 * s}px;margin-right:{4 * s}px">{t}</span>' for t in ['Rust', 'pulldown-cmark']) + '</div></div>'
            f'<div class="mk" style="left:10px;top:-14px">1</div><div class="mk" style="left:470px;top:-14px">2</div><div class="mk" style="left:-16px;top:46px">3</div></div>')
    legend = [('Компонент', 'SemiBold 8,6 пт, ночь — что это за часть'), ('Что делает', 'Regular 7,6 пт, серый, справа — одна короткая строка'),
              ('Технологии', 'плашки Menlo 8,6 пт: настоящие имена и версии, не «бэкенд»')]
    leg = ''.join(f'<div style="display:flex;gap:10px;margin:8px 0"><b style="color:{C["orange"]};font:700 13px Inter">{i + 1}</b><div><b style="font:600 12px Inter;color:{C["night"]}">{a}</b><div class="s">{b}</div></div></div>' for i, (a, b) in enumerate(legend))
    def n(t, sub, chips, hot=False):
        return (f'<div style="flex:1;background:{C["navy"] if hot else C["surface"]};border-radius:7px;padding:3px 9px 4px"><div style="display:flex;justify-content:space-between;gap:6px">'
                f'<span style="{css(ST["panel"]["node_title"])}{"color:#fff" if hot else ""}">{t}</span><span style="{css(ST["panel"]["node_sub"])}{"color:" + C["on_dark_dim"] if hot else ""}">{sub}</span></div>'
                + ''.join(f'<span class="chip" style="{"background:" + C["night"] + ";border-color:" + C["night"] + ";color:" + C["on_dark_dim"] if hot else ""}">{c}</span>' for c in chips) + '</div>')
    arr = f'<div style="text-align:center;color:{C["grey"]};font-size:8px;line-height:7px;height:7px">↓</div>'
    flow = (n('Источник', 'текст, факты, макет', ['*.leodoc.md', 'YAML']) + arr + n('Ядро', 'разбор, модель', ['Rust', 'pulldown-cmark']) + arr +
            f'<div style="display:flex;gap:6px">{n("DOCX", "", ["docx-rs"])}{n("PDF", "без Word", ["Typst 0.15"])}{n("PPTX", "", ["свой writer"])}</div>' + arr +
            n('Проверка', 'переполнение — ошибка', ['PyMuPDF', 'pandoc + Lua'], True))
    rules = ['Последовательные шаги — сверху вниз, серая стрелка 8 px', 'Параллельные части — рядом в одном ряду', 'Выделенный узел тёмно-синий — один на схему: о нём рассказываем', 'Отступ в узле 3 / 9 / 4 px, скругление 7 px, между узлами 6 px']
    return (f'<div style="display:flex;gap:40px"><div style="width:560px">{head("Узел схемы: три слоя, увеличено вдвое")}<div style="padding-top:18px">{node}</div>{leg}</div>'
            f'<div style="flex:1">{head("Схема в натуральную величину")}{flow}<div style="margin-top:12px">' + ''.join(f'<div class="s" style="margin:3px 0">• {r}</div>' for r in rules) + '</div></div></div>')


def p_project():
    w = 820; hh = int(w * 9 / 16)
    marks = [(.2, .5, 'Настоящий интерфейс: снимок экрана с демо-данными, без личных и рабочих данных'),
             (.72, .3, '«Как устроено»: схема с технологиями на каждом узле'), (.585, .69, 'Четыре цифры; первая — оранжевая'),
             (.585, .77, 'Два пункта — что важно'), (.585, .855, 'Строка статуса: где проект сейчас')]
    mk = ''.join(f'<div class="mk" style="left:{x * w - 11:.0f}px;top:{y * hh - 11:.0f}px">{i + 1}</div>' for i, (x, y, _) in enumerate(marks))
    leg = ''.join(f'<div style="display:flex;gap:10px;margin:7px 0"><b style="color:{C["orange"]};font:700 13px Inter">{i + 1}</b><span style="font-size:12px;color:{C["ink"]}">{t}</span></div>' for i, (_, _, t) in enumerate(marks))
    return (f'<div style="display:flex;gap:30px"><div>{head("Слайд проекта: всё о проекте на одной странице")}<div style="position:relative;width:{w}px;height:{hh}px">'
            f'<img src="{img("talk-12.png")}" style="width:{w}px;border-radius:6px;box-shadow:0 0 0 1px {C["line"]}">{mk}</div></div>'
            f'<div style="flex:1;padding-top:30px">{leg}<div class="s" style="margin-top:14px;line-height:1.45">Заголовок: «Название: что делает». Панель собирает tools/project_slide.py из JSON с проверенными фактами.</div></div></div>')


def p_types():
    cells = [('talk-1.png', 'Обложка', 'Cover · повторяет афишу'), ('talk-8.png', 'Содержание', '01…05 Раздел · одна плотная панель'),
             ('talk-12.png', 'Проект', 'интерфейс + схема + цифры'), ('kit-5.png', 'Большая цифра', 'Big number · один сильный факт'),
             ('talk-23.png', 'Утверждение', 'Section · главная мысль части'), ('talk-24.png', 'Финал', 'Closing · девиз и вопросы')]
    return head('Шесть типов слайдов — в шаблоне это макеты PowerPoint') + '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px 18px">' + ''.join(
        f'<div><img src="{img(f)}" style="width:100%;border-radius:5px;box-shadow:0 0 0 1px {C["line"]}"><div style="display:flex;justify-content:space-between;margin-top:2px">'
        f'<b style="font:600 12px Inter;color:{C["night"]}">{a}</b><span class="s">{b}</span></div></div>' for f, a, b in cells) + '</div>'


def p_typo():
    pairs = [('Скорость разработки', 'Код пишется быстрее, отвечаем за него по-прежнему', 'заголовок — вывод, а не тема'),
             ('каждые 3,6 месяца', 'каждые 3–4 месяца', 'округляем, как говорят люди'), ('"кавычки"', '«ёлочки»', 'кавычки'),
             ('2018-2022', '2018–2022', 'диапазон — короткое тире'), ('ИИ - это инструмент', 'ИИ — это инструмент', 'тире с пробелами'),
             ('59.4%', '59,4%', 'десятичная запятая'), ('10100 коммитов', '10 127 коммитов', 'пробел в тысячах; точная цифра'),
             ('≈ 40, ≤ 2 ГиБ (в тексте слайда)', '~40, не больше 2 ГиБ', 'в шрифте слайдов нет ≈ ≤ ≥ ✓ и стрелок')]
    rows = ''.join(f'<div style="display:grid;grid-template-columns:330px 420px 1fr;gap:16px;align-items:center;border-bottom:1px solid {C["line"]};padding:7px 0">'
                   f'<span style="font:400 {px(12):.0f}px Inter;color:{C["code_del"]};text-decoration:line-through;text-decoration-color:{C["code_del"]}66">{e(a)}</span>'
                   f'<span style="font:600 {px(12):.0f}px Inter;color:{C["night"]}">{e(b)}</span><span class="s">{e(c)}</span></div>' for a, b, c in pairs)
    return head('Русский текст на слайде: было → стало') + rows


def p_check():
    steps = [('tokens.json', 'цвета, кегли, стили'), ('make_template.py', 'шаблон из токенов и event.json'), ('слайды', 'LeoDoc или PowerPoint'),
             ('pikii check', 'PDF и PPTX: шрифт, кегль, цвет, контраст, поля'), ('release.sh', 'ZIP и релиз на GitHub')]
    flow = ''.join(f'<div style="flex:1;background:{C["navy"] if i == 3 else C["surface"]};border-radius:8px;padding:8px 10px"><div class="mono" style="font-size:12px;font-weight:600;color:{"#fff" if i == 3 else C["night"]}">{a}</div>'
                   f'<div style="font-size:11px;color:{C["on_dark_dim"] if i == 3 else C["grey"]}">{b}</div></div>' + ('' if i == 4 else f'<div style="align-self:center;color:{C["grey"]}">→</div>') for i, (a, b) in enumerate(steps))
    term = (f'<div style="background:{C["night"]};border-radius:8px;padding:14px 16px;font:12px/1.6 Menlo,monospace;color:{C["on_dark_dim"]}">'
            f'<div>$ uv run pikii.py check talk.pdf talk.pptx</div><div style="color:#fff">talk.pdf: 0 findings · talk.pptx: 0 findings</div><div style="margin-top:6px">$ release.sh 2.2.0 --publish</div>'
            f'<div>…</div><div style="color:#fff">built dist/pikii-2.2.0.zip</div><div style="margin-top:6px">$ pikii.py check deck.pdf --json  # для ИИ-агента</div></div>')
    checks = ['Шрифт — Inter, код — Menlo', 'Кегль — только из шкалы', 'Цвет — только из палитры, и в графиках', 'Контраст — по WCAG 2', 'Поля — ничего за полями, одна левая линия', 'Пропорции — ни одна картинка не сжата', 'Заголовок — не длиннее 58 знаков', 'Каждая находка — с готовым исправлением']
    ch = ''.join(f'<div style="display:flex;gap:8px;margin:5px 0;font-size:12px"><span class="ok">да</span>{c}</div>' for c in checks)
    return (f'{head("Правила проверяет программа, а не глаз")}<div style="display:flex;gap:8px">{flow}</div>'
            f'<div style="display:flex;gap:30px;margin-top:22px"><div style="width:520px">{term}</div><div style="flex:1">{ch}</div></div>')


def p_kit():
    files = [('pikii-template.potx', 'шаблон PowerPoint: 10 макетов'), ('pikii-slides.pptx / .pdf', 'образец каждого типа слайда'), ('pikii-brandbook.pdf', 'этот брендбук'),
             ('SKILL.md', 'инструкция для ИИ-агента и запрос для чата'), ('README.md', 'как работать вручную'), ('example_python_pptx.py', 'колода программой, проверено в PowerPoint'),
             ('tokens.json', 'все числа бренда'), ('event.json', 'данные обложки встречи')]
    fl = ''.join(f'<div class="card bar" style="padding:8px 12px"><div class="mono" style="font-size:12px;font-weight:600;color:{C["night"]}">{a}</div><div class="s">{b}</div></div>' for a, b in files)
    routes = [('Вручную', 'PowerPoint или Keynote: открыть образцы, дублировать слайды, заполнить. Шрифт Inter установить.'),
              ('С агентом', 'Claude Code, Codex: «сделай презентацию ПИК.ИИ по SKILL.md» — агент соберёт колоду и проверит.'),
              ('В чате', 'ChatGPT, DeepSeek, GigaChat: запрос из SKILL.md + материалы → список слайдов по макетам.')]
    rt = ''.join(f'<div style="background:{C["night"] if i == 1 else C["surface"]};border-radius:10px;padding:14px"><b style="font:700 {px(16):.0f}px Inter;color:{"#fff" if i == 1 else C["night"]}">{a}</b>'
                 f'<div style="font-size:12px;line-height:1.45;margin-top:6px;color:{C["on_dark_dim"] if i == 1 else C["ink"]}">{b}</div></div>' for i, (a, b) in enumerate(routes))
    return (f'<div style="display:flex;gap:30px"><div style="width:560px">{head("Что в наборе: pikii-ВЕРСИЯ.zip из релизов на GitHub")}<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">{fl}</div></div>'
            f'<div style="flex:1">{head("Три способа сделать презентацию")}<div style="display:grid;gap:12px">{rt}</div></div></div>')


PAGES = [p_poster, p_palette, p_contrast, p_fonts, p_styles_large, p_styles_text, p_styles_panel, p_title_anatomy, p_grid,
         p_marks, p_charts, p_chart_types, p_scheme, p_project, p_types, p_typo, p_check, p_kit]

if __name__ == '__main__':
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    only = sys.argv[2:]
    for f in PAGES:
        if not only or f.__name__ in only:
            render(f(), out / f'{f.__name__}.png')
    print('pages done')
