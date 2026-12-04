#!/usr/bin/env python3
"""Build a one-page explainer site from a site.json content file.

Usage:
  python3 build.py SITE_JSON [--out DIR] [--mmdc PATH] [--chrome PATH]

SITE_JSON is the content file (see reference/site-schema.md).
Mermaid .mmd paths inside it are relative to the folder that holds SITE_JSON.
The output is OUT/index.html, one self-contained file (charts are inlined SVG).
"""
import argparse, html, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

# fixed rules: change them in SKILL.md and here together, never per project
LIMITS = {
    'overview_cards': (2, 3),
    'decided': (4, 6),
    'steps': (6, 9),
    'faq': (6, 8),
    'glossary': (10, 14),
    'flashcards': (8, 10),
    'wont': (3, 5),
    'agents': (1, 4),
}
BAD_CHARS = ['—', ';']  # no em dash, no semicolon in any visible text


def e(t):
    return html.escape(str(t), quote=True)


def rich(t):
    """Escape, then allow **bold** only."""
    return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', e(t))


def check_count(name, n, warn):
    lo, hi = LIMITS[name]
    if not (lo <= n <= hi):
        warn.append('%s has %d items, expected %d to %d' % (name, n, lo, hi))


def collect_text(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from collect_text(v)
    elif isinstance(o, list):
        for v in o:
            yield from collect_text(v)


def render_mermaid(mmd_path, svg_id, mmdc, chrome):
    tmp = tempfile.mkdtemp()
    out = os.path.join(tmp, svg_id + '.svg')
    cfg = os.path.join(tmp, 'pp.json')
    conf = {'args': ['--no-sandbox']}
    if chrome:
        conf['executablePath'] = chrome
    json.dump(conf, open(cfg, 'w'))
    cmd = [mmdc, '-i', mmd_path, '-o', out, '-I', svg_id, '-b', 'white', '-p', cfg, '-q']
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(out):
        sys.exit('mmdc failed for %s\n%s' % (mmd_path, r.stderr or r.stdout))
    svg = open(out).read()
    shutil.rmtree(tmp, ignore_errors=True)
    return re.sub(r'^<\?xml[^>]*>', '', svg).strip()


def figure(d, base, mmdc, chrome, details):
    did = d['id']
    svg = render_mermaid(os.path.join(base, d['mmd']), did, mmdc, chrome)
    details[did] = d['nodes']
    head = '<h2>%s</h2>\n  ' % e(d['heading']) if d.get('heading') else ''
    return (head + '<figure class="diagram" data-diagram="%s">'
            '<div class="zbar"><span class="hint">Click a box to see what it means. Drag to move. Ctrl + scroll to zoom.</span>'
            '<span class="zbtns"><button type="button" data-z="out" aria-label="Zoom out">&minus;</button>'
            '<button type="button" data-z="fit" aria-label="Fit to width">Fit</button>'
            '<button type="button" data-z="in" aria-label="Zoom in">+</button>'
            '<span class="zlvl">100%%</span></span></div>'
            '<div class="chart">%s</div>'
            '<figcaption>%s</figcaption>'
            '<div class="detail" aria-live="polite"><p class="detail-empty">Nothing selected yet.</p></div></figure>'
            % (e(did), svg, e(d['caption'])))


def cards(items, default_kind=''):
    out = []
    for c in items:
        kind = c.get('kind', default_kind)
        icon = '<div class="big">%s</div>' % c['icon'] if c.get('icon') else ''
        title = '<h3>%s</h3>' % e(c['title']) if c.get('title') else ''
        link = '<p style="margin-top:8px"><a href="#%s">Read more</a></p>' % e(c['link']) if c.get('link') else ''
        out.append('<div class="card %s">%s%s<p>%s</p>%s</div>' % (kind, icon, title, rich(c['body']), link))
    return '<div class="cards">\n    ' + '\n    '.join(out) + '\n  </div>'


def table(head, rows):
    th = ''.join('<th>%s</th>' % e(h) for h in head)
    body = ''.join('<tr>' + ''.join('<td>%s</td>' % rich(c) for c in r) + '</tr>' for r in rows)
    return '<div class="table-wrap"><table>\n    <tr>%s</tr>\n    %s\n  </table></div>' % (th, body)


def build(spec_path, out_dir, mmdc, chrome):
    spec = json.load(open(spec_path))
    base = os.path.dirname(os.path.abspath(spec_path))
    warn = []
    details = {}
    nav = []
    secs = []

    def nav_btn(i, label, on=False):
        nav.append('    <button data-tab="%s"%s>%s</button>' % (e(i), ' class="on"' if on else '', e(label)))

    # 1 overview (always first, always present)
    o = spec['overview']
    check_count('overview_cards', len(o['cards']), warn)
    check_count('decided', len(o['decided']), warn)
    nav_btn('overview', 'Overview', True)
    secs.append('''<section id="overview" class="on">
  <span class="tag">Overview</span>
  <h1>%s</h1>
  <p class="lead">%s</p>
  %s
  <h2>The big idea in one line</h2>
  <div class="card"><p>%s</p></div>
  <h2>%s</h2>
  %s
</section>''' % (e(o['title']), rich(o['lead']), cards(o['cards']), rich(o['one_line']),
                 e(o.get('decided_heading', 'What is already decided')), cards(o['decided'])))

    # 2 one tab per agent
    agents = spec['agents']
    check_count('agents', len(agents), warn)
    for a in agents:
        check_count('steps', len(a['steps']), warn)
        check_count('wont', len(a['wont']), warn)
        nav_btn(a['id'], a['nav'])
        parts = ['<span class="tag">%s</span>' % e(a['tag']), '<h1>%s</h1>' % e(a['title']),
                 '<p class="lead">%s</p>' % rich(a['lead']),
                 '<h2>How it works, step by step</h2>',
                 '<ol class="steps">\n' + '\n'.join('    <li>%s</li>' % rich(s) for s in a['steps']) + '\n  </ol>']
        for t in a.get('tables', []):
            parts.append('<h2>%s</h2>' % e(t['title']))
            if t.get('intro'):
                parts.append('<p>%s</p>' % rich(t['intro']))
            parts.append(table(t['head'], t['rows']))
        if a.get('diagrams'):
            parts.append('<h2>Pictures</h2>')
            for d in a['diagrams']:
                parts.append(figure(d, base, mmdc, chrome, details))
        parts.append('<h2>What it will not do</h2>')
        parts.append(cards([{'body': w} for w in a['wont']], 'stop'))
        secs.append('<section id="%s">\n  %s\n</section>' % (e(a['id']), '\n  '.join(parts)))

    # 3 together (only when there are two or more agents)
    if len(agents) >= 2:
        t = spec['together']
        nav_btn('together', 'How they work together')
        flow = '<b>&rarr;</b>\n    '.join('<span>%s %s</span>' % (s['icon'], e(s['label'])) for s in t['flow'])
        secs.append('''<section id="together">
  <span class="tag">The full journey</span>
  <h1>%s</h1>
  <p class="lead">%s</p>
  <div class="flow">
    %s
  </div>
  <h2>Why this matters</h2>
  <div class="card green"><p>%s</p></div>
  <h2>Shared pieces</h2>
  %s
</section>''' % (e(t['title']), rich(t['lead']), flow, rich(t['why']), cards(t['shared'])))

    # 4 questions and assumptions
    q = spec['questions']
    nav_btn('questions', 'Questions and assumptions')
    qs = '\n'.join('    <li>%s%s</li>' % (rich(i['q']), ' <small>%s</small>' % rich(i['note']) if i.get('note') else '') for i in q['list'])
    secs.append('''<section id="questions">
  <span class="tag">Before we build</span>
  <h1>%s</h1>
  <p class="lead">%s</p>
  <ol class="qs">
%s
  </ol>
  <h2>Our assumptions</h2>
  %s
</section>''' % (e(q['title']), rich(q['lead']), qs, cards([{'body': a} for a in q['assumptions']], 'warn')))

    # 5 faq
    check_count('faq', len(spec['faq']), warn)
    nav_btn('faq', 'FAQ')
    fq = '\n  '.join('<details><summary>%s</summary><p>%s</p></details>' % (e(i['q']), rich(i['a'])) for i in spec['faq'])
    secs.append('<section id="faq">\n  <span class="tag">FAQ</span>\n  <h1>Common questions</h1>\n  %s\n</section>' % fq)

    # 6 glossary
    check_count('glossary', len(spec['glossary']), warn)
    nav_btn('glossary', 'Glossary')
    secs.append('<section id="glossary">\n  <span class="tag">Glossary</span>\n  <h1>Words used in the proposals</h1>\n  %s\n</section>'
                % table(['Word', 'Simple meaning'], spec['glossary']))

    # 7 flashcards (always last)
    check_count('flashcards', len(spec['flashcards']), warn)
    nav_btn('cards', 'Flashcards')
    fc = '\n    '.join('<button class="fc" type="button"><div class="fc-in"><div class="fc-f">%s</div><div class="fc-b">%s</div></div></button>'
                       % (e(a), e(b)) for a, b in spec['flashcards'])
    secs.append('<section id="cards">\n  <span class="tag">Study</span>\n  <h1>Flashcards</h1>\n  <p class="lead">Click a card to flip it.</p>\n  <div class="flash">\n    %s\n  </div>\n</section>' % fc)

    # rules that apply to all visible text
    for t in collect_text(spec):
        for bad in BAD_CHARS:
            if bad in t:
                warn.append('forbidden character %r in: %s' % (bad, t[:60]))
    # every diagram node needs a description
    for a in agents:
        for d in a.get('diagrams', []):
            src = open(os.path.join(base, d['mmd'])).read()
            if 'sequenceDiagram' in src:
                n_msgs = len([l for l in src.splitlines() if re.search(r'-{1,2}>>', l)])
                for i in range(n_msgs):
                    if 'm%d' % i not in d['nodes']:
                        warn.append('%s: message m%d has no description' % (d['id'], i))
            else:
                ids = set(re.findall(r'\b([A-Za-z][A-Za-z0-9_]*)\s*(?:\[|\(|\{)', src))
                groups = set(re.findall(r'^\s*subgraph\s+([A-Za-z][A-Za-z0-9_]*)', src, re.M))
                for i in sorted(ids - groups):
                    if i not in d['nodes'] and i != 'subgraph':
                        warn.append('%s: node %s has no description' % (d['id'], i))

    tpl = open(os.path.join(HERE, 'template.html')).read()
    page = (tpl.replace('{{TITLE}}', e(spec['title'])).replace('{{BRAND}}', rich(spec['brand']))
            .replace('{{SUBTITLE}}', e(spec['subtitle'])).replace('{{NAV}}', '\n'.join(nav))
            .replace('{{MAIN}}', '\n\n'.join(secs)).replace('{{DETAILS_JSON}}', json.dumps(details)))
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, 'index.html'), 'w').write(page)
    print('wrote %s (%d KB), %d side menu items' % (os.path.join(out_dir, 'index.html'), len(page) // 1024, len(nav)))
    for w in warn:
        print('WARNING:', w)
    return 1 if warn else 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('site_json')
    ap.add_argument('--out', default=None)
    ap.add_argument('--mmdc', default=shutil.which('mmdc') or 'mmdc')
    ap.add_argument('--chrome', default=shutil.which('google-chrome') or shutil.which('chromium') or '')
    a = ap.parse_args()
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.site_json)), 'site')
    sys.exit(build(a.site_json, out, a.mmdc, a.chrome))
