"""Static rebuild of the UXfolio portfolio, matched to the live UXfolio layout.

Layout model: UXfolio uses a 12-column grid (55px columns, 48px gutters, 1188px wide,
126px side padding at 1440px). Every block in pages.json carries its x/width, so each
column's grid position is recovered as start = (x-126)/103 + 1, span = (w+48)/103.
Section-specific settings (gallery type, card style, backgrounds) were measured from
the live UXfolio preview and are listed in SEC below.

The contact address is read from the CONTACT_EMAIL environment variable.
"""
import json, re, os, shutil, html
from PIL import Image

SRC = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(SRC, '..', 'dist')
P = json.load(open(os.path.join(SRC, 'pages.json')))
M = json.load(open(os.path.join(SRC, 'urlmap.json')))
EMAIL = os.environ.get('CONTACT_EMAIL', '').strip()

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT + '/img', exist_ok=True)
os.makedirs(OUT + '/work', exist_ok=True)

# ---------------------------------------------------------------- images
used = {}
TRIMWHITE = {'Onboarding_16x9-485641.webp', 'Home_Discovery_16x9-0125f5.webp', 'ArtVenture_01_16x9-ad0021.webp',
             'ArtVenture_02_16x9-f0affd.webp', 'Profile_16x9-af795f.webp'}
TRIM = {'favio-hero-full-fe241f.webp', 'sprout-hero-safe-ee7774.webp'}

def img(url):
    fn = M.get(url)
    if not fn:
        return None
    if fn not in used:
        src = os.path.join(SRC, 'img', fn)
        im = Image.open(src)
        if fn in TRIMWHITE:
            from PIL import ImageChops
            rgb = im.convert('RGB')
            bb = ImageChops.difference(rgb, Image.new('RGB', rgb.size, (255, 255, 255))).point(lambda v: 255 if v > 12 else 0).getbbox()
            pad = int(0.025 * rgb.width)
            bb = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(rgb.width, bb[2] + pad), min(rgb.height, bb[3] + pad))
            im = rgb.crop(bb)
            im.save(os.path.join(OUT, 'img', fn), 'WEBP', quality=92)
        elif fn in TRIM and im.mode == 'RGBA':
            im = im.crop(im.split()[-1].getbbox())
            im.save(os.path.join(OUT, 'img', fn), 'WEBP', quality=92)
        else:
            shutil.copy(src, os.path.join(OUT, 'img', fn))
        used[fn] = im.size
    return fn

def dims(fn):
    return used.get(fn, (0, 0))

def copy_static_img(path, name):
    shutil.copy(path, os.path.join(OUT, 'img', name))
    return name

# ---------------------------------------------------------------- text helpers
def clean(h):
    """Keep inline colours (UXfolio uses coloured spans for accents), drop editor noise."""
    h = h or ''
    def span(m):
        c = re.search(r'color:\s*(rgb\([^)]*\)|#[0-9a-fA-F]{3,6})', m.group(0))
        if c and c.group(1).replace(' ', '') not in ('rgb(0,0,0)', '#000000'):
            return f'<span style="color:{c.group(1)}">'
        return '<span>'
    h = re.sub(r'<span[^>]*>', span, h)
    h = re.sub(r'<font[^>]*>|</font>', '', h)
    h = re.sub(r'\s(class|data-[a-z-]+)="[^"]*"', '', h)
    h = re.sub(r'<(p|h\d|li|ul|ol|strong|em|b|i|u|br|blockquote)\s+style="[^"]*"', r'<\1', h)
    h = re.sub(r'<a ([^>]*?)href="([^"]+)"[^>]*>', r'<a href="\2" target="_blank" rel="noopener">', h)
    h = h.replace('<p></p>', '').replace('<span></span>', '')
    return h.strip()

def text(h):
    return html.unescape(re.sub(r'<[^>]+>', '', h or '')).strip()

E = html.escape

def style_of(b, extra=''):
    st = []
    a = b.get('align')
    if a in ('center', 'right'):
        st.append(f'text-align:{a}')
    c = (b.get('color') or '').replace(' ', '')
    if c and c not in ('rgb(0,0,0)',):
        st.append(f'color:{b["color"]}')
    if extra:
        st.append(extra)
    return f' style="{";".join(st)}"' if st else ''

def col_of(x, w):
    start = max(1, round((x - 126) / 103) + 1)
    span = max(1, round((w + 48) / 103))
    return start, min(13, start + span)

# ---------------------------------------------------------------- blocks
def iframe_html(src):
    src = src.strip()
    portrait = 'video/12433' in src
    if 'vimeo' in src:
        src = src + ('&' if '?' in src else '?') + 'background=1&title=0&byline=0&portrait=0'
        return f'<div class="video{" portrait" if portrait else ""}"><iframe src="{E(src)}" title="Prototype video" loading="lazy" allow="autoplay; fullscreen; picture-in-picture" allowfullscreen></iframe></div>'
    return f'<div class="embed"><iframe src="{E(src)}" title="Interactive prototype" loading="lazy" allowfullscreen></iframe></div>'

def img_html(b, ctx, cls='media'):
    fn = img(b['src'])
    if not fn:
        return ''
    w, h = dims(fn)
    return f'<figure class="{cls}"><img src="{ctx}img/{fn}" alt="{E(b.get("alt") or "")}" width="{w}" height="{h}" loading="lazy"></figure>'

def btn_html(b, ctx=''):
    href = b.get('href') or '#'
    label = b.get('label') or 'Open'
    if 'resume' in label.lower():
        return f'<div class="actions"><a class="ubtn" href="{ctx}resume.pdf" download="Mugdha-Gupta-Resume.pdf">{E(label)}</a></div>'
    return f'<div class="actions"><a class="ubtn" href="{E(href)}" target="_blank" rel="noopener">{E(label)}</a></div>'

def block_html(b, ctx=''):
    t = b['t']
    if t in ('H1', 'H2', 'H3', 'H4', 'H5', 'H6'):
        tag = t.lower()
        return f'<{tag}{style_of(b)}>{clean(b["html"])}</{tag}>'
    if t == 'P':
        return f'<p{style_of(b)}>{clean(b["html"])}</p>'
    if t in ('UL', 'OL'):
        return f'<{t.lower()}{style_of(b)}>{clean(b["html"])}</{t.lower()}>'
    if t == 'BLOCKQUOTE':
        return f'<blockquote>{clean(b["html"])}</blockquote>'
    if t == 'IMG':
        return img_html(b, ctx)
    if t == 'IFRAME':
        if 'figma.com' in b['src']:
            return ''
        return iframe_html(b['src'])
    if t == 'BTN':
        return btn_html(b, ctx)
    return ''

def columns(blocks):
    """Group blocks into grid columns by x; blocks without x (buttons, embeds) join the previous column."""
    cols = []
    last = None
    for b in blocks:
        x = b.get('x')
        if x is None:
            if b['t'] == 'IFRAME':
                last = {'x': -1, 'w': 1188, 'items': [b]}
                cols.append(last)
            elif last is not None:
                last['items'].append(b)
            else:
                last = {'x': 126, 'w': 1188, 'items': [b]}
                cols.append(last)
            continue
        for c in cols:
            if c['x'] >= 0 and abs(c['x'] - x) < 40:
                c['items'].append(b); c['w'] = max(c['w'], b.get('w', 0)); last = c; break
        else:
            last = {'x': x, 'w': b.get('w', 0), 'items': [b]}
            cols.append(last)
    return cols

def is_meta(items):
    heads = [x for x in items if x['t'].startswith('H')]
    if len(heads) < 2 or len(items) > 2 * len(heads): return False
    if any(len(text(x['html'])) > 22 for x in heads): return False
    return all(len(text(x.get('html', ''))) < 45 for x in items if x['t'] == 'P')

def grid_cols(cols, ctx, override=None, valign='middle'):
    out = ''
    for i, c in enumerate(cols):
        if override and i < len(override):
            s, e = override[i]
        elif c['x'] < 0:
            s, e = 1, 13
        else:
            s, e = col_of(c['x'], c['w'])
        inner = ''.join(block_html(b, ctx) for b in c['items'])
        meta = ' meta' if is_meta(c['items']) else ''
        out += f'<div class="col v-{valign}{meta}" style="--s:{s};--e:{e}">{inner}</div>'
    return f'<div class="grid">{out}</div>'

FIGMA_PROTO = 'https://www.figma.com/proto/q6hb7TULKvbZAwvLGEbPES/Favio-Wireframes?node-id=1497-19006&starting-point-node-id=1070%3A6983&show-proto-sidebar=1&page-id=1070%3A6860'

# ---------------------------------------------------------------- per-section settings measured from UXfolio
SEC = {
    # graffix
    '21ac82': {'gal': 'phones', 'n': 5},
    '2723ef': {'gal': 'carousel'},
    '2b4dfd': {'gal': 'grid', 'n': 2},
    '1ef377': {'gal': 'grid', 'n': 3},
    '1acfd5': {'card': ('outline', '#EBEBEB', 16)},
    'ad2904': {'card': ('fill', '#F1CCCB', 16)},
    # sprout
    '6b2c96': {'card': ('fill', '#F0F5D2', 16)},
    '81e433': {'card': ('fill', '#FFFFFF', 16), 'bg': '#F0F5D2'},
    '6b80be': {'bg': '#F0F5D2'},
    '6c000d': {'bg': '#F0F5D2'},
    '71c16f': {'gal': 'grid', 'n': 2, 'bg': '#F0F5D2'},
    '729af3': {'gal': 'carousel'},
    '74af2b': {'gal': 'grid', 'n': 2},
    '78d3ee': {'gal': 'phones', 'n': 3, 'bg': '#F0F5D2'},
    '7a4b9b': {'gal': 'phone-slider'},
    '79fc82': {'gal': 'laptops'},
    '6f0ea6': {'pad': (0, 60)},
    # favio
    '3f8003': {'bg': '#07B875'},
    'dad33b': {'card': ('fill', '#F4F6F9', 16)},
    'db57b2': {'card': ('fill', '#FFFFFF', 12), 'bg': '#F4F6F9'},
    'e136ff': {'gal': 'slider', 'ratio': None},
    'c26ca5': {'gal': 'grid', 'n': 2},
    'e39c53': {'gal': 'phones', 'n': 5},
    '2617f4': {'gal': 'phones', 'n': 4},
    'bb2c74': {'gal': 'slider', 'ratio': '4/3'},
    'e5b1e4': {'pad': (20, 20)},
    'e47ae5': {'pad': (0, 60)},
    '229127': {'pad': (0, 60)},
    'be8f71': {'cols': [(1, 1), (3, 11)]},
    'dc6851': {'frame': True},
    'e47ae5': {'frame': True},
    '229127': {'frame': True},
    # guided run
    'a94549': {'card': ('fill', '#E1E1E1', 16)},
    'd68f68': {'gal': 'slider', 'ratio': '16/9'},
    'a94543': {'gal': 'phone-slider'},
    # about
    'df3a42': {'bg': '#FFE9C2'},
    '32a553': {'bg': '#FFE9C2'},
    '326119': {'bg': '#FFE9C2'},
}

def sec_open(sid, typ, extra_cls=''):
    cfg = SEC.get(sid, {})
    st = []
    if 'bg' in cfg:
        st.append(f'background:{cfg["bg"]}')
    if 'pad' in cfg:
        st.append(f'padding-top:{cfg["pad"][0]}px;padding-bottom:{cfg["pad"][1]}px')
    s = f' style="{";".join(st)}"' if st else ''
    return f'<section id="s-{sid}" class="sec sec-{typ} {extra_cls}"{s}><div class="wrap">'

CAPS = {
    '2723ef': ['01. Onboarding Screens', '02. Homepage', '03. ArtVenture', '04. ArtVenture Hunt', '05. Profile'],
    'bb2c74': [('2.', 'Rider Confirmation'), ('3.', 'Tracking Progress'), ('4.', 'Expected Delay')],
}

def phone(inner):
    return f'<div class="phone"><i class="pbtn" aria-hidden="true"></i><div class="phone-screen">{inner}</div><span class="island" aria-hidden="true"></span></div>'

def render_gallery(s, sid, ctx):
    cfg = SEC.get(sid, {})
    seen, imgs = set(), []
    for b in s['blocks']:
        if b['t'] != 'IMG':
            continue
        fn = img(b['src'])
        if fn and fn not in seen:
            seen.add(fn); imgs.append(fn)
    kind = cfg.get('gal', 'grid')
    def tag(fn, cls=''):
        w, h = dims(fn)
        return f'<img class="{cls}" src="{ctx}img/{fn}" alt="" width="{w}" height="{h}" loading="lazy">'
    if kind == 'phones':
        items = ''.join(phone(tag(fn)) for fn in imgs)
        if sid in ('e39c53', '2617f4'):
            items = items.replace('<div class="phone">', '<div class="phone static">')
        return f'<div class="gal-phones" style="--n:{cfg["n"]}">{items}</div>'
    if kind == 'grid':
        items = ''.join(f'<figure class="media">{tag(fn)}</figure>' for fn in imgs)
        return f'<div class="gal-grid" style="--n:{cfg["n"]}">{items}</div>'
    ui = '<div class="slide-ui"><div class="dots"></div><div class="arrows"><button type="button" class="arw prev" aria-label="Previous">&#8592;</button><button type="button" class="arw next" aria-label="Next">&#8594;</button></div></div>'
    caps = CAPS.get(sid, [])
    def cap(i):
        if i >= len(caps): return ''
        c = caps[i]
        if isinstance(c, tuple):
            return f'<p class="cap cap-num"><span>{E(c[0])}</span><span>{E(c[1])}</span></p>'
        return f'<p class="cap">{E(c)}</p>'
    if kind == 'carousel':
        items = ''.join(f'<div class="slide">{tag(fn)}{cap(i)}</div>' for i, fn in enumerate(imgs))
        return f'<div class="carousel" data-slider><div class="track">{items}</div>{ui}</div>'
    if kind == 'laptops':
        items = ''.join(f'<div class="slide"><div class="laptop"><div class="laptop-screen">{tag(fn)}</div><div class="laptop-base"></div></div></div>' for fn in imgs)
        return f'<div class="carousel laptops" data-slider><div class="track">{items}</div>{ui}</div>'
    if kind == 'phone-slider':
        items = ''.join(f'<div class="slide">{phone(tag(fn))}</div>' for fn in imgs)
        return f'<div class="slider phone-slider" data-slider><div class="track">{items}</div>{ui}</div>'
    if kind == 'slider':
        r = cfg.get('ratio')
        items = ''.join(f'<div class="slide"><div class="slide-in">{tag(fn, "fit" if r else "")}{cap(i)}</div></div>' for i, fn in enumerate(imgs))
        extra = ' ui-center' if sid == 'bb2c74' else ''
        return f'<div class="slider wide{extra}" data-slider{f" style=--ratio:{r}" if r else ""}><div class="track">{items}</div>{ui}</div>'
    return ''

def render_cards(s, sid, ctx):
    kind, color, radius = SEC.get(sid, {}).get('card', ('outline', '#EBEBEB', 16))
    cards, cur = [], None
    for b in s['blocks']:
        if cur is None or (b['t'].startswith('H') and any(not x['t'].startswith('H') for x in cur['items'])) \
                or (b['t'] == 'IMG' and cur['items']) or abs(b.get('x', cur['x']) - cur['x']) > 40:
            cur = {'x': b.get('x', 126), 'w': b.get('w', 300), 'items': []}
            cards.append(cur)
        cur['items'].append(b)
    out = ''
    metac = all(len(c['items']) == 2 and c['items'][0]['t'].startswith('H') and c['items'][1]['t'] == 'P'
                and len(text(c['items'][0]['html'])) < 22 and len(text(c['items'][1]['html'])) < 45 for c in cards)
    for c in cards:
        s0, e0 = col_of(c['x'] - 32, c['w'] + 64)
        inner = ''.join(block_html(b, ctx) for b in c['items'])
        out += f'<div class="card card-{kind}" style="--s:{s0};--e:{e0};--cbg:{color};--cr:{radius}px">{inner}</div>'
    return f'<div class="grid cards{" meta-cards" if metac else ""}">{out}</div>'

def render_accordion(s, ctx):
    cols = columns(s['blocks'])
    title = ''
    if len(cols) > 1:
        tc = cols[0]; rest = [b for c in cols[1:] for b in c['items']]
        ts, te = col_of(tc['x'], tc['w'])
        rs, re_ = col_of(cols[1]['x'], cols[1]['w'])
        title = f'<div class="col v-top" style="--s:{ts};--e:{te}">{"".join(block_html(b, ctx) for b in tc["items"])}</div>'
    else:
        rest = cols[0]['items']; rs, re_ = 1, 13
    items, cur = [], None
    for b in rest:
        if b['t'].startswith('H'):
            cur = [b, []]; items.append(cur)
        elif cur:
            cur[1].append(b)
    acc = ''
    for i, (h, body) in enumerate(items):
        tag = h['t'].lower()
        acc += (f'<details class="acc"{" open" if i == 0 else ""}><summary><{tag}>{clean(h["html"])}</{tag}>'
                f'<span class="chev" aria-hidden="true"></span></summary>'
                f'<div class="acc-body">{"".join(block_html(b, ctx) for b in body)}</div></details>')
    return f'<div class="grid">{title}<div class="col v-top" style="--s:{rs};--e:{re_}">{acc}</div></div>'

def render_section(s, ctx):
    typ = s['cls'].split()[1].replace('ufo-sec--', '')
    sid = s['id'][-6:]
    if typ == 'navigation':
        return ''
    if typ == 'animatedtext':
        items = []
        for t in (s.get('text') or '').split('\n'):
            t = t.strip()
            if t and t not in items:
                items.append(t)
        seq = ''.join(f'<span class="mq-item">{E(t)}</span><span class="mq-arrow" aria-hidden="true">&#8594;</span>' for t in items)
        return (f'<section class="sec sec-animatedtext" aria-label="{E(", ".join(items))}"><div class="mq">'
                f'<div class="mq-track" aria-hidden="true"><div class="mq-seq">{seq}</div><div class="mq-seq">{seq}</div></div></div></section>')
    if typ == 'process':
        parts = [t.strip() for t in (s.get('text') or '').split('\n') if t.strip()]
        steps = [(parts[i], parts[i + 1]) for i in range(0, len(parts) - 1, 2)]
        lis = ''.join(f'<li><span class="pnum">{E(a)}</span><span class="plabel">{E(b)}</span></li>' for a, b in steps)
        return f'@@PROCESS@@<div class="process" style="background:{SEC.get(sid, {}).get("bg", "#fff")}"><div class="wrap"><ol class="psteps">{lis}</ol></div></div>'
    out = sec_open(sid, typ)
    bl = s['blocks']
    if typ == 'gallery':
        out += render_gallery(s, sid, ctx)
    elif typ == 'cards':
        out += render_cards(s, sid, ctx)
    elif typ == 'accordion':
        out += render_accordion(s, ctx)
    elif typ == 'dividerline':
        out += f'<div class="divider">{"".join(block_html(b, ctx) for b in bl)}<span class="line"></span></div>'
    elif typ == 'contactform':
        cols = columns([b for b in bl if b['t'] != 'BTN'])
        left = ''.join(block_html(b, ctx) for b in cols[0]['items'])
        out += (f'<div class="grid"><div class="col v-middle" style="--s:1;--e:7">{left}</div>'
                f'<div class="col v-middle" style="--s:7;--e:13"><form class="cform" data-to="{E(EMAIL)}">'
                f'<label>Email<input type="email" name="email" required></label>'
                f'<label>Name<input type="text" name="name" required></label>'
                f'<label>Message<textarea name="message" rows="5" required></textarea></label>'
                f'<button class="ubtn" type="submit">Send email</button></form></div></div>')
    else:
        if not bl:
            return ''
        g = grid_cols(columns(bl), ctx, SEC.get(sid, {}).get('cols'))
        if sid == 'dc6851':
            g = re.sub(r'<figure class="media">(<img [^>]+>)</figure>',
                       lambda m: '<div class="phone static">' + '<i class="pbtn" aria-hidden="true"></i><div class="phone-screen">' + m.group(1) + '</div><span class="island" aria-hidden="true"></span></div>', g)
        elif SEC.get(sid, {}).get('frame'):
            g = g.replace('<figure class="media">', '<figure class="media framed">')
        if sid == 'be8f71':
            btn = next((x for x in bl if x['t'] == 'BTN'), {})
            arrow = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M5 3h8v8M13 3 3 13" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
            g = (f'<div class="proto-cta">'
                 f'<a class="pbtn-main" href="{E(btn.get("href", "#"))}" target="_blank" rel="noopener">Visit Favio {arrow}</a>'
                 f'<a class="pbtn-alt" href="{E(FIGMA_PROTO)}" target="_blank" rel="noopener">View Figma prototype {arrow}</a>'
                 f'</div>')
        out += g
    return out + '</div></section>'

# ---------------------------------------------------------------- chrome
import hashlib
VER = hashlib.md5((open(os.path.join(SRC, 'v2', 'styles.css'), 'rb').read() + open(os.path.join(SRC, 'v2', 'site.js'), 'rb').read())).hexdigest()[:8]

FONTS = {
    'default': ('Lexend:wght@400;500;600;700', 'Lexend', 'Roboto'),
    'guided-run': ('Barlow+Condensed:wght@500;600;700', "'Barlow Condensed'", 'Inter'),
    'favio': ('Outfit:wght@400;500;600;700', "'Uni Neue','Outfit'", 'Roboto'),
}
GF_BASE = 'family=Roboto:wght@400;500;700&family=Inter:wght@400;500;600&family=Source+Sans+3:wght@400;600&family=PT+Serif:wght@700'

def head(title, desc, ctx, page='default', active=''):
    gf, hfont, bfont = FONTS.get(page, FONTS['default'])
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:type" content="website">
<meta property="og:image" content="https://mugdhagupta97.github.io/og-card.jpg?v=2">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Mugdha Gupta, UX/UI Designer in Vancouver">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="https://mugdhagupta97.github.io/og-card.jpg?v=2">
<link rel="icon" href="{ctx}favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{ctx}styles.css?v={VER}">
<style>:root{{--hf:{hfont},Lexend,system-ui,sans-serif;--bf:{bfont},system-ui,sans-serif}}</style>
</head>
<body class="page-{page}">
<a class="skip" href="#main">Skip to content</a>
<header class="nav">
  <div class="navbar">
    <a class="logo" href="{ctx}index.html" aria-label="Mugdha Gupta, home">Mugdha</a>
    <button class="burger" type="button" aria-label="Open menu" aria-expanded="false"><span></span><span></span><span></span></button>
    <nav aria-label="Main">
      <a class="flip{' on' if active == 'home' else ''}" href="{ctx}index.html" data-text="Home"><span>Home</span></a>
      <a class="flip{' on' if active == 'about' else ''}" href="{ctx}about.html" data-text="About"><span>About</span></a>
      <a class="flip" href="https://www.behance.net/mugdhagupta7" target="_blank" rel="noopener" data-text="Other Works"><span>Other Works</span></a>
      <a class="flip" href="{ctx}resume.pdf" data-text="Resume"><span>Resume</span></a>
    </nav>
  </div>
</header>
<main id="main">
'''

ICON = {
    'behance': '<span class="be">Bē</span>',
    'linkedin': '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9.75h4v11H3v-11zm6.5 0h3.8v1.5h.1c.5-1 1.8-1.8 3.6-1.8 3.9 0 4.5 2.4 4.5 5.6v5.7h-4v-5c0-1.2 0-2.8-1.7-2.8s-2.3 1.3-2.3 2.7v5.1h-4v-11z"/></svg>',
    'instagram': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="3.5" width="17" height="17" rx="5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="17.2" cy="6.8" r="1.2" fill="currentColor"/></svg>',
}
LINKS = {'behance': 'https://www.behance.net/mugdhagupta7', 'linkedin': 'https://www.linkedin.com/in/mugdhagupta7/',
         'instagram': 'https://www.instagram.com/the_wild.flower/'}

def socials(order):
    return '<div class="socials">' + ''.join(
        f'<a href="{LINKS[k]}" target="_blank" rel="noopener" aria-label="{k.title()}">{ICON[k]}</a>' for k in order) + '</div>'

def foot(ctx):
    mail = f'<h2 class="f-mail"><a href="mailto:{E(EMAIL)}">{E(EMAIL)}</a></h2>' if EMAIL else ''
    return f'''<footer class="sec footer">
  <div class="wrap">
    <p class="f-kicker"><strong>Let's Connect</strong></p>
    {mail}
    {socials(['linkedin', 'behance', 'instagram'])}
    <div class="f-line"></div>
    <nav class="f-links" aria-label="Footer">
      <a class="flip" href="{ctx}index.html" data-text="Home"><span>Home</span></a>
      <a class="flip" href="{ctx}about.html" data-text="About"><span>About</span></a>
      <a class="flip" href="https://www.behance.net/mugdhagupta7" target="_blank" rel="noopener" data-text="Other Works"><span>Other Works</span></a>
      <a class="flip" href="{ctx}resume.pdf" data-text="Resume"><span>Resume</span></a>
    </nav>
    <p class="copy">&copy; Mugdha Gupta 2026</p>
  </div>
</footer>
</main>
<script src="{ctx}site.js?v={VER}" defer></script>
</body>
</html>
'''

# ---------------------------------------------------------------- projects
CASES = [
    # key, title, subtitle (as on UXfolio home), accent
    ('guided-run', 'Guided Run Design', 'Real-time pacing for runners', '#F5A623'),
    ('graffix', 'Graffix', "Let's Explore Local Creativity", '#E43D37'),
    ('favio', 'Favio', 'Sustainable Same-Day Delivery', '#07B875'),
    ('sprout', 'Sprout', 'Sow and grow your farming goals', '#57B84A'),
]
TAGS = {'guided-run': ['Smartwatch', 'Personal project'], 'graffix': ['Mobile app', 'Capstone'],
        'favio': ['Progressive web app', 'Team project'], 'sprout': ['Responsive web app', 'Team project']}
cards_by_title = {c['title']: c for c in P['home']['cards'] if c.get('title')}

def thumb_file(key, title):
    tf = os.path.join(SRC, 'thumbs', key + '.webp')
    if os.path.exists(tf):
        return copy_static_img(tf, f'thumb-{key}.webp')
    c = cards_by_title.get(title)
    for u, *_ in (c or {}).get('imgs', []):
        fn = img(u)
        if fn:
            return fn
    return None

THUMBS = {k: thumb_file(k, t) for k, t, _, _ in CASES}

def related(key, ctx):
    i = [c[0] for c in CASES].index(key)
    others = [CASES[(i + j) % 4] for j in (1, 2, 3)]
    items = ''.join(
        f'<a class="rel" href="{k}.html"><span class="rel-img"><img src="{ctx}img/{THUMBS[k]}" alt="" loading="lazy"></span>'
        f'<span class="rel-title" style="color:{a}">{E(t)}</span><span class="rel-sub">{E(s)}</span></a>'
        for k, t, s, a in others)
    return f'<section class="sec related"><div class="wrap"><h2>Read more of my case studies</h2><div class="rel-grid">{items}</div></div></section>'

# ---------------------------------------------------------------- case pages
def mainheader(s, ctx):
    sid = s['id'][-6:]
    bl = s['blocks']
    txt = [b for b in bl if b['t'] != 'IMG']
    im = next((b for b in bl if b['t'] == 'IMG'), None)
    t_s, t_e = col_of(txt[0]['x'], max(b['w'] for b in txt))
    center = txt[0].get('align') == 'center'
    tx = ''
    for b in txt:
        tag = 'h1' if b['t'] == 'H1' else ('p' if b['t'] == 'P' or len(text(b['html'])) > 80 else 'h2')
        fs = (b.get('fs') or '').replace('px', '')
        tx += f'<{tag} class="mh-{tag}"{style_of(b, f"--fs:{fs}")}>{clean(b["html"])}</{tag}>'
    i_s, i_e = col_of(im['x'], im['w']) if im else (1, 13)
    img_tag = img_html(im, ctx, 'mh-media') if im else ''
    cls = 'mh-center' if center else 'mh-side'
    return (sec_open(sid, 'mainheader', cls) +
            f'<div class="grid"><div class="col mh-text" style="--s:{t_s};--e:{t_e}">{tx}</div>'
            f'<div class="col mh-img" style="--s:{i_s};--e:{i_e}">{img_tag}</div></div></div></section>')

def case_page(key, title, sub, accent):
    ctx = '../'
    page = key if key in FONTS else 'default'
    secs = P[key]['sections']
    hero = next(s for s in secs if 'mainheader' in s['cls'])
    intro = next((b for b in hero['blocks'] if b['t'] in ('H2', 'P')), None)
    out = head(f'{title} – Mugdha Gupta', text(intro['html']) if intro else sub, ctx, page)
    body = ''
    proc_end = None
    for s in secs:
        if s is hero:
            body += mainheader(s, ctx); continue
        h = render_section(s, ctx)
        if h.startswith('@@PROCESS@@'):
            # UXfolio pins the process bar while the following sections scroll (sections 9-30 on Sprout)
            body += '<div class="process-wrap" data-process>' + h[len('@@PROCESS@@'):]
            proc_end = 30
            continue
        body += h + '\n'
        if proc_end is not None and s.get('i') == proc_end:
            body += '</div>'; proc_end = None
    if proc_end is not None:
        body += '</div>'
    out += body + related(key, ctx) + foot(ctx)
    open(f'{OUT}/work/{key}.html', 'w').write(out)

for k, t, s, a in CASES:
    case_page(k, t, s, a)

# ---------------------------------------------------------------- home
home_img = img(P['home']['hero']['img'])
hw, hh = dims(home_img)
cards = ''.join(f'''<a class="project" href="work/{k}.html">
  <span class="p-img"><img src="img/{THUMBS[k]}" alt="{E(t)} thumbnail" loading="lazy"></span>
  <span class="p-title"><span class="ul">{E(t)}</span></span>
  <span class="p-sub">{E(s)}</span>
  <span class="p-tags">{''.join(f'<span>{E(x)}</span>' for x in TAGS[k])}</span>
</a>''' for k, t, s, a in CASES)
idx = head('Mugdha Gupta – Product Designer', 'Mugdha Gupta is a product designer in Vancouver crafting usable and delightful experiences for web, mobile and wearables.', '', 'default', 'home')
idx += f'''<section class="sec home-hero">
  <canvas class="dotgrid" aria-hidden="true"></canvas>
  <div class="wrap"><div class="grid">
    <div class="col v-middle hero-text" style="--s:2;--e:12">
      <h1>Hi, I’m Mugdha Gupta</h1>
      <h2>A product designer crafting usable and delightful experiences</h2>
      <p class="hero-loc">Based in Vancouver, BC · UX/UI for web, mobile &amp; wearables</p>
      {socials(['behance', 'linkedin', 'instagram'])}
    </div>
  </div></div>
</section>
<section class="sec projects" id="work"><div class="wrap"><div class="sec-head"><h2>Selected work</h2></div><div class="pgrid">{cards}</div></div></section>
'''
idx += foot('')
open(f'{OUT}/index.html', 'w').write(idx)

# ---------------------------------------------------------------- about
abt = head('About – Mugdha Gupta', 'About Mugdha Gupta, a product designer in Vancouver.', '', 'default', 'about')
for s in P['about']['sections']:
    abt += render_section(s, '') + '\n'
abt += foot('')
open(f'{OUT}/about.html', 'w').write(abt)

# ---------------------------------------------------------------- static
for f in ('styles.css', 'site.js', 'favicon.svg', 'og-card.jpg'):
    shutil.copy(os.path.join(SRC, 'v2', f), OUT)
shutil.copytree(os.path.join(SRC, 'v2', 'fonts'), os.path.join(OUT, 'fonts'))
shutil.copy(os.path.join(SRC, 'resume', 'Mugdha-Gupta-UX-UI-Designer-Resume.pdf'), os.path.join(OUT, 'resume.pdf'))
open(os.path.join(OUT, '.nojekyll'), 'w').write('')
open(os.path.join(OUT, '404.html'), 'w').write(head('Page not found – Mugdha Gupta', 'Page not found', '/') + '<section class="sec"><div class="wrap" style="text-align:center;padding:160px 0 40px"><h1>Page not found</h1><p><a class="ubtn" href="/">Back to home</a></p></div></section>' + foot('/'))
# highlight the delay feature on the first and last screens of Favio's delay scenario
from PIL import ImageDraw
for _fn, _box, _r in [('7-Delivery_complete-Notificatopn-57a63c.webp', (228, 452, 366, 490), 19),
                      ('ZQ6ulFNRp8o83wVu-0d4198.webp', (22, 662, 350, 736), 16)]:
    if not os.path.exists(os.path.join(OUT, 'img', _fn)):
        continue
    _im = Image.open(os.path.join(SRC, 'img', _fn)).convert('RGB')
    S = 4
    big = _im.resize((_im.width * S, _im.height * S), Image.LANCZOS)
    ImageDraw.Draw(big).rounded_rectangle([v * S for v in _box], radius=_r * S, outline=(7, 184, 117), width=3 * S)
    big.resize(_im.size, Image.LANCZOS).save(os.path.join(OUT, 'img', _fn), 'WEBP', quality=94)
print('built', len(used), 'images', '(no contact email set)' if not EMAIL else '')
