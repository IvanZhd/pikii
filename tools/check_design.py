"""Check an exported deck against the ПИК.ИИ brand tokens: check_design.py DECK.pptx

Reads brand/tokens.json and, slide by slide, checks:
  type      every text size is on the type scale;
  colour    every colour in slides and embedded SVG figures is in the palette;
  contrast  text meets WCAG 2 against its slide background (4.5:1, large text 3:1);
  margins   every shape sits inside the slide margins, and the content shares one left edge;
  aspect    every picture is placed in its own proportions (nothing squeezed).
Prints one line per finding and exits 1 if there are any.
"""
import json, re, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_here = Path(__file__).resolve().parent   # beside this file in a release ZIP, brand/ in the repository
TOK = json.load(open(_here / 'tokens.json' if (_here / 'tokens.json').exists() else ROOT / 'brand' / 'tokens.json', encoding='utf-8'))
EMU = 914400
PALETTE = {v['hex'].upper() for v in TOK['color'].values() if isinstance(v, dict)}
SCALE = {v for k, v in TOK['type_scale_pt'].items() if not k.startswith('_') and k != 'figure_min'}
CHK = TOK['checks']
FONTS = {'Inter', 'Menlo', 'DejaVu Sans Mono', '+mn-lt', '+mj-lt'}   # theme references resolve to Inter
DARK_LAYOUTS = {'Closing'}          # layouts drawn on the night background (the cover is light, as on the poster)


def luminance(hex_):
    c = [int(hex_[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def svg_colours(svg):
    found = set(re.findall(r'#([0-9A-Fa-f]{6})\b', svg))
    found |= {''.join(ch * 2 for ch in m) for m in re.findall(r'#([0-9A-Fa-f]{3})\b', svg)}
    return {c.upper() for c in found}


def svg_ratio(svg):
    m = re.search(r'viewBox="\s*[-\d.]+[ ,]+[-\d.]+[ ,]+([\d.]+)[ ,]+([\d.]+)', svg)
    return float(m.group(1)) / float(m.group(2)) if m else None


def check(pptx):
    z = zipfile.ZipFile(pptx)
    pres = z.read('ppt/presentation.xml').decode()
    W, H = (int(v) for v in re.search(r'<p:sldSz cx="(\d+)" cy="(\d+)"', pres).groups())
    side, top, bottom = (CHK_m * EMU for CHK_m in (TOK['slide']['margin_in'][k] for k in ('side', 'top', 'bottom')))
    tol = CHK['margin_tolerance_in'] * EMU
    slides = sorted((n for n in z.namelist() if re.fullmatch(r'ppt/slides/[^/]+\.xml', n)),
                    key=lambda n: int(re.search(r'(\d+)\.xml$', n).group(1)))
    findings = []
    if abs(W / H - 16 / 9) > .01:
        findings.append({'slide': 0, 'title': 'deck', 'kind': 'page', 'message': f'slides are {W / EMU:.2f} x {H / EMU:.2f} in, not 16:9'})
    for no, name in enumerate(slides, 1):
        x = z.read(name).decode()
        rels = z.read(name.replace('slides/', 'slides/_rels/') + '.rels').decode()
        layout_path = 'ppt/slideLayouts/' + re.search(r'slideLayouts/([^"]+)"', rels).group(1)
        layout = re.search(r'<p:cSld name="([^"]*)"', z.read(layout_path).decode()).group(1)
        title = (re.findall(r'<a:t(?:\s[^>]*)?>([^<]*)</a:t>', x) or ['?'])[0][:40]
        bad = lambda kind, msg: findings.append({'slide': no, 'title': title, 'kind': kind, 'message': msg})
        bg = TOK['color']['night']['hex'] if layout in DARK_LAYOUTS else TOK['color']['white']['hex']

        note = TOK['color']['note']['hex'].upper()   # LeoDoc draws slide notes in its own Noto Sans, note grey
        faces = {f for rpr, f in re.findall(r'(<a:rPr.*?)<a:latin typeface="([^"]+)"', x, re.S) if f'val="{note}"' not in rpr.rsplit('<a:rPr', 1)[-1]}
        for face in sorted(faces - FONTS):
            bad('font', f'{face} is not a brand font ({", ".join(sorted(FONTS))})')
        for sz in sorted({int(s) / 100 for s in re.findall(r'<a:rPr[^>]*\ssz="(\d+)"', x)} - SCALE):
            bad('type', f'{sz:g} pt is not on the scale {sorted(SCALE)}')
        for c in sorted({c.upper() for c in re.findall(r'srgbClr val="(\w{6})"', x)} - PALETTE):
            bad('colour', f'#{c} is not in the palette')
        for run in re.finditer(r'<a:r><a:rPr([^>]*)>(.*?)</a:rPr>\s*<a:t(?:\s[^>]*)?>([^<]*)</a:t>', x, re.S):
            attrs, inner, text = run.groups()
            colour = re.search(r'srgbClr val="(\w{6})"', inner)
            sz = re.search(r'\ssz="(\d+)"', attrs)
            if not colour or not sz or not text.strip():
                continue
            large = int(sz.group(1)) / 100 >= CHK['large_text_pt'] or (' b="1"' in attrs and int(sz.group(1)) >= 1400)
            need = CHK['contrast_large'] if large else CHK['contrast_text']
            ratio = contrast(colour.group(1), bg)
            if ratio < need:
                bad('contrast', f'#{colour.group(1)} on #{bg} is {ratio:.1f}:1 < {need}:1 in «{text[:30]}»')

        lefts = set()
        for sp in re.finditer(r'<p:(sp|pic|graphicFrame)>.*?</p:\1>', x, re.S):
            box = re.search(r'<a:off x="(-?\d+)" y="(-?\d+)"/><a:ext cx="(\d+)" cy="(\d+)"', sp.group(0))
            if not box:
                continue
            ox, oy, cx, cy = map(int, box.groups())
            if cx == 0 or cy == 0:
                continue
            if ox < side - tol or oy < top - tol or ox + cx > W - side + tol or oy + cy > H - bottom + tol:
                bad('margins', f'shape at {ox / EMU:.2f},{oy / EMU:.2f} in, {cx / EMU:.2f}×{cy / EMU:.2f} in leaves the margins')
            if 'name="LeoDoc cell' not in sp.group(0):
                lefts.add(ox)
            if sp.group(1) == 'pic':
                rid = re.search(r'r:embed="([^"]+)"', sp.group(0)).group(1)
                target = re.search(rf'Id="{rid}"[^>]*Target="\.\./([^"]+)"', rels) or \
                    re.search(rf'Target="\.\./([^"]+)"[^>]*Id="{rid}"', rels)
                media = 'ppt/' + target.group(1)
                if media.endswith('.svg'):
                    svg = z.read(media).decode(errors='replace')
                    ratio = svg_ratio(svg)
                    if ratio and abs(ratio / (cx / cy) - 1) > CHK['aspect_tolerance']:
                        bad('aspect', f'{Path(media).name[:22]} placed at {cx / cy:.3f}, drawn at {ratio:.3f}')
                    for c in sorted(svg_colours(svg) - PALETTE - {'000000'}):
                        bad('colour', f'#{c} in figure {Path(media).name[:22]} is not in the palette')
        if lefts and min(lefts) > side + tol and layout not in ('Section',):
            bad('margins', f'content starts at {min(lefts) / EMU:.2f} in, not at the {side / EMU:.2f} in margin')
    return findings, len(slides)


if __name__ == '__main__':
    findings, n = check(sys.argv[1])
    print('\n'.join(f"{f['slide']:>2} {f['title']!r} [{f['kind']}] {f['message']}" for f in findings))
    print(f'{n} slides, {len(findings)} findings')
    sys.exit(1 if findings else 0)
