# -*- coding: utf-8 -*-
"""看板：在本机开一个小服务，把项目画成能点能拖的关系图，记录一变就推给页面。几个项目共用一个服务。

  python board.py serve        由 pdd.py board 在后台启动，不用自己跑
  python board.py open 目录    登记目录所在的项目并确保服务在运行，输出端口；供其他智能体的插件在沙箱外调用
只听 127.0.0.1，别的电脑连不上；请求里的 Host 和 Origin 不对就拒绝，别的网页借浏览器也读不到。三天没人看就自己退出；停了以后由 live.py 的 wake 开回来。
"""
import errno, hashlib, http.server, json, math, os, re, socket, sys, threading, time, urllib.parse, urllib.request
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import lang, overview, pdd, window; from lang import T; from live import HOME, detach, hold, put
PORTS = () if os.environ.get('PDD_HOME') else range(38417, 38447)              # 另设登记目录的隔离环境不占用户看板这一段
IDLE = 72 * 3600; FRESH = 6 * 3600; WAIT = 15
key = lambda root: hashlib.md5(os.path.normcase(os.path.realpath(root)).encode()).hexdigest()[:6]

def version():
    h = hashlib.md5()
    for f in ('board.py', 'board.html', 'overview.py', 'pdd.py', 'live.py', 'window.py', 'lang.py', os.path.join('..', 'locale', 'en.json')):
        with open(os.path.join(H, f), 'rb') as g: h.update(g.read())
    return h.hexdigest()[:10]

def read(name):
    try:
        with open(os.path.join(HOME, name), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return {}

def write(name, d):
    os.makedirs(HOME, exist_ok=True); p = os.path.join(HOME, name); t = f'{p}.{os.getpid()}.tmp'
    with open(t, 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False, indent=1)
    put(t, p)

def register(root):
    d = read('projects.json'); k = key(root); root = os.path.abspath(root)
    if d.get(k) != root: d[k] = root; write('projects.json', d)
    return k


# ---------------------------------------------------------------- AI 正在哪几块干活：把记下的一笔笔重放一遍
def owners(d):
    """检查和出图命令里点到的文件，归那条记录所在的块；好几块都用到的不算"""
    O = {}
    for p in d['parts']:
        for c in d['checks']:
            if c['id'] in p['items']:
                for f in re.findall(r'[^\s"\'|&;<>()=,{}]+\.[A-Za-z0-9]{1,5}\b', c.get('cmd') or c.get('make') or ''): O.setdefault(f.replace('\\', '/').lstrip('./'), set()).add(p['name'])
    return {f: next(iter(s)) for f, s in O.items() if len(s) == 1}

def tail(root, n=400000):
    try:
        with open(os.path.join(root, 'pdd', '.out', 'live.jsonl'), 'rb') as f:
            f.seek(0, 2); s = f.tell(); f.seek(max(0, s - n)); b = f.read()
    except OSError: return []
    L = []
    for x in b.decode('utf-8', 'replace').splitlines()[1 if s > n else 0:]:
        try: L.append(json.loads(x))
        except ValueError: pass
    return L

VERB = dict(改='修改 {0}', 看='查看 {0}', 找='检索 {0}')                                      # 日志里记的是单字，显示时写全
SHOW = dict(作废='已作废', 未改好='未解决', 改好了='已解决', 弄清了='已明确', 没弄清='待明确')                       # 记录文件里的说法，显示时换成书面的
PAST = dict(跑检查='运行检查', 定初步计划='制定初步计划', 改计划='调整计划', 准备拿给你看='准备提交确认')          # 早先记进日志的说法
def live(root, d, now=None, events=None):
    now = now or time.time(); P = {p['name'] for p in d['parts']}; O = owners(d); learn, A, feed, warm = {}, {}, [], {}; last = None; E = events if events is not None else tail(root); near = [e for e in E if now - e['t'] < 1800]
    deaf = len(near) >= 3 and not any(e.get('s') for e in near)                    # 只有工具自己记的，没有钩子记的：会话是装钩子之前开的
    for e in E:
        if e.get('x') in PAST: e = dict(e, x=PAST[e['x']])
        k = '·'.join(x for x in (e.get('s'), e.get('a')) if x) or (last or '?')
        if '?' in A and e.get('s') and k not in A: A[k] = dict(A.pop('?'), who=k)          # 先前不知道是谁记的，就是它
        a = A.setdefault(k, dict(who=k, focus='', part='', what='', step='', plan=[], state='busy', q='', t=0)); a['t'] = e['t']; a['m'] = e.get('m') or a.get('m'); ev = e.get('e')
        if e.get('s'): last = k
        if ev == '停': a.update(state='idle', q=''); continue
        a['state'] = 'busy'
        if ev in ('说话', '答'): a['q'] = ''; continue
        g = e.get('k', '')
        if g == '计划':
            q = e.get('plan') or {}; L = a['plan']
            if q.get('L'): a['plan'] = L = [list(x) for x in q['L']]
            if q.get('advance'):
                i = next((i for i, x in enumerate(L) if x[1] == 'i'), -1)
                if i >= 0: L[i][1] = 'c'
                j = next((j for j, x in enumerate(L) if x[1] == 'p'), -1)
                if j >= 0: L[j][1] = 'i'
            for i in q.get('done') or []:
                if 0 < i <= len(L): L[int(i) - 1][1] = 'c'
            if q.get('start') and 0 < q['start'] <= len(L): L[int(q['start']) - 1][1] = 'i'
            a['step'] = next((x[0] for x in L if x[1] == 'i'), a['step']); continue
        if g == '问': a.update(state='ask', q=e.get('x', '')); continue
        part = e.get('p') if e.get('p') in P else ''
        if part: a['focus'] = part
        if g == '说':
            a['step'] = e.get('x') or a['step']
            if not part: a.update(focus='', part='')                          # 在定计划，不在哪一块上
        for f in e.get('f') or []:
            w = learn.get(f) or {}; q = O.get(f) or next((v for o, v in O.items() if f.endswith('/' + o) or o.endswith('/' + f)), '') or (max(w, key=w.get) if w else '')
            if g == '改' and not O.get(f) and a['focus']: learn.setdefault(f, {}); learn[f][a['focus']] = learn[f].get(a['focus'], 0) + 1
            part = part or q
        part = part or a['focus']; name = T('、').join(os.path.basename(f) for f in [f for f in e.get('f') or [] if 'pdd' not in f][:2]); a['part'] = part or a['part']
        own = [f for f in e.get('f') or [] if f.startswith('pdd/')]; a['what'] = dict(说='').get(g, ('编写检查' if g == '改' and re.search('检查|check', own[0]) else '更新记录' if g == '改' else '查阅记录') if own and not name and g in '改看找' else T(VERB[g], name) if g in '改看找' else e['x'] if e.get('x') and bool(lang.CJK.search(e['x'])) == (lang.lang() == 'zh') else T('运行 {0}', name) if name else '执行命令') or a['what']
        if part: warm[part] = e['t']
        feed.append(dict(t=e['t'], part=part, what=a['what'] if g != '说' else a['step'], who=k))
    on = [a for a in A.values() if a['state'] != 'idle' and now - a['t'] < (300 if a['who'] == '?' or a['m'] and a['state'] == 'busy' else 1800)]; ask = next((a for a in on if a['state'] == 'ask'), None)
    return dict(deaf=deaf, state='ask' if ask else 'busy' if on else 'idle', q=ask['q'] if ask else '', agents=[dict(who=a['who'], part=a['part'], what=a['what'], step=a['step'], state=a['state'], age=round(now - a['t'])) for a in on], warm={k: round(now - t) for k, t in warm.items() if now - t < 900}, feed=[dict(x, age=round(now - x['t'])) for x in feed[-14:]][::-1], last=round(now - max([a['t'] for a in A.values()] or [now])))


# ---------------------------------------------------------------- 用户自己摆的位置。单独一个文件，AI 那边随时在写 pdd.json，混在一起会互相盖掉
def arranged(root, P=None):
    try:
        with open(os.path.join(root, 'pdd', '.out', 'layout.json'), encoding='utf-8') as f: d = json.load(f)
    except (OSError, ValueError): return {}
    return {k: v for k, v in d.items() if P is None or k in {p['id'] for p in P}} if isinstance(d, dict) else {}

def arrange(root, xy):
    f = os.path.join(root, 'pdd', '.out', 'layout.json'); I = {p['id'] for p in pdd.load(root)['parts']}
    if not isinstance(xy, dict) or any(k not in I or not isinstance(v, list) or len(v) != 2 or any(type(n) not in (int, float) or not math.isfinite(n) or abs(n) > 50000 for n in v) for k, v in xy.items()): raise ValueError(T('位置无效'))
    if not xy: os.path.isfile(f) and os.remove(f); return
    os.makedirs(os.path.dirname(f), exist_ok=True); t = f'{f}.{threading.get_ident()}.tmp'
    with open(t, 'w', encoding='utf-8') as g: json.dump({k: [round(v[0]), round(v[1])] for k, v in xy.items()}, g)
    put(t, f)


# ---------------------------------------------------------------- 页面要的数据
def model(root, d=None, st=None, show=''):
    d = d or pdd.load(root); lang.use(show or lang.of(d)); st = st or pdd.state(root); P = d['parts']; red = {r.split(' ')[0] for r in (st or {}).get('red', [])}; pic = os.path.join(root, 'pdd', '.out', 'pic'); have = sorted(os.listdir(pic)) if os.path.isdir(pic) else []; at = d.get('at') or {}; moved = at.get('moved') or {}
    E = {(p['name'], t['name']): dict(u=p['name'], v=t['name'], why=t.get('why', ''), hot=False, n=0) for p in P for t in p['to'] if t['name'] != p['name']}
    for m in d.get('moves') or []:                                             # 没有登记过关系的带上 t：只是某次变更影响到它，用那次的文字，不当成固定关系
        if m['from'] == m['to']: continue
        e = E.setdefault((m['from'], m['to']), dict(u=m['from'], v=m['to'], why='', hot=False, n=0, t='')); e['n'] += 1
        if 't' in e: e.update(t=m.get('t') or e['t'] or '-', why=m.get('why') or e['why'])
    for k, w in moved.items():
        if at.get('now') and k != at['now']: E.setdefault((at['now'], k), dict(u=at['now'], v=k, why='', hot=False, n=0)).update(hot=True, why=w)
    name = {p['name'] for p in P}; E = [e for e in E.values() if e['u'] in name and e['v'] in name]; pos = {p['name']: p['at'] for p in P} if all(p.get('at') for p in P) else overview.layout([p['name'] for p in P], [(p['name'], t['name']) for p in P for t in p['to']], {p['name']: tuple(p['at']) for p in P if p.get('at')})
    s, h = overview.summary(d, st) if P else (T('尚未划分板块'), 0); where = {i: p['name'] for p in P for i in p['items']}; I = []; add = lambda x, kind, text, state, **k: I.append(dict(id=x['id'], kind=kind, part=where.get(x['id'], ''), text=text, state=state, date=x.get('date', ''), **k))
    for x in d['unknowns']: add(x, 'unknown', x['text'], '已明确' if x['status'] != '没弄清' else x['risk'], end=x.get('closed', ''), by='' if str(x.get('by', '')).startswith('dec') else x.get('by', ''))
    for x in d['decisions']: add(x, 'decide', x['a'], SHOW.get(x['status'], x['status']), q=x['q'], who=x.get('by', ''), moved=x.get('moved') or {})
    last = {where.get(x['id']): x['id'] for x in d.get('marks') or []}
    for x in d.get('marks') or []: add(x, 'mark', x['text'] or x['state'], x['state'], old=last[where.get(x['id'])] != x['id'], by=x.get('note', ''))
    for x in d['rejections']: add(x, 'reject', x['words'], SHOW.get(x['status'], x['status']))
    for x in d['checks']:
        if x['kind'] == 'seen': add(x, 'see', x['title'], '有变更' if x['id'] in red and x.get('confirmed') else '生成失败' if x['id'] in red else '已确认' if x.get('confirmed') else '待确认', end=(x.get('confirmed') or {}).get('time', ''), pics=[f for f in have if re.fullmatch(re.escape(x['id']) + r'_\d+\.jpg', f)], no=x.get('not_checked') or [])
        else: add(x, 'check', x['title'], '已接受' if x.get('accepted') else '未通过' if x['id'] in red else '通过', no=x.get('not_checked') or [])
    ids = {i['id'] for i in I}; K = [dict(a=x['id'], b=x['by'], k='明确') for x in d['unknowns'] if x.get('by') in ids] + [dict(a=f, b=x['id'], k='转为检查') for x in d['checks'] for f in x.get('from') or [] if f in ids] + [dict(a=f, b=x['id'], k='引出') for x in d['decisions'] for f in x.get('from') or [] if f in ids] + [dict(a=x['on'], b=x['id'], k='修改意见') for x in d['rejections'] if x['on'] in ids] + [dict(a=x['id'], b=x['replaced_by'], k='替代') for x in d['decisions'] if x.get('replaced_by') in ids]
    day = lambda p: min([i['date'] for i in I if i['part'] == p['name'] and i['date']] + ([p['date']] if p.get('date') else []) or [''])
    return dict(name=pdd.title(root), root=root, goal=d['goal'], sum=s, hang=h, at=dict(now=at.get('now', ''), moved=moved), queue=[q['title'] for q in d['queue']], plan=dict(title=d['plan']['title'], ok=bool(d['plan']['ok']), steps=overview.steps(d, st), mine=sorted({x['part'] for x in d['plan']['steps']} | set(d['plan']['made'])), links=d['plan']['links']) if d.get('plan') else None, checked=(st or {}).get('time', ''), xy=arranged(root, P), edges=E, items=I, links=K, live=live(root, d),
                parts=[dict(id=p['id'], name=p['name'], status=overview.status(d, st, p), look=overview.LOOK[overview.status(d, st, p)][0], group=overview.LOOK[overview.status(d, st, p)][1], hang=len(overview.hanging(d, p)), marked=bool(overview.marked(d, p)), at=list(pos[p['name']]), date=day(p), pic=p['id'] + '.jpg' if p['id'] + '.jpg' in have else '', crop=bool((p.get('pic') or {}).get('crop'))) for p in P])

def sign(root):
    s = []
    for f in ('pdd.json', '.state.json', '.out/live.jsonl', '.out/pic', '.out/layout.json'):
        try: q = os.stat(os.path.join(root, 'pdd', f)); s.append((q.st_mtime_ns, q.st_size))
        except OSError: s.append(0)
    return tuple(s)

def mesh(d):
    n = [p['name'] for p in d['parts']]; return dict(at=[p['at'] for p in d['parts']], to=[[i, n.index(t['name'])] for i, p in enumerate(d['parts']) for t in p['to'] if t['name'] in n]) if n and all(p.get('at') for p in d['parts']) else None

def everyone(show=''):
    L = []
    for k, r in read('projects.json').items():
        if not os.path.isfile(os.path.join(r, 'pdd', 'pdd.json')): continue
        try:
            d = pdd.load(r); lang.use(show or lang.of(d)); st = pdd.state(r); s, h = overview.summary(d, st) if d['parts'] else (T('尚未划分板块'), 0); v = live(r, d); w = overview.steps(d, st); g = [overview.LOOK[overview.status(d, st, p)][1] for p in d['parts']]; pic = lambda p: os.path.isfile(os.path.join(r, 'pdd', '.out', 'pic', p['id'] + '.jpg'))
            L.append(dict(key=k, name=pdd.title(r), goal=d['goal'].get('what', ''), sum=s, hang=h, state=v['state'], q=v['q'], step=next((a['step'] or a['what'] for a in v['agents']), ''), part=next((a['part'] for a in v['agents']), ''), last=v['last'], blocks=len(d['parts']), plan=dict(done=sum(x['state'] == 'done' for x in w), n=len(w), ok=bool(d['plan']['ok'])) if w else None, you=sum(x in ('待确认', '修改中') for x in g), pics=[p['id'] + '.jpg' for p in d['parts'] if pic(p)][:3], net=mesh(d)))
        except Exception as e: L.append(dict(key=k, name=pdd.title(r), goal='', sum=T('读取失败：{0}', e), hang=0, state='idle', q='', step='', part='', last=0, blocks=0, plan=None, you=0, pics=[], net=None))
    return sorted(L, key=lambda x: (dict(ask=0, busy=1, idle=2)[x['state']], x['last']))


# ---------------------------------------------------------------- 服务
def owned(root, *sub):
    """项目的 pdd/.out 和下面的文件夹没有被换成指向别处的链接：服务在沙箱外，不能被借来写别处"""
    return os.path.normcase(os.path.realpath(os.path.join(root, 'pdd', '.out', *sub))) == os.path.normcase(os.path.join(os.path.realpath(root), 'pdd', '.out', *sub))

def paint(root, q, alone=False):
    """替沙箱里的程序画图，返回状态和图的路径。只画这个项目自己的全貌、小全貌条，和项目内的页面或本机服务。alone：来自不许联网的沙箱，页面也不许联网"""
    lang.at(root)
    if not owned(root) or re.search(r'[\\/:*?"<>|]', str(q.get('now') or '')): return 400, T('只能写入项目自身的文件夹')
    if q.get('kind') == 'page':
        u = overview.address(root, str(q.get('page') or '')); f = os.path.join(root, 'pdd', '.out', T('截图_{0}.png', os.urandom(4).hex())); num = lambda k, lo, hi, d: min(hi, max(lo, float(q.get(k) or d)))
        return (200, f if overview.shot(u, f, num('w', 50, 6000, 1280), num('h', 50, 12000, 860), num('scale', .5, 4, 1), int(num('wait', 0, 60000, 0)), bool(q.get('three')), alone=alone) else '') if u else (400, T('只能截取项目内的页面或本机服务'))
    d = pdd.load(root); st = pdd.state(root); return 200, (overview.whole(root, d, st, pdd.title(root), True) if q.get('kind') == 'whole' else overview.strip(root, d, st, str(q.get('picture') or ''), str(q.get('now') or ''), True)) or ''

def mail(srv):
    """有的沙箱连不上这里，就把请求写成文件放在项目的 pdd/.out/ask 里：取走，代画，把图的路径写回去"""
    def do(root, k):
        try:
            with open(k + '.busy', encoding='utf-8') as f: q = json.loads(f.read(100000))
            c, s = paint(root, q, True); s = s if c == 200 else ''
        except (ValueError, AttributeError, OSError, KeyError, TypeError): s = ''
        if not owned(root, 'ask'): return                                      # 画图要几秒，其间文件夹可能被换成链接，写之前再看一次
        try:
            with open(k + '.tmp', 'x', encoding='utf-8') as f: f.write(s)      # 只新建：文件夹里的东西沙箱里的程序也能放，不能替它覆盖别的文件
            os.replace(k + '.tmp', k + '.txt'); os.remove(k + '.busy')
        except OSError: pass
    while not srv.done:
        for root in list(read('projects.json').values()):
            d = os.path.join(root, 'pdd', '.out', 'ask')
            try: L = [x[:-5] for x in os.listdir(d) if re.fullmatch(r'[0-9a-f]{6,16}\.json', x)]
            except OSError: continue
            for x in L if L and owned(root, 'ask') else []:
                k = os.path.join(d, x); srv.seen = time.time()
                try: os.replace(k + '.json', k + '.busy'); threading.Thread(target=do, args=(root, k), daemon=True).start()
                except OSError: pass
        time.sleep(.25)

class Web(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'; server_version = 'pdd'; sys_version = ''; csp = "default-src 'self' 'unsafe-inline' data:"
    def log_message(self, *a): pass
    def send(self, code, body=b'', kind='text/plain; charset=utf-8', **h):
        body = body if isinstance(body, bytes) else body.encode(); self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff'); self.send_header('Content-Security-Policy', self.csp); self.end_headers(); self.wfile.write(body)
    def stream(self): self.send_response(200); self.send_header('Content-Type', 'text/event-stream'); self.send_header('Cache-Control', 'no-store'); self.send_header('Connection', 'close'); self.end_headers(); self.close_connection = True
    def mine(self):
        ok = {f'{h}:{self.server.server_port}' for h in ('localhost', '127.0.0.1', '[::1]')}; o = self.headers.get('Origin'); return self.headers.get('Host') in ok and (not o or o.split('://')[-1] in ok)
    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0); b = self.rfile.read(min(n, 100000)); m = re.fullmatch(r'/p/([0-9a-f]{6})/(layout|draw)', self.path); root = m and read('projects.json').get(m[1])
        if not self.mine(): return self.send(403)
        if root and os.path.isfile(os.path.join(root, 'pdd', 'pdd.json')):
            try:
                q = json.loads(b)
                if m[2] == 'layout' and owned(root): arrange(root, q.get('xy')); return self.send(200, 'ok')
                return self.send(*paint(root, q))
            except (ValueError, AttributeError, OSError, KeyError, TypeError): return self.send(400, T('位置保存失败') if m[2] == 'layout' else '')
        if self.path == '/front':
            try: q = json.loads(b); k = key(str(q['root'])); t = float(q.get('born') or 0); desk = self.server.main.desk
            except (ValueError, KeyError, TypeError, AttributeError): return self.send(400)
            if k not in read('projects.json'): return self.send(404)
            s = desk.state(t); desk.front(k, bool(q.get('open')), t, bool(q.get('force'))); return self.send(200, json.dumps(s), 'application/json')
        if self.path == '/quit': self.send(200, 'ok'); threading.Thread(target=self.server.main.shutdown).start()
        else: self.send(404)
    def do_GET(self):
        self.server.seen = time.time(); u, _, q = self.path.partition('?'); u = urllib.parse.urlsplit(u).path; show = urllib.parse.parse_qs(q).get('lang', [''])[0]; show = show if show in ('zh', 'en') else ''
        if not self.mine(): return self.send(403)
        if u == '/ping': return self.send(200, json.dumps(dict(app='keyline', ver=self.server.ver)), 'application/json')
        if u == '/front': return self.send(200, json.dumps(self.server.main.desk.state()), 'application/json')
        if u == '/window':
            self.stream(); w = self.server.main.desk.watch('first=1' in self.path, lambda: self.server.done)
            try:
                for k in w: self.server.seen = time.time(); self.wfile.write(f'data: {k}\n\n'.encode() if k else b': .\n\n'); self.wfile.flush()
            except OSError: pass
            finally: w.close()
            return
        if u == '/all': return self.send(200, json.dumps(everyone(show), ensure_ascii=False), 'application/json')
        if u == '/': return self.send(200, html().encode(), 'text/html; charset=utf-8')                     # 全部项目页跟随浏览器的语言
        m = re.fullmatch(r'/p/([0-9a-f]{6})/(data|events|pic/([^/\\]+))?', urllib.parse.unquote(u)); root = m and read('projects.json').get(m[1])
        if not m or not root or not os.path.isfile(os.path.join(root, 'pdd', 'pdd.json')): return self.send(404, T('未找到该项目'))
        if not m[2]: lang.at(root); return self.send(200, html().encode(), 'text/html; charset=utf-8')
        if m[2] == 'data':
            try: return self.send(200, json.dumps(dict(model(root, show=show), ver=self.server.ver), ensure_ascii=False), 'application/json')
            except (OSError, ValueError, KeyError) as e: return self.send(503, repr(e))
        if m[3]:
            p = os.path.join(root, 'pdd', '.out', 'pic', m[3])
            if not re.fullmatch(r'[\w\-]+\.jpg', m[3]) or not os.path.isfile(p): return self.send(404)
            with open(p, 'rb') as f: b = f.read()
            return self.send(200, b, 'image/png' if b[:4] == b'\x89PNG' else 'image/jpeg')
        self.stream(); old = None; beat = 0
        try:
            self.wfile.write(b': hi\n\n'); self.wfile.flush()
            while not self.server.done:
                s = sign(root); self.server.seen = time.time()
                if s != old and old is not None: self.wfile.write(b'data: change\n\n'); self.wfile.flush(); beat = 0
                old = s; time.sleep(.4); beat += 1
                if beat > 25: self.wfile.write(b': .\n\n'); self.wfile.flush(); beat = 0
        except OSError: pass

def html():
    """看板页面，标明现在的语言"""
    with open(os.path.join(H, 'board.html'), encoding='utf-8') as f: return f.read().replace('<html lang="zh">', f'<html lang="{lang.lang()}">', 1)

REUSE = os.name != 'nt'                                                       # Linux 和 macOS 上，刚停掉的端口要一分钟才放开，不设这个就占不回原来的端口；Windows 上设了反而会和别的程序抢
class Six(http.server.ThreadingHTTPServer): address_family = socket.AF_INET6; allow_reuse_address = REUSE; daemon_threads = True

def used():
    """各项目记下过的网址用的端口：换了端口也接着听，早先打开的页面不失效"""
    S = set()
    for r in read('projects.json').values():
        try:
            with open(os.path.join(r, 'pdd', '.out', 'board.url'), encoding='utf-8') as f: S.add(int(re.search(r':(\d+)/p/', f.read())[1]))
        except (OSError, TypeError): pass
    return {p for p in S if not PORTS or p in PORTS}

def half(p):
    """端口的 IPv6 那一半被别的程序占着：localhost 先走 IPv6，会连到别的程序上去"""
    try: s = socket.socket(socket.AF_INET6)
    except OSError: return False
    try: REUSE and s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('::1', p)); return False
    except OSError as e: return e.errno in (errno.EADDRINUSE, errno.EACCES, 10048, 10013)
    finally: s.close()

def taken(p):
    """端口的 IPv4 或 IPv6 那一半有程序占着"""
    if half(p): return True
    with socket.socket() as s:
        try: REUSE and s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', p)); return False
        except OSError: return True

def only():
    """同时只许一个服务：几个会话一起来开，后到的看到已经开好就退出，返回 False。锁随进程结束自动放开"""
    os.makedirs(HOME, exist_ok=True); end = time.time() + WAIT
    while time.time() < end:
        f = hold()
        if f: return f
        if alive()[1] == version(): return False
        time.sleep(.2)                                                         # 旧版本正在退出，等它放开
    return open(os.devnull)                                                    # 占着位置却一直不应答的，不再等它

def serve():
    lock = only()
    if lock is False: return 0
    last = read('board.json').get('port'); srv = None; http.server.ThreadingHTTPServer.allow_reuse_address = REUSE; end = time.time() + 5
    while last and taken(last) and time.time() < end: time.sleep(.2)           # 上一个服务可能还在收尾，等它放开原来的端口，网址才不变
    for p in ([last] if last else []) + [p for p in PORTS if p != last] + [0]:                # 都被占着就用系统给的空闲端口
        if half(p): continue
        try: srv = http.server.ThreadingHTTPServer(('127.0.0.1', p), Web); break
        except OSError: continue
    if not srv: return 1
    srv.daemon_threads = True; srv.seen = time.time(); srv.ver = version(); srv.done = False; srv.main = srv; srv.desk = window.Desk(srv.server_port, write); more = []
    def also(cls, host, p):
        try: x = cls((host, p), Web)
        except OSError: return
        x.daemon_threads = True; x.seen, x.ver, x.done, x.main = srv.seen, srv.ver, False, srv; more.append(x); threading.Thread(target=x.serve_forever, args=(.3,), daemon=True).start()
    also(Six, '::1', srv.server_port)                                          # localhost 会先试 IPv6，两条路都听，不然每次白等两秒
    for p in sorted(used() - {srv.server_port}): also(http.server.ThreadingHTTPServer, '127.0.0.1', p); also(Six, '::1', p)
    write('board.json', dict(port=srv.server_port, pid=os.getpid(), ver=srv.ver))
    def watch():
        while time.time() - max([srv.seen] + [x.seen for x in more]) < IDLE: time.sleep(30)
        srv.shutdown()
    for f in (watch, lambda: mail(srv)): threading.Thread(target=f, daemon=True).start()
    srv.serve_forever(.3); srv.done = True
    for x in more: x.done = True; x.shutdown(); x.server_close()
    srv.server_close(); lock.close(); return 0

def ask(port, path, data=None, t=2):
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(f'http://127.0.0.1:{port}{path}', data=data), timeout=t) as r: return r.read().decode()
    except (OSError, ValueError): return ''

def alive(t=2):
    p = read('board.json').get('port'); s = ask(p, '/ping', t=t) if p else ''
    return (p, json.loads(s).get('ver')) if '"keyline"' in s or '"progressive-dev"' in s else (None, None)  # 后者是改名之前的服务，认得出才能换掉

def boxed():
    """登记目录写不进去，说明正在沙箱里：这里起的服务存不了东西，浏览器也启动不了"""
    try: os.makedirs(HOME, exist_ok=True); t = os.path.join(HOME, f'.{os.getpid()}.tmp'); open(t, 'w').close(); os.remove(t); return False
    except OSError: return True

def held(port):
    """端口上有没有程序在听：有，只是答得慢；没有，才是真没开"""
    try: socket.create_connection(('127.0.0.1', port), 1).close(); return True
    except OSError: return False

def handed(root):
    """插件在沙箱外开好看板，把网址留在项目里。沙箱里不一定连得上本机服务，直接用它；放得太久的不算"""
    f = os.path.join(root, 'pdd', '.out', 'board.url')
    try:
        if time.time() - os.path.getmtime(f) > FRESH: return ''
        with open(f, encoding='utf-8') as g: u = g.read().strip()
        return u if re.fullmatch(r'http://localhost:\d+/p/[0-9a-f]{6}/', u) else ''
    except OSError: return ''

def launch(root):
    """登记项目、确保服务在运行，把网址留在项目里。返回网址，开不了返回空"""
    try: k = register(root); p = start()
    except OSError: return ''                                                   # 沙箱不让写项目以外的地方
    if not p: return ''
    u = f'http://localhost:{p}/p/{k}/'; f = os.path.join(root, 'pdd', '.out', 'board.url'); os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'w', encoding='utf-8') as g: g.write(u)
    overview.hide(root); return u

def start():
    """服务没开就在后台开一个；版本旧了换新的。返回端口"""
    for t in (2, 8, 20):                                                       # 机器忙时答得慢，不能当成没开又起一份
        p, v = alive(t); last = read('board.json').get('port')
        if p or not last or not held(last): break
    if p and v == version(): return p
    if boxed(): return None
    if p: ask(p, '/quit', b'{}'); time.sleep(.8)
    detach([sys.executable, os.path.abspath(__file__), 'serve'])
    for _ in range(40):
        time.sleep(.15); p, v = alive()
        if p and v == version(): return p
    return None

if __name__ == '__main__':
    if sys.argv[1:] == ['serve']: sys.exit(serve())
    if sys.argv[1:2] == ['open'] and len(sys.argv) == 3:
        r = pdd.find_root(sys.argv[2]); u = r and launch(r); print(u.split(':')[2].split('/')[0] if u else ''); sys.exit(0 if u else 1)
