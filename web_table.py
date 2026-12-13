"""web_table.py: extracts a table from a public web page to a CSV file, without a browser.

Usage: python -I web_table.py URL output.csv [--table N] [--max N] [--ranked] [--sep ";"] [--overwrite] [--local]
  --table N   : index of the data table (0 = the first one). Default: the first "wikitable",
                otherwise the table with the most rows.
  --max N     : keep only N data rows (the header row is always kept).
  --ranked    : keep only the rows whose first cell is a number (drops "World", totals...).
  --sep S     : column separator (one character, or "tab"). Default: the Windows list separator,
                which Excel uses to split CSV files (";" where decimals use a comma, "," elsewhere).
  --overwrite : replace the output file if it already exists (refused otherwise).
  --local     : allow an address on the local network or on this machine (refused otherwise).

Skips footnote markers (<sup class="reference">), hidden sort keys, styles and scripts.
Numbers like "1 438 069 596" become "1438069596". Prints the row count and the first 3 rows.
For a page that needs a sign-in or is built with JavaScript, use the browser instead.

Safeguards: http(s) only, public addresses only (redirects included, unless --local),
15 MB at most, .csv output that never overwrites, cells that start like a formula neutralized.
"""
import argparse, csv, html.parser, ipaddress, os, re, socket, sys, urllib.parse, urllib.request

NUM = re.compile(r'[\d\s  ]+(?:[.,]\d+)?')
MAX_BYTES = 15 * 1024 * 1024           # a heavier page is refused
FORMULA = re.compile(r'^[=+\-@\t\r]')   # a spreadsheet would run these cells as formulas


def safe(s):
    """Neutralizes a cell that starts like a formula (CSV injection), except signed numbers and
    single characters ("-" often means "not applicable"; one character is not a formula)."""
    return "'" + s if len(s) > 1 and FORMULA.match(s) and not NUM.fullmatch(s.lstrip('+-')) else s


def default_sep():
    """The Windows list separator, which Excel uses to split CSV files; ',' if it can't be read."""
    if sys.platform == 'win32':
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(8)
            if ctypes.windll.kernel32.GetLocaleInfoEx(None, 0x0C, buf, 8) and len(buf.value) == 1:  # LOCALE_SLIST
                return buf.value
        except Exception:
            pass
    return ','


def is_public(url):
    """True if the URL's host only leads to public addresses (neither the local network nor this machine)."""
    host = urllib.parse.urlsplit(url).hostname
    if not host:
        return False
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return True  # unknown name: urlopen will report the error itself
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split('%')[0])
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global:
            return False
    return True


def check(url, local):
    if not re.match(r'https?://', url, re.I):
        sys.exit(f'ERROR: address refused ({url}): http:// or https:// only.')
    if not local and not is_public(url):
        sys.exit(f'ERROR: {url} leads to the local network or to this machine; add --local if that is intended.')


def opener(local):
    """urlopen that checks every redirect again (a public page can't send the request to the local network)."""
    class Redirects(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            check(newurl, local)
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    return urllib.request.build_opener(Redirects)


class Reader(html.parser.HTMLParser):
    """Hidden text: <style>, <script>, footnote markers <sup class="reference">, sort keys
    (<span class="sortkey"> or style display:none). Other <sup> ("1st") are kept."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.stack, self.hidden, self.tags, self.n = [], [], 0, [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls, style = a.get('class') or '', (a.get('style') or '').replace(' ', '')
        words = cls.split()
        if tag in ('style', 'script', 'sup', 'span'):
            hidden = (tag in ('style', 'script') or (tag == 'sup' and 'reference' in words)
                      or (tag == 'span' and ('sortkey' in words or 'display:none' in style)))
            self.tags.append((tag, hidden))
            self.hidden += hidden
        elif tag == 'table':
            self.stack.append({'cls': cls, 'rows': [], 'row': None, 'cell': None, 'n': self.n})
            self.n += 1
        elif self.stack:
            t = self.stack[-1]
            if tag == 'tr':
                t['row'] = []
            elif tag in ('td', 'th') and t['row'] is not None:
                t['cell'] = []
            elif tag == 'br' and t['cell'] is not None:
                t['cell'].append(' ')

    def handle_endtag(self, tag):
        if tag in ('style', 'script', 'sup', 'span'):
            # pop back to the matching opening tag (tolerates badly closed HTML)
            for i in range(len(self.tags) - 1, -1, -1):
                if self.tags[i][0] == tag:
                    for _, h in self.tags[i:]:
                        self.hidden -= h
                    del self.tags[i:]
                    break
            return
        if not self.stack:
            return
        t = self.stack[-1]
        if tag in ('td', 'th') and t['cell'] is not None and t['row'] is not None:
            s = ' '.join(''.join(t['cell']).split())
            if NUM.fullmatch(s):
                s = re.sub(r'[\s  ]', '', s)
            t['row'].append(s)
            t['cell'] = None
        elif tag == 'tr' and t['row'] is not None:
            if t['row']:
                t['rows'].append(t['row'])
            t['row'] = None
        elif tag == 'table':
            self.tables.append(self.stack.pop())

    def handle_data(self, d):
        if self.stack and self.stack[-1]['cell'] is not None and not self.hidden:
            self.stack[-1]['cell'].append(d)


def main():
    ap = argparse.ArgumentParser(description='Extracts a table from a public web page to CSV, without a browser.')
    ap.add_argument('url')
    ap.add_argument('output')
    ap.add_argument('--table', type=int)
    ap.add_argument('--max', type=int)
    ap.add_argument('--ranked', action='store_true')
    ap.add_argument('--sep')
    ap.add_argument('--overwrite', action='store_true')
    ap.add_argument('--local', action='store_true')
    o = ap.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

    if not o.output.lower().endswith('.csv'):
        sys.exit('ERROR: the output file must end in .csv.')
    if os.path.exists(o.output) and not o.overwrite:
        sys.exit(f'ERROR: {o.output} already exists (add --overwrite to replace it).')
    sep = default_sep() if o.sep is None else ('\t' if o.sep.lower() in ('tab', '\\t') else o.sep)
    if len(sep) != 1:
        sys.exit('ERROR: --sep takes a single character (or "tab").')
    check(o.url, o.local)
    req = urllib.request.Request(o.url, headers={'User-Agent': 'Mozilla/5.0 (compatible; web-table/1.1)'})
    with opener(o.local).open(req, timeout=30) as resp:
        raw = resp.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            sys.exit('ERROR: page over 15 MB, refused.')
        page = raw.decode(resp.headers.get_content_charset() or 'utf-8', 'replace')

    reader = Reader()
    reader.feed(page)
    tables = sorted((t for t in reader.tables if len(t['rows']) >= 2), key=lambda t: t['n'])
    if not tables:
        sys.exit('ERROR: no data table in the page (built with JavaScript? use the browser).')
    if o.table is not None:
        if not 0 <= o.table < len(tables):
            sys.exit(f'ERROR: --table {o.table}: the page only has {len(tables)} tables (0 to {len(tables) - 1}).')
        t = tables[o.table]
    else:
        wiki = [t for t in tables if 'wikitable' in t['cls']]
        t = wiki[0] if wiki else max(tables, key=lambda t: len(t['rows']))

    header, rows = t['rows'][0], t['rows'][1:]
    if o.ranked:
        rows = [r for r in rows if r and re.fullmatch(r'\d+', r[0])]
    if o.max:
        rows = rows[:o.max]
    with open(o.output, 'w', encoding='utf-8', newline='') as f:
        csv.writer(f, delimiter=sep).writerows([[safe(c) for c in r] for r in [header] + rows])
    print(f'OK: {len(rows)} rows, {len(header)} columns ({len(tables)} tables in the page) -> {o.output}')
    for r in [header] + rows[:3]:
        print('  ' + sep.join(r))


if __name__ == '__main__':
    main()
