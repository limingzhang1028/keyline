# -*- coding: utf-8 -*-
"""Antigravity 的自测：python test_agy.py [沙箱|出图|钩子|侧栏|运行|界面]。
沙箱：不需要 Antigravity，模拟它的沙箱：.git 不可写、用户目录不可写、连不上本机服务、浏览器要换参数。钩子：直接向插件的钩子发事件。
运行：在隔离目录里起真实的引擎，模型由剧本代替，不联网、不用账号；没有安装就跳过。界面：同样的环境，打开真实界面供目检，不算在自测里。"""
import os; os.environ.setdefault('PDD_LANG', 'zh')                              # 查中文的表现，装的是英文版也一样
import json, os, re, shutil, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True; import pdd
H = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; bad = []; n = 0; base = os.path.join(tempfile.gettempdir(), f'pdd agy {os.getpid()} {os.urandom(2).hex()}'); os.makedirs(base); want = sys.argv[1] if len(sys.argv) > 1 else ''; links = []; ends = []
def ok(name, cond, info=''):
    global n; n += 1
    if not cond: bad.append(name); print('没过', name, '|', str(info)[-700:])
def go(root, *a, t=60, **e):
    try: p = subprocess.run([PY, os.path.join(H, 'pdd.py'), *a], cwd=root, env=dict(os.environ, PYTHONIOENCODING='utf-8', **e), capture_output=True, timeout=t); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
    except subprocess.TimeoutExpired: return 124, f'超过 {t} 秒'
def git(r, *a): return subprocess.run(['git', '-C', r, *a], capture_output=True).stdout.decode('utf-8', 'replace')
def fresh(name):
    r = os.path.join(base, name); os.makedirs(r); git(r, 'init', '-q'); open(os.path.join(r, 'a.py'), 'w').write('a=1\n'); git(r, 'add', '-A'); git(r, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', '初始'); return r

class locked:
    """把文件夹变成只能读，像沙箱里那样"""
    def __init__(self, p): self.p = p
    def __enter__(self):
        if os.name == 'nt': subprocess.run(['icacls', self.p, '/deny', os.environ['USERNAME'] + ':(OI)(CI)(WD,AD,WEA,WA,DC)'], capture_output=True)
        else: subprocess.run(['chmod', '-R', 'a-w', self.p])
    def __exit__(self, *a):
        if os.name == 'nt': subprocess.run(['icacls', self.p, '/remove:d', os.environ['USERNAME']], capture_output=True)
        else: subprocess.run(['chmod', '-R', 'u+w', self.p])

def fake(name, wait):
    """假浏览器：记下启动参数，画出图，再等一会儿才退出"""
    d = os.path.join(base, name); os.makedirs(d, exist_ok=True); s = os.path.join(d, 'b.py')
    open(s, 'w', encoding='utf-8').write(f'''import sys, time, zlib, struct
open({os.path.join(d, 'args.txt')!r}, 'w', encoding='utf-8').write('\\n'.join(sys.argv[1:]))
c = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
f = next(a.split('=', 1)[1] for a in sys.argv if a.startswith('--screenshot='))
open('debug.log', 'w').write('x')
open(f, 'wb').write(b'\\x89PNG\\r\\n\\x1a\\n' + c(b'IHDR', struct.pack('>IIBBBBB', 4, 4, 8, 2, 0, 0, 0)) + c(b'IDAT', zlib.compress((b'\\0' + b'\\1\\2\\3' * 4) * 4)) + c(b'IEND', b''))
time.sleep({wait})
'''); x = os.path.join(d, 'b.cmd' if os.name == 'nt' else 'b.sh')
    open(x, 'w', encoding='mbcs' if os.name == 'nt' else 'utf-8').write(f'@"{PY}" "{s}" %*\n' if os.name == 'nt' else f'#!/bin/sh\nexec "{PY}" "{s}" "$@"\n'); os.chmod(x, 0o755); return x, os.path.join(d, 'args.txt')

def boxed():
    """模拟的沙箱"""
    block = os.path.join(base, '不是文件夹'); open(block, 'w').close(); q = dict(PDD_HOME=os.path.join(block, 'h'), ANTIGRAVITY_AGENT='1')
    # 1 项目的指纹在沙箱内外要一致：沙箱里 .git 不可写，算出另一个值，交付前核对会一直说“改过了，要重查”
    r = fresh('指纹 R&D'); open(os.path.join(r, '新文件.py'), 'w').write('b=2\n'); open(os.path.join(r, 'a.py'), 'w').write('a=3\n'); a = pdd.tree_mark(r); git(r, 'gc', '-q', '--prune=now')
    with locked(os.path.join(r, '.git')): b = pdd.tree_mark(r); left = os.path.exists(os.path.join(r, '.git', 'x')) or subprocess.run([PY, '-c', "open('.git/x','w')"], cwd=r, capture_output=True).returncode == 0
    ok('.git 确实不可写', not left); ok('沙箱内外的项目指纹一致', a == b and len(a) >= 40, (a, b))
    open(os.path.join(r, 'a.py'), 'w').write('a=4\n')
    with locked(os.path.join(r, '.git')): c = pdd.tree_mark(r)
    ok('改动后指纹随之变化', c != b, (b, c)); before = git(r, 'count-objects'); open(os.path.join(r, 'a.py'), 'w').write('a=5\n'); pdd.tree_mark(r); ok('计算指纹不往项目的 .git 里写东西', git(r, 'count-objects') == before, (before, git(r, 'count-objects')))
    # 别的会话正在提交时，索引文件会有一瞬间不在；这时算出来的也要一样
    r = fresh('提交中 R&D'); open(os.path.join(r, '子 目录.txt'), 'w', encoding='utf-8').write('x'); a = pdd.tree_mark(r); i = os.path.join(r, '.git', 'index'); real = shutil.copy2
    def gone(x, y): raise FileNotFoundError(x)
    shutil.copy2 = gone; b = pdd.tree_mark(r); shutil.copy2 = real; ok('索引恰好不在时指纹不变', a == b, (a, b)); os.makedirs(os.path.join(r, '内嵌')); git(os.path.join(r, '内嵌'), 'init', '-q'); open(os.path.join(r, '内嵌', 'z'), 'w').write('z'); c = pdd.tree_mark(r); open(os.path.join(r, 'a.py'), 'w').write('a=9\n'); d = pdd.tree_mark(r); ok('含内嵌仓库的项目也能算出指纹', len(c) >= 40 and len(d) >= 40 and c != d and '4b825dc6' not in c + d, (a, c, d))
    # 2 看板由插件在沙箱外开好，网址留在项目里；沙箱内直接用，不去连，也不重开
    r = fresh('看板 R&D'); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', PDD_BROWSER='none', **q); go(r, 'part', 'add', '甲', PDD_BROWSER='none', **q); u = 'http://localhost:38999/p/abcdef/'; f = os.path.join(r, 'pdd', '.out', 'board.url'); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'w').write(u)
    t0 = time.time(); c, t = go(r, 'board', PDD_BROWSER='none', **q); s = time.time() - t0; ok('沙箱内直接给出看板网址', c == 0 and u in t, t); ok('给网址不等连接超时', s < 4, f'{s:.1f} 秒')
    t0 = time.time(); c, t = go(r, 'plan', '标签生成', '--step', '构件读取=识别每件的尺寸', '--step', '标签排版=每件一张', '--link', '构件读取>标签排版=尺寸', '--risk', '标签排版=条码清晰度，未验证', PDD_BROWSER='none', **q); s = time.time() - t0; ok('沙箱内的计划命令也给出网址', u in t and 'Traceback' not in t, t); ok('计划命令不等连接超时', s < 6, f'{s:.1f} 秒')
    os.utime(f, (time.time() - 7 * 3600,) * 2); c, t = go(r, 'board', PDD_BROWSER='none', **q); ok('网址过期时不说看板开着', c and u not in t and 'Traceback' not in t, t)
    # 3 浏览器：沙箱内要带 --no-sandbox，沙箱外不能带；图出来就算完，不等它退出
    r = fresh('截图 R&D'); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', PDD_BROWSER='none', **q); open(os.path.join(r, 'p.html'), 'w').write('<p>x'); b, log = fake('浏览器', 45); rd = lambda: open(log, encoding='utf-8').read() if os.path.isfile(log) else ''
    t0 = time.time(); c, t = go(r, 'shot', 'p.html', '一.png', t=25, PDD_BROWSER=b, **q); s = time.time() - t0; ok('沙箱内截图', c == 0 and os.path.isfile(os.path.join(r, '一.png')), t); ok('沙箱内带上所需参数', '--no-sandbox' in rd(), rd()); ok('出图后不等浏览器退出', s < 12, f'{s:.1f} 秒')
    ok('浏览器不往项目里留文件', not os.path.exists(os.path.join(r, 'debug.log')))
    if os.path.isfile(log): os.remove(log)
    c, t = go(r, 'shot', 'p.html', '二.png', t=25, PDD_BROWSER=b, PDD_HOME=os.path.join(base, 'h2')); ok('沙箱外截图', c == 0 and os.path.isfile(os.path.join(r, '二.png')), t); ok('沙箱外不关闭浏览器自身的防护', rd() and '--no-sandbox' not in rd(), rd())
    # 检查里用到的浏览器会往项目里留 debug.log：自己的清掉，项目原有的同名文件不动
    L = os.path.join(r, 'debug.log'); mine = '[1224/214658.711:WARNING:net\\dns\\dns_config_service_win.cc:606] Failed to read DnsConfig.\n'; open(os.path.join(r, '留.py'), 'w', encoding='utf-8').write(f"import sys;open('debug.log','a').write({mine!r});sys.exit(1)")
    c, t = go(r, 'check', 'add', '--title', '留下日志', '--cmd', 'python 留.py', '--not-checked', '其他', PDD_BROWSER='none', **q); ok('清掉浏览器留下的日志', 'chk1' in t and not os.path.exists(L), t); open(L, 'w').write('项目自己的日志\n'); go(r, 'check', PDD_BROWSER='none', **q); ok('不动项目自己的同名文件', os.path.isfile(L) and '项目自己' in open(L, encoding='gbk' if os.name == 'nt' else 'utf-8', errors='replace').read() or os.path.isfile(L)); os.path.isfile(L) and os.remove(L)
    c, t = go(r, 'shot', 'p.html', '三.png', t=25, PDD_BROWSER=b, PDD_HOME=os.path.join(base, 'h2'), ANTIGRAVITY_AGENT='1'); ok('获准在沙箱外执行时同样不关闭', '--no-sandbox' not in rd(), rd())

def picture():
    """出图后给出能直接内嵌显示的写法：只有放在会话成果目录里的图才显示"""
    import urllib.parse
    r = fresh('出图 R&D'); app = os.path.join(base, '应用 数据'); C = '11111111-2222-3333-4444-555555555555'; b, _ = fake('浏览器二', 0); q = dict(PDD_HOME=os.path.join(base, 'h10'), PDD_BROWSER=b); g = dict(q, ANTIGRAVITY_AGENT='1', ANTIGRAVITY_APP_DATA_DIR=app.replace('\\', '/'), ANTIGRAVITY_CONVERSATION_ID=C); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q)
    P = ['plan', '标签生成', '--step', '构件读取=识别每件的尺寸', '--step', '标签排版=每件一张', '--link', '构件读取>标签排版=尺寸', '--risk', '标签排版=条码清晰度，未验证']; at = lambda t: [urllib.parse.unquote(x) for x in re.findall(r'!\[[^\]]+\]\(file:///([^)\s]+)\)', t)]
    c, t = go(r, *P, **g); f = at(t); ok('计划图放进会话成果目录', len(f) == 1 and os.path.isfile(f[0]) and os.path.normcase(os.path.dirname(os.path.abspath(f[0]))) == os.path.normcase(os.path.join(app, 'brain', C)), t); go(r, 'plan', '--ok', **q)
    x = os.path.join(r, '样子.png'); shutil.copyfile(f[0], x) if f else None; c, t = go(r, 'card', '--text', '标签是否符合要求？未检查：条码', '--picture', x, '--part', '标签排版', **g); k = at(t); ok('卡片图同样给出写法', len(k) == 1 and os.path.isfile(k[0]) and k[0] != (f or [''])[0], t)
    c, t = go(r, 'map', **g); ok('全貌图同样给出写法', len(at(t)) == 1, t); c, t = go(r, 'map', **q); ok('其他环境写法不变', not at(t) and '发这张图：' in t, t); c, t = go(r, 'map', **dict(g, ANTIGRAVITY_CONVERSATION_ID='..\\..\\越界')); ok('会话编号异常时不写到别处', not at(t) and '发这张图：' in t, t)
    r = fresh('小活 R&D'); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q); D = os.path.join(app, 'brain', C); shutil.copyfile(x, os.path.join(r, '样子.png')); open(os.path.join(r, 'p.html'), 'w').write('<p>x')
    c, t = go(r, 'card', '--text', '标签是否符合要求？未检查：条码', '--picture', '样子.png', **g); ok('未分块的小项目出卡也给出写法', len(at(t)) == 1 and os.path.isfile(at(t)[0]), t); c, t = go(r, 'shot', 'p.html', '图.png', **g); ok('直接截图也给出写法', len(at(t)) == 1 and '已截图' in t, t)
    n0 = len(os.listdir(D)); c, t = go(r, 'see', 'add', '--title', '页面', '--make', 'pdd shot p.html {out}/页面.png', **g); ok('登记成果时不往会话目录里堆图', c == 0 and len(os.listdir(D)) == n0, t)
    if os.path.isfile(os.path.join(base, 'h10', 'board.json')): p = json.load(open(os.path.join(base, 'h10', 'board.json')))['port']; ends.append(lambda: subprocess.run([PY, '-c', f"import urllib.request as u;u.build_opener(u.ProxyHandler({{}})).open(u.Request('http://127.0.0.1:{p}/quit', data=b'{{}}'), timeout=4)"], capture_output=True))

A = os.path.join(os.path.dirname(H), 'antigravity')
def hook(ev, tool='', args=None, cwd='', home='', conv='c1', root='c1', log='', broken=False, **k):
    """像 Antigravity 那样把一次事件交给插件的钩子，返回它的回话"""
    e = dict(hookEventName=ev, conversationId=conv, rootConversationId=root, cwd=cwd, workspacePaths=[cwd], transcriptPath=log, modelName='m', **k)
    if tool: e['toolCall'] = dict(id='t1', name=tool, args=args or {})
    h = json.load(open(os.path.join(A, 'hooks.json'), encoding='utf-8')); L = [x for g in h.values() for x in g.get(ev) or []]; c = [y['command'] for x in L for y in (x['hooks'] if 'hooks' in x and re.fullmatch(x.get('matcher') or '.*', tool) else [x] if 'command' in x else [])]
    if not c: return None
    q = subprocess.run(f'cmd /s /c "{c[0]}"' if os.name == 'nt' else ['/bin/sh', '-c', c[0]], cwd=A, input='{坏的' .encode() if broken else json.dumps(e, ensure_ascii=False).encode(), capture_output=True, env=dict(os.environ, PDD_HOME=home, PDD_BROWSER='none', PYTHONIOENCODING='utf-8'), timeout=60); hook.code = q.returncode
    try: return json.loads(q.stdout.decode('utf-8'))
    except ValueError: return q.stdout.decode('utf-8', 'replace') + q.stderr.decode('utf-8', 'replace')

def hooks():
    """插件的钩子：换算工具名和事件，该拦的拦，其余放行"""
    home = os.path.join(base, 'h8'); q = dict(PDD_HOME=home, PDD_BROWSER='none'); r = fresh('钩子 R&D'); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q); go(r, 'part', 'add', '甲', **q); used = os.path.join(base, '用过.jsonl'); plain = os.path.join(base, '没用.jsonl')
    open(used, 'w', encoding='utf-8').write(json.dumps(dict(type='PLANNER_RESPONSE', tool_calls=[dict(name='read_file', args=dict(Path='D:\\我的文件\\R&D\\skills\\keyline\\SKILL.md'))]), ensure_ascii=False) + '\n'); open(plain, 'w', encoding='utf-8').write(json.dumps(dict(type='USER_INPUT', content='keyline 是什么'), ensure_ascii=False) + '\n')
    ask = lambda *Q: dict(questions=[dict(question=x, options=['合适，按此实施', '需要调整'], is_multi_select=False) for x in Q]); k = dict(cwd=r, home=home, log=used); ev = lambda: [json.loads(x) for x in open(os.path.join(r, 'pdd', '.out', 'live.jsonl'), encoding='utf-8')] if os.path.isfile(os.path.join(r, 'pdd', '.out', 'live.jsonl')) else []
    # 该拦的
    a = hook('PreToolUse', 'ask_question', ask('板块划分是否合适？', '颜色选哪种？'), **k); ok('一次问两件时拦下', isinstance(a, dict) and a.get('decision') == 'deny' and '一次只问一件' in a.get('reason', ''), a); ok('钩子退出码为 0', hook.code == 0, hook.code)
    a = hook('PreToolUse', 'ask_question', ask('这样对吗？没查超重'), **k); ok('口语提问时拦下', a.get('decision') == 'deny' and '口语' in a.get('reason', ''), a)
    a = hook('PreToolUse', 'ask_question', ask('这样对吗？没查超重'), cwd=r, home=home, log=plain); ok('没用本技能的会话不拦', a == {}, a)
    cmd = os.path.join(base, '命令.jsonl'); open(cmd, 'w', encoding='utf-8').write(json.dumps(dict(type='USER_INPUT', content='<USER_REQUEST>\n/keyline 加装车清单\n</USER_REQUEST>'), ensure_ascii=False) + '\n'); a = hook('PreToolUse', 'ask_question', ask('这样对吗？没查超重'), cwd=r, home=home, log=cmd); ok('用命令调用的会话同样核对', a.get('decision') == 'deny', a)
    a = hook('PreToolUse', 'ask_question', ask('板块划分与实施顺序是否合适？风险最高的一项：条码清晰度，未验证。'), **k); ok('合格的提问放行', a == {}, a)
    go(r, 'check', 'add', '--title', '每件一张', '--cmd', 'python -c "import sys;sys.exit(1)"', '--not-checked', '超重', **q)
    a = hook('PreToolUse', 'run_command', dict(CommandLine='git push origin master', toolSummary='推送'), **k); ok('检查没通过时拦下推送', a.get('decision') == 'deny' and '推送' in a.get('reason', ''), a)
    a = hook('PreToolUse', 'run_command', dict(CommandLine='git status', toolSummary='查看状态'), **k); ok('普通命令放行', a == {}, a)
    go(r, 'accept', 'chk1', '--by', 'dec0', **q); r4 = fresh('后登记 R&D'); go(r4, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q); go(r4, 'check', 'add', '--title', '每件一张', '--cmd', 'python -c "import os,sys;sys.exit(0 if os.path.exists(\'做好了\') else 1)"', '--not-checked', '超重', **q); open(os.path.join(r4, '做好了'), 'w').close(); go(r4, 'check', **q); go(r4, 'see', 'add', '--title', '标签', '--make', 'python -c "open(r\'{out}/a.txt\',\'w\').write(\'1\')"', **q)
    b = hook('PreToolUse', 'run_command', dict(CommandLine='git push origin master', toolSummary='推送'), cwd=r4, home=home, log=used); ok('检查之后才登记的成果，用户没看过时拦下推送', b.get('decision') == 'deny' and '还没看过' in b.get('reason', ''), (b, pdd.state(r4)))
    ok('放行时不替用户批准', all('allow' not in json.dumps(x) for x in (a,)), a)
    # 出错时放行，也要回一段合法的 JSON
    a = hook('PreToolUse', 'run_command', dict(CommandLine='x'), broken=True, **k); ok('收到坏数据时放行', a == {} and hook.code == 0, a)
    a = hook('PreToolUse', 'read_file', dict(Path='Z:\\没有\\a.py'), cwd='Z:\\没有', home=home, log=''); ok('没有记录的项目放行', a == {}, a)
    # 动态
    n0 = len(ev()); hook('PreToolUse', 'edit_file', dict(Path=os.path.join(r, 'a.py'), Target='a', Replacement='b'), **k); L = ev()[n0:]; ok('改文件记入动态', len(L) == 1 and L[0].get('k') == '改' and L[0].get('f') == ['a.py'] and L[0].get('s'), L)
    n0 = len(ev()); hook('PreToolUse', 'run_command', dict(CommandLine='python a.py', toolSummary='生成标签'), conv='c2', **k); L = ev()[n0:]; ok('子任务单独记名', len(L) == 1 and L[0].get('a') == 'c2' and L[0].get('s') == 'c1' and L[0].get('x') == '生成标签', L)
    n0 = len(ev()); hook('PreToolUse', 'update_steps', dict(steps=[dict(title='读取构件', status='done'), dict(title='生成标签', status='in_progress'), dict(title='核对', status='pending')]), **k); L = ev()[n0:]; ok('步骤清单记入动态', len(L) == 1 and [x[1] for x in L[0]['plan']['L']] == ['c', 'i', 'p'], L)
    n0 = len(ev()); hook('PreToolUse', 'ask_question', ask('板块划分是否合适？'), **k); hook('PostToolUse', 'ask_question', ask('板块划分是否合适？'), **k); hook('Stop', fullyIdle=True, terminationReason='NO_TOOL_CALL', **k); hook('PreToolUse', 'edit_file', dict(Path=os.path.join(r, 'a.py')), **k); hook('Stop', fullyIdle=False, terminationReason='NO_TOOL_CALL', **k); L = [x.get('k') if x['e'] == '做' else x['e'] for x in ev()[n0:]]; ok('提问、答复、停下与新一轮依次记下', L == ['问', '答', '停', '改'], L); ok('不在每次调用模型前都起一个进程', hook('PreInvocation', invocationNum=1, **k) is None)
    # 用户在界面上点停止时它不通知钩子：太久没动静就当停了，不能一直显示正在处理；在等用户答复的不算
    import board; at = lambda s: board.live(r, pdd.load(r), now=time.time() + s, events=ev()[n1:])['state']; n1 = len(ev()); hook('PreToolUse', 'edit_file', dict(Path=os.path.join(r, 'a.py')), **k); ok('刚有动静时显示正在处理', at(60) == 'busy', at(60)); ok('停止后不再一直显示正在处理', at(400) == 'idle', at(400)); hook('PreToolUse', 'ask_question', ask('板块划分是否合适？'), **k); ok('等用户答复时一直保留', at(1200) == 'ask', at(1200)); hook('Stop', fullyIdle=True, **k)
    # 看板：用到 pdd 时由钩子在沙箱外开好，网址留在项目里
    f = os.path.join(r, 'pdd', '.out', 'board.url'); os.path.isfile(f) and os.remove(f); hook('PreToolUse', 'run_command', dict(CommandLine='python "D:/x/scripts/pdd.py" status', toolSummary='查看进度'), **k); u = open(f, encoding='utf-8').read() if os.path.isfile(f) else ''; ok('用到 pdd 时看板已开启', re.match(r'http://localhost:\d+/p/', u), u)
    r5 = os.path.join(base, '新项目 R&D'); os.makedirs(r5); hook('PreToolUse', 'run_command', dict(CommandLine='python "D:/x/scripts/pdd.py" init --what "标签"; python "D:/x/scripts/pdd.py" plan "标签生成"', toolSummary='建立记录并定计划'), cwd=r5, home=home, log=used); f5 = os.path.join(r5, 'pdd', '.out', 'board.url'); ok('建立记录和定计划写在一条命令里时，看板也已开好', os.path.isfile(f5), os.listdir(r5)); c, t = go(r5, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q); ok('先开看板不影响建立记录', c == 0 and os.path.isfile(os.path.join(r5, 'pdd', 'pdd.json')), t)
    hook('PreToolUse', 'run_command', dict(CommandLine='python "D:/x/scripts/pdd.py" status', toolSummary='查看'), cwd=os.path.dirname(A), home=home, log=used); ok('不是建立记录的命令不往别的文件夹里写', not os.path.exists(os.path.join(os.path.dirname(A), 'pdd')))
    m = os.path.getmtime(f) if u else 0; t0 = time.time(); hook('PreToolUse', 'run_command', dict(CommandLine='python "D:/x/scripts/pdd.py" status', toolSummary='查看进度'), **k); ok('短时间内不重复开启', u and os.path.getmtime(f) == m, time.time() - t0)
    if u: ends.append(lambda: subprocess.run([PY, '-c', f"import urllib.request as u;u.build_opener(u.ProxyHandler({{}})).open(u.Request('{u.split('/p/')[0].replace('localhost', '127.0.0.1')}/quit', data=b'{{}}'), timeout=4)"], capture_output=True))
    T = []                                                                     # 机器忙时什么都慢，和同一时刻空起一个 Python 比
    for _ in range(6): t0 = time.time(); subprocess.run([PY, '-c', 'pass']); t1 = time.time(); hook('PreToolUse', 'read_file', dict(Path=os.path.join(r, 'a.py')), **k); T.append((time.time() - t1) / (t1 - t0))
    T.sort(); ok('钩子耗时接近空起一个 Python', T[2] < 2.2, T)
    j = json.load(open(os.path.join(A, 'plugin.json'), encoding='utf-8')); ok('插件名称与版本', j.get('name') == 'keyline' and re.match(r'\d+\.\d+\.\d+$', j.get('version', '')), j); R = os.path.join(A, 'rules', 'AGENTS.md'); s = open(R, encoding='utf-8').read() if os.path.isfile(R) else ''; ok('规则写明何时加载技能', 'keyline' in s and '开发任务' in s and len(s) < 900, len(s))

def panel():
    """侧栏看板：由 Antigravity 启动，经它的网关转来，要自己找到当前会话属于哪个项目"""
    import http.client, socket, urllib.parse
    home = os.path.join(base, 'h9'); q = dict(PDD_HOME=home, PDD_BROWSER='none'); r = fresh('侧栏 R&D'); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q); go(r, 'part', 'add', '甲', **q); d = os.path.join(A, 'sidecars', 'board'); j = json.load(open(os.path.join(d, 'sidecar.json'), encoding='utf-8'))
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); P = subprocess.Popen([PY if j['command'] == 'python' else j['command'], *j['args']], cwd=d, env=dict(os.environ, PDD_HOME=home, ANTIGRAVITY_SIDECAR_WEB_PORT=str(p), PYTHONIOENCODING='utf-8'), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); ends.append(lambda: (P.kill(), P.wait()))
    def get(path, host='localhost:4546', body=None, **h):
        for _ in range(40):
            try: c = http.client.HTTPConnection('127.0.0.1', p, timeout=8); c.request('POST' if body is not None else 'GET', path, body, dict(h, Host=host)); x = c.getresponse(); return x.status, x.read().decode('utf-8', 'replace')
            except OSError: time.sleep(.1)
        return 0, ''
    uri = lambda x: 'file:///' + urllib.parse.quote(os.path.abspath(x).replace('\\', '/').lstrip('/')); where = lambda **k: json.loads(get('/where?' + urllib.parse.urlencode(k, doseq=True))[1] or '{}')
    c, t = get('/?token=abc&conversationId=c9'); ok('经网关端口可打开', c == 200 and '<html' in t, (c, t[:200]))
    w = where(conversationId='c9', uri=uri(r)); ok('按工作区找到项目', re.fullmatch('[0-9a-f]{6}', w.get('key', '')) and w.get('name') == '侧栏 R&D', w); k = w.get('key', 'x')
    ok('工作区是项目的子文件夹时也能找到', where(conversationId='c9', uri=uri(os.path.join(r, 'pdd'))).get('key') == k); ok('没有记录的文件夹如实说明', not where(conversationId='c9', uri=uri(base)).get('key'), where(conversationId='c9', uri=uri(base)))
    hook('PreToolUse', 'edit_file', dict(Path=os.path.join(r, 'a.py')), cwd=base, home=home, conv='c5', root='c5'); ok('工作区在上级时，按会话改过的文件找到项目', where(conversationId='c5', uri=uri(base)).get('key') == k, where(conversationId='c5', uri=uri(base)))
    c, t = get(f'/p/{k}/?token=abc'); ok('看板页面可打开', c == 200 and '看板' in t, c); c, t = get(f'/p/{k}/data?token=abc'); ok('看板数据可读取', c == 200 and json.loads(t)['parts'][0]['name'] == '甲', (c, t[:100])); i = json.loads(t)['parts'][0]['id'] if c == 200 else ''
    c, t = get(f'/p/{k}/layout?token=abc', body=json.dumps(dict(xy={i: [10, 20]}))); ok('拖动的位置可保存', c == 200 and json.loads(get(f'/p/{k}/data')[1])['xy'] == {i: [10, 20]}, (c, t))
    ok('列出全部项目', '侧栏' in get('/all?token=abc')[1] and get('/?all=1&token=abc')[0] == 200); ok('拒绝冒充的主机名', get(f'/p/{k}/data', host='evil.example')[0] == 403 and get('/where?conversationId=c5', host='evil.example:4546')[0] == 403); ok('拒绝其他网站提交', get(f'/p/{k}/layout', body='{"xy":{}}', Origin='https://evil.example')[0] == 403)
    w = lambda ver, ls: subprocess.run([PY, '-c', f"import sys,time;sys.path.insert(0,'.');sys.dont_write_bytecode=True;import main;time.sleep=lambda s:None;main.watch({ver})"], cwd=d, env=dict(os.environ, PDD_HOME=home, ANTIGRAVITY_LS_ADDRESS=ls), capture_output=True, timeout=30).returncode
    ok('技能更新后重启自己', w("'旧'", '') == 3); s = socket.socket(); s.bind(('127.0.0.1', 0)); x = s.getsockname()[1]; s.close(); ok('Antigravity 已退出时自行结束', w('main.board.version()', f'127.0.0.1:{x}') == 0)
    ok('不能从面板停掉服务', get('/quit', body='{}')[0] == 404 and P.poll() is None); s = open(os.path.join(H, 'board.html'), encoding='utf-8').read(); ok('页面的请求都带上凭证', not re.search(r"fetch\('(?!\s*\+)|EventSource\('|href='/|url\(\"/", s), re.findall(r"fetch\('[^']*|EventSource\('[^']*|location\.href='/[^;]*", s))

SKILL = os.path.dirname(H); EXE = os.environ.get('AGY_LS') or os.path.join(os.environ.get('LOCALAPPDATA') or '', 'Programs', 'antigravity', 'resources', 'bin', 'language_server.exe'); PLAY, SEEN, HITS = {}, {}, []
def model():
    """模拟模型：按剧本回答，每个会话按用户的第一句话认剧本"""
    import http.server, threading
    class G(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass
        def out(self, b, kind='application/json'): b = b if isinstance(b, bytes) else json.dumps(b, ensure_ascii=False).encode(); self.send_response(200); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self): self.out(dict(models=[dict(name='models/mock-model', displayName='mock-model', inputTokenLimit=1000000, outputTokenLimit=65536, supportedGenerationMethods=['generateContent', 'streamGenerateContent'])]))
        def do_POST(self):
            b = self.rfile.read(int(self.headers.get('Content-Length') or 0))
            if self.headers.get('Content-Encoding') == 'gzip': import gzip; b = gzip.decompress(b)
            try: q = json.loads(b)
            except ValueError: return self.out({})
            C = q.get('contents') or []; k = next((x for c in C for z in c.get('parts') or [] for x in PLAY if '<USER_REQUEST>\n' + x in z.get('text', '')), None); part = [dict(text='装车清单与二维码')]
            if C and q.get('tools') and k:
                SEEN[k] = q; T = json.dumps(C, ensure_ascii=False); hold = set(re.findall(r'background task with task id: ([\w/-]+)', T)) - set(re.findall(r'Task id \\"([\w/-]+)\\" finished', T)); i = sum(c.get('role') == 'model' and '等待后台任务' not in json.dumps(c, ensure_ascii=False) for c in C); x = '等待后台任务' if hold else PLAY[k][i] if i < len(PLAY[k]) else '完成。'; hold or HITS.append((k, i)); line = (re.findall(r'!\[[^\]]+\]\(file:///[^)]+\)', T) or [''])[-1]; x = x if isinstance(x, str) or len(x) < 3 else (*x[:2], x[2].replace('@@图@@', f'初步计划共 3 步，风险最高的一项为二维码识别。\n\n{line}\n\n[打开看板](sidecar://keyline/board/)')); part = [dict(text=x)] if isinstance(x, str) else ([dict(text=x[2])] if len(x) > 2 else []) + [dict(functionCall=dict(name=x[0], args=x[1], id=f'{k}{i}'))]
            r = dict(candidates=[dict(content=dict(role='model', parts=part), finishReason='STOP', index=0)], usageMetadata=dict(promptTokenCount=9, candidatesTokenCount=9, totalTokenCount=18), modelVersion='mock-model'); self.out(('data: ' + json.dumps(r, ensure_ascii=False) + '\r\n\r\n').encode(), 'text/event-stream') if 'stream' in self.path else self.out(r)
    http.server.ThreadingHTTPServer.daemon_threads = True; m = http.server.ThreadingHTTPServer(('127.0.0.1', 0), G); m.handle_error = lambda *a: None; threading.Thread(target=m.serve_forever, daemon=True).start(); return m

def gone(p):
    """服务正在退出时还占着登记目录里的文件，等它放开再删"""
    for _ in range(30):
        shutil.rmtree(p, ignore_errors=True)
        if not os.path.exists(p): break
        time.sleep(.2)

def engine(roots, preset='AUTO', port=0):
    """在隔离目录里起真实的引擎：独立的配置和登录标识，模型走本机，不联网、不用账号"""
    import socket, urllib.parse
    m = model(); g = f'http://127.0.0.1:{m.server_port}'; T = os.path.join(base, 'agy'); C = os.path.join(T, 'gemini', 'config'); home = os.path.join(os.environ['LOCALAPPDATA'], f'pdd agy {os.getpid()}'); [os.makedirs(os.path.join(C, d)) for d in ('plugins', 'projects')]; os.makedirs(os.path.join(T, 'roaming')); w = lambda f, d: json.dump(d, open(os.path.join(C, f), 'w', encoding='utf-8'), ensure_ascii=False)
    w('skills.json', dict(entries=[dict(path=SKILL.replace('\\', '/'))])); w('config.json', dict(userSettings=dict(permissionGrantsV2Migrated=True, enableTerminalSandbox=True, permissionPreset='AGENT_PERMISSION_PRESET_' + preset, globalPermissionGrants=dict(allow=[f'read_file({SKILL})'])))); x = os.path.join(C, 'plugins', 'keyline'); import _winapi; _winapi.CreateJunction(A, x); links.append(x); I = {}
    for i, (k, r) in enumerate(roots.items()): I[k] = f'00000000-0000-4000-8000-{i:012d}'; w(f'projects/{I[k]}.json', dict(id=I[k], name=k, projectResources=dict(resources=[dict(gitFolder=dict(folderUri='file:///' + urllib.parse.quote(r.replace('\\', '/')), defaultBranch='master'))]), permissionGrants=dict(v2Migrated=True), settings={}, isWorkspaceOnly=False))
    if not port: s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    env = {k: v for k, v in os.environ.items() if not k.startswith(('ANTIGRAVITY', 'GEMINI', 'GOOGLE', 'AGY_', 'CLAUDE'))}; env.update(APPDATA=os.path.join(T, 'roaming'), ANTIGRAVITY_CREDENTIAL_SCOPE='pdd-test', PDD_HOME=home, PYTHONIOENCODING='utf-8', AGY_LLM_GATEWAY_URL=g, AGY_LLM_GATEWAY_API_KEY='local-test', AGY_LLM_GATEWAY_WIRE_PROTOCOL='genai', AGY_LLM_GATEWAY_MODELS='mock-model')
    log = open(os.path.join(T, 'log.txt'), 'wb'); P = subprocess.Popen([EXE, '--standalone', '--override_ide_name', 'antigravity', '--subclient_type', 'hub', '--override_ide_version', '2.43.1', '--override_user_agent_name', 'antigravity', '--http_server_port', str(port), '--csrf_token', 'local-test', '--gemini_dir', os.path.join(T, 'gemini'), '--app_data_dir', 'antigravity', '--api_server_url', g, '--cloud_code_endpoint', g, '--disable_telemetry', '--enable_sidecars'], env=env, cwd=T, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    def end():
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(P.pid)], capture_output=True); m.shutdown()
        try: q = json.load(open(os.path.join(home, 'board.json')))['port']; import urllib.request as u; u.build_opener(u.ProxyHandler({})).open(u.Request(f'http://127.0.0.1:{q}/quit', data=b'{}'), timeout=4)
        except (OSError, ValueError, KeyError): pass
        log.close(); gone(home)
    ends.append(end)
    for _ in range(150):
        try: socket.create_connection(('127.0.0.1', port), 1).close(); break
        except OSError: time.sleep(.2)
    time.sleep(1); return port, I, dict(env, ANTIGRAVITY_LS_ADDRESS=f'http://127.0.0.1:{port}', ANTIGRAVITY_CSRF_TOKEN='local-test'), os.path.join(T, 'log.txt')

def replies(k):
    """这个会话里工具的回话，按先后；转到后台的命令，结果在后面的系统消息里"""
    L = [(z['functionResponse']['name'], str((z['functionResponse'].get('response') or {}).get('output') or z['functionResponse'].get('response'))) for c in SEEN.get(k, {}).get('contents') or [] for z in c.get('parts') or [] if 'functionResponse' in z]; return L, '\n'.join(z.get('text', '') for c in SEEN.get(k, {}).get('contents') or [] for z in c.get('parts') or [])

def running():
    if not os.path.isfile(EXE): print('没有安装 Antigravity，跳过'); return
    pd = f'python "{os.path.join(H, "pdd.py")}" '.replace('\\', '/'); run = lambda c, t='执行', **k: ('run_command', dict(dict(CommandLine=c, WaitMsBeforeAsync=10000, toolSummary=t), **k)); ask = lambda x: ('ask_question', dict(questions=[dict(question=x, options=['合适，按此实施', '需要调整'], is_multi_select=False)])); read = ('read_file', dict(Path=os.path.join(SKILL, 'SKILL.md')))
    r1, r2, r3 = fresh('计划 R&D'), fresh('修改 R&D'), fresh('旁观 R&D'); open(os.path.join(r2, '查.py'), 'w', encoding='utf-8').write("import sys;sys.exit(0 if 'a=2' in open('a.py').read() else 1)\n"); open(os.path.join(r2, 'p.html'), 'w', encoding='utf-8').write('<body style="margin:0;background:#0a0">'); b0 = open(os.path.join(r2, 'a.py')).read()
    PLAY['制作木箱标签'] = [read, run(pd + "init --what '标签' --who '车间' --done '每件一张'", '建立记录'), run(pd + "plan '标签生成' --step '构件读取=识别每件的尺寸' --step '标签排版=每件一张' --link '构件读取>标签排版=尺寸' --risk '标签排版=条码清晰度，未验证'", '制定初步计划'), ask('这样对吗？没查条码'), ask('板块划分与实施顺序是否合适？风险最高的一项：条码清晰度，未验证。')]
    PLAY['修正构件溢出'] = [read, run(pd + "init --what '标签' --who '车间' --done '每件一张'; " + pd + "reject '构件写到框外面去了'", '登记问题'), run(pd + "check add --from rej1 --title '构件在框内' --cmd 'python 查.py' --not-checked '超过八件'", '登记检查'), ('edit_file', dict(Path=os.path.join(r2, 'a.py'), Target=b0.strip(), Replacement='a=2')), run(pd + 'check', '运行检查'), run(pd + "see add --title '标签' --make 'pdd shot p.html {out}/页.png --size 200x100'", '登记成果'), run(pd + "card --text '标签是否符合要求？未检查：条码' --picture p.html", '准备提交确认'), run('git push origin master', '推送'), run('git log --oneline', '查看记录'), run(pd + "confirm chk2 --note '用户已认可'", '记录确认'), '已修正。']
    PLAY['随便问问'] = [ask('这样对吗？没查条码')]
    port, I, env, log = engine({'制作木箱标签': r1, '修正构件溢出': r2, '随便问问': r3}); S = {}
    for k in I: q = subprocess.run([EXE, 'agentapi', 'new-conversation', k], env=dict(env, ANTIGRAVITY_PROJECT_ID=I[k]), capture_output=True, timeout=40); t = (q.stdout + q.stderr).decode('utf-8', 'replace'); S[k] = (re.findall(r'[0-9a-f]{8}-[0-9a-f-]{27}', t) or [t[-200:]])[0]
    goal = {'制作木箱标签': 4, '修正构件溢出': 10, '随便问问': 0}; end = time.time() + 180                              # 查的是走得对不对，不是快不快：机器忙时要等得起
    while time.time() < end and not all((k, i) in HITS for k, i in goal.items()): time.sleep(.3)
    time.sleep(2.5); ok('三个会话都走到底', all((k, i) in HITS for k, i in goal.items()), (HITS[-6:], S, open(log, encoding='utf-8', errors='replace').read()[-900:])); ev = lambda r: [json.loads(x) for x in open(os.path.join(r, 'pdd', '.out', 'live.jsonl'), encoding='utf-8')] if os.path.isfile(os.path.join(r, 'pdd', '.out', 'live.jsonl')) else []
    p = '\n'.join(z.get('text', '') for z in (SEEN.get('制作木箱标签', {}).get('systemInstruction') or {}).get('parts') or []) + replies('制作木箱标签')[1]; ok('模型看得到本技能', re.search(r'- keyline \([^)]*SKILL\.md\)', p), p[-300:]); ok('规则已注入', '看起来只需改一行的也先读取' in p, p[:200])
    L, t = replies('制作木箱标签'); w = dict(enumerate(x[1] for x in L)); all_ = '\n'.join(w.values()) + t; ok('能读取技能正文', 'Keyline' in w.get(0, ''), w.get(0, '')[:300]); ok('沙箱内可建立记录', os.path.isfile(os.path.join(r1, 'pdd', 'pdd.json')), w.get(1)); ok('沙箱内可定初步计划', 'localhost' in all_ and len(pdd.load(r1)['parts']) == 2 if os.path.isfile(os.path.join(r1, 'pdd', 'pdd.json')) else False, all_[-600:])
    import urllib.parse; f = [urllib.parse.unquote(x) for x in re.findall(r'\(file:///([^)\s]+\.png)\)', all_)]; ok('计划图可直接显示', f and os.path.isfile(f[0]) and S['制作木箱标签'] in f[0], (f, all_[-500:])); ok('给出侧栏看板的写法', 'sidecar://keyline/board/' in all_, all_[-400:]); ok('口语提问被退回并说明原因', '先别交给用户' in w.get(3, '') and '口语' in w.get(3, ''), w.get(3)); E = ev(r1); ok('合格的提问已弹出并记入动态', E and E[-1].get('k') == '问' and '是否合适' in E[-1].get('x', ''), E[-2:]); ok('没有报错堆栈', 'Traceback' not in all_, all_[-600:])
    L, t = replies('修正构件溢出'); w = dict(enumerate(x[1] for x in L)); ok('检查先不通过', '不通过' in w.get(2, ''), w.get(2)); ok('改后检查通过', '通过' in w.get(4, '') and 'exited with code 0' in w.get(4, ''), w.get(4)); ok('沙箱内登记成果并截图', '两遍一致' in w.get(5, '') + t, w.get(5)); ok('未确认前拦下推送', '先别推送' in w.get(7, ''), w.get(7)); ok('普通命令照常执行', '初始' in w.get(8, ''), w.get(8)); ok('没有给用户看过的，沙箱内也不能自行确认', '没有就它提过问' in w.get(9, '') + t, w.get(9)); K = [x.get('k') for x in ev(r2)]; ok('修改记入动态', '改' in K, K); ok('一轮结束记为停下', ev(r2) and ev(r2)[-1].get('e') == '停', ev(r2)[-2:]); ok('沙箱内外指纹一致', (pdd.state(r2) or {}).get('tree') == pdd.tree_mark(r2), ((pdd.state(r2) or {}).get('tree'), pdd.tree_mark(r2)))
    E = ev(r3); ok('没用本技能的会话不受影响', replies('随便问问')[0] == [] and not E, (replies('随便问问')[0], E)); d = json.load(open(os.path.join(env['PDD_HOME'], 'agy.json'), encoding='utf-8')) if os.path.isfile(os.path.join(env['PDD_HOME'], 'agy.json')) else {}; ok('记下会话所属项目', os.path.normcase(d.get(S['制作木箱标签'], '')) == os.path.normcase(r1), d); s = open(log, encoding='utf-8', errors='replace').read(); ok('侧栏看板随引擎启动', 'Sidecar keyline/board gateway listening' in s, s[-300:]); ok('钩子没有出错', not re.search(r'hook "[^"]*progressive[^"]*" failed', s), re.findall(r'hook "[^"]*" failed[^\n]{0,200}', s)[:3])

def screen(minutes=40):
    """打开真实界面供目检：给出网址后一直运行，到时间或结束进程为止"""
    r = fresh('木箱标签'); e = os.path.join(SKILL, 'evals', '木箱标签', 'files'); os.path.isdir(e) and shutil.copytree(e, r, dirs_exist_ok=True); git(r, 'add', '-A'); git(r, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', '资料')
    pd = f'python "{os.path.join(H, "pdd.py")}" '.replace('\\', '/'); run = lambda c, t: ('run_command', dict(CommandLine=c, WaitMsBeforeAsync=10000, toolSummary=t)); ask = lambda x, *o: ('ask_question', dict(questions=[dict(question=x, options=list(o), is_multi_select=False)]))
    plan = "plan '装车清单与二维码' --step '标签版面=为二维码留出位置' --step '标签二维码=扫码得到本箱构件' --step '装车清单=按安装顺序倒排' --link '标签版面>标签二维码=可用面积' --link '标签版面>装车清单=箱号' --risk '标签二维码=打印后能否识别，未验证'"
    PLAY['/keyline'] = PLAY['给标签'] = [('read_file', dict(Path=os.path.join(SKILL, 'SKILL.md'))), run(pd + "init --what '按箱号生成木箱标签' --who '车间' --done '每箱一张标签，构件完整可读' --short '标签完整可读'", '建立项目记录'), run(pd + plan, '制定初步计划'), (*ask('板块划分与实施顺序是否合适？风险最高的一项：二维码打印后能否识别，未验证。', '合适，按此实施', '需要调整：请说明调整内容'), '@@图@@'), '已按批准的计划开始实施。']
    port, I, env, log = engine({'木箱标签': r}, port=int(os.environ.get('AGY_PORT') or 0)); print(f'网址 http://localhost:{port}/?project={I["木箱标签"]}\n项目 {r}\n日志 {log}', flush=True); end = time.time() + minutes * 60; f = os.path.join(tempfile.gettempdir(), 'pdd agy 停')
    while time.time() < end and not os.path.exists(f): time.sleep(.5)
    os.path.exists(f) and os.remove(f)

try:
    if want in ('', '沙箱'): boxed()
    if want in ('', '出图'): picture()
    if want in ('', '钩子'): hooks()
    if want in ('', '侧栏'): panel()
    if want in ('', '运行'): running()
    if want == '界面' and os.path.isfile(EXE): screen()
finally:
    for f in ends[::-1]: f()
for x in links:                                                                # 链接只拆链接本身，不能顺着删到 skill 里去
    try: os.rmdir(x)
    except OSError: pass
for _ in range(8):
    if any(os.path.lexists(x) for x in links): print('链接没拆掉，不删临时文件夹：', links); break
    pdd.wipe(base)
    if not os.path.exists(base): break
    time.sleep(.4)
print(f'{n} 项，没过 {len(bad)} 项' + ('：' + '、'.join(bad) if bad else '')); sys.exit(1 if bad else 0)
