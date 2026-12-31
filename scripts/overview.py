# -*- coding: utf-8 -*-
"""全貌：每一块现在怎么样、摆在哪、用哪张画面。由 pdd.py 和 board.py 调用，内容全部来自 pdd/pdd.json，不手填。

画面只有一套：看板页面 board.html。项目文件夹里的 全貌.html 和对话里发的整张图，都是同一个页面装上当时的数据。
"""
import base64, glob, html, json, os, pathlib, random, re, shutil, struct, subprocess, tempfile, time

import lang; from lang import T, most, words; from live import put
PART_MAX = 24
def long(name): return words(name) > most('name') or len(name) > 26                # 名字再长方块里放不下
LOOK = {'修改中': ('o', '修改中'), '检查未通过': ('o', '修改中'), '有变更，待复核': ('o', '待确认'), '待确认': ('o', '待确认'), '已修改，待确认': ('o', '待确认'), '已确认': ('g', '已确认'),
        '已完成，未确认': ('b', '已完成未确认'), '已定案，未实施': ('k', '未开始'), '未开始': ('k', '未开始')}
TINT = dict(o=('#C27812', '#9A5800'), g=('#6FA796', '#2B7563'), b=('#6FA796', '#14332D'), k=('#A9B6B1', '#5B6663'))      # 小方格、字，和看板一致
esc = lambda s: html.escape(str(s), quote=True)


# ---------------------------------------------------------------- 每一块现在怎么样
def mine(d, p):
    I = set(p.get('items') or []); return {k: [x for x in d.get(k) or [] if x['id'] in I] for k in ('unknowns', 'decisions', 'rejections', 'checks', 'marks')}

def marked(d, p):
    """不写代码的项目没有检查可跑，进展由 AI 标注：最近一次标注。登记过检查、成果或修改意见的块不看标注"""
    m = mine(d, p); return m['marks'][-1] if m['marks'] and not m['checks'] and not m['rejections'] else None

def status(d, st, p):
    k = marked(d, p)
    if k: return '已完成，未确认' if k['state'] == '已完成' else k['state']
    m = mine(d, p); red = {r.split(' ')[0] for r in (st or {}).get('red', [])}; seen = [c for c in m['checks'] if c['kind'] == 'seen']; ids = {c['id'] for c in seen}
    no = [r for r in d['rejections'] if r['status'] == '未改好' and (r in m['rejections'] or r['on'] in ids)]; fix = {r['id']: [c for c in d['checks'] if r['id'] in c.get('from', [])] for r in no}
    if any(not fix[r['id']] or any(c['id'] in red or not c.get('proved') for c in fix[r['id']]) for r in no): return '修改中'
    if any(c['id'] in red and not (c['kind'] == 'seen' and c.get('confirmed')) for c in m['checks']): return '检查未通过'
    if any(c['id'] in red for c in seen): return '有变更，待复核'
    if no: return '已修改，待确认'
    if any(not c.get('confirmed') for c in seen): return '待确认'
    if seen: return '已确认'
    if m['checks']: return '已完成，未确认'
    return '已定案，未实施' if any(x['status'] == '有效' for x in m['decisions']) else '未开始'

def hanging(d, p): return [x for x in mine(d, p)['unknowns'] if x['status'] == '没弄清' and x['risk'] == '高']

def steps(d, st):
    """计划里每一步走到哪了。全从登记过的记录里算，不用谁去勾"""
    P = d.get('plan'); L = []; red = {r.split(' ')[0] for r in (st or {}).get('red', [])}
    for n, s in enumerate(P['steps'] if P else [], 1):
        p = next((p for p in d['parts'] if p['name'] == s['part']), None)
        if not p: continue
        m = mine(d, p); t0 = P['date']; did = s['part'] in P['did']; yes = lambda c: (c.get('confirmed') or {}).get('time', '') >= t0 and c['id'] not in red; new = [c for c in m['checks'] if c.get('date', '') >= t0]
        sure = [c for c in m['checks'] if c['kind'] == 'seen' and yes(c)]; wait = [c for c in new if c['kind'] == 'seen' and not yes(c)] + [c for c in m['checks'] if did and c['kind'] == 'seen' and c['id'] in red]; no = [r for r in m['rejections'] if r['status'] == '未改好']; cmd = [c for c in new if c['kind'] == 'cmd']; look = status(d, st, p)
        k = marked(d, p); k = k if k and k['date'] >= t0 else None
        if k: r = ('done' if k['state'] in ('已完成', '已确认') else 'todo' if k['state'] == '未开始' else 'doing'), k['state']
        elif (sure or cmd) and not wait and not no and not any(c['id'] in red or not (c['kind'] == 'seen' or st) for c in new): r = 'done', '已确认' if sure else '已完成'
        elif wait or did and no: r = 'doing', look if LOOK[look][0] == 'o' else '待确认'
        elif did and not cmd and P['ok'] and any(x['status'] == '有效' and x['date'] >= P['ok'] for x in m['decisions']): r = 'done', '已定案'
        else: r = ('doing', '进行中') if did or cmd else ('todo', '未开始')
        L.append(dict(n=n, part=s['part'], text=s['text'], state=r[0], label=r[1]))
    return L

def summary(d, st):
    n = {}
    for p in d['parts']: k = LOOK[status(d, st, p)][1]; n[k] = n.get(k, 0) + 1
    h = sum(x['status'] == '没弄清' and x['risk'] == '高' for x in d['unknowns'])
    return T('{0} 个板块：', len(d["parts"])) + T('，').join(f'{T(k)} {n[k]}' for k in ('已确认', '待确认', '修改中', '已完成未确认', '未开始') if k in n), h


# ---------------------------------------------------------------- 摆位置：在格子里找最顺的摆法，摆过的尽量不动。8 块以内三列，再多就加列
def _many(n, E, keep, cells, C, R, out, inn):
    """超过 8 块时用。一块一块挪到最合适的格子，每挪一次只重算碰到的线；算法和 layout 里的 cost 一样，只是行数算得贵：多一行，整张就要缩小一截。"""
    m = len(E); inc = [[k for k, e in enumerate(E) if i in e] for i in range(n)]; apart = [[len({*a, *b}) == 4 for b in E] for a in E]; best = None
    def edge(k):
        (a, b), (c, d) = pos[E[k][0]], pos[E[k][1]]; dx, dy = c - a, abs(d - b)
        if dx == 0: return (1.4 if dy == 1 else 1.5 * dy + 3 * any((a, r) in cell for r in range(min(b, d) + 1, max(b, d)))) + 2 * (d < b)
        return 1.8 * dx - .8 + .8 * dy + 2.5 * (dy == 0 and any((x, b) in cell for x in range(a + 1, c))) if dx > 0 else 4.5 - dx + .5 * dy
    def cross(k, f):
        (px, py), (qx, qy), (rx, ry), (tx, ty) = pos[E[k][0]], pos[E[k][1]], pos[E[f][0]], pos[E[f][1]]; ux, uy, vx, vy = qx - px, qy - py, tx - rx, ty - ry
        return (ux * (ry - py) - uy * (rx - px)) * (ux * (ty - py) - uy * (tx - px)) < 0 and (vx * (py - ry) - vy * (px - rx)) * (vx * (qy - ry) - vy * (qx - rx)) < 0
    def node(i, c): return (1.7 * (C - 1 - c[0]) + .3 * c[1] if i not in out else 0) + (.7 * c[0] if i not in inn else 0) + .12 * c[1] + 3.2 * (i in keep and keep[i] != c)
    def move(i, c): # 那一格有人就对调；挪完再挪回原来那格，就和没挪过一样
        h = pos[i]; j = cell.get(c); pos[i] = c; cell[c] = i
        if j is None: del cell[h]
        else: pos[j] = h; cell[h] = j
    def gain(i, c): # 挪过去这笔账变多少，负的是变好
        h = pos[i]; j = cell.get(c); A = inc[i] if j is None else sorted({*inc[i], *inc[j]}); S = set(A); top = max(r for _, r in pos); move(i, c)
        d = node(i, c) - node(i, h) + (node(j, h) - node(j, c) if j is not None else 0) + 5 * (max(r for _, r in pos) - top)
        for k in A:
            d += edge(k) - Et[k]; ak, xk = apart[k], X[k]
            for f in range(m):
                if ak[f] and (f > k or f not in S): d += 2.2 * (cross(k, f) - xk[f])
        if j is None: d += sum(edge(k) - Et[k] for k in range(m) if k not in S) # 空格被占、被腾出来，会挡住或让开别的直线
        move(i, h); return d
    for t in range(max(6, 330 // n)):
        free = [c for c in cells if c not in keep.values()]; R.shuffle(free); pos = [keep.get(i) for i in range(n)]; pos = [c or free.pop() for c in pos]; cell = {c: i for i, c in enumerate(pos)}; now = 0; go = True
        while go:
            go = False
            for i in (range(n) if len(keep) < n - 3 else [i for i in range(n) if i not in keep]):
                Et = [edge(k) for k in range(m)]; X = [[apart[k][f] and cross(k, f) for f in range(m)] for k in range(m)]; d, c = min((gain(i, c), c) for c in cells if c != pos[i])
                if d < -1e-9: move(i, c); go = True
        now = sum(edge(k) for k in range(m)) + 2.2 * sum(apart[k][f] and cross(k, f) for k in range(m) for f in range(k)) + sum(node(i, c) for i, c in enumerate(pos)) + 5 * max(r for _, r in pos)
        if best is None or now < best[0] - 1e-9: best = (now, pos[:])
    return best[1]

def layout(names, edges, old):
    names = list(names); E = [(names.index(u), names.index(v)) for u, v in edges if u in names and v in names and u != v]; n = len(names); out = {u for u, _ in E}; inn = {v for _, v in E}
    keep = {i: tuple(old[x]) for i, x in enumerate(names) if x in old}; R = random.Random(n * 100 + len(E)); C = max([3 if n <= 8 else 4 if n <= 14 else 5] + [p[0] + 1 for p in keep.values()]); Z = max([3, -(-(n + 2) // C) if n > 8 else 3] + [p[1] + 1 for p in keep.values()])
    def cost(pos):
        s = 0.0; cell = {p: i for i, p in enumerate(pos)}
        for u, v in E:
            (a, b), (c, d) = pos[u], pos[v]; dx, dy = c - a, abs(d - b)
            if dx == 0: s += (1.4 if dy == 1 else 1.5 * dy + 3 * any((a, r) in cell for r in range(min(b, d) + 1, max(b, d)))) + 2 * (d < b)
            elif dx > 0: s += 1.8 * dx - .8 + .8 * dy + 2.5 * (dy == 0 and any((m, b) in cell for m in range(a + 1, c)))
            else: s += 4.5 - dx + .5 * dy
        for i in range(len(E)):
            for j in range(i):
                (a, b), (c, e) = E[i], E[j]
                if len({a, b, c, e}) == 4:
                    p, q, r, t = pos[a], pos[b], pos[c], pos[e]; f = lambda o, x, y: (x[0] - o[0]) * (y[1] - o[1]) - (x[1] - o[1]) * (y[0] - o[0])
                    if f(p, q, r) * f(p, q, t) < 0 and f(r, t, p) * f(r, t, q) < 0: s += 2.2
        for i, (c, r) in enumerate(pos): s += (1.7 * (C - 1 - c) + .3 * r if i not in out else 0) + (.7 * c if i not in inn else 0) + .12 * r
        return s + .5 * max(r for _, r in pos) + sum(3.2 for i, p in keep.items() if pos[i] != p)
    cells = [(c, r) for r in range(Z) for c in range(C)]; best = None if n <= 8 else (0, _many(n, E, keep, cells, C, R, out, inn))
    for t in range(26 if n <= 8 else 0):
        hold = t < 6; free = [c for c in cells if c not in keep.values()] if hold else cells[:]; R.shuffle(free); pos = [keep[i] if hold and i in keep else None for i in range(n)]; pos = [p or free.pop() for p in pos]; now = cost(pos)
        while True:
            cand = None; used = set(pos)
            for i in range(n):
                for p in cells:
                    q = pos[:]
                    if p in used: j = pos.index(p); q[i], q[j] = pos[j], pos[i]
                    else: q[i] = p
                    if q != pos:
                        w = cost(q)
                        if cand is None or w < cand[0] - 1e-9: cand = (w, q)
            if cand and cand[0] < now - 1e-9: now, pos = cand
            else: break
        if best is None or now < best[0] - 1e-9: best = (now, pos)
    pos = best[1]; top = min(r for _, r in pos); return {x: (pos[i][0], pos[i][1] - top) for i, x in enumerate(names)}

# ---------------------------------------------------------------- 画面
def thumbs(root, p, src, crop):
    """从成果图取两张：方块里的小图，点开看的大图。没有 Pillow 就直接用原图"""
    d = os.path.join(root, 'pdd', '.out', 'pic'); os.makedirs(d, exist_ok=True); a, b = os.path.join(d, p['id'] + '.jpg'), os.path.join(d, p['id'] + '_big.jpg')
    try:
        from PIL import Image
        i = Image.open(src).convert('RGB'); j = i.crop(tuple(round(v) for v in (crop[0] * i.width, crop[1] * i.height, (crop[0] + crop[2]) * i.width, (crop[1] + crop[3]) * i.height))) if crop else i
        j.thumbnail((560, 560), Image.LANCZOS); j.save(a, quality=84); i.thumbnail((1500, 1500), Image.LANCZOS); i.save(b, quality=82)
    except ImportError: shutil.copyfile(src, a); shutil.copyfile(src, b)
    except (OSError, ValueError): return False
    return True

def shrink(src, dst, m=1500):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        from PIL import Image
        i = Image.open(src).convert('RGB'); i.thumbnail((m, m), Image.LANCZOS); i.save(dst, quality=82)
    except ImportError: shutil.copyfile(src, dst)
    except (OSError, ValueError): pass

def small(root, f):
    f = os.path.join(root, 'pdd', '.out', 'pic', f)
    if not os.path.isfile(f): return ''
    with open(f, 'rb') as g: b = g.read()
    kind = 'png' if b[:4] == b'\x89PNG' else 'jpeg'; return f'data:image/{kind};base64,' + base64.b64encode(b).decode()

def ratio(root, p):
    try: from PIL import Image; i = Image.open(os.path.join(root, 'pdd', '.out', 'pic', p['id'] + '.jpg')); return i.width / i.height
    except (ImportError, OSError): return None

# ---------------------------------------------------------------- 出页面、出图
def browser():
    env = os.environ.get
    if env('PDD_BROWSER') == 'none': return None                                # 自测用：不截图，跑得快
    c = [env('PDD_BROWSER') or ''] + [os.path.join(env(e) or '', *q) for e in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA') for q in (('Microsoft', 'Edge', 'Application', 'msedge.exe'), ('Google', 'Chrome', 'Application', 'chrome.exe'))]
    c += [shutil.which(x) or '' for x in ('msedge', 'google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge')] + ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge']
    return next((x for x in c if x and os.path.isfile(x)), None)

def nested():
    """在 Antigravity 的沙箱里：浏览器自带的防护和外层沙箱叠不起来，画不出图，只在这里关掉自带的那层。沙箱外一律不关"""
    import board; return bool(os.environ.get('ANTIGRAVITY_AGENT')) and board.boxed()

def caged():
    """在 Codex 的沙箱里：启动不了浏览器，也不一定连得上本机服务，只有项目文件夹是通的"""
    import board; return bool(os.environ.get('CODEX_THREAD_ID')) and board.boxed()

def ended(f):
    """PNG 写完了没有：看末尾的结束标记"""
    try:
        with open(f, 'rb') as g: g.seek(-12, 2); return g.read() == b'\0\0\0\0IEND\xaeB`\x82'
    except OSError: return False

def turns(wait, own):
    """依次用哪个浏览器、最多等几秒。沙箱里约两成的启动会卡住不动，成功的都在一两秒内，所以先短等、再重来"""
    b = browser(); w = wait / 1000
    if not b: return []
    if not nested(): return [(b, '--headless=new', 60), (b, '--headless', 60)]
    s = '' if os.environ.get('PDD_BROWSER') else max(glob.glob(os.path.join(os.environ.get('LOCALAPPDATA') or '', 'ms-playwright', 'chromium_headless_shell-*', '*', '*shell.exe')), default='')       # 随 Playwright 装的，沙箱里从不卡住
    if own and s: return [(s, '--headless', 15 + w), (b, '--headless=new', 6 + w), (b, '--headless=new', 20 + w)]
    return [(b, '--headless=new', t + w) for t in (5, 6, 10)] + [(s, '--headless', 20 + w) if s else (b, '--headless=new', 20 + w)]          # 成果的样子要和沙箱外画的一致，先用同一个浏览器

def shot(page, out, w, h, scale=1.0, wait=0, three=False, own=False, alone=False):
    """把一段网页或一个网址截成图。own：画的是看板自己的图，不和存过的样子比；alone：页面不许联网，本机服务除外"""
    if not browser(): return False
    import pdd; t = pdd.scratch('pdd_shot_'); f = os.path.join(t, 'p.html'); u = page if re.match('(https?|file)://', page) else pathlib.Path(f).as_uri(); box = nested(); gl = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--allow-file-access-from-files'] if three else ['--disable-gpu']
    if alone: gl += ['--proxy-server=http://127.0.0.1:9']                      # 浏览器访问本机地址不走代理，其余都连不上
    # 沙箱里关掉用不上的后台功能，少起几个进程
    if box: gl += ['--no-sandbox', '--in-process-gpu', '--disable-extensions', '--disable-background-networking', '--disable-sync', '--disable-component-update', '--disable-default-apps', '--no-service-autorun', '--disable-breakpad', '--disable-crash-reporter']
    try:
        if u != page:
            with open(f, 'w', encoding='utf-8') as q: q.write(page)
        for i, (b, mode, limit) in enumerate(turns(wait, own)):
            g = os.path.join(t, f'p{i}.png')
            with open(os.path.join(t, f'log{i}'), 'w+b') as log, open(os.path.join(t, f'in{i}'), 'w+b') as null:      # 输入输出都用文件：沙箱里接到空设备上，浏览器一定卡住
                p = subprocess.Popen([b, mode, *gl, '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--user-data-dir=' + os.path.join(t, f'u{i}'), f'--force-device-scale-factor={scale}', f'--window-size={round(w)},{round(h)}', *([f'--virtual-time-budget={wait}'] if wait else []), '--screenshot=' + g, u], cwd=t, stdin=null, stdout=log, stderr=log)      # 在临时文件夹里启动：它出错时会往当前目录写 debug.log
                j = pdd.leash(p); end = time.time() + limit
                while p.poll() is None and time.time() < end and not ended(g): time.sleep(.05)
                try: p.wait(1.5 if ended(g) and not box else .1)               # 图已经写完，不等它慢慢退出
                except subprocess.TimeoutExpired: pass
                pdd.stop(p, j)
            if ended(g): os.makedirs(os.path.dirname(out), exist_ok=True); shutil.move(g, out); return True
        return False
    finally:
        for _ in range(8):                                                     # 浏览器的收尾进程还占着文件时，等一下再删
            shutil.rmtree(t, ignore_errors=True)
            if not os.path.exists(t): break
            time.sleep(.25)

def page(root, d, st, title, plain=False):
    """看板页面装上现在的数据，双击就能看、能点；看板开着时它自己跳过去。plain 是截图用的，去掉按钮"""
    import board
    m = dict(board.model(root, d, st), name=title); m['live'].update(state='idle', agents=[], q='', deaf=False, warm={}); link = ''
    try:
        with open(os.path.join(root, 'pdd', '.out', 'board.url'), encoding='utf-8') as f: link = f.read().strip()
    except OSError: pass
    snap = dict(data=m, pics={p['pic']: small(root, p['pic']) for p in m['parts'] if p['pic']}, time=time.time(), at=time.strftime('%m-%d %H:%M'), url=link if re.fullmatch(r'http://localhost:\d+/p/[0-9a-f]{6}/', link) else '', plain=plain)
    return board.html().replace('<title>看板</title>', f'<title>{esc(title)}</title>', 1).replace('<script>', '<script>window.SNAP=' + json.dumps(snap, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', ' ').replace('\u2029', ' ') + '</script>\n<script>', 1)

def refresh(root, d, st, title):
    """把项目文件夹里的那张更新到现在；它是生成出来的，不进 git"""
    if not d.get('parts'): return None
    f = os.path.join(root, T('全貌.html')); s = page(root, d, st, title)
    with open(f + '.tmp', 'w', encoding='utf-8', newline='\n') as g: g.write(s)
    put(f + '.tmp', f); hide(root); return f

def hide(root):
    """让 git 不理会 全貌.html"""
    try:
        q = subprocess.run(['git', '-C', root, 'rev-parse', '--git-path', 'info/exclude'], capture_output=True).stdout.decode('utf-8', 'replace').strip()
        if q:
            q = os.path.join(root, q); old = ''
            if os.path.isfile(q):
                with open(q, encoding='utf-8', errors='replace') as g: old = g.read()
            if T('全貌.html') not in old:
                os.makedirs(os.path.dirname(q), exist_ok=True)
                with open(q, 'a', encoding='utf-8', newline='\n') as g: g.write(('' if not old or old.endswith('\n') else '\n') + T('全貌.html\n'))
    except OSError: pass

def address(root, page):
    """截图只认项目文件夹里的页面和本机服务；别的返回 None。文件名后面可以带 ? 和 #"""
    if re.match(r'https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?([/?#]|$)', page): return page
    if re.match(r'[a-z]+://', page, re.I): return None
    p = os.path.join(root, page); m = None if os.path.isfile(p) else re.match(r'([^?#]+)([?#].*)$', p); p, tail = (m[1], m[2]) if m else (p, ''); a, b = (os.path.normcase(os.path.realpath(x)) for x in (p, root))
    return pathlib.Path(os.path.realpath(p)).as_uri() + tail if os.path.isfile(p) and a.startswith(b + os.sep) else None

def either(local, asked):
    """平时本机自己画，画不了再请看板服务；沙箱里反过来，启动浏览器要等很久才失败。Antigravity 的沙箱能自己画，连不上服务；Codex 的画不了，只能请人画"""
    import board; L = [local] if nested() else [asked] if caged() else [asked, local] if board.boxed() else [local, asked]
    return next((x for x in (f() for f in L) if x), None)

def capture(root, page, out, w, h, scale, wait, three):
    """pdd shot 用：把页面截到 out"""
    f = either(lambda: shot(address(root, page), out, w, h, scale, wait, three) and out, lambda: drawn(root, 'page', page=page, w=w, h=h, scale=scale, wait=wait, three=three))
    if f and f != out:
        os.makedirs(os.path.dirname(out), exist_ok=True); shutil.copyfile(f, out)
        try: os.remove(f)
        except OSError: pass
    return bool(f)

def drawn(root, kind, **q):
    """沙箱里的程序启动不了浏览器，请沙箱外的看板服务代画；它只画这个项目自己的全貌、小全貌条和页面"""
    import board; b = json.dumps(dict(q, kind=kind)).encode()
    if os.environ.get('PDD_BROWSER') == 'none': return None
    if caged(): f = mailed(root, b)
    else: p = board.alive(8)[0]; f = board.ask(p, f'/p/{board.key(root)}/draw', b, 90) if p else ''
    return f if f and os.path.isfile(f) else None

def mailed(root, b, pick=6, limit=90):
    """把请求写成文件放在项目里，等看板服务取走、画完、写回图的路径。几秒内没人取，就是看板没开"""
    d = os.path.join(root, 'pdd', '.out', 'ask'); k = os.path.join(d, os.urandom(6).hex()); os.makedirs(d, exist_ok=True)
    with open(k + '.tmp', 'wb') as f: f.write(b)
    os.replace(k + '.tmp', k + '.json')
    for f, t, want in ((k + '.json', pick, False), (k + '.txt', limit, True)):
        end = time.time() + t
        while os.path.exists(f) != want and time.time() < end: time.sleep(.05)
        if os.path.exists(f) != want: break
    s = ''
    try:
        with open(k + '.txt', encoding='utf-8') as f: s = f.read()
    except OSError: pass
    for x in ('.json', '.txt'):
        try: os.remove(k + x)
        except OSError: pass
    return s

def whole(root, d, st, title, here=False):
    import board
    out = os.path.join(root, 'pdd', '.out', T('全貌.png')); xy = list(board.arranged(root, d['parts']).values()); rows = len({p['at'][1] for p in d['parts'] if p.get('at')}) or 3; h = 130 + rows * 262
    if xy: w, t = (max(q[i] for q in xy) - min(q[i] for q in xy) + (232, 190)[i] for i in (0, 1)); h = 170 + t * min(1.12, 1100 / w)
    local = lambda: out if shot(page(root, d, st, title, True), out, 1440, max(640, min(1700, h)), 1.5, 4000, own=True) else None
    return local() if here else either(local, lambda: drawn(root, 'whole'))

def tiles(d, st, now, at, k):
    """小全貌条：每行最多 8 块，名字长的少放几块，不能被截"""
    c = []; n = len(d['parts']); em = max(sum(1 if ord(x) > 0x2e7f else .58 for x in p['name']) for p in d['parts']); rows = -(-n // max(2, min(8, int(72 / max(em, 1))))); cols = -(-n // rows)
    for p in d['parts']:
        s = status(d, st, p); q, t = TINT[LOOK[s][0]]; on = p['name'] == now; go = not on and p['name'] in at
        c.append(f'<div class="{"on" if on else "go" if go else LOOK[s][0]}"><b>{esc(p["name"])}</b><span style="color:{"#CFE9E0" if on else TINT["o"][1] if go else t}"><i style="background:{"#5EE3B8" if on else TINT["o"][0] if go else q}"></i>{T("当前板块") if on else T("受影响") if go else T(s)}</span></div>')
    h = round((18 + rows * 60 + (rows - 1) * 6) * k); z = lambda v: f'{v * k:.1f}px'
    css = f'*{{box-sizing:border-box;margin:0}}body{{font-family:"IBM Plex Sans","Source Han Sans SC","Noto Sans SC","PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif;background:#fff;color:#161616}}.s{{display:grid;grid-template-columns:repeat({cols},minmax(0,1fr));gap:{z(6)};padding:{z(9)};height:{h}px;background:#F3F6F5}}.s div{{min-width:0;border-radius:{z(7)};border:{z(1.2)} solid #DAE2DF;background:#fff;padding:0 {z(12)};white-space:nowrap;overflow:hidden;display:flex;flex-direction:column;justify-content:center;line-height:1.4}}.s .k{{background:transparent;border-style:dashed;border-color:#B9C5C0}}.s .go{{border:{z(2.6)} dashed #C27812}}.s .on{{background:#14332D;border-color:#14332D;color:#fff}}b{{font-size:{z(17)}}}span{{font-size:{z(13.5)};display:flex;align-items:center;gap:{z(6)}}}i{{width:{z(8)};height:{z(8)};flex:none}}img{{display:block;margin:auto}}'
    bar = f'<!doctype html><meta charset="utf-8"><style>{css}</style><div class="s">{"".join(c)}</div>'
    return bar, h

def strip(root, d, st, picture, now, here=False):
    """把一条小全貌拼在细节图上方"""
    at = (d.get('at') or {}).get('moved') or {}; size = None; e = os.path.splitext(picture or '')[1].lower(); out = os.path.join(root, 'pdd', '.out', T('卡_{0}.png', now))
    if e == '.png':
        with open(picture, 'rb') as f: b = f.read(24)
        if b[:4] == b'\x89PNG': size = struct.unpack('>II', b[16:24])
    if not size and e in ('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.gif'):
        try: from PIL import Image; size = Image.open(picture).size
        except (ImportError, OSError): pass
    w = max(size[0] if size else 0, 1200); bar, h = tiles(d, st, now, at, w / 1440)
    if size and size[1] < 9000: bar += f'<img src="{esc(pathlib.Path(os.path.abspath(picture)).as_uri())}" width="{size[0]}" height="{size[1]}">'; h += size[1]
    local = lambda: out if shot(bar, out, w, h, own=True) else None
    return local() if here else either(local, lambda: drawn(root, 'strip', picture=os.path.abspath(picture) if picture else '', now=now))
