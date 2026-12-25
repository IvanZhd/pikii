"""Build the talk's styled PPTX template from LeoDoc's own export and adopt it.

make_template.py OUT_POTX [EVENT.json]  -> builds from a plain LeoDoc export, prints the adopted template info (sha256, layouts).
"""
import base64, json, os, re, subprocess, sys, zipfile
from xml.sax.saxutils import escape

CORE = os.path.expanduser('~/Repo/leodoc/target/release/leodoc-core')
TOKENS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'brand', 'tokens.json'), encoding='utf-8'))
C = {k: v['hex'] for k, v in TOKENS['color'].items()}
T = TOKENS['type_scale_pt']
BG, PANEL, ACCENT, ACCENT2, TEXT, MUTED = C['white'], C['surface'], C['orange_deep'], C['blue'], C['night'], C['grey']
BODY = C['ink']
EMU = 914400
HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(HERE, '..', 'brand', 'pik-logo.png')     # 851 x 204, cut from the official poster
# The meeting (badge, date, questions, speaker, photo, section labels) comes from one JSON file, drawn on the cover:
# kit/event.json for the generic ПИК.ИИ template, or a talk's own event file. Photo paths are relative to it.
EVENT_PATH = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..', 'kit', 'event.json')
EVENT = json.load(open(EVENT_PATH, encoding='utf-8'))
PHOTO = os.path.join(os.path.dirname(os.path.abspath(EVENT_PATH)), EVENT['photo'])
XML_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'


def check_package(parts):
    """Every reference resolves: PowerPoint offers to repair a package where one does not."""
    import posixpath
    types = parts['[Content_Types].xml'].decode(); bad = []
    defaults = set(re.findall(r'<Default\b[^>]*Extension="([^"]+)"', types))
    overrides = set(p.lstrip('/') for p in re.findall(r'<Override\b[^>]*PartName="([^"]+)"', types))
    bad += [f'content type for a missing part: {p}' for p in sorted(overrides - set(parts))]
    bad += [f'part without a content type: {n}' for n in parts if n != '[Content_Types].xml' and n not in overrides and n.rsplit('.', 1)[-1] not in defaults]
    for n in [n for n in parts if n.endswith('.xml') and '_rels' not in n and n != '[Content_Types].xml']:
        d, f = posixpath.split(n); rels = parts.get(posixpath.join(d, '_rels', f + '.rels'), b'').decode()
        ids = dict(re.findall(r'<Relationship\b(?=[^>]*\bId="([^"]+)")(?=[^>]*\bTarget="([^"]+)")', rels))
        if 'TargetMode="External"' in rels: bad.append(f'{n}: external relationship')
        bad += [f'{n}: r:{a}="{i}" has no relationship' for a, i in re.findall(r'\br:(id|embed|link|pict)="([^"]+)"', parts[n].decode()) if i not in ids]
        bad += [f'{n}: relationship {i} points to a missing part {t}' for i, t in ids.items() if posixpath.normpath(posixpath.join(d, t)) not in parts]
    top = parts['_rels/.rels'].decode()
    bad += [f'_rels/.rels points to a missing part {t}' for t in re.findall(r'Target="/?([^"]+)"', top) if t not in parts]
    assert not bad, 'broken template package:\n  ' + '\n  '.join(bad)


NS_R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def sp(id_, name, x, y, w, h, fill=None, ph=None, size=None, color=None, bold=False, text='', geom='rect'):
    nv = (f'<p:nvPr><p:ph type="{ph}"{"" if ph == "title" else " idx=\"1\""}/></p:nvPr>' if ph else '<p:nvPr/>')   # idx: python-pptx and PowerPoint clone the body onto new slides
    fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill><a:ln><a:noFill/></a:ln>' if fill else '<a:noFill/>'
    body = ''
    if ph or text:
        rpr = f'<a:rPr lang="ru-RU" sz="{size}" b="{int(bold)}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:rPr>'
        body = (f'<p:txBody><a:bodyPr lIns="0" tIns="0" rIns="0" bIns="0" anchor="t"/><a:lstStyle><a:lvl1pPr><a:defRPr sz="{size}" b="{int(bold)}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:defRPr></a:lvl1pPr></a:lstStyle>'
                f'<a:p><a:r>{rpr}<a:t>{text or "Placeholder"}</a:t></a:r></a:p></p:txBody>')
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{id_}" name="{name}"/><p:cNvSpPr/>{nv}</p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
            f'<a:prstGeom prst="{geom}"><a:avLst/></a:prstGeom>{fill_xml}</p:spPr>{body}</p:sp>')


def tx(id_, name, x, y, w, h, paras, fill=None, geom='rect', anchor='t', ins=0, adj=None):
    """A static text box; paras = [[(text, pt, colour, bold, italic), ...], ...] or (align, runs).
    LeoDoc templates take top-anchored text only, so anchor='ctr' is done here: the fill becomes its own
    rectangle and the text box moves down by half the free height."""
    if anchor == 'ctr':
        lines = [max(r[1] for r in (p[1] if isinstance(p, tuple) else p)) for p in paras]
        th = int(sum(pt * 1.2 / 72 for pt in lines) * EMU)
        back = sp(id_ + 500, name + ' fill', x, y, w, h, fill=fill) if fill else ''
        return back + tx(id_, name, x, y + (h - th) // 2 + th // 25, w, th, paras, ins=ins)
    av = f'<a:avLst><a:gd name="adj" fmla="val {adj}"/></a:avLst>' if adj is not None else '<a:avLst/>'
    fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill><a:ln><a:noFill/></a:ln>' if fill else '<a:noFill/><a:ln><a:noFill/></a:ln>'
    body = ''
    for para in paras:
        algn, runs = para if isinstance(para, tuple) else ('l', para)
        rs = ''.join(f'<a:r><a:rPr lang="ru-RU" sz="{int(pt * 100)}" b="{int(b)}" i="{int(i)}"><a:solidFill><a:srgbClr val="{c}"/></a:solidFill></a:rPr><a:t>{escape(t)}</a:t></a:r>'
                     for t, pt, c, b, i in runs)
        body += f'<a:p><a:pPr algn="{algn}"><a:lnSpc><a:spcPct val="105000"/></a:lnSpc></a:pPr>{rs}</a:p>'
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{id_}" name="{name}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="{geom}">{av}</a:prstGeom>{fill_xml}</p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="{ins}" tIns="0" rIns="{ins}" bIns="0" anchor="{anchor}"/><a:lstStyle/>{body}</p:txBody></p:sp>')


def plain_base(tmp):
    src = '---\nschema: leodoc.authoring.v1\ntitle: "Base"\nauthor: ""\npage: landscape\nheader: ""\nfooter: ""\nlang: ru\npresentation: {}\n---\n# Base\n\nText\n'
    dest = os.path.join(tmp, 'base.pptx')
    call = lambda op, params: json.loads(subprocess.run([CORE], input=(json.dumps({"id": 1, "operation": op, "params": params}) + '\n').encode(), capture_output=True).stdout.decode().splitlines()[0])
    r = call('export', {"destination": dest, "expected": call('stamp', {"path": dest})['result'], "format": "pptx", "source": src})
    assert not r['error'], r['error']
    return dest


def pic(id_, x, y, w, h, rid='rIdLogo', geom='rect', adj=None):
    av = f'<a:avLst><a:gd name="adj" fmla="val {adj}"/></a:avLst>' if adj is not None else '<a:avLst/>'
    return (f'<p:pic><p:nvPicPr><p:cNvPr id="{id_}" name="{rid[3:]}"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="{geom}">{av}</a:prstGeom></p:spPr></p:pic>')


def main(out):
    import tempfile
    tmp = tempfile.mkdtemp()
    z = zipfile.ZipFile(plain_base(tmp))
    parts = {n: z.read(n) for n in z.namelist() if not n.startswith('ppt/slides/')}
    # keep presentation without slides
    pres = parts['ppt/presentation.xml'].decode()
    pres = re.sub(r'<p:sldIdLst\b[^>]*>.*?</p:sldIdLst>', '', pres, flags=re.S)   # LeoDoc writes xmlns on these tags
    parts['ppt/presentation.xml'] = pres.encode()
    rels = parts['ppt/_rels/presentation.xml.rels'].decode()
    rels = re.sub(r'<Relationship [^>]*relationships/slide"[^>]*/>', '', rels)
    parts['ppt/_rels/presentation.xml.rels'] = rels.encode()
    types = parts['[Content_Types].xml'].decode()
    types = re.sub(r'<Override\b[^>]*PartName="/ppt/slides/[^"]*"[^>]*/>', '', types)
    types = types.replace('presentation.main+xml', 'template.main+xml')
    # the parts PowerPoint itself always writes; without them some versions offer to repair the file
    P = 'http://schemas.openxmlformats.org/presentationml/2006/main'; CT = 'application/vnd.openxmlformats-officedocument.presentationml.'
    RT = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
    for name, xml, ct, rt in (('presProps', f'<p:presentationPr xmlns:p="{P}"/>', 'presProps', 'presProps'),
                              ('viewProps', f'<p:viewPr xmlns:p="{P}"/>', 'viewProps', 'viewProps'),
                              ('tableStyles', '<a:tblStyleLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" def="{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"/>', 'tableStyles', 'tableStyles')):
        parts[f'ppt/{name}.xml'] = (XML_DECL + xml).encode()
        types = types.replace('</Types>', f'<Override PartName="/ppt/{name}.xml" ContentType="{CT}{ct}+xml"/></Types>')
        rels = rels.replace('</Relationships>', f'<Relationship Id="rId{name}" Type="{RT}{rt}" Target="{name}.xml"/></Relationships>')
    parts['ppt/_rels/presentation.xml.rels'] = rels.encode()
    parts['[Content_Types].xml'] = types.encode()

    master = parts['ppt/slideMasters/slideMaster1.xml'].decode().replace('FFFFFF', BG)
    master = master.replace('<p:titleStyle/>', f'<p:titleStyle><a:lvl1pPr><a:defRPr sz="{T['title'] * 100}" b="1"><a:solidFill><a:srgbClr val="{TEXT}"/></a:solidFill></a:defRPr></a:lvl1pPr></p:titleStyle>')
    master = master.replace('<p:bodyStyle/>', f'<p:bodyStyle><a:lvl1pPr><a:defRPr sz="{T['body'] * 100}"><a:solidFill><a:srgbClr val="{BODY}"/></a:solidFill></a:defRPr></a:lvl1pPr></p:bodyStyle>')
    theme = parts['ppt/theme/theme1.xml'].decode()
    theme = theme.replace('<a:dk2><a:srgbClr val="15324F"/>', f'<a:dk2><a:srgbClr val="{ACCENT}"/>').replace('<a:lt2><a:srgbClr val="EEF2F6"/>', f'<a:lt2><a:srgbClr val="{PANEL}"/>').replace('<a:accent1><a:srgbClr val="15324F"/>', f'<a:accent1><a:srgbClr val="{ACCENT}"/>')
    theme = theme.replace('typeface="Noto Sans"', f'typeface="{TOKENS["font"]["family"]}"')
    parts['ppt/theme/theme1.xml'] = theme.encode()
    parts['ppt/slideMasters/slideMaster1.xml'] = master.encode()

    W, H = 12192000, 6858000
    G = TOKENS['slide']
    M, TOP = int(G['margin_in']['side'] * EMU), int(G['margin_in']['top'] * EMU)
    BOTTOM = H - int(G['margin_in']['bottom'] * EMU)
    full = W - 2 * M
    I = lambda inches: int(inches * EMU)
    E, NIGHT, ORANGE, BLUE, SURF2 = EVENT, C['night'], C['orange'], C['blue'], C['surface_2']
    title = lambda size=T['title'], y=TOP + 230000, h=430000, color=TEXT, w=full: sp(2, 'Title', M, y, w, h, ph='title', size=size * 100, color=color, bold=True)
    body = lambda y, size=T['body'], color=BODY, w=full: sp(3, 'Body', M, y, w, BOTTOM - y, ph='body', size=size * 100, color=color)
    small_logo = pic(23, W - M - I(1.0), H - I(0.36), I(1.0), I(0.24))   # bottom-right, in the margin: long titles stay clear
    SECTIONS = E['sections']

    def eyebrow(label):
        # the section label: an orange bar (the poster's accent) and small orange capitals above the title
        return (sp(12, 'Accent bar', M, TOP + I(0.015), I(0.05), I(0.15), fill=ORANGE)
                + sp(13, 'Section label', M + I(0.13), TOP, full, 200000, text=label.upper(), size=T['label'] * 100, color=C['orange_text'], bold=True))

    def content(label=None):
        return (eyebrow(label) if label else '') + title() + body(TOP + 800000) + small_logo

    def cover():
        lw = I(0.62) * 851 // 204
        # LeoDoc templates take rectangles only: the poster's round dots become an orange bullet glyph
        q = ''.join(tx(40 + 2 * i, 'Dot', M + I(0.28), I(3.92 + 0.85 * i), I(0.3), I(0.4), [[('●', 12, ORANGE, False, False)]])
                    + tx(41 + 2 * i, 'Question', M + I(0.62), I(3.92 + 0.85 * i), I(6.7), I(0.7), [[(t, 16, NIGHT, True, False)]])
                    for i, t in enumerate(E['questions']))
        col = (W - 2 * M) // 3
        band = (sp(50, 'Date band', 0, I(5.98), W, I(0.62), fill=NIGHT)
                + tx(51, 'Date', M, I(5.98), col, I(0.62), [[(E['date'], 18, 'FFFFFF', True, False)]], anchor='ctr')
                + sp(52, 'Divider', M + col - I(0.2), I(6.1), I(0.02), I(0.38), fill=C['teal_light'])
                + tx(53, 'Time', M + col, I(5.98), col, I(0.62), [[(E['time'], 18, 'FFFFFF', True, False)]], anchor='ctr')
                + sp(54, 'Divider', M + 2 * col - I(0.2), I(6.1), I(0.02), I(0.38), fill=C['teal_light'])
                + tx(55, 'Where', M + 2 * col, I(5.98), col, I(0.62), [[(E['where'], 18, 'FFFFFF', True, False), (f"  •  {E['price']}", 16, 'FFFFFF', False, False)]], anchor='ctr'))
        foot = (sp(60, 'Footer', 0, I(6.6), W, H - I(6.6), fill=SURF2)
                + tx(61, 'Motto', M, I(6.6), I(8), H - I(6.6), [[(E['motto'], 18, NIGHT, True, True)]], anchor='ctr')
                + tx(62, 'Tag', W - M - I(3), I(6.6), I(3), H - I(6.6), [('r', [(E['tag'], 16, NIGHT, False, False)])], anchor='ctr'))
        return (pic(20, M, I(0.33), lw, I(0.62))
                + tx(21, 'Badge', W - M - I(2.7), I(0.4), I(2.7), I(0.5), [('ctr', [(E['badge'], 16, 'FFFFFF', True, False)])], fill=C['orange_deep'], anchor='ctr')  # 3.2:1 with white; poster orange is 2.6:1
                + title(size=T['title_poster'], y=I(1.12), h=I(1.75), color=NIGHT, w=I(8.1))
                + sp(22, 'Underline', M, I(2.74), I(5.8), I(0.055), fill=ORANGE)
                + sp(3, 'Body', M, I(2.88), I(7.9), I(0.78), ph='body', size=1600, color=NIGHT, bold=True)
                + sp(30, 'Question card', M, I(3.68), I(7.65), I(2.05), fill=C['surface'])
                + q
                + pic(24, I(9.0), I(1.18), I(3.73), I(3.73) * 911 // 944, rid='rIdPhoto')   # corners are rounded in the PNG
                + sp(25, 'Name bar', I(9.0), I(5.0), I(0.06), I(0.8), fill=ORANGE)
                + tx(26, 'Name', I(9.2), I(4.93), I(3.6), I(0.45), [[(E['name'], 26, NIGHT, True, False)]])   # one paragraph per box (LeoDoc)
                + ''.join(tx(31 + i, 'Role', I(9.2), I(5.42 + 0.19 * i), I(3.6), I(0.2), [[(r, 11, NIGHT, False, False)]]) for i, r in enumerate(E['role']))
                + band + foot)

    def closing():
        return (sp(9, 'Panel', 0, 0, W, H, fill=NIGHT)
                + sp(22, 'Underline', M, I(3.35), I(5.8), I(0.055), fill=ORANGE)
                + title(size=T['title_cover'], y=I(2.2), h=I(1.05), color='FFFFFF')
                + sp(3, 'Body', M, I(3.6), full - I(3.2), I(1.6), ph='body', size=T['lead'] * 100, color=C['on_dark_dim'])
                + sp(27, 'Logo card', W - M - I(2.75), H - I(1.2), I(2.75), I(0.8), fill='FFFFFF')
                + pic(28, W - M - I(2.6), H - I(1.1), I(0.6) * 851 // 204, I(0.6))
                + tx(29, 'Tag', M, H - I(1.2), I(4), I(0.8), [[(E['tag'], 16, C['on_dark_dim'], False, False)]], anchor='ctr'))

    def section():
        return (sp(22, 'Underline', M, I(2.15), I(1.4), I(0.06), fill=ORANGE)
                + title(size=T['statement'], y=I(2.4), h=I(1.9)) + small_logo)

    layouts = {'Talk content': 'obj', 'Big number': 'obj', 'Section': 'title', 'Cover': 'obj', 'Closing': 'obj', **{n: 'obj' for n in SECTIONS}}
    shapes = {
        **{n: content(n) for n in SECTIONS},
        'Talk content': content(),
        'Big number': title(size=T['display'], y=TOP, h=1300000, color=ACCENT) + body(TOP + 1400000, size=T['lead']) + small_logo,
        'Section': section(),
        'Cover': cover(),
        'Closing': closing(),
    }
    pres_rels = parts['ppt/slideMasters/_rels/slideMaster1.xml.rels'].decode()
    master = parts['ppt/slideMasters/slideMaster1.xml'].decode()
    ids = ''
    for i, (name, kind) in enumerate(layouts.items(), 1):
        layout = (f'<p:sldLayout xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                  f'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" {NS_R} type="{kind}" preserve="1">'
                  f'<p:cSld name="{name}"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
                  f'<p:grpSpPr/>{shapes[name]}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>')
        parts[f'ppt/slideLayouts/slideLayout{i}.xml'] = layout.encode()
        parts[f'ppt/slideLayouts/_rels/slideLayout{i}.xml.rels'] = parts['ppt/slideLayouts/_rels/slideLayout1.xml.rels']
        ids += f'<p:sldLayoutId id="{2147483648 + i}" r:id="rIdL{i}"/>'
        if i > 1:
            types = parts['[Content_Types].xml'].decode().replace('</Types>',
                f'<Override PartName="/ppt/slideLayouts/slideLayout{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/></Types>')
            parts['[Content_Types].xml'] = types.encode()
    master = re.sub(r'<p:sldLayoutIdLst>.*?</p:sldLayoutIdLst>', f'<p:sldLayoutIdLst>{ids}</p:sldLayoutIdLst>', master)
    parts['ppt/slideMasters/slideMaster1.xml'] = master.encode()
    pres_rels = re.sub(r'<Relationship [^>]*slideLayout[^>]*/>', '', pres_rels).replace('</Relationships>', ''.join(
        f'<Relationship Id="rIdL{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout{i}.xml"/>'
        for i in range(1, len(layouts) + 1)) + '</Relationships>')
    parts['ppt/slideMasters/_rels/slideMaster1.xml.rels'] = pres_rels.encode()

    parts['ppt/media/pik-logo.png'] = open(LOGO, 'rb').read()
    parts['ppt/media/speaker.png'] = open(PHOTO, 'rb').read()
    image = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/image'
    for k in [k for k in parts if k.startswith('ppt/slideLayouts/_rels/')]:
        parts[k] = parts[k].decode().replace('</Relationships>', f'<Relationship Id="rIdLogo" Type="{image}" Target="../media/pik-logo.png"/>'
                                             f'<Relationship Id="rIdPhoto" Type="{image}" Target="../media/speaker.png"/></Relationships>').encode()
    if 'Extension="png"' not in parts['[Content_Types].xml'].decode():
        parts['[Content_Types].xml'] = parts['[Content_Types].xml'].decode().replace('</Types>', '<Default Extension="png" ContentType="image/png"/></Types>').encode()
    check_package(parts)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as o:
        for n in ['[Content_Types].xml'] + sorted(k for k in parts if k != '[Content_Types].xml'):
            # fixed entry times and document dates: the same inputs give the same template sha256
            data = parts[n]
            if n == 'docProps/core.xml':
                data = re.sub(rb'(<dcterms:(?:created|modified)[^>]*>)[^<]*', rb'\g<1>2026-12-24T00:00:00Z', data)
            o.writestr(zipfile.ZipInfo(n, date_time=(2026, 12, 24, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    data = open(out, 'rb').read()
    req = {"id": 1, "operation": "presentation_template", "params": {"bytes_base64": base64.b64encode(data).decode()}}
    r = json.loads(subprocess.run([CORE], input=(json.dumps(req) + '\n').encode(), capture_output=True).stdout.decode().splitlines()[0])
    print(json.dumps(r.get('error') or r['result'], ensure_ascii=False, indent=1)[:3000])


main(sys.argv[1])
