# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf>=1.24"]
# ///
"""pikii: check a presentation against the ПИК.ИИ brand book, for people, programs and AI agents
(agents run the CLI with --json; see kit/SKILL.md).

    uv run tools/pikii.py check DECK.pdf DECK.pptx [--json]   report; exit code 1 when anything is off-brand
    uv run tools/pikii.py rules                               the brand as JSON: tokens.json and SKILL.md

API: import tools/pikii.py and call check(path) -> list of findings {slide, title, kind, message, fix}.
Every rule comes from brand/tokens.json; PPTX checks are tools/check_design.py, PDF checks are below.
"""
import importlib.util, json, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _find(name, repo_dir):
    """A file beside this script (unpacked release ZIP) or in its place in the pikii repository."""
    return HERE / name if (HERE / name).exists() else HERE.parent / repo_dir / name


TOK = json.loads(_find('tokens.json', 'brand').read_text(encoding='utf-8'))
SKILL = _find('SKILL.md', 'kit')
VERSION = '2.2.0'

# What to do about each kind of finding: agents act on this text.
FIX = {
    'type': 'Use a size from the scale: 72, 48, 40, 32, 26, 18, 16, 12, 11 pt on slides (charts and panels: see text_styles.panel).',
    'font': 'Set the text in Inter (code and technology names: Menlo). Install Inter or embed it when exporting.',
    'colour': 'Use a palette colour from tokens.json (color.*.hex); in charts start with grey and highlight one thing with orange_deep.',
    'contrast': 'Darken the text or change the background: text needs 4.5:1, 18 pt and larger 3:1. Poster orange is never text on white.',
    'margins': 'Keep everything inside the margins (0.6 in at the sides, 0.45 in top and bottom) and start content on the left margin.',
    'aspect': 'Place the picture in its own proportions: never stretch or squash it.',
    'page': 'Use a 16:9 slide (13.333 x 7.5 in).',
    'title': 'Shorten the headline to 58 characters: it is a conclusion, not a topic.',
}

_spec = importlib.util.spec_from_file_location('check_design', HERE / 'check_design.py')
check_design = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_design)  # type: ignore[union-attr]

PALETTE = {v['hex'].upper() for v in TOK['color'].values() if isinstance(v, dict) and 'hex' in v}
SIZES = {v for v in TOK['type_scale_pt'].values() if isinstance(v, (int, float))} | \
    {s['size_pt'] for s in TOK['text_styles']['panel'].values() if isinstance(s, dict)}
FONTS = ('Inter', 'Menlo', 'DejaVuSansMono')
NOTE = TOK['color']['note']['hex'].upper()
CHK = TOK['checks']
SLIDE_W_PT = TOK['slide']['size_in'][0] * 72


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _near_palette(h, tol=3):
    r = _rgb(h)
    return any(max(abs(a - b) for a, b in zip(r, _rgb(p))) <= tol for p in PALETTE)


def check_pdf(path):
    """Off-brand text in an exported deck (PowerPoint, Keynote, Google Slides, LeoDoc): page, font, size, colour,
    contrast against what is actually drawn behind the text, margins and headline length."""
    import pymupdf
    findings = []
    doc = pymupdf.open(path)
    m = TOK['slide']['margin_in']
    for no, page in enumerate(doc, 1):
        k = page.rect.width / SLIDE_W_PT                      # 1.0 for a 13.333 in slide; scales other export sizes
        spans = [s for b in page.get_text('dict')['blocks'] for l in b.get('lines', []) for s in l['spans'] if s['text'].strip()]
        title = next((s['text'] for s in spans if abs(s['size'] / k - TOK['type_scale_pt']['title']) < .3), spans[0]['text'] if spans else '?')[:40]
        bad = lambda kind, msg: findings.append({'slide': no, 'title': title, 'kind': kind, 'message': msg})
        if abs(page.rect.width / page.rect.height - 16 / 9) > .01:
            bad('page', f'page is {page.rect.width / 72:.2f} x {page.rect.height / 72:.2f} in, not 16:9')
        pix = page.get_pixmap(dpi=36)                            # what is drawn behind each line, for contrast
        sx, sy = pix.width / page.rect.width, pix.height / page.rect.height
        seen = set()
        # full-width poster bands (date band, motto strip, closing background) may reach the page edge
        bands = [d['rect'] for d in page.get_drawings() if d.get('fill') and d['rect'].width >= page.rect.width * .98]
        heads = []
        for s in spans:
            font = s['font'].split('+')[-1]
            colour = f"{s['color']:06X}"
            size = round(s['size'] / k * 2) / 2
            note = colour == NOTE and font.startswith('NotoSans')   # LeoDoc's slide-note style
            if note:
                continue
            key = lambda kind, v: (kind, v) not in seen and not seen.add((kind, v))
            if not font.startswith(FONTS) and key('font', font):
                bad('font', f'{font} is not a brand font')
            if not any(abs(size - z) < .3 for z in SIZES) and key('type', size):
                bad('type', f'{size:g} pt is not on the scale')
            if not _near_palette(colour) and key('colour', colour):
                bad('colour', f'#{colour} is not in the palette («{s["text"][:30]}»)')
            x0, y0, x1, y1 = s['bbox']
            around = [(x0 - 2, y0 - 2), (x1 + 2, y0 - 2), (x0 - 2, y1 + 2), (x1 + 2, y1 + 2)]
            px = [pix.pixel(min(max(int(x * sx), 0), pix.width - 1), min(max(int(y * sy), 0), pix.height - 1)) for x, y in around]
            bg = '%02X%02X%02X' % Counter(tuple(p[:3]) for p in px).most_common(1)[0][0]
            large = size >= CHK['large_text_pt'] or ('Bold' in font and size >= 14)
            need = CHK['contrast_large'] if large else CHK['contrast_text']
            ratio = check_design.contrast(colour, bg)
            decorative = len(s['text'].strip()) == 1 and not s['text'].strip().isalnum()   # bullet marks
            if not decorative and ratio < need and key('contrast', (colour, bg)):
                bad('contrast', f'#{colour} on #{bg} is {ratio:.1f}:1 < {need}:1 in «{s["text"][:30]}»')
            vt = 2 + .35 * size                  # a text box is taller than its letters: allow the ascender and descender
            on_band = any(b.contains(pymupdf.Point((x0 + x1) / 2, (y0 + y1) / 2)) for b in bands)
            if not on_band and (x0 < (m['side'] * 72 - 2) * k or x1 > page.rect.width - (m['side'] * 72 - 2) * k
                    or y0 < (m['top'] * 72 - vt) * k or y1 > page.rect.height - (m['bottom'] * 72 - vt) * k) and key('margins', s['text'][:20]):
                bad('margins', f'«{s["text"][:30]}» at {x0 / 72 / k:.2f},{y0 / 72 / k:.2f} in leaves the margins')
            if abs(size - TOK['type_scale_pt']['title']) < .3 and y0 < 1.4 * 72 * k:
                heads.append(s['text'])
        head = ' '.join(heads).strip()
        if len(head) > 58:
            bad('title', f'headline has {len(head)} characters: «{head[:40]}…»')
    return findings


def check(path):
    """Findings for one deck (.pdf or .pptx); each has slide, title, kind, message and fix."""
    path = str(path)
    if path.lower().endswith('.pdf'):
        found = check_pdf(path)
    elif path.lower().endswith(('.pptx', '.potx')):
        found = check_design.check(path)[0]
    else:
        raise ValueError(f'{path}: give a .pdf or .pptx file')
    for f in found:
        f['fix'] = FIX.get(f['kind'], '')
    return found


def rules():
    return {'tokens': TOK, 'skill': SKILL.read_text(encoding='utf-8'), 'version': VERSION}


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == 'rules':
        print(json.dumps(rules(), ensure_ascii=False, indent=1))
        return 0
    if cmd == 'check':
        as_json = '--json' in rest
        files = [a for a in rest if a != '--json']
        report = {f: check(f) for f in files}
        if as_json:
            print(json.dumps(report, ensure_ascii=False, indent=1))
        else:
            for f, found in report.items():
                for x in found:
                    print(f"{x['slide']:>2} {x['title']!r} [{x['kind']}] {x['message']}")
                print(f'{f}: {len(found)} findings')
        return 1 if any(report.values()) else 0
    print(f'unknown command {cmd}; see --help')
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
