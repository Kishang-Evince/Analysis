#!/usr/bin/env python3
"""Build a one-page explainer site from a site.json content file.

Usage:
  python3 build.py SITE_JSON [--out DIR] [--mmdc PATH] [--chrome PATH]

SITE_JSON is the content file (see reference/site-schema.md).
Mermaid .mmd paths inside it are relative to the folder that holds SITE_JSON.
The output is OUT/index.html, one self-contained file (charts are inlined SVG).

Structure (fixed): one Home page, then a group of 7 pages per agent.
Every agent has its own overview, steps, charts, questions, FAQ, glossary and flashcards.
"""
import argparse, html, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

# fixed rules: change them in SKILL.md and here together, never per project
LIMITS = {
    'decided': (4, 6),
    'steps': (6, 9),
    'faq': (6, 8),
    'glossary': (10, 14),
    'flashcards': (8, 10),
    'wont': (3, 5),
    'diagrams': (2, 3),
    'agents': (1, 4),
}
BAD_CHARS = ['—', ';']  # no em dash, no semicolon in any visible text
PAGES = [('overview', 'Overview'), ('how', 'How it works'), ('diagrams', 'Diagrams'),
         ('questions', 'Questions and assumptions'), ('faq', 'FAQ'), ('glossary', 'Glossary'), ('cards', 'Flashcards')]


def e(t):
    return html.escape(str(t), quote=True)


def rich(t):
    """Escape, then allow **bold** only."""
    return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', e(t))


def check_count(name, n, warn, who=''):
    lo, hi = LIMITS[name]
    if not (lo <= n <= hi):
        warn.append('%s%s has %d items, expected %d to %d' % (who + ': ' if who else '', name, n, lo, hi))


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


def section(sid, tag, title, body, on=False, wide=False):
    cls = ' '.join(c for c in ('on' if on else '', 'wide' if wide else '') if c)
    return '<section id="%s"%s>\n  <span class="tag">%s</span>\n  <h1>%s</h1>\n  %s\n</section>' % (
        e(sid), ' class="%s"' % cls if cls else '', e(tag), e(title), body)


def build(spec_path, out_dir, mmdc, chrome):
    spec = json.load(open(spec_path))
    base = os.path.dirname(os.path.abspath(spec_path))
    warn = []
    details = {}
    nav = []
    secs = []
    agents = spec['agents']
    check_count('agents', len(agents), warn)

    def btn(i, label, on=False):
        return '<button data-tab="%s"%s>%s</button>' % (e(i), ' class="on"' if on else '', e(label))

    # ---- Home: both agents side by side, plus how they fit together
    h = spec['home']
    nav.append('    ' + btn('home', 'Home', True))
    home_cards = [dict(a['card'], title=a['nav'], link=a['id'] + '-overview') for a in agents]
    body = '<p class="lead">%s</p>\n  %s\n  <h2>The big idea in one line</h2>\n  <div class="card"><p>%s</p></div>' % (
        rich(h['lead']), cards(home_cards), rich(h['one_line']))
    if len(agents) >= 2:
        t = h['together']
        flow = '<b>&rarr;</b>\n    '.join('<span>%s %s</span>' % (s['icon'], e(s['label'])) for s in t['flow'])
        body += ('\n  <h2>How the agents work together</h2>\n  <p>%s</p>\n  <div class="flow">\n    %s\n  </div>\n'
                 '  <div class="card green" style="margin-top:12px"><p>%s</p></div>\n  <h2>Shared pieces</h2>\n  %s'
                 % (rich(t['lead']), flow, rich(t['why']), cards(t['shared'])))
    secs.append(section('home', 'Home', h['title'], body, True))

    # ---- one group of seven pages per agent
    for a in agents:
        who = a['id']
        for name in ('steps', 'decided', 'wont', 'faq', 'glossary', 'flashcards', 'diagrams'):
            check_count(name, len(a[name]), warn, who)
        nav.append('    <div class="grp"><div class="gl" role="button" tabindex="0" aria-expanded="true">%s</div><div class="gi">' % e(a['nav']))
        for key, label in PAGES:
            nav.append('      ' + btn('%s-%s' % (who, key), label))
        nav.append('    </div></div>')
        tag = a['nav']

        # overview
        secs.append(section(who + '-overview', tag, 'Overview: ' + a['nav'],
                            '<p class="lead">%s</p>\n  <h2>In one line</h2>\n  <div class="card green"><p>%s</p></div>\n  <h2>What is already decided</h2>\n  %s\n  <h2>What it will not do</h2>\n  %s'
                            % (rich(a['lead']), rich(a['one_line']), cards(a['decided']), cards([{'body': w} for w in a['wont']], 'stop'))))
        # how it works
        parts = ['<ol class="steps">\n' + '\n'.join('    <li>%s</li>' % rich(s) for s in a['steps']) + '\n  </ol>']
        for t in a.get('tables', []):
            parts.append('<h2>%s</h2>' % e(t['title']))
            if t.get('intro'):
                parts.append('<p>%s</p>' % rich(t['intro']))
            parts.append(table(t['head'], t['rows']))
        secs.append(section(who + '-how', tag, 'How it works', '\n  '.join(parts)))
        # diagrams
        figs = '\n  '.join(figure(d, base, mmdc, chrome, details) for d in a['diagrams'])
        secs.append(section(who + '-diagrams', tag, 'Diagrams', '<p class="lead">Click any box to see what it means.</p>\n  ' + figs, wide=True))
        # questions
        q = a['questions']
        qs = '\n'.join('    <li>%s%s</li>' % (rich(i['q']), ' <small>%s</small>' % rich(i['note']) if i.get('note') else '') for i in q['list'])
        qbody = '<p class="lead">%s</p>\n  <h2>Still open</h2>\n  <ol class="qs">\n%s\n  </ol>' % (rich(q['lead']), qs)
        if q.get('answered'):
            qbody += '\n  <h2>Already answered</h2>\n  ' + cards([{'title': i['q'], 'body': i['a'], 'kind': 'green'} for i in q['answered']])
        qbody += '\n  <h2>Our assumptions</h2>\n  ' + cards([{'body': x} for x in q['assumptions']], 'warn')
        secs.append(section(who + '-questions', tag, 'Questions and assumptions', qbody))
        # faq
        fq = '\n  '.join('<details><summary>%s</summary><p>%s</p></details>' % (e(i['q']), rich(i['a'])) for i in a['faq'])
        secs.append(section(who + '-faq', tag, 'FAQ', fq))
        # glossary
        secs.append(section(who + '-glossary', tag, 'Glossary', table(['Word', 'Simple meaning'], a['glossary'])))
        # flashcards
        fc = '\n    '.join('<button class="fc" type="button"><div class="fc-in"><div class="fc-f">%s</div><div class="fc-b">%s</div></div></button>'
                           % (e(x), e(y)) for x, y in a['flashcards'])
        secs.append(section(who + '-cards', tag, 'Flashcards', '<p class="lead">Click a card to flip it.</p>\n  <div class="flash">\n    %s\n  </div>' % fc))

    # ---- rules that apply to all visible text
    for t in collect_text(spec):
        for bad in BAD_CHARS:
            if bad in t:
                warn.append('forbidden character %r in: %s' % (bad, t[:60]))
    # ---- every diagram box needs a description
    for a in agents:
        for d in a['diagrams']:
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
    items = 1 + len(PAGES) * len(agents)
    print('wrote %s (%d KB), %d side menu items in %d groups' % (os.path.join(out_dir, 'index.html'), len(page) // 1024, items, len(agents)))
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
