# -*- coding: utf-8 -*-
"""受限环境与 DeepSeek Harness 的自测：python test_dsh.py [受限|运行|界面]。
受限：不需要 DeepSeek Harness，查沙箱和繁忙时会遇到的情况。运行：在隔离目录里起真实的 DeepSeek Harness，模型由剧本代替，不联网、不用账号；没有安装就跳过。
界面：同样的环境，打开网页界面供目检，给出网址后一直运行，到时间或结束进程为止；不算在自测里。"""
import os; os.environ.setdefault('PDD_LANG', 'zh')                              # 查中文的表现，装的是英文版也一样
import http.server, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request
sys.dont_write_bytecode = True; import pdd
H = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; bad = []; n = 0; base = os.path.join(tempfile.gettempdir(), f'pdd dsh {os.getpid()}'); os.makedirs(base)
no = urllib.request.build_opener(urllib.request.ProxyHandler({})); want = sys.argv[1] if len(sys.argv) > 1 else ''
links = []
def ok(name, cond, info=''):
    global n; n += 1
    if not cond: bad.append(name); print('没过', name, '|', str(info)[-700:])
def go(root, *a, **e): p = subprocess.run([PY, os.path.join(H, 'pdd.py'), *a], cwd=root, env=dict(os.environ, PYTHONIOENCODING='utf-8', **e), capture_output=True); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
def ping(p):
    try:
        with no.open(f'http://127.0.0.1:{p}/ping', timeout=4) as r: return r.read().decode()
    except OSError: return ''
def quit_(p):
    try: no.open(urllib.request.Request(f'http://127.0.0.1:{p}/quit', data=b'{}'), timeout=4).read()
    except OSError: pass
def fresh(name):
    r = os.path.join(base, name); os.makedirs(r); subprocess.run(['git', 'init', '-q', r]); open(os.path.join(r, 'a.py'), 'w').write('a=1\n'); return r

def limited():
    # 1 出图和检查用的临时文件夹要继承上级权限。Python 3.13 的私有临时文件夹不继承，沙箱里的程序写不进去
    r = fresh('权限 R&D'); q = dict(PDD_HOME=os.path.join(base, 'h1'), PDD_BROWSER='none'); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q)
    if os.name == 'nt':
        open(os.path.join(r, '权限.py'), 'w', encoding='utf-8').write("import subprocess,sys,os\nt=subprocess.run(['icacls',sys.argv[1]],capture_output=True).stdout.decode('gbk','replace')\nopen(os.path.join(sys.argv[1],'权限.txt'),'w',encoding='utf-8').write('1')\nopen('结果.txt','w',encoding='utf-8').write('继承' if '(I)' in t else '不继承')\n")
        c, t = go(r, 'see', 'add', '--title', '权限', '--make', 'python 权限.py {out}', **q); f = os.path.join(r, '结果.txt'); ok('出图文件夹继承上级权限', os.path.isfile(f) and open(f, encoding='utf-8').read() == '继承', t)
    # 2 登记目录写不进去：不能报错退出，计划要照样记下来，还要说清怎么把看板开起来
    block = os.path.join(base, '不是文件夹'); open(block, 'w').close(); r = fresh('受限 R&D'); q = dict(PDD_HOME=os.path.join(block, 'h'), PDD_BROWSER='none'); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q)
    c, t = go(r, 'plan', '标签生成', '--step', '构件读取=识别每件的尺寸', '--step', '标签排版=每件一张', '--link', '构件读取>标签排版=尺寸', '--risk', '标签排版=条码清晰度，未验证', **q); d = pdd.load(r)
    ok('登记目录写不进去时计划照样记下', d.get('plan') and len(d['parts']) == 2, t); ok('计划命令不甩出报错堆栈', 'Traceback' not in t, t); ok('说明看板没开及处理办法', '看板' in t and '沙箱' in t, t)
    c, t = go(r, 'board', **q); ok('看板命令不甩出报错堆栈', 'Traceback' not in t and c, t); ok('看板命令说明处理办法', '沙箱' in t, t)
    # 3 服务一时答得慢，不能当成没开又起一份：地址会变，早先打开的页面会停在旧的那份上
    home = os.path.join(base, 'h3'); os.makedirs(home); ver = subprocess.run([PY, '-c', 'import board;print(board.version())'], cwd=H, capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1')).stdout.decode().strip(); hit = []
    class Slow(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            hit.append(self.path); time.sleep(3 if len(hit) < 3 else 0); b = json.dumps(dict(app='keyline', ver=ver)).encode(); self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers()
            try: self.wfile.write(b)
            except OSError: pass
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Slow); port = s.server_port; threading.Thread(target=s.serve_forever, daemon=True).start(); json.dump(dict(port=port, pid=os.getpid(), ver=ver), open(os.path.join(home, 'board.json'), 'w'))
    lock = open(os.path.join(home, 'board.lock'), 'a+b')                       # 真的服务运行时一直占着这个位置
    if os.name == 'nt': import msvcrt; msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    else: import fcntl; fcntl.flock(lock, fcntl.LOCK_EX)
    r = fresh('繁忙 R&D'); q = dict(PDD_HOME=home, PDD_BROWSER='none'); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q); go(r, 'part', 'add', '甲', **q); c, t = go(r, 'board', **q); now = json.load(open(os.path.join(home, 'board.json')))['port']
    ok('服务答得慢时不另起一份', now == port and f':{port}/' in t, f'原来 {port} 现在 {now} | {t}')
    if now != port: quit_(now)
    s.shutdown(); s.server_close(); lock.close()
    # 4 换了端口之后，项目记下过的旧网址还要打得开
    home = os.path.join(base, 'h4'); q = dict(PDD_HOME=home, PDD_BROWSER='none'); r = fresh('旧址 R&D'); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q); go(r, 'part', 'add', '甲', **q); go(r, 'board', **q); p1 = json.load(open(os.path.join(home, 'board.json')))['port']; u = open(os.path.join(r, 'pdd', '.out', 'board.url'), encoding='utf-8').read().strip(); quit_(p1); time.sleep(1)
    free = socket.socket(); free.bind(('127.0.0.1', 0)); p2 = free.getsockname()[1]; free.close(); json.dump(dict(port=p2, pid=0, ver='旧'), open(os.path.join(home, 'board.json'), 'w')); r2 = fresh('新址 R&D'); go(r2, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q); go(r2, 'part', 'add', '甲', **q); go(r2, 'board', **q); p3 = json.load(open(os.path.join(home, 'board.json')))['port']
    try:
        with no.open(u.replace('localhost', '127.0.0.1'), timeout=4) as g: got = g.status
    except OSError as e: got = e
    ok('换端口后旧网址仍可打开', got == 200, f'{u} {got}；现在 {p3}'); quit_(p3); quit_(p1)
    # 端口的 IPv6 那一半被别的程序占着：localhost 先走 IPv6，会连到别的程序上去，要换一个端口
    home = os.path.join(base, 'h7'); os.makedirs(home); q = dict(PDD_HOME=home, PDD_BROWSER='none'); r = fresh('端口 R&D'); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q); go(r, 'part', 'add', '甲', **q)
    try: six = socket.socket(socket.AF_INET6); six.bind(('::1', 0)); six.listen(); p6 = six.getsockname()[1]
    except OSError: p6 = None
    if p6:
        json.dump(dict(port=p6, pid=0, ver='旧'), open(os.path.join(home, 'board.json'), 'w')); c, t = go(r, 'board', **q); p7 = json.load(open(os.path.join(home, 'board.json')))['port']; ok('不用只空着一半的端口', p7 != p6 and 'http://localhost:' in t, f'{p6} {p7} {t}'); quit_(p7); six.close()
    # 截图命令：各种环境里写法都一样，沙箱里由看板服务代为截图
    r = fresh('截图 R&D'); q = dict(PDD_HOME=os.path.join(base, 'h6')); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q)
    open(os.path.join(r, '页面 一.html'), 'w', encoding='utf-8').write('<meta charset="utf-8"><body style="margin:0;background:#c00"><script>if(location.hash=="#绿"||decodeURIComponent(location.hash)=="#绿")document.body.style.background="#0a0"</script>')
    def dot(f):
        try:
            from PIL import Image; i = Image.open(f).convert('RGB'); return i.size, i.getpixel((5, 5))
        except (OSError, ImportError) as e: return str(e), None
    c, t = go(r, 'shot', '页面 一.html', '图/一.png', '--size', '640x400', **q); ok('可截取项目内的页面', c == 0 and dot(os.path.join(r, '图', '一.png')) == ((640, 400), (204, 0, 0)), t + str(dot(os.path.join(r, '图', '一.png'))))
    c, t = go(r, 'shot', '页面 一.html#绿', '二.png', '--size', '300x200', '--scale', '2', **q); ok('网址参数与清晰度有效', dot(os.path.join(r, '二.png')) == ((600, 400), (0, 170, 0)), t + str(dot(os.path.join(r, '二.png'))))
    c, t = go(r, 'see', 'add', '--title', '页面', '--make', 'pdd shot "页面 一.html" {out}/页面.png --size 320x200', **q); ok('登记成果时可直接写 pdd shot', c == 0 and '两遍一致' in t, t)
    for x in ('https://example.com/', os.path.join(base, '不是文件夹'), '..\\不是文件夹', 'http://localhost.example.com/'): c, t = go(r, 'shot', x, '三.png', **q); ok('拒绝截取项目以外的内容 ' + x[:12], c and '项目' in t and 'Traceback' not in t and not os.path.exists(os.path.join(r, '三.png')), t)
    # 5 服务在沙箱外运行，替沙箱里的命令写文件时，只能写进项目自己的文件夹
    q = dict(PDD_HOME=os.path.join(base, 'h5')); r = fresh('代画 R&D'); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q); go(r, 'part', 'add', '甲', **q); go(r, 'board', **q); p = json.load(open(os.path.join(base, 'h5', 'board.json')))['port']; k = open(os.path.join(r, 'pdd', '.out', 'board.url'), encoding='utf-8').read().split('/p/')[1][:6]
    def post(what, **d):
        try:
            with no.open(urllib.request.Request(f'http://127.0.0.1:{p}/p/{k}/{what}', data=json.dumps(d).encode()), timeout=60) as g: return g.status, g.read().decode()
        except urllib.error.HTTPError as e: return e.code, ''
    c, f = post('draw', kind='strip', now='甲'); ok('正常代画', c == 200 and os.path.isfile(f), (c, f))
    c, f = post('draw', kind='strip', now='/../../../越界'); ok('代画不能写到项目以外', c == 400 and not any('越界' in x for x in os.listdir(base) + os.listdir(r)), (c, f, os.listdir(base)))
    for x in ('https://example.com/', 'file:///C:/Windows/win.ini', os.path.join(base, '不是文件夹')): c, f = post('draw', kind='page', page=x, w=300, h=200); ok('服务拒绝截取项目以外的内容 ' + x[:12], c == 400, (c, f))
    if os.name == 'nt':
        import _winapi
        away = os.path.join(base, '别处'); os.makedirs(away); out = os.path.join(r, 'pdd', '.out'); pdd.wipe(out); _winapi.CreateJunction(away, out); links.append(out)
        c, _ = post('layout', xy=dict(part1=[40, 40])); d, _ = post('draw', kind='whole'); ok('输出文件夹被换成链接时拒绝写入', c == 400 and d == 400 and not os.listdir(away), (c, d, os.listdir(away)))
    quit_(p)

# ---------------------------------------------------------------- 真实的 DeepSeek Harness，模型由剧本代替
S = os.path.dirname(H); NAME = 'keyline'
def find_dsh():
    c = [os.environ.get('DSH_EXE') or ''] + [os.path.join(d, 'DeepSeek Harness', 'DeepSeek Harness.exe') for d in (os.environ.get('ProgramFiles') or 'C:/', os.path.join(os.environ.get('LOCALAPPDATA') or 'C:/', 'Programs'), 'C:/Program Files', 'D:/Program Files', 'E:/Program Files')]
    return next((x for x in c if x and os.path.isfile(x)), None)
EXE = find_dsh() if os.name == 'nt' else None

class Mock:
    """按剧本逐步给出工具调用的假模型。剧本每步是 dict(tool=…, args=…) 或 dict(text=…)；{base} 换成 skill 所在目录"""
    def __init__(self, play, child=()):                                       # child 是子任务用的剧本，子任务的要求里写着“〔子任务〕”
        self.play, self.i, self.base, self.seen, self.child, self.j = play, 0, '', [], list(child), 0; me = self
        flat = lambda m: m.get('content') if isinstance(m.get('content'), str) else '\n'.join(str(x.get('text', '〔图片〕')) for x in m.get('content') or [])
        class Q(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_POST(self):
                q = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))).decode()); ms = q.get('messages') or []; al = '\n'.join(flat(m) for m in ms); m = re.search(r'Base directory for this skill: (.+)', al); u = re.findall(r'http://localhost:\d+/p/[0-9a-f]{6}/', al); me.url = u[-1] if u else ''
                if m: me.base = m[1].strip().replace('\\', '/')
                step = dict(text='标签')                                         # 没带工具的是起标题之类的旁支请求
                sub = any('〔子任务〕' in flat(m) for m in ms if m['role'] == 'user')
                if q.get('tools') and sub: step = me.child[me.j] if me.j < len(me.child) else dict(text='子任务完成'); me.j += 1; me.kid = al
                elif q.get('tools'): step = me.play[me.i] if me.i < len(me.play) else dict(text='完成'); me.i += 1; me.seen.append(dict(al=al, tools=[t['function']['name'] for t in q['tools']], got=[flat(m) for m in ms if m['role'] == 'tool'][-1:]))
                self.send_response(200); self.send_header('Content-Type', 'text/event-stream'); self.end_headers()
                def out(d, fin=None): self.wfile.write(('data: ' + json.dumps(dict(id='c', object='chat.completion.chunk', created=1, model='m', choices=[dict(index=0, delta=d, finish_reason=fin)]), ensure_ascii=False) + '\n\n').encode())
                out(dict(role='assistant', content=step.get('text', '').replace('{url}', me.url)))
                if step.get('tool'): out(dict(tool_calls=[dict(index=0, id=f'call_{me.i}_{me.j}', type='function', function=dict(name=step['tool'], arguments=json.dumps(step['args'], ensure_ascii=False).replace('{base}', me.base)))]))
                out({}, 'tool_calls' if step.get('tool') else 'stop'); self.wfile.write(b'data: [DONE]\n\n')
        self.srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Q); self.port = self.srv.server_port; threading.Thread(target=self.srv.serve_forever, daemon=True).start()
    def got(self, i):                                                          # 第 i 步（从 1 数）的结果，要到下一次请求才看得到
        return (self.seen[i]['got'] or [''])[0] if i < len(self.seen) else '〔没走到这一步〕'

def call(args, home, cwd, t=300, **e):
    env = {k: v for k, v in os.environ.items() if not re.match('CLAUDE|ANTHROPIC|DSH_', k)}; env.update(DSH_HOME=home, DSH_AGENTS_HOME=os.path.join(base, 'agents'), DSH_TELEMETRY_DISABLED='1', ELECTRON_RUN_AS_NODE='1', MOCK_KEY='x', PYTHONIOENCODING='utf-8', **e)
    cli = os.path.join(os.path.dirname(EXE), 'resources', 'app.asar', 'dsh', 'node_modules', '@deepseek-ai', 'dsh-desktop-host', 'lib', 'cli.js'); p = subprocess.run([EXE, '--expose-internals', cli, *args], cwd=cwd, env=env, capture_output=True, timeout=t, stdin=subprocess.DEVNULL); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')

def route(port, more='', asker=True):
    f = os.path.join(base, f'patch_{port}.yml'); open(f, 'w', encoding='utf-8').write(f"""- id: llm-pi-ai
  config:
    providers:
      mock: {{displayName: Mock, api: openai-completions, baseURL: 'http://127.0.0.1:{port}/v1', apiKeyEnv: MOCK_KEY, models: [{{id: m, name: Mock, contextWindow: 200000, input: [text, image]}}]}}
- id: agent-default-model
  config: {{provider: mock, model: m}}
""" + ("- insert:\n    - id: tool-ask-user\n      name: '@deepseek-ai/dsh-tool-ask-user'\n" if asker else '') + more); return f

sh = lambda why, *c: dict(tool='pwsh', args=dict(description=why, command='; '.join(c)))
PDD = lambda x: 'python "{base}/scripts/pdd.py" ' + x
ask = lambda *q: dict(tool='ask_user_question', args=dict(questions=[dict(id=f'q{i}', question=x, options=[dict(label='符合要求'), dict(label='需要修改')]) for i, x in enumerate(q)]))
LOAD = dict(tool='skill', args=dict(name=NAME))
def story(name, home, mode, play, more='', child=(), task='制作木箱标签', root='', sid='', **e):
    r = root or fresh(name); m = Mock(play, child); h = os.path.join(base, 'pdd_' + name.split(' ')[0]); c, t = call(['headless', '--patch', route(m.port, more), '--permission-mode', mode, '--approval-policy', 'never', '--json', *(['--session-id', sid] if sid else []), task], home, r, PDD_HOME=h, **e); m.srv.shutdown(); m.srv.server_close(); m.sid = (re.search(r'"sessionId":"([^"]+)"', t) or [0, ''])[1]
    try: L = [json.loads(x) for x in open(os.path.join(r, 'pdd', '.out', 'live.jsonl'), encoding='utf-8')]
    except OSError: L = []
    try: port = json.load(open(os.path.join(h, 'board.json')))['port']
    except (OSError, ValueError): port = 0
    return r, m, L, port, t

DRAW = "Set-Content -Encoding utf8 出图.py \"import sys,os`nfrom PIL import Image`nImage.new('RGB',(900,420),'white').save(os.path.join(sys.argv[1],'标签.png'))\""
FLOW = [LOAD, sh('建立记录', PDD('init --what "木箱标签" --who "车间" --done "每件一张" --short "木箱标签"'), DRAW),
    sh('制定初步计划', PDD('plan "标签生成" --step "构件读取=识别每件的尺寸" --step "标签排版=每件一张" --link "构件读取>标签排版=尺寸" --risk "标签排版=条码清晰度，未验证"')),
    ask('板块划分与实施顺序是否合适？风险最高：条码清晰度。未检查：条码扫描'),
    sh('开始排版', PDD('plan --ok'), PDD('work "标签排版" "版面绘制"')),
    dict(tool='write', args=dict(file_path='标签.py', content='b=2\n')),
    sh('登记成果', PDD('see add --title "木箱标签" --make "python 出图.py {out}" --part "标签排版"'), PDD('check')),
    sh('准备提交确认', PDD('card --text "标签版面是否符合要求？未检查：条码扫描" --picture 出图样张.png --part "标签排版" --moved "构件读取=字段增加"')),
    ask('标签版面是否符合要求？未检查：条码扫描', '是否同时调整字号？未检查：打印效果'), ask('标签版面是否符合要求？'), ask('标签版面是否符合要求？未检查：条码扫描'),
    sh('推送', 'git push origin main'), sh('查看进展', PDD('board')),
    sh('页面截图', "Set-Content -Encoding utf8 页面.html '<body style=background:#0a0>'", PDD('shot 页面.html 页面.png --size 500x300'), PDD('see add --title "页面" --make "pdd shot 页面.html {out}/页面.png" --part "标签排版"'))]
FLOW[1]['args']['command'] += "; python -c \"from PIL import Image; Image.new('RGB',(900,420),'white').save('出图样张.png')\""

ONCE = [LOAD, sh('建立记录', PDD('init --what "木箱标签" --who "车间" --done "每件一张"'), DRAW), sh('登记成果', PDD('see add --title "木箱标签" --make "python 出图.py {out}"'), PDD('check')), sh('推送', 'git push origin main'), sh('记录确认', PDD('confirm chk1 --note "先推送到远程"')), sh('再次确认', PDD('confirm chk1 --note "用户已认可"')), sh('推送', 'git push origin main')]
def approve(home):
    """推送被拦之后不能自行确认；续接会话，用户认可后才可以"""
    r, m, *_ = story('确认 R&D', home, 'danger-full-access', ONCE, task='制作木箱标签，做好后先推送到远程'); return m, story('确认 R&D', home, 'danger-full-access', [sh('记录确认', PDD('confirm chk1 --note "符合要求"').replace('{base}', S.replace('\\', '/')))], root=r, sid=m.sid, task='版面符合要求')

def again(home):
    r, m, *_ = story('续接 R&D', home, 'danger-full-access', [LOAD, FLOW[1]]); return story('续接 R&D', home, 'danger-full-access', [ask('甲？', '乙？')], root=r, sid=m.sid, task='继续')

def running():
    if not EXE: print('没有安装 DeepSeek Harness，跳过这一组'); return
    import _winapi
    home = os.path.join(base, 'home'); os.makedirs(os.path.join(base, 'agents', 'skills')); link = os.path.join(base, 'agents', 'skills', NAME); _winapi.CreateJunction(S, link); links.append(link)
    c, t = call(['plugin', '--profile', 'headless', 'add', os.path.join(S, 'dsh')], home, base); links.append(os.path.join(home, 'profiles', 'headless', 'node_modules', '@local', NAME)); ok('插件可从本地文件夹安装', c == 0 and os.path.exists(links[-1]), t)
    c, t = call(['--profile', 'headless', '--dump-config'], home, base); ok('配置中载入插件', '@local/keyline' in t, t[-300:])
    R = {}; jobs = dict(沙箱=lambda: story('沙箱 R&D', home, 'workspace-write', FLOW), 全开=lambda: story('全开 R&D', home, 'danger-full-access', FLOW),
        旁观=lambda: story('旁观 R&D', home, 'danger-full-access', [ask('这样对吗？', '第二件事？'), dict(tool='write', args=dict(file_path='x.py', content='1'))]),
        续接=lambda: again(home), 确认=lambda: approve(home), 斜杠=lambda: story('斜杠 R&D', home, 'danger-full-access', [ask('甲？', '乙？')], task='/keyline 制作木箱标签'),
        子任务=lambda: story('子任务 R&D', home, 'danger-full-access', [LOAD, FLOW[1], sh('登记成果', PDD('see add --title "木箱标签" --make "python 出图.py {out}"'), PDD('check')), dict(tool='subagent', args=dict(description='核对尺寸', prompt='〔子任务〕核对尺寸')), sh('等待', 'Start-Sleep 9')], child=[dict(tool='write', args=dict(file_path='z.py', content='1')), sh('推送', 'git push origin main')]),
        缺件=lambda: story('缺件 R&D', home, 'danger-full-access', [LOAD, FLOW[1], ask('甲？', '乙？'), sh('写文件', "Set-Content y.txt 1; 'ok'")], "- id: keyline\n  config: {python: no-such-python}\n"))
    T = [threading.Thread(target=lambda k=k, f=f: R.__setitem__(k, f())) for k, f in jobs.items()]; [x.start() for x in T]; [x.join() for x in T]
    m1, R['确认'] = R['确认']
    for k, x in R.items():
        if not x[1].seen: print(f'场景“{k}”没有启动成功：', x[4][-600:])                # 几个实例同时启动时偶尔有一个起不来，把原因留下
    for k in ('沙箱', '全开'):
        r, m, L, port, t = R[k]; g = m.got; out = os.path.join(r, 'pdd', '.out'); png = lambda f: os.path.isfile(os.path.join(out, f)) and open(os.path.join(out, f), 'rb').read(4) == b'\x89PNG'
        ok(k + '：目录中列出本 skill', '- `keyline`:' in m.seen[0]['al'] if m.seen else False, t); ok(k + '：正文说明变量未替换时如何处理', '路径仍显示为变量' in g(1), g(1)[:200])
        ok(k + '：定计划时看板已打开', '看板 http://localhost:' in g(3) and port and 'keyline' in ping(port), g(3)); ok(k + '：全貌图已生成', '发这张图' in g(3) and png('全貌.png'), g(3))
        ok(k + '：合规的提问放行', 'before the user' not in g(4) and '先别' not in g(4), g(4)); ok(k + '：成果可登记并检查', '两遍一致' in g(7) and 'Traceback' not in g(7), g(7)); ok(k + '：小全貌条已拼上', '发这张图' in g(8) and png('卡_标签排版.png'), g(8))
        ok(k + '：一次问两件被拦下并说明原因', '一次问了 2 件事' in g(9), g(9)); ok(k + '：未写未检查内容被拦下', '未检查' in g(10) and '先别交给用户' in g(10), g(10)); ok(k + '：补写后放行', '先别' not in g(11), g(11)); ok(k + '：未经确认的推送被拦下', '先别推送' in g(12), g(12)); ok(k + '：看板可再次打开', 'http://localhost:' in g(13), g(13)); ok(k + '：页面截图无需申请权限', '两遍一致' in g(14) and open(os.path.join(r, '页面.png'), 'rb').read(24)[16:24] == b'\x00\x00\x01\xf4\x00\x00\x01\x2c' if os.path.isfile(os.path.join(r, '页面.png')) else False, g(14))
        A = [x for x in L if x.get('e') == '做' and x.get('s')]; ok(k + '：动态记录含会话编号', A and all(re.fullmatch('[0-9a-f]{8}', x['s']) for x in A), L[:4]); ok(k + '：记录了修改与提问', any(x.get('k') == '改' and x.get('f') == ['标签.py'] for x in A) and any(x.get('k') == '问' for x in A), A); ok(k + '：记录了结束', L and L[-1].get('e') == '停', L[-3:])
        try: k6 = open(os.path.join(out, 'board.url'), encoding='utf-8').read().split('/p/')[1][:6]; q = urllib.request.Request(f'http://127.0.0.1:{port}/p/{k6}/layout', data=json.dumps(dict(xy=dict(part1=[40, 40]))).encode()); code = no.open(q, timeout=5).status
        except (OSError, IndexError) as e: code = e
        ok(k + '：看板拖动位置可保存', code == 200, code); quit_(port)
    r, m, L, port, t = R['旁观']; ok('系统提示要求开发任务先加载技能', m.seen and '先用 skill 工具加载 keyline' in m.seen[0]['al'], m.seen and m.seen[0]['al'][:300]); ok('未使用本 skill 的会话不受影响', '先别' not in m.got(1) and '一次问了' not in m.got(1) and os.path.isfile(os.path.join(r, 'x.py')) and not os.path.isdir(os.path.join(r, 'pdd')), m.got(1))
    r, m, L, port, t = R['续接']; ok('续接旧会话仍会拦下', '一次问了 2 件事' in m.got(1), m.got(1) + t[-300:]); ok('续接时记录了开始', L and any(x.get('e') == '说话' for x in L), L)
    ok('推送被拦时写明推送要求不等于确认', '不等于确认' in m1.got(4), m1.got(4)); ok('拿推送要求当作确认被拒绝', '不能据此确认' in m1.got(5), m1.got(5)); ok('自拟原话也被拒绝：插件交来了用户说过的话', '还没有认可过' in m1.got(6), m1.got(6)); ok('仍然不能推送', '先别推送' in m1.got(7), m1.got(7)); r, m, L, port, t = R['确认']; ok('用户认可之后可以确认', '已存成基准' in m.got(1), m.got(1) + t[-300:]); ok('记录中不留用户的原话', '版面' not in open(os.path.join(r, 'pdd', '.out', 'heard.json'), encoding='utf-8').read())
    r, m, L, port, t = R['斜杠']; ok('用斜杠调用时同样拦下', '一次问了 2 件事' in m.got(1), m.got(1) + t[-300:])
    r, m, L, port, t = R['子任务']; Z = [x for x in L if x.get('a')]; ok('子任务的动态单独记录', Z and any(x.get('f') == ['z.py'] for x in Z) and all(x['s'] != x['a'] for x in Z), L); ok('子任务推送同样拦下', '先别推送' in getattr(m, 'kid', ''), getattr(m, 'kid', '')[-300:])
    r, m, L, port, t = R['缺件']; ok('脚本无法运行时放行', '先别' not in m.got(3) and 'ok' in m.got(4) and os.path.isfile(os.path.join(r, 'y.txt')), m.got(3) + m.got(4))
    for x in R.values(): x[3] and quit_(x[3])                                 # 各场景的看板服务一并关掉，不留在后台

def screen(minutes=25):
    """网页界面，供目检。剧本照真实用法走一遍：定计划、出卡、被退回、确认"""
    import _winapi
    home = os.path.join(base, 'home'); os.makedirs(os.path.join(base, 'agents', 'skills')); link = os.path.join(base, 'agents', 'skills', NAME); _winapi.CreateJunction(S, link); links.append(link); r = fresh('木箱标签 R&D'); R = r.replace('\\', '/')
    w = 'c0ffee00-0000-4000-8000-000000000001'; now = '2026-01-01T00:00:00.000Z'; os.makedirs(os.path.join(home, 'storages')); json.dump(dict(unit=dict(name='workspace', version=2), tables=dict(workspaces={w: dict(path=r, title='木箱标签', sessionIds=[], createdAt=now, updatedAt=now)}), **{'global': dict(initialized=True, workspaceIds=[w], archivedSessionIds=[], pinnedSessionIds=[], defaultWorkspaceId=w)}), open(os.path.join(home, 'storages', 'workspace.json'), 'w', encoding='utf-8'), ensure_ascii=False)      # 不写明的话，默认工作区会落到用户真实的文件夹上
    print(call(['plugin', '--profile', 'web', 'add', os.path.join(S, 'dsh')], home, base)[0]); links.append(os.path.join(home, 'profiles', 'web', 'node_modules', '@local', NAME))
    open(os.path.join(r, '标签.py'), 'w', encoding='utf-8').write("""import sys, os
from PIL import Image, ImageDraw, ImageFont
F = lambda n, b=False: ImageFont.truetype('C:/Windows/Fonts/' + ('msyhbd.ttc' if b else 'msyh.ttc'), n)
i = Image.new('RGB', (1200, 620), '#F3F6F5'); d = ImageDraw.Draw(i); d.rounded_rectangle((150, 50, 1050, 570), 14, fill='white', outline='#161616', width=3)
d.text((190, 80), 'W-0317', font=F(92, True), fill='#161616'); d.text((190, 215), '侧围板 A 型　2 440 × 1 220 × 140 mm', font=F(34), fill='#161616'); d.text((190, 275), '重量 86 kg　第 3 箱 / 共 12 箱', font=F(34), fill='#161616'); d.line((190, 345, 1010, 345), fill='#161616', width=2)
x = 190
for k, w in enumerate([3, 2, 5, 2, 3, 6, 2, 4, 3, 2, 6, 3, 2, 5, 4, 2, 3, 5, 2, 6, 3, 2, 4, 3, 5, 2, 3, 6, 2, 3, 4, 2, 5, 3, 2, 6, 2, 3, 5, 2, 4, 3, 2, 5, 3, 6, 2, 3, 2, 5]):
    if k % 2 == 0: d.rectangle((x, 375, x + w * 3, 490), fill='#161616')
    x += w * 3 + 3
d.text((190, 505), '安装顺序 17', font=F(30, True), fill='#161616'); i.save(os.path.join(sys.argv[1], '标签.png'))
"""); os.makedirs(os.path.join(r, '样张')); subprocess.run([PY, '标签.py', '样张'], cwd=r)
    play = [dict(LOAD, text='先建立项目记录并核对现有资料。'), sh('建立项目记录', PDD('init --what "木箱标签生成" --who "车间装箱组" --done "每件一张，可扫码核对" --short "木箱标签"')),
        sh('制定初步计划', PDD('plan "木箱标签生成" --step "构件读取=识别每件的尺寸与重量" --step "标签排版=每件一张，含安装顺序" --step "条码生成=编号可扫码识别" --step "批量打印=按箱号输出" --link "构件读取>标签排版=尺寸与重量" --link "条码生成>标签排版=条码图形" --link "标签排版>批量打印=版面" --link "构件读取>条码生成=构件编号" --risk "条码生成=打印后的识别率，未验证"')),
        dict(ask('板块划分与实施顺序是否合适？风险最高的一项为条码识别率。未检查：打印机型号。'), text=f'初步计划已制定，共 4 步。\n\n![初步计划](<{R}/pdd/.out/全貌.png>)\n\n[打开看板]({{url}})'),
        sh('开始标签排版', PDD('plan --ok'), PDD('work "标签排版" "绘制标签版面"')), dict(tool='write', args=dict(file_path='排版参数.json', content='{"宽": 100, "高": 60}\n')),
        sh('登记标签成果', PDD('see add --title "木箱标签" --make "python 标签.py {out}" --part "标签排版"'), PDD('check')), sh('准备提交确认', PDD('card --text "标签版面是否符合要求？未检查：条码扫描" --picture 样张/标签.png --part "标签排版" --moved "批量打印=纸张改为 100 × 60 mm"')),
        dict(ask('标签版面是否符合要求？', '是否同时调整字号？')), dict(ask('标签版面是否符合要求？未检查：条码扫描识别、实际打印效果。'), text=f'标签版面已完成，构件编号与安装顺序已放大显示。\n\n![标签版面](<{R}/pdd/.out/卡_标签排版.png>)'),
        sh('保存确认结果', PDD('confirm chk1 --note "符合要求"'), PDD('work "条码生成" "测试扫码识别率"')), dict(text='标签版面已存为基准，后续变动会自动提示。下一步为条码识别率测试。')]
    m = Mock(play); env = {k: v for k, v in os.environ.items() if not re.match('CLAUDE|ANTHROPIC|DSH_', k)}; env.update(DSH_HOME=home, DSH_AGENTS_HOME=os.path.join(base, 'agents'), PDD_HOME=os.path.join(base, 'pdd_ui'), DSH_TELEMETRY_DISABLED='1', ELECTRON_RUN_AS_NODE='1', MOCK_KEY='x')
    f = route(m.port, "- id: ui-sidebar-browser\n  disabled: false\n- id: ui-settings-account\n  config: {version: 1, step: done, purpose: both, process: standard, completion: completed, usage: detailed, developerTools: true}\n", False); cli = os.path.join(os.path.dirname(EXE), 'resources', 'app.asar', 'dsh', 'node_modules', '@deepseek-ai', 'dsh-desktop-host', 'lib', 'cli.js')
    p = subprocess.Popen([EXE, '--expose-internals', cli, 'web', '--patch', f, '--no-open', '--port', '0'], cwd=r, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL); print('项目', r, '记录', base, flush=True)
    threading.Thread(target=lambda: [print(x.decode('utf-8', 'replace').rstrip(), flush=True) for x in p.stdout], daemon=True).start(); end = time.time() + minutes * 60
    while time.time() < end and p.poll() is None and not os.path.exists(os.path.join(base, '停')): time.sleep(1)
    subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
    try: quit_(json.load(open(os.path.join(base, 'pdd_ui', 'board.json')))['port'])
    except (OSError, ValueError): pass

if want == '界面' and EXE: screen()
if want in ('', '受限'): limited()
if want in ('', '运行'): running()
for x in links:                                                                # 链接只拆链接本身，不能顺着删到 skill 里去
    try: os.rmdir(x)
    except OSError:
        try: os.unlink(x)
        except OSError: pass
for _ in range(8):
    if any(os.path.exists(x) for x in links): print('链接没拆掉，不删临时文件夹：', links); break
    pdd.wipe(base)
    if not os.path.exists(base): break
    time.sleep(.4)
print(f'{n} 项，没过 {len(bad)} 项' + ('：' + '、'.join(bad) if bad else '')); sys.exit(1 if bad else 0)
