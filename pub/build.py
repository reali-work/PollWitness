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


def build_page(src, page, titles):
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
    s = s.replace('</head>', init + '</head>', 1)
    # 預設顯示對應分頁，避免首頁閃一下
    s = sub(r'<section data-view="' + page['view'] + r'">', f'<section data-view="{page["view"]}" class="on">', s, 'section ' + page['view'])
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
            f.write(build_page(src, page, titles))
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
