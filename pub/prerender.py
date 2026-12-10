#!/usr/bin/env python3
"""民意目擊者 PollWitness：預先渲染（在 build.py 之後執行）

    python3 pub/build.py && python3 pub/prerender.py

用無頭瀏覽器打開 build.py 產出的每個分頁，等程式畫完，把「本頁區塊」畫好的結果
寫回該頁的 index.html。讀者打開時程式照常重畫，看到的和現在一樣；
不跑 JavaScript 的爬蟲（多數 AI 搜尋爬蟲）也讀得到結論、數字與表格。
需要 Python Playwright（缺 chromium 時：python3 -m playwright install chromium）。
"""
import functools, http.server, os, re, sys, threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import PAGES, ROOT, path_of, section_spans  # noqa: E402

WAIT_MS = 2500  # 等數字動畫與圖表畫完


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


CLEAN_JS = r"""(view)=>{
  const sec=document.querySelector('section[data-view="'+view+'"]');
  /* 本頁中讀者看不見的部分（同一區塊裡其他子頁的內容、封關浮水印等）包進 <template data-pw>：
     不跑程式的爬蟲讀不到，頁面程式啟動時先還原，畫面與互動不變 */
  const hid=e=>e.hidden||getComputedStyle(e).display==='none';
  const skip=e=>e.namespaceURI!=='http://www.w3.org/1999/xhtml'||/^(OPTION|SCRIPT|TEMPLATE|TD|TH|TR|THEAD|TBODY|LI)$/.test(e.tagName);
  const outer=[...sec.querySelectorAll('*')].filter(e=>!skip(e)&&hid(e)&&e.textContent.trim()&&!(e.parentElement.closest('[hidden]')&&e.parentElement.closest('[hidden]')!==e&&sec.contains(e.parentElement.closest('[hidden]'))));
  const top=outer.filter(e=>!outer.some(o=>o!==e&&o.contains(e)));
  top.forEach(e=>{const t=document.createElement('template');t.setAttribute('data-pw','');e.replaceWith(t);t.content.appendChild(e)});
  const c=sec.cloneNode(true);
  c.querySelectorAll('[data-cu]').forEach(e=>{e.removeAttribute('data-cu');e.style.minWidth=''});
  c.querySelectorAll('[style=""]').forEach(e=>e.removeAttribute('style'));
  return c.outerHTML}"""


def main():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit('需要 Python Playwright：pip install playwright && python3 -m playwright install chromium')
    srv = serve()
    base = f'http://127.0.0.1:{srv.server_address[1]}'
    done = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for page in PAGES:
            f = os.path.join(ROOT, *[x for x in page['key'].split('/') if x], 'index.html')
            src = open(f, encoding='utf-8').read()
            if 'data-prerendered' in src:
                sys.exit(f'{f} 已經預先渲染過；請先重跑 build.py')
            pg = br.new_page(viewport={'width': 1280, 'height': 900})
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(base + path_of(page['key']))
            pg.wait_for_timeout(WAIT_MS)
            if errs:
                sys.exit(f'{path_of(page["key"])} 主控台錯誤：{errs[0][:200]}')
            html_ = pg.evaluate(CLEAN_JS, page['view'])
            pg.close()
            html_ = html_.replace('<section ', '<section data-prerendered ', 1)
            span = [x for x in section_spans(src) if x[0] == page['view']]
            if len(span) != 1:
                sys.exit(f'{f} 找不到本頁區塊 {page["view"]}')
            _, a, b = span[0]
            start = src.rfind('<section', 0, a)
            end = b + len('</section>')
            out = src[:start] + html_ + src[end:]
            open(f, 'w', encoding='utf-8').write(out)
            done.append((os.path.relpath(f, ROOT), len(out) - len(src)))
        br.close()
    srv.shutdown()
    print(f'已預先渲染 {len(done)} 頁：')
    for f, d in done:
        print(f'  {f}（+{d // 1024}KB）')


if __name__ == '__main__':
    main()
