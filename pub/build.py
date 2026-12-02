#!/usr/bin/env python3
"""民意目擊者 PollWitness：多頁靜態輸出（第二階段）

只編輯專案根目錄的 pollwitness_index.html（母版），執行：
    python pub/build.py
就會在專案根目錄產出 10 個分頁的 index.html、robots.txt、sitemap.xml。
只用 Python 標準函式庫。
"""
import html, json, os, re, sys

SITE = 'https://pollwitness.reali.work'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'pollwitness_index.html')
BRAND = '民意目擊者 PollWitness'

# key：路由鍵（同 #hash）；view：預設顯示的 section[data-view]；sub：2026 九合一第三層
PAGES = [
    dict(key='', view='home',
         title='民意目擊者 PollWitness｜台灣公開民調整理',
         desc='民意目擊者整理台灣公開民調：施政滿意度、政黨支持度、選舉與議題民調。每個數字都追回原始出處，各家分開呈現，不混成平均。'),
    dict(key='approval', view='approval',
         title=f'總統施政滿意度：各家民調走勢｜{BRAND}',
         desc='賴清德總統施政滿意度與信任度，各家民調機構每月數字、走勢與調查方法並列，每一筆都附原始出處。'),
    dict(key='party', view='party',
         title=f'政黨支持度：各家民調走勢｜{BRAND}',
         desc='民進黨、國民黨、民眾黨的支持度與藍綠陣營，各家民調機構分開呈現，附題目、樣本與原始出處。'),
    dict(key='election', view='election',
         title=f'選舉民調總覽：2026 九合一與 2028 大選｜{BRAND}',
         desc='2026 九合一六都市長與 2028 總統、立委、不分區政黨票的公開民調整理，依場次切換，各家數字與方法分開呈現。'),
    dict(key='election/2026/results', view='election', sub='results',
         title=f'2026 九合一開票結果：22 縣市長版圖與議會席次｜{BRAND}',
         desc='2026 九合一 22 縣市長得票最高者、和 2022 相比哪些縣市換黨執政，以及縣市議員各黨席次與六都議會是否過半；數字來自中選會計票網站。'),
    dict(key='election/2026/polls', view='election', sub='polls',
         title=f'2026 六都市長選前民調對照｜{BRAND}',
         desc='台北、新北、桃園、台中、台南、高雄六都市長選前公開民調：各家最新一期、兩人差距走勢與全部民調，附調查方法與原始出處。'),
    dict(key='election/2026/audit', view='election', sub='audit',
         title=f'2026 六都選後開票檢驗：各家民調和開票差多少｜{BRAND}',
         desc='把 2026 六都市長開票結果和選前各家民調對照：哪些城市民調大致抓對、哪一家最接近開票、平均差幾個百分點。'),
    dict(key='issues', view='issues',
         title=f'議題民調：國防、兩岸、能源、經濟與社會｜{BRAND}',
         desc='台灣全國性議題民調整理，附題目原文、委託與執行單位；同一議題不同機構、不同問法並列比較。'),
    dict(key='sources', view='sources',
         title=f'追蹤來源：各家民調機構｜{BRAND}',
         desc='民意目擊者持續追蹤的民調機構：調查頻率、委託與執行單位、訪問方式，以及去哪裡找原始報告。'),
    dict(key='about', view='about',
         title=f'揭露聲明與方法｜{BRAND}',
         desc='民意目擊者的收錄規則、方法揭露、計算方式、常見問題與更正紀錄；經營者與政治中立聲明。'),
]


def path_of(key):
    return '/' if not key else f'/{key}/'


ROUTE_KEYS = ('home', 'approval', 'party', 'election', 'issues', 'sources', 'about')


def href_for(key):
    """把站內 #hash 連結換成乾淨路徑（給沒有執行 JS 的爬蟲看）。"""
    if key in ('', 'home'):
        return '/'
    if key == 'election/2026':
        return '/election/2026/results/'
    if key in [p['key'] for p in PAGES]:
        return path_of(key)
    if key.startswith('election/'):
        return '/election/#' + key
    if key == 'changelog' or key.startswith('ab-'):
        return '/about/#' + key
    return None


def sub(pattern, repl, s, label):
    out, n = re.subn(pattern, repl, s, count=1)
    if n != 1:
        sys.exit(f'找不到要替換的標籤：{label}')
    return out


def section_spans(s):
    """回傳每個頂層 section[data-view] 的 (view, 內容起點, 內容終點)；內層 <section> 用深度計算配對。"""
    out = []
    for m in re.finditer(r'<section data-view="([^"]+)"[^>]*>', s):
        depth, i = 1, m.end()
        for t in re.finditer(r'<(/?)section\b[^>]*>', s[i:]):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                out.append((m.group(1), i, i + t.start()))
                break
        else:
            sys.exit('section 沒有配對：' + m.group(1))
    return out


def wrap_other_views(s, view):
    """非本頁的區塊包進 <template data-pw>：原始 HTML 只露出本頁內容，頁面程式啟動時再還原。"""
    spans = [x for x in section_spans(s) if x[0] != view]
    for v, a, b in sorted(spans, key=lambda x: -x[1]):
        s = s[:a] + '<template data-pw>' + s[a:b] + '</template>' + s[b:]
    return s


def strip_tags(h):
    h = re.sub(r'</li>\s*<li>', '；', h)
    h = re.sub(r'<[^>]+>', '', h)
    return re.sub(r'\s+', ' ', html.unescape(h)).strip().rstrip('；')


def faq_items(src):
    """從母版 DIS 取「讀民調常見問題」（g='faq'），題目用 FQ 對照的問句。"""
    fq = {}
    m = re.search(r'FQ=(\{.*?\});', src)
    if m:
        fq = json.loads(m.group(1))
    items = re.findall(r"\['([^']+)','faq',`(.*?)`\]", src, flags=re.S)
    return [(fq.get(t, t), strip_tags(b)) for t, b in items]


def json_ld(src, page, asof_iso):
    url = SITE + path_of(page['key'])
    org = {'@type': 'Organization', '@id': SITE + '/#org', 'name': BRAND, 'alternateName': ['民意目擊者', 'PollWitness'],
           'url': SITE + '/', 'logo': SITE + '/icon-512.png'}
    site = {'@type': 'WebSite', '@id': SITE + '/#website', 'name': BRAND, 'alternateName': ['民意目擊者', 'PollWitness'],
            'url': SITE + '/', 'inLanguage': 'zh-Hant-TW', 'publisher': {'@id': SITE + '/#org'}}
    web = {'@type': 'WebPage', '@id': url + '#webpage', 'url': url, 'name': page['title'], 'description': page['desc'],
           'inLanguage': 'zh-Hant-TW', 'isPartOf': {'@id': SITE + '/#website'}, 'dateModified': asof_iso}
    graph = [org, site, web]
    if page['key']:
        crumbs = [('首頁', SITE + '/')]
        parts = page['key'].split('/')
        names = {'approval': '施政滿意度', 'party': '政黨支持度', 'election': '選舉民調', 'issues': '議題民調',
                 'sources': '追蹤來源', 'about': '揭露聲明與方法', 'results': '開票結果', 'polls': '選前民調', 'audit': '選後開票檢驗'}
        if parts[0] == 'election' and len(parts) > 1:
            crumbs.append(('選舉民調', SITE + '/election/'))
            crumbs.append(('2026 九合一' + names[parts[-1]], url))
        else:
            crumbs.append((names[parts[0]], url))
        graph.append({'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(crumbs)]})
    ds = DATASETS.get(page['key'])
    if ds:
        graph.append({'@type': 'Dataset', '@id': url + '#dataset', 'name': ds[0], 'description': ds[1], 'url': url,
                      'keywords': ds[2], 'inLanguage': 'zh-Hant-TW', 'isAccessibleForFree': True,
                      'spatialCoverage': {'@type': 'Place', 'name': '台灣'},
                      'dateModified': asof_iso, 'creator': {'@id': SITE + '/#org'}, 'publisher': {'@id': SITE + '/#org'}})
        if ds[3]:
            graph[-1]['temporalCoverage'] = ds[3]
    if page['key'] == 'about':
        qa = faq_items(src)
        if qa:
            graph.append({'@type': 'FAQPage', '@id': url + '#faq', 'mainEntity': [
                {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in qa]})
    data = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, separators=(',', ':'))
    return '<script type="application/ld+json">' + data.replace('</', '<\\/') + '</script>\n'


# Dataset：名稱、說明、關鍵字、時間範圍（只標有逐筆民調資料的頁面）
DATASETS = {
    'approval': ('台灣總統施政滿意度民調整理', '各家民調機構公開發布的總統施政滿意度與信任度，逐期記錄調查日期、樣本數、抽樣誤差、委託與執行單位及原始出處；不同機構分開呈現、不做平均。',
                 ['施政滿意度', '總統', '民意調查', '台灣'], None),
    'party': ('台灣政黨支持度民調整理', '各家民調機構公開發布的全國政黨支持度、藍綠陣營與政黨好感度，逐期記錄題目、樣本、誤差、委託與執行單位及原始出處；不同機構分開呈現。',
              ['政黨支持度', '民進黨', '國民黨', '民眾黨', '民意調查', '台灣'], None),
    'issues': ('台灣全國性議題民調整理', '國防、兩岸、能源、經濟與民生、國會、司法、社會、外交等全國性議題的公開民調，附題目原文或報導轉述、委託與執行單位及原始出處。',
               ['議題民調', '民意調查', '台灣'], None),
    'election/2026/polls': ('2026 六都市長選前民調整理', '2026 年台北、新北、桃園、台中、台南、高雄市長選舉的公開選前民調，逐筆記錄調查日期、方式、樣本、誤差、委託與執行單位及原始出處。',
                            ['2026 九合一', '六都市長', '選舉民調', '台灣'], None),
    'election/2026/results': ('2026 九合一縣市長與縣市議員開票結果', '2026 年 22 縣市長各候選人得票數與得票率、和 2022 的當選人對照，以及縣市議員各黨席次；數字來自中選會計票資訊。',
                              ['2026 九合一', '開票結果', '縣市長', '縣市議員', '台灣'], '2026-11-28'),
    'election/2026/audit': ('2026 六都選前民調與開票結果比較', '把 2026 六都市長開票結果與封關前 30 天內各家選前民調對照，計算各家預測差距與方向是否正確。',
                            ['2026 九合一', '民調準確度', '選舉民調', '台灣'], None),
}


def build_page(src, page, titles, asof_iso):
    key, url = page['key'], SITE + path_of(page['key'])
    t, d = html.escape(page['title'], quote=True), html.escape(page['desc'], quote=True)
    s = src
    s = sub(r'<title>.*?</title>', f'<title>{t}</title>', s, 'title')
    s = sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{d}">', s, 'description')
    s = sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{t}">', s, 'og:title')
    s = sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{d}">', s, 'og:description')
    s = sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', s, 'og:url')
    s = sub(r'<meta property="og:image" content="[^"]*">', f'<meta property="og:image" content="{SITE}/og.jpg">', s, 'og:image')
    s = sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', s, 'canonical')
    init = ('<script>window.__INIT_ROUTE__=' + json.dumps(key) + ';window.__TITLES__='
            + json.dumps(titles, ensure_ascii=False) + ';</script>\n')
    s = s.replace('</head>', init + json_ld(src, page, asof_iso) + '</head>', 1)
    # 預設顯示對應分頁，避免首頁閃一下
    s = sub(r'<section data-view="' + page['view'] + r'">', f'<section data-view="{page["view"]}" class="on">', s, 'section ' + page['view'])
    s = wrap_other_views(s, page['view'])
    # HTML 裡的整理日期同步為 ASOF（不跑 JS 的爬蟲也看到最新日期）
    y, mo, d = asof_iso.split('-')
    s = re.sub(r'(<span class="asof">)[^<]*(</span>)', rf'\g<1>{y}/{mo}/{d}\2', s)
    if page.get('sub'):
        s = sub(r'<div id="ebody" hidden data-sub="polls">', f'<div id="ebody" hidden data-sub="{page["sub"]}">', s, 'ebody')
    # 靜態 <a href="#…"> 換成乾淨路徑（JS 產生的連結由頁面程式處理）
    def fix(m):
        h = href_for(m.group(2))
        return m.group(0) if h is None else f'{m.group(1)}href="{h}"'
    s = re.sub(r'(<a\b[^>]*?)href="#([^"$]*)"', fix, s)
    # 站內資源一律用絕對網址
    for name in ('favicon.ico', 'icon-192.png', 'icon-512.png', 'apple-touch-icon.png', 'og.jpg'):
        s = re.sub(r'(href|content|src)="(?:\./|\.\./)*' + re.escape(name) + '"', rf'\1="{SITE}/{name}"', s)
    return s


def main():
    if not os.path.exists(SRC):
        sys.exit(f'找不到母版：{SRC}')
    src = open(SRC, encoding='utf-8').read()
    m = re.search(r"const ASOF='(\d{4})/(\d{1,2})/(\d{1,2})'", src)
    if not m:
        sys.exit('母版裡找不到 const ASOF')
    lastmod = f'{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}'
    if 'const ESTRIP' in src:
        print('注意：母版含 const ESTRIP（封關期間公開版）', file=sys.stderr)
    titles = {p['key']: p['title'] for p in PAGES}
    made = []
    for page in PAGES:
        out = os.path.join(ROOT, *[x for x in page['key'].split('/') if x], 'index.html')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'w', encoding='utf-8') as f:
            f.write(build_page(src, page, titles, lastmod))
        made.append(out)
    with open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8') as f:
        f.write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
    made.append(os.path.join(ROOT, 'robots.txt'))
    urls = ''.join(f'  <url>\n    <loc>{SITE}{path_of(p["key"])}</loc>\n    <lastmod>{lastmod}</lastmod>\n  </url>\n' for p in PAGES)
    with open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + '</urlset>\n')
    made.append(os.path.join(ROOT, 'sitemap.xml'))
    print(f'母版：{os.path.relpath(SRC, ROOT)}（ASOF {lastmod}）')
    print(f'已產生 {len(made)} 個檔案：')
    for x in made:
        print('  ' + os.path.relpath(x, ROOT))


if __name__ == '__main__':
    main()
