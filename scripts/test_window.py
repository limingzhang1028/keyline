# -*- coding: utf-8 -*-
"""独立看板窗口的自测：python test_window.py [钩子|页面]，两组可以同时跑。开窗只记下网址，不会真的在屏幕上弹出。改了 window.py、live.py 的 front、board.html 的窗口部分之后跑一遍。页面组要有 playwright 和 Edge。"""
import os; os.environ.setdefault('PDD_LANG', 'zh')                              # 查中文的表现，装的是英文版也一样
import json, os, re, socket, subprocess, sys, tempfile, threading, time
sys.dont_write_bytecode = True; sys.stdout.reconfigure(encoding='utf-8')
if len(sys.argv) < 2: sys.exit(max(subprocess.run([sys.executable, os.path.abspath(__file__), g]).returncode for g in ('钩子', '页面')))          # 两组各开一个进程：登记目录在载入时就定下了
H = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; bad = []; n = 0; base = tempfile.mkdtemp(prefix='pdd window '); log = os.path.join(base, '开窗.txt'); os.environ.update(PDD_HOME=os.path.join(base, '登记'), PDD_BROWSER='none'); os.environ.pop('CODEX_THREAD_ID', None)
env = dict(os.environ, PYTHONIOENCODING='utf-8', PDD_WINDOW=log); DESK = 'claude-desktop'; import board, live, pdd
def ok(name, cond, info=''):
    global n; n += 1
    if not cond: bad.append(name); print('没过', name, '|', str(info)[-420:])
def go(*a, cwd, at='cli', **k): p = subprocess.run([PY, os.path.join(H, 'pdd.py'), *a], cwd=cwd, env=dict(env, CLAUDE_CODE_ENTRYPOINT=at, **k), capture_output=True); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
def say(cwd, ev='UserPromptSubmit', at=DESK, script='live.py', **k): p = subprocess.run([PY, os.path.join(H, script)], input=json.dumps(dict(session_id='s1', hook_event_name=ev, cwd=cwd, **k)).encode(), env=dict(env, CLAUDE_CODE_ENTRYPOINT=at), capture_output=True); return p.stdout.decode('utf-8', 'replace') + p.stderr.decode('utf-8', 'replace')
def urls():
    try:
        with open(log, encoding='utf-8') as f: return f.read().split()
    except OSError: return []
def until(f, sec=12):
    end = time.time() + sec
    while time.time() < end:
        if f(): return True
        time.sleep(.1)
    return bool(f())
def port(sec=15): until(lambda: board.alive(1)[1] == board.version(), sec); return board.alive(1)[0]
def down():
    p = board.read('board.json').get('port'); p and board.ask(p, '/quit', b'{}')
    def free(): f = live.hold(); f and f.close(); return bool(f)
    return until(free, 10)
def front(root, **k): return board.ask(port(), '/front', json.dumps(dict(dict(root=root, open=False, born=0), **k)).encode())
class Page:
    """假窗口：像页面那样一直连着服务，记下让它显示哪个项目"""
    def __init__(self, first=True): self.got = []; self.on = True; p = port(); self.s = socket.create_connection(('127.0.0.1', p), 5); self.s.sendall(f'GET /window{"?first=1" if first else ""} HTTP/1.1\r\nHost: localhost:{p}\r\n\r\n'.encode()); self.s.settimeout(.2); threading.Thread(target=self.read, daemon=True).start()
    def read(self):
        buf = b''
        while self.on:
            try: b = self.s.recv(4096)
            except TimeoutError: continue
            except OSError: break
            if not b: break
            buf += b; *L, buf = buf.split(b'\n'); self.got += [x[6:].decode().strip() for x in L if x.startswith(b'data: ')]
    def sees(self, root, sec=8): return until(lambda: self.got[-1:] == [board.key(root)], sec)
    def close(self): self.on = False; self.s.close()
def make(*names):
    R = []
    for x in names: r = os.path.join(base, x); os.makedirs(r); go('init', '--what', os.path.basename(x), cwd=r); go('part', 'add', '排版', '--to', '打印=尺寸', cwd=r); go('board', cwd=r); R.append(r)
    return R
shut = lambda: until(lambda: not json.loads(board.ask(port(), '/front') or '{"open": true}').get('open'), 12)              # 服务已知道窗口关了

def hooks():
    a, b, c = make('甲 R&D', '乙', os.path.join('上一级', '丙')); ok('不在桌面应用里开看板，不弹窗口', urls() == [], urls()); down()
    s = say(a, 'SessionStart', source='startup'); ok('打开会话时窗口自动出现', until(lambda: len(urls()) == 1, 20), urls()); ok('新会话不往对话里塞提醒', s == '', s); ok('窗口网址带窗口标记', re.fullmatch(r'http://localhost:\d+/\?w=1', (urls() or [''])[0]), urls())
    w = Page(); ok('窗口一出现就显示这个项目', w.sees(a), w.got); s = say(b, 'SessionStart', source='resume'); ok('再打开别的会话，窗口切换过去，不另开一个', w.sees(b) and len(urls()) == 1, (w.got, urls())); ok('继续会话时只提醒重新调用技能，不再让 AI 开面板', 'Skill' in s and 'show_pane' not in s and 'preview_start' not in s, s)
    say(a); ok('在哪个项目发消息，窗口就切到哪个项目', w.sees(a), w.got); k = len(w.got); say(b, 'PreToolUse', tool_name='Read', tool_input=dict(file_path=os.path.join(b, 'x.py'))); say(b, 'Stop'); say(b, at='cli'); time.sleep(1.5); ok('AI 自己干活、命令行里的会话都不切换窗口', len(w.got) == k, w.got)
    say(os.path.dirname(c)); ok('会话文件夹在项目上一级时也认得出', w.sees(c), w.got); w.close(); v = Page(first=False); say(a, 'SessionStart', source='resume'); ok('页面跳转时断开一下，不当成关了窗口', v.sees(a) and len(urls()) == 1, (v.got, urls()))
    v.close(); ok('用户关掉窗口后服务知道', shut(), board.ask(port(), '/front')); say(b, 'SessionStart', source='resume'); say(b); r, t = go('board', cwd=b, at=DESK); time.sleep(1.5); ok('用户关掉窗口后不再自动弹出', len(urls()) == 1, urls()); ok('执行 board 时说明窗口已被用户关闭', r == 0 and '--show' in t and '关闭' in t, t)
    r, t = go('board', '--show', cwd=b, at=DESK); ok('用户要求时重新打开', r == 0 and until(lambda: len(urls()) == 2), (t, urls())); w = Page(); ok('重新打开后显示当前项目', w.sees(b), w.got); r, t = go('board', cwd=a, at=DESK); ok('窗口开着时执行 board 只切换', w.sees(a) and len(urls()) == 2 and '独立窗口' in t and '面板里打开' not in t, t)
    w.close(); shut(); [x.start() or x for x in [threading.Thread(target=front, args=(b,), kwargs=dict(open=True, born=time.time() + 60)) for _ in range(5)]]; ok('重启客户端之后重新自动出现，几个会话同时打开也只开一个', until(lambda: len(urls()) == 3) and not until(lambda: len(urls()) > 3, 3), urls())
    w = Page(); w.sees(b); down(); w.close(); T = threading.Thread(target=say, args=(a, 'SessionStart'), kwargs=dict(source='resume')); T.start(); port(20); time.sleep(1.5); w = Page(); T.join(); ok('服务重启后等原来的窗口连回来，不另开', w.sees(a) and not until(lambda: len(urls()) > 3, 9), (w.got, urls()))
    down(); w.close(); say(a, 'SessionStart', source='resume'); ok('窗口随电脑重启没了的，等不到就重新开', until(lambda: len(urls()) == 4, 25), urls()); w = Page()
    import window; t = window.born(); q = subprocess.run([PY, '-c', f'import sys; sys.path.insert(0, {H!r}); import window; print(window.born())'], env=env, capture_output=True).stdout.decode().strip(); ok('认得出客户端是什么时候启动的，子进程里结果相同', 0 < t < time.time() and abs(float(q or 0) - t) < 1, (t, q))
    cod = os.path.join('..', 'codex', 'hook.py'); say(b, 'SessionStart', script=cod, source='startup'); ok('Codex 中打开会话同样切换', w.sees(b), w.got); say(a, script=cod, prompt='好'); ok('Codex 中发消息同样切换', w.sees(a), w.got); w.close(); shut(); k = len(urls()); cmd = lambda x: say(b, 'PreToolUse', script=cod, tool_name='Bash', tool_input=dict(command=f'python "{H}/pdd.py" board{x}')); cmd(''); time.sleep(4); m = len(urls()); cmd(' --show'); ok('Codex 沙箱里执行 board，由钩子代为打开窗口', m == k and until(lambda: len(urls()) == k + 1), (k, m, urls()))
    e = {k: v for k, v in env.items() if k != 'PDD_WINDOW'}; p = subprocess.run([PY, '-c', f'import sys; sys.path.insert(0, {H!r}); import window; print(window.able(), window.pop(1))'], env=e, capture_output=True); ok('隔离环境里绝不真的弹窗', p.stdout.decode().split() == ['False', 'False'], (p.stdout, p.stderr))

def page():
    try: from playwright.sync_api import sync_playwright
    except ImportError: print('没装 playwright，页面组没有跑'); return
    a, b = make(os.path.join('页面组', '甲'), os.path.join('页面组', '乙')); p = port(); k = board.key; front(a)
    with sync_playwright() as pw:
        br = pw.chromium.launch(channel='msedge'); X = br.new_context(viewport=dict(width=1280, height=860)); g = X.new_page(); err = []; g.on('pageerror', lambda e: err.append(str(e))); at = lambda r: until(lambda: (g.wait_for_timeout(50), g.url.split('?')[0].endswith(f'/p/{k(r)}/'))[1], 8)
        g.goto(f'http://localhost:{p}/?w=1'); ok('窗口打开后直接显示当前项目', at(a), g.url); front(b); ok('收到通知后切到另一个项目', at(b), g.url); f = g.locator('#follow'); ok('窗口里有“跟随会话”开关，默认开启', f.is_visible() and '跟随会话' in f.inner_text() and f.get_attribute('aria-pressed') == 'true', f.count() and f.get_attribute('aria-pressed'))
        f.click(); front(a); g.wait_for_timeout(1500); ok('关掉跟随后停在当前项目', at(b) and f.get_attribute('aria-pressed') == 'false', g.url); g.reload(); g.wait_for_timeout(600); front(a); g.wait_for_timeout(1200); ok('刷新后仍记得没有跟随', at(b) and g.locator('#follow').get_attribute('aria-pressed') == 'false', g.url); g.locator('#follow').click(); ok('重新开启跟随，马上切到最近对话的项目', at(a), g.url)
        g.locator('#home').click(); until(lambda: (g.wait_for_timeout(50), g.locator('#all a').count())[1] == 2); ok('全部项目页也有开关，手动翻看时不会马上被切走', g.locator('#follow').is_visible() and g.url.split('?')[0].endswith(f':{p}/'), g.url); front(b); ok('在全部项目页也会切过去', at(b), g.url); g.locator('#home').click(); g.locator('#all a').first.click(); g.wait_for_timeout(800); front(a); ok('从列表点进去之后仍会跟随', at(a), g.url)
        c = g.locator('.card').first; c.wait_for(); q = c.bounding_box(); g.mouse.move(q['x'] + 30, q['y'] + 10); g.mouse.down(); g.mouse.move(q['x'] + 90, q['y'] + 60, steps=5); front(b); g.wait_for_timeout(1200); h = at(a); g.mouse.up(); ok('正在拖动卡片时不切走，松手后再切', h and at(b), g.url)
        for wd in (1280, 760, 420): g.set_viewport_size(dict(width=wd, height=700)); g.wait_for_timeout(250); ok(f'宽 {wd} 时顶栏不溢出', g.evaluate("(()=>{const h=document.querySelector('header');return h.scrollWidth<=h.clientWidth+1&&[...h.querySelectorAll('button')].filter(b=>b.offsetParent).every(b=>b.getBoundingClientRect().right<=innerWidth+1)})()"), wd)
        o = X.browser.new_context().new_page(); o.goto(f'http://localhost:{p}/p/{k(b)}/'); o.wait_for_timeout(700); front(a); o.wait_for_timeout(1500); ok('会话旁的面板和普通标签页不受影响，也没有开关', o.url.endswith(f'/p/{k(b)}/') and not o.locator('#follow').is_visible(), o.url); ok('页面没有报错', not err, err); br.close()

try:
    want = sys.argv[1] if len(sys.argv) > 1 else ''
    if want in ('', '钩子'): hooks()
    if want in ('', '页面'):
        page()
finally: down(); time.sleep(.5); pdd.wipe(base)
print(f'{n} 项，没过 {len(bad)} 项' + ('：' + '、'.join(bad) if bad else '')); sys.exit(1 if bad else 0)
