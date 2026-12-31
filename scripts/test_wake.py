# -*- coding: utf-8 -*-
"""看板断开后自己恢复的自测：python test_wake.py。客户端重启、闲置太久，服务都会没了；改了 live.py 的 wake、board.py 的 serve 和 start 之后跑一遍，约半分钟。"""
import os; os.environ.setdefault('PDD_LANG', 'zh')                              # 查中文的表现，装的是英文版也一样
import json, os, subprocess, sys, tempfile, time, urllib.request
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; bad = []; n = 0; base = tempfile.mkdtemp(prefix='pdd wake '); os.environ['PDD_HOME'] = os.path.join(base, '登记'); env = dict(os.environ, PYTHONIOENCODING='utf-8'); import board, live, pdd   # 先换登记目录再导入，碰不到用户真的看板
null = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); L = []
def ok(name, cond, info=''):
    global n; n += 1
    if not cond: bad.append(name); print('没过', name, '|', str(info)[-420:])
def go(*a, cwd): p = subprocess.run([PY, os.path.join(H, 'pdd.py'), *a], cwd=cwd, env=env, capture_output=True); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
def say(cwd, ev='UserPromptSubmit', at='cli', **k): p = subprocess.run([PY, os.path.join(H, 'live.py')], input=json.dumps(dict(session_id='s1', hook_event_name=ev, cwd=cwd, **k)).encode(), env=dict(env, CLAUDE_CODE_ENTRYPOINT=at), capture_output=True); return p.returncode, p.stdout + p.stderr
def told(cwd, source, at='claude-desktop'):
    q = say(cwd, 'SessionStart', at, source=source)
    try: d = json.loads(q[1])['hookSpecificOutput']; return d['additionalContext'] if q[0] == 0 and d['hookEventName'] == 'SessionStart' else str(q)
    except (ValueError, KeyError, TypeError): return '' if q == (0, b'') else str(q)
def up(sec=15):
    end = time.time() + sec
    while time.time() < end:
        p, v = board.alive(1)
        if v == board.version(): return p
        time.sleep(.15)
    return None
def down():
    p = board.read('board.json').get('port'); end = time.time() + 10
    if up(.1): board.ask(p, '/quit', b'{}')
    while time.time() < end:
        f = live.hold()
        if f: f.close(); return not board.held(p)
        time.sleep(.1)
    return False
try:
    a, b = os.path.join(base, '风扇 R&D (试)'), os.path.join(base, '没开过看板'); [os.makedirs(x) for x in (a, b)]; [go('init', '--what', '试', cwd=x) for x in (a, b)]
    go('part', 'add', '外观', cwd=a); r, s = go('board', cwd=a); p0 = up(); ok('先开起来', p0 and str(p0) in s, s); ok('隔离环境不占用户看板的端口', p0 not in range(38417, 38447), p0); ok('停得下来', down())
    r, s = go('status', cwd=a); ok('服务没了，下一条命令把它开回来，网址不变', r == 0 and up() == p0, s); ok('命令本身的输出不变', '目标' in s and 'Traceback' not in s, s)
    down(); say(a); ok('服务没了，用户一说话也开回来', up() == p0)
    down(); sub = os.path.join(a, '规则'); os.makedirs(sub); q = say(sub, 'SessionStart', source='resume'); ok('打开会话就开回来，在子文件夹里开的也算', up() == p0); ok('命令行里没有面板，不提醒', q == (0, b''), q); f = os.path.join(a, 'pdd', '.out', 'live.jsonl'); ok('打开会话不算 AI 的动静', not os.path.isfile(f) or 'SessionStart' not in open(f, encoding='utf-8').read())
    down(); r, s = go('part', 'drop', '没有这一块', cwd=a); ok('命令出错也不妨碍开回来，出错照样报', r != 0 and up() == p0, (r, s))
    u = f'http://localhost:{p0}/p/{board.key(a)}/'; s = told(a, 'resume'); ok('继续会话时提醒 AI 把看板显示出来，两步都写明工具', u in s and s.index('preview_start') < s.index(u) < s.index('show_pane'), s); down(); s = told(a, 'resume'); ok('看板停着时，等它答得上才提醒', u in s and up(.1) == p0, s); ok('同时提醒重新调用技能', 'Skill' in s and 'keyline' in s, s); s = told(sub, 'startup'); ok('新会话只提醒打开看板', u in s and 'Skill' not in s, s); ok('没开过看板的项目不提醒', told(b, 'resume') == '', told(b, 'resume'))
    up_ = os.path.join(base, '上一级'); c = os.path.join(up_, '项目一'); os.makedirs(c); go('init', '--what', '试', cwd=c); go('board', cwd=c); s = told(up_, 'resume'); ok('在上一级文件夹打开的会话也认得出项目', board.key(c) in s, s); down(); say(up_, 'SessionStart', source='resume'); ok('这种会话同样把看板开好', up() == p0)
    d2 = os.path.join(up_, '项目二'); os.makedirs(d2); go('init', '--what', '试', cwd=d2); go('board', cwd=d2); ok('下面有几个项目时说不准是哪个，不提醒', told(up_, 'resume') == '', told(up_, 'resume')); ok('隔着几层的不算', told(base, 'resume') == '' or board.key(c) not in told(base, 'resume'))
    down(); go('status', cwd=b); say(b); say(b, 'SessionStart', source='startup'); os.makedirs(os.path.join(base, '无关', '里面')); say(os.path.join(base, '无关'), 'SessionStart', source='startup'); ok('没开过看板的项目不会自己开', not up(3))
    L += [subprocess.Popen([PY, os.path.join(H, 'board.py'), 'serve'], env=env, **null) for _ in range(4)]; end = time.time() + 15
    while sum(x.poll() is None for x in L) > 1 and time.time() < end: time.sleep(.2)
    ok('几个会话同时来开，只留一个', sum(x.poll() is None for x in L) == 1 and up(8) == p0, [x.poll() for x in L]); down(); time.sleep(.5); ok('停了就能再开', all(x.poll() is not None for x in L) and (go('status', cwd=a), up())[1] == p0, [x.poll() for x in L])
    down(); import socket, threading; z = socket.socket(); os.name != 'nt' and z.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); z.bind(('127.0.0.1', p0)); z.listen(); threading.Timer(1.5, z.close).start(); L.append(subprocess.Popen([PY, os.path.join(H, 'board.py'), 'serve'], env=env, **null))
    ok('原来的端口一时没空出来就等一等，网址不变', up() == p0, (p0, board.read('board.json')))
    t = time.perf_counter(); [live.wake(a) for _ in range(20)]; t = (time.perf_counter() - t) / 20; ok('服务开着时不耽误命令', t < .02, t); ok('隔一夜或一个周末没人看也还开着', board.IDLE >= 60 * 3600, board.IDLE)
    h3 = os.path.join(base, '登记三'); os.makedirs(h3); json.dump(dict(port=64987, pid=0, ver='旧'), open(os.path.join(h3, 'board.json'), 'w')); was = live.HOME; live.HOME = h3; stuck = live.hold(); live.HOME = was
    r = subprocess.run([PY, '-c', f'import sys; sys.path.insert(0, {H!r}); import board; board.WAIT = 2; board.held = lambda p: False; import threading; threading.Thread(target=board.serve, daemon=True).start(); import time; end = time.time() + 25; exec("while not board.alive()[0] and time.time() < end: time.sleep(.3)"); print(board.alive()[0])'], env=dict(env, PDD_HOME=h3), capture_output=True); s = r.stdout.decode().strip(); ok('有服务占着位置却不应答时，照样开得起来', stuck and s.isdigit(), (s, r.stderr[-300:])); stuck and stuck.close()
    Z = [socket.socket() for _ in range(2)]; [z.bind(('127.0.0.1', 0)) for z in Z]; q = [z.getsockname()[1] for z in Z]; h2 = os.path.join(base, '登记二')
    L.append(subprocess.Popen([PY, '-c', f'import sys; sys.path.insert(0, {H!r}); import board; board.PORTS = {q}; sys.exit(board.serve())'], env=dict(env, PDD_HOME=h2), **null)); end = time.time() + 15; f = os.path.join(h2, 'board.json')
    while not os.path.isfile(f) and L[-1].poll() is None and time.time() < end: time.sleep(.1)
    p = json.load(open(f))['port'] if os.path.isfile(f) else None; ok('常用的端口全被别的程序占着，也开得起来', p and p not in q and 'keyline' in board.ask(p, '/ping'), (p, q, L[-1].poll())); [z.close() for z in Z]
finally:
    [x.kill() for x in L if x.poll() is None]; down(); time.sleep(.6); [(pdd.wipe(base), time.sleep(.2)) for _ in range(20) if os.path.exists(base)]; ok('自测不留垃圾', not os.path.exists(base), base)
import threading                                                               # 杀毒软件和网盘常会短暂占住刚写过的文件，那时替换会被拒绝，要等一等再试，不能丢掉这次记录
import overview, pdd; L_ = os.path.join(tempfile.mkdtemp(prefix='pdd lock '), 'p'); os.makedirs(os.path.join(L_, 'pdd')); d_ = dict(goal=dict(what='x', who='', done='', short=''), unknowns=[], decisions=[], rejections=[], checks=[], queue=[], parts=[dict(id='part1', name='甲', items=[], to=[], at=[0, 0], date='')], marks=[]); pdd.save(L_, d_); overview.refresh(L_, d_, None, 'x')
for name_, do_ in (('pdd/pdd.json', lambda: pdd.save(L_, dict(d_, name='新的'))), ('全貌.html', lambda: overview.refresh(L_, d_, None, '新的'))):
    h_ = open(os.path.join(L_, name_), 'rb'); threading.Timer(.6, h_.close).start()
    try: do_(); e_ = ''
    except OSError as x_: e_ = repr(x_)
    h_.close()
    with open(os.path.join(L_, name_), encoding='utf-8') as g_: ok(f'{name_} 被别的程序短暂占住时，等一等照样写得进去', not e_ and '新的' in g_.read(), e_)
pdd.wipe(os.path.dirname(L_))
print(f'{n} 项，没过 {len(bad)} 项' + ('：' + '、'.join(bad) if bad else '')); sys.exit(1 if bad else 0)
