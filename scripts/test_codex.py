# -*- coding: utf-8 -*-
"""Codex 适配的自测：python test_codex.py [出图|钩子|运行]。前两组不需要 Codex。运行组用真实的 Codex 命令行加本机模拟的模型，不登录、不联网；
从环境变量 PDD_CODEX 或 PATH 找 codex，找不到就跳过。它的沙箱会给临时文件夹加权限记录并逐个传到里面的文件，所以这里另给一个小的临时文件夹，不能用系统那个。"""
import os; os.environ.setdefault('PDD_LANG', 'zh')                              # 查中文的表现，装的是英文版也一样
import http.server, json, os, re, shutil, subprocess, sys, tempfile, threading, time, urllib.request
sys.dont_write_bytecode = True; import pdd
H = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.dirname(H); PY = sys.executable; bad = []; n = 0; base = os.path.join(tempfile.gettempdir(), f'pdd codex {os.getpid()}'); os.makedirs(base); want = sys.argv[1] if len(sys.argv) > 1 else ''; ends = []; links = []
no = urllib.request.build_opener(urllib.request.ProxyHandler({})); X = os.path.join(SKILL, 'codex')
def ok(name, cond, info=''):
    global n; n += 1
    if not cond: bad.append(name); print('没过', name, '|', str(info)[-700:])
def go(root, *a, t=60, **e):
    try: p = subprocess.run([PY, os.path.join(H, 'pdd.py'), *a], cwd=root, env=dict(os.environ, PYTHONIOENCODING='utf-8', **e), capture_output=True, timeout=t); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
    except subprocess.TimeoutExpired: return None, f'超过 {t} 秒'
def git(r, *a): return subprocess.run(['git', '-C', r, *a], capture_output=True).stdout.decode('utf-8', 'replace').strip()
def fresh(name): r = os.path.join(base, name); os.makedirs(r); git(base, 'init', '-q', r); open(os.path.join(r, 'a.py'), 'w').write('a=1\n'); return r
def reg(home, name): 
    try:
        with open(os.path.join(home, name), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return {}
def quit_(home):
    p = reg(home, 'board.json').get('port')
    try: p and no.open(urllib.request.Request(f'http://127.0.0.1:{p}/quit', data=b'{}'), timeout=4).read()
    except OSError: pass
def serve(root, home, **e): ends.append(lambda: quit_(home)); return subprocess.run([PY, os.path.join(H, 'board.py'), 'open', root], env=dict(os.environ, PDD_HOME=home, **e), capture_output=True).returncode == 0
def fake(name):
    """假浏览器：记下启动参数，画一张小图"""
    d = os.path.join(base, name); os.makedirs(d, exist_ok=True); s = os.path.join(d, 'b.py'); open(s, 'w', encoding='utf-8').write(f'''import sys, time, zlib, struct
open({os.path.join(d, 'args.txt')!r}, 'a', encoding='utf-8').write('\\n'.join(sys.argv[1:]) + '\\n=\\n')
c = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
f = next(a.split('=', 1)[1] for a in sys.argv if a.startswith('--screenshot='))
if any('慢' in a or '%E6%85%A2' in a.upper() for a in sys.argv): time.sleep(3)
open(f, 'wb').write(b'\\x89PNG\\r\\n\\x1a\\n' + c(b'IHDR', struct.pack('>IIBBBBB', 4, 4, 8, 2, 0, 0, 0)) + c(b'IDAT', zlib.compress((b'\\0' + b'\\1\\2\\3' * 4) * 4)) + c(b'IEND', b''))
'''); x = os.path.join(d, 'b.cmd' if os.name == 'nt' else 'b.sh'); open(x, 'w', encoding='mbcs' if os.name == 'nt' else 'utf-8').write(f'@"{PY}" "{s}" %*\n' if os.name == 'nt' else f'#!/bin/sh\nexec "{PY}" "{s}" "$@"\n'); os.chmod(x, 0o755); return x, os.path.join(d, 'args.txt')
PLAN = ['plan', '标签生成', '--step', '构件读取=识别每件的尺寸', '--step', '标签排版=每件一张', '--link', '构件读取>标签排版=尺寸', '--risk', '标签排版=条码清晰度，未验证']

def drawing():
    """沙箱里启动不了浏览器，也不一定连得上本机服务：出图请求写成文件放在项目里，由沙箱外的看板服务取走代画"""
    from unittest.mock import patch
    with patch.dict(os.environ, CODEX_THREAD_ID='test', ANTIGRAVITY_APP_DATA_DIR=''):
        hint = pdd.hand('成果.png')
    ok('出图提示要求先展示再提问，等待实际答复', '提问前' in hint and '等待用户答复' in hint and '最后一条消息' not in hint, hint)
    r = fresh('出图 R&D'); home = os.path.join(base, 'h1'); block = os.path.join(base, '不是文件夹'); open(block, 'w').close(); q = dict(PDD_HOME=os.path.join(block, 'h'), CODEX_THREAD_ID='t1'); b, args = fake('浏览器'); ask = os.path.join(r, 'pdd', '.out', 'ask'); open(os.path.join(r, 'p.html'), 'w', encoding='utf-8').write('<p>好')
    go(r, 'init', '--what', '标签', **q); t0 = time.time(); c, t = go(r, 'shot', 'p.html', '无.png', **q); ok('没有看板服务时很快说明，不一直等', c and time.time() - t0 < 15 and 'board' in t, (time.time() - t0, t)); ok('没人取的请求自己收走', not os.path.isdir(ask) or not os.listdir(ask), ask)
    ok('看板可由沙箱外开好', serve(r, home, PDD_BROWSER=b)); c, t = go(r, *PLAN, **q); m = re.search(r'!\[[^\]]*\]\(<?([^>)]+\.png)>?\)', t); ok('沙箱内定计划：看板网址和图都有', c == 0 and '/p/' in t and m and os.path.isfile(m[1]), t); ok('图给出绝对路径的现成写法', m and os.path.isabs(m[1]) and '\\' not in m[1], t)
    c, t = go(r, 'shot', 'p.html', '一 图.png', '--size', '300x200', **q); ok('沙箱内可以截图', c == 0 and os.path.isfile(os.path.join(r, '一 图.png')), t); a = open(args, encoding='utf-8').read() if os.path.isfile(args) else ''; ok('代画的页面不能联网，本机服务除外', a and all('--proxy-server=http://127.0.0.1:9' in x for x in a.split('\n=\n')[-2:-1]), a[-500:])
    c, t = go(r, 'see', 'add', '--title', '页面', '--make', 'pdd shot p.html {out}/页面.png', **q); ok('沙箱内可以登记成果', c == 0 and '两遍一致' in t, t); go(r, 'check', **q); c, t = go(r, 'card', '--text', '标签是否符合要求？未检查：条码', '--picture', '一 图.png', '--part', '标签排版', **q); ok('沙箱内可以出卡', re.search(r'!\[[^\]]*\]\(', t), t)
    def drop(**d): 
        os.makedirs(ask, exist_ok=True); k = os.urandom(4).hex(); f = os.path.join(ask, k + '.json'); open(f + '.tmp', 'w', encoding='utf-8').write(d.pop('raw', None) or json.dumps(d)); os.replace(f + '.tmp', f); g = os.path.join(ask, k + '.txt'); end = time.time() + 10
        while time.time() < end and not os.path.isfile(g): time.sleep(.05)
        s = open(g, encoding='utf-8').read() if os.path.isfile(g) else None; s is not None and os.remove(g); return s
    out = os.path.join(base, '项目外.html'); open(out, 'w').write('<p>x'); k = len(open(args, encoding='utf-8').read()); ok('不替它读项目外的页面和外面的网站', drop(kind='page', page=out) == '' and drop(kind='page', page='https://example.com/') == '' and drop(kind='page', page='file:///C:/Windows/win.ini') == '' and len(open(args, encoding='utf-8').read()) == k); ok('乱写的请求不影响服务', drop(raw='{坏的') == '' and drop(raw='[1]') == '' and drop(kind='page', page='p.html', w='大') == '' and drop(kind='whole'), '')
    ok('用完不留请求', not os.listdir(ask), os.listdir(ask)); k = os.path.join(ask, 'abcdef01'); open(k + '.tmp', 'w', encoding='utf-8').write('原有'); open(k + '.json', 'w', encoding='utf-8').write('{}'); time.sleep(3); ok('回写结果时不覆盖已有的文件', open(k + '.tmp', encoding='utf-8').read() == '原有', open(k + '.tmp', encoding='utf-8').read()); [os.remove(os.path.join(ask, x)) for x in os.listdir(ask)]
    if os.name == 'nt':
        import _winapi; far = os.path.join(base, '换走'); os.makedirs(far); open(os.path.join(r, '慢.html'), 'w', encoding='utf-8').write('<p>好'); k = os.path.join(ask, 'abcdef02'); open(k + '.tmp', 'w', encoding='utf-8').write(json.dumps(dict(kind='page', page='慢.html'))); os.replace(k + '.tmp', k + '.json'); end = time.time() + 10
        while time.time() < end and not os.path.isfile(k + '.busy'): time.sleep(.05)
        os.rename(ask, ask + '_旧'); _winapi.CreateJunction(far, ask); links.append(ask); time.sleep(6); ok('代画期间请求文件夹被换成链接，结果不写到别处', os.listdir(far) == [], os.listdir(far)); os.rmdir(ask); links.remove(ask); shutil.rmtree(ask + '_旧'); os.makedirs(ask)
        away = os.path.join(base, '别处'); os.makedirs(away); os.rmdir(ask); _winapi.CreateJunction(away, ask); links.append(ask); open(os.path.join(away, 'zz.json'), 'w').write(json.dumps(dict(kind='page', page='p.html'))); time.sleep(1.5); ok('请求文件夹被换成链接时不理会', os.listdir(away) == ['zz.json'], os.listdir(away)); os.rmdir(ask); links.remove(ask)

def hook(ev, tool='', args=None, cwd='', home='', sid='s1', broken=False, ps=False, **k):
    """把一次事件交给钩子，返回它的回话；没挂这个事件返回 None。Codex 在 Windows 上用 PowerShell 执行，这里多数用 cmd，启动快"""
    e = dict(hook_event_name=ev, session_id=sid, cwd=cwd, model='m', permission_mode='default', transcript_path=None, turn_id='t', **k)
    if tool: e.update(tool_name=tool, tool_input=args or {}, tool_use_id='u')
    G = json.load(open(os.path.join(X, 'hooks.json'), encoding='utf-8'))['hooks'].get(ev) or []; c = [y for g in G if not tool or re.search(g.get('matcher') or '', tool) for y in g['hooks']]
    if not c: return None
    s = c[0]['commandWindows' if os.name == 'nt' else 'command'].replace('<SKILL_DIR>', SKILL.replace('\\', '/'))
    q = subprocess.run(['powershell', '-NoProfile', '-Command', s] if ps else f'cmd /C "{s}"' if os.name == 'nt' else ['/bin/sh', '-lc', s], cwd=cwd or base, input='{坏的'.encode() if broken else json.dumps(e, ensure_ascii=False).encode(), capture_output=True, env=dict(os.environ, PDD_HOME=home, PDD_BROWSER='none'), timeout=60); hook.code = q.returncode; o = q.stdout.decode('utf-8', 'replace')
    try: return json.loads(o) if o.strip() else {}
    except ValueError: return o + q.stderr.decode('utf-8', 'replace')

def hooks():
    """钩子：换算工具名和事件，该拦的拦，其余放行"""
    home = os.path.join(base, 'h2'); r = fresh('钩子 R&D'); q = dict(PDD_HOME=home, PDD_BROWSER='none'); ends.append(lambda: quit_(home)); k = dict(cwd=r, home=home); L = os.path.join(r, 'pdd', '.out', 'live.jsonl'); ev = lambda: [json.loads(x) for x in open(L, encoding='utf-8')] if os.path.isfile(L) else []; sh = lambda c, **z: hook('PreToolUse', 'Bash', dict(command=c), **dict(k, **z)); no_ = lambda x: (x or {}).get('hookSpecificOutput', {}).get('permissionDecisionReason', '') if isinstance(x, dict) and x.get('hookSpecificOutput', {}).get('permissionDecision') == 'deny' else ''
    s = hook('SessionStart', source='startup', **k); w = (s or {}).get('hookSpecificOutput', {}) if isinstance(s, dict) else {}; ok('打开会话时说明何时加载技能', w.get('hookEventName') == 'SessionStart' and 'keyline' in w.get('additionalContext', '') and 'SKILL.md' in w['additionalContext'] and '看起来只需改一行的也先读取' in w['additionalContext'], s); ok('没有记录的项目只说明，不做别的', not os.path.exists(os.path.join(r, 'pdd')) and not os.path.exists(home))
    pd = 'python "' + os.path.join(H, 'pdd.py').replace('\\', '/') + '" '; ok('第一条命令就把看板开好', sh(pd + "init --what '标签'") == {} and os.path.isfile(os.path.join(r, 'pdd', '.out', 'board.url')) and reg(home, 'board.json').get('port'), reg(home, 'board.json')); go(r, 'init', '--what', '标签', '--who', '车间', '--done', '每件一张', **q); go(r, *PLAN, **q); go(r, 'plan', '--ok', **q)
    A = lambda t, *o, **z: hook('PreToolUse', 'request_user_input_async', dict(questions=[dict(title=t, options=list(o) or ['符合要求', '需要调整'])]), **dict(k, **z)); ok('没读过技能的会话不拦', A('这样对吗？没查条码', sid='别的') == {}); hook('UserPromptSubmit', prompt='好', **dict(k, sid='别的')); hook('Stop', stop_hook_active=False, last_assistant_message='好', **dict(k, sid='别的')); ok('口语提问被退回并说明原因', '口语' in no_(A('这样对吗？没查条码')), A('这样对吗？没查条码')); os.name == 'nt' and ok('经 PowerShell 执行同样有效', '口语' in no_(A('这样对吗？没查条码', ps=True))); ok('一次只问一件', '一次只问一件' in no_(hook('PreToolUse', 'request_user_input_async', dict(questions=[dict(title='甲？'), dict(title='乙？')]), **k)))
    n0 = len(ev()); ok('合格的提问放行', A('采用哪种字体？', '黑体', '宋体') == {} and hook.code == 0); hook('PostToolUse', 'request_user_input_async', dict(questions=[]), tool_response='{"accepted":true}', **k); hook('Stop', stop_hook_active=False, last_assistant_message='已提问', **k); E = [x.get('k') or x['e'] for x in ev()[n0:]]; ok('发出提问不算已答复，结束本轮后仍显示待答复', E == ['问'], E)
    import board; d = board.live(r, pdd.load(r)); ok('看板显示待答复的问题', d['state'] == 'ask' and '字体' in d['q'], d); hook('UserPromptSubmit', prompt='黑体', **k); ok('用户答复后不再显示', board.live(r, pdd.load(r))['state'] != 'ask')
    chat = lambda msg: go(r, 'ask', msg, CODEX_THREAD_ID='s1', **q)
    c, out = chat('这样对吗？没查条码')
    ok('聊天提问仍受交付核对约束，退回时看板不显示问题', c and '口语' in out and board.live(r, pdd.load(r))['state'] != 'ask', out)
    c, out = chat('采用哪种字体？')
    hook('Stop', stop_hook_active=False, last_assistant_message='采用哪种字体？', **k)
    ok('聊天提问显示在看板并保留到下一轮', c == 0 and board.live(r, pdd.load(r))['q'] == '采用哪种字体？', out)
    hook('UserPromptSubmit', prompt='其他事项', **dict(k, sid='s2'))
    ok('其他会话不清除本会话的提问', board.live(r, pdd.load(r))['state'] == 'ask')
    hook('UserPromptSubmit', prompt='宋体', **k)
    ok('同一会话聊天回复后撤下待答提示', board.live(r, pdd.load(r))['state'] != 'ask')
    n0 = len(ev()); hook('PreToolUse', 'apply_patch', dict(command='*** Begin Patch\n*** Update File: a.py\n@@\n-a=1\n+a=2\n*** Add File: 新 文件.py\n+b=1\n*** End Patch'), **k); sh('python a.py'); hook('Stop', stop_hook_active=False, last_assistant_message='好', **k); E = [(x.get('k') or x['e'], x.get('f') or []) for x in ev()[n0:]]; ok('改动、命令和停下都记下', E == [('改', ['a.py']), ('改', ['新 文件.py']), ('跑', ['a.py']), ('停', [])], E)
    n0 = len(ev()); hook('Interrupt', **k); ok('用户中断也算停下', [x['e'] for x in ev()[n0:]] == ['停'], ev()[n0:]); open(os.path.join(r, '查.py'), 'w', encoding='utf-8').write("import sys;sys.exit(0 if 'a=2' in open('a.py').read() else 1)\n"); go(r, 'check', 'add', '--title', '数值正确', '--cmd', 'python 查.py', '--not-checked', '其他', **q)
    ok('检查没通过时不让推送', '先别推送' in no_(sh('git add -A; git commit -m "试"; git push')), sh('git push')); ok('只提交不拦', sh('git add -A; git commit -m "git push 之前"') == {}); ok('没读过技能的会话推送不拦', sh('git push', sid='别的') == {}); ok('请他确认却没写未检查时退回', '未检查' in no_(A('标签是否符合要求？')) or '通过' in no_(A('标签是否符合要求？')), A('标签是否符合要求？'))
    ok('提到技能名就算在用', hook('UserPromptSubmit', prompt='$keyline 做个标签', **dict(k, sid='新的')) == {} and '口语' in no_(A('这样对吗？没查条码', sid='新的'))); ok('出错不影响使用', hook('PreToolUse', 'Bash', broken=True, **k) == {} and hook.code == 0); ok('没用本技能的文件夹里不留东西', hook('PreToolUse', 'Bash', dict(command='dir'), cwd=base, home=os.path.join(base, 'h3')) == {} and not os.path.exists(os.path.join(base, 'pdd')) and not os.path.exists(os.path.join(base, 'h3')))
    quit_(home); time.sleep(1.5); hook('SessionStart', source='resume', **k); end = time.time() + 12
    while time.time() < end and not board.ask(reg(home, 'board.json').get('port') or 1, '/ping', t=1): time.sleep(.2)
    ok('打开会话时把看板开回来', 'keyline' in board.ask(reg(home, 'board.json').get('port') or 1, '/ping')); T = []
    for _ in range(6): t0 = time.time(); subprocess.run([PY, '-c', 'pass']); t1 = time.time(); sh('dir'); T.append((time.time() - t1) / (t1 - t0))
    T.sort(); ok('钩子耗时接近空起一个 Python', T[2] < 2.6, T); s = open(os.path.join(SKILL, 'references', 'Codex.md'), encoding='utf-8').read(); m = re.search(r'```json\n(.*?)```', s, re.S); ok('说明里的钩子与文件一致', not m or json.loads(m[1]) == json.load(open(os.path.join(X, 'hooks.json'), encoding='utf-8')))

class Mock:
    """按剧本扮演模型。play：用户的话 → 一步步的动作；动作是要说的话，或 (工具名, 参数)"""
    def __init__(self, play):
        me = self; self.play = play; self.seen = []
        class G(http.server.BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'
            def log_message(self, *a): pass
            def out(self, b, kind='application/json'): self.send_response(200); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
            def do_GET(self): self.out(b'{"object":"list","data":[],"models":[]}')
            def do_POST(self):
                b = self.rfile.read(int(self.headers.get('Content-Length') or 0))
                if not self.path.rstrip('/').endswith('/responses'): return self.out(b'{}')
                q = json.loads(b); me.seen.append(q); L = me.step(q); r = f'resp_{len(me.seen)}'; ev = lambda d: f'event: {d["type"]}\ndata: {json.dumps(d, ensure_ascii=False)}\n\n'
                self.out((ev({'type': 'response.created', 'response': {'id': r}}) + ''.join(ev({'type': 'response.output_item.done', 'output_index': i, 'item': x}) for i, x in enumerate(L)) + ev({'type': 'response.completed', 'response': {'id': r, 'usage': {'input_tokens': 10, 'input_tokens_details': None, 'output_tokens': 5, 'output_tokens_details': None, 'total_tokens': 15}}})).encode(), 'text/event-stream')
        http.server.ThreadingHTTPServer.daemon_threads = True; self.srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), G); self.port = self.srv.server_port; threading.Thread(target=self.srv.serve_forever, daemon=True).start()
    def step(self, q):
        """数一数最后一句认得的用户的话之后，模型已经动过几次，就轮到第几步"""
        I = q.get('input') or []; k = len(self.seen); say = lambda t: [{'type': 'message', 'id': f'msg_{k}', 'role': 'assistant', 'content': [{'type': 'output_text', 'text': t}]}]; at = key = None
        for i, x in enumerate(I):
            t = ''.join(z.get('text', '') for z in x.get('content') or [] if isinstance(z, dict)) if x.get('role') == 'user' else ''; m = next((p for p in self.play if p in t), None); at, key = (i, m) if m else (at, key)
        P = self.play.get(key) or []; done = sum(x.get('type') in ('function_call', 'custom_tool_call') or x.get('role') == 'assistant' for x in I[(at or 0) + 1:]); a = P[done] if done < len(P) else '完成。'
        if isinstance(a, str): return say(a)
        return [{'type': 'custom_tool_call', 'id': f'ctc_{k}', 'call_id': f'call_{k}', 'name': 'exec', 'input': a[1]}] if a[0] == 'exec' else [{'type': 'function_call', 'id': f'fc_{k}', 'call_id': f'call_{k}', 'namespace': 'functions', 'name': a[0], 'arguments': json.dumps(a[1], ensure_ascii=False)}]
    def replies(self):
        """工具的回话，按先后"""
        s = lambda v: v if isinstance(v, str) else '\n'.join(z.get('text', '') for z in v or [] if isinstance(z, dict)); return [s(x.get('output')) for x in (self.seen[-1]['input'] if self.seen else []) if str(x.get('type')).endswith('_output')]

def running(box):
    """真实的 Codex 走一遍：先定计划，提问后结束本轮；答复后写检查、改到通过、出卡，未确认前推送被拦"""
    exe = os.environ.get('PDD_CODEX') or shutil.which('codex')
    if not exe: print('没有安装 Codex，跳过'); return
    P = '"' + os.path.join(H, 'pdd.py').replace('\\', '/') + '" '; pd = 'python ' + P; home = os.path.join(base, 'cx_' + box); tmp = os.path.join(base, 'tmp_' + box); regs = os.path.join(base, 'reg_' + box); r = fresh('标签 R&D ' + box); [os.makedirs(x) for x in (home, tmp)]; ends.append(lambda: quit_(regs)); open(os.path.join(r, 'p.html'), 'w', encoding='utf-8').write('<body style="margin:0;background:#0a0">标签'); open(os.path.join(r, '查.py'), 'w', encoding='utf-8').write("import sys;sys.exit(0 if 'a=2' in open('a.py').read() else 1)\n")
    sh = lambda c, **k: ('exec', '// @exec: {"yield_time_ms": 150000}\nlet r = await tools.exec_command(' + json.dumps(dict(cmd=c, yield_time_ms=30000, **k), ensure_ascii=False) + '); let o = r.output; while (r.session_id) { r = await tools.write_stdin({session_id: r.session_id, yield_time_ms: 20000}); o += r.output } text(o + "\\n[" + r.exit_code + "]");'); ask = lambda t, *o: ('request_user_input_async', dict(questions=[dict(title=t, options=list(o))])); fix = '*** Begin Patch\n*** Update File: a.py\n@@\n-a=1\n+a=2\n*** End Patch'
    m = Mock({'制作木箱标签': [sh('Get-Content -Encoding utf8 "' + os.path.join(SKILL, 'SKILL.md') + '"' if os.name == 'nt' else f'cat "{SKILL}/SKILL.md"'), sh(pd + "init --what '标签' --who '车间' --done '每件一张'; " + pd + "plan '标签生成' --step '构件读取=识别每件的尺寸' --step '标签排版=每件一张' --link '构件读取>标签排版=尺寸' --risk '标签排版=条码清晰度，未验证'"), ask('这样对吗？没查条码', '对', '不对'), ask('板块划分与实施顺序是否合适？风险最高：条码清晰度，未验证', '合适：按此实施', '需要调整：说明何处不妥'), '计划已放上看板，请选择。'],
              '合适：按此实施': [sh(pd + 'plan --ok; ' + pd + "check add --title '数值正确' --cmd 'python 查.py' --not-checked '超过八件' --part '标签排版'"), ('exec', 'await tools.apply_patch(' + json.dumps(fix) + '); text("ok")'), sh(pd + 'check; ' + pd + "see add --title '木箱标签' --make 'pdd shot p.html {out}/标签.png --size 300x200' --part '标签排版'"), sh(pd + 'check'), sh('git push origin main'), sh(pd + "confirm chk2 --note '用户已认可'"), sh(pd + 'status')]})
    open(os.path.join(home, 'config.toml'), 'w', encoding='utf-8').write(f'model = "gpt-6.3-astra"\nmodel_provider = "mock"\ncheck_for_update_on_startup = false\nsandbox_mode = "workspace-write"\n[analytics]\nenabled = false\n[features]\nplugins = false\n[model_providers.mock]\nname = "mock"\nbase_url = "http://127.0.0.1:{m.port}/v1"\nwire_api = "responses"\n[windows]\nsandbox = "{box}"\n')
    G = json.load(open(os.path.join(X, 'hooks.json'), encoding='utf-8')); at = lambda c: c.replace('<SKILL_DIR>', SKILL.replace('\\', '/'))
    for y in [y for L in G['hooks'].values() for g in L for y in g['hooks']]: y.update(command=at(y['command']), commandWindows=at(y['commandWindows']))
    json.dump(G, open(os.path.join(home, 'hooks.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'ANTHROPIC', 'CODEX', 'OPENAI'))}; env.update(CODEX_HOME=home, TEMP=tmp, TMP=tmp, PDD_HOME=regs, PYTHONIOENCODING='utf-8', NO_PROXY='127.0.0.1,localhost')
    def turn(say, *a):
        f = os.path.join(base, f'输出_{box}.txt')                             # 不用管道：它留在后台的子进程会占着管道，测试就一直等下去
        with open(f, 'wb') as o: subprocess.run([exe, 'exec', *a[:1], '--json', '--skip-git-repo-check', '--dangerously-bypass-hook-trust', *(['-C', r] if not a else []), *a[1:], say], cwd=r, env=env, stdout=o, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=170)
        with open(f, encoding='utf-8', errors='replace') as o: return o.read()
    ev = lambda: [json.loads(x) for x in open(os.path.join(r, 'pdd', '.out', 'live.jsonl'), encoding='utf-8')] if os.path.isfile(os.path.join(r, 'pdd', '.out', 'live.jsonl')) else []; g = lambda i: (W + [''] * 9)[i]; T = lambda s: f'{box}：{s}'
    o = turn('制作木箱标签'); W = m.replies(); a = json.dumps(m.seen[0], ensure_ascii=False) if m.seen else o; ok(T('会话开头就说明何时加载技能'), '先读取 keyline 技能' in a, o[-600:]); ok(T('沙箱内读得到技能'), 'Keyline' in g(0), g(0)[:300]); ok(T('沙箱内建立记录并定计划'), os.path.isfile(os.path.join(r, 'pdd', 'pdd.json')) and len(pdd.load(r)['parts']) == 2, g(1)); u = re.search(r'http://localhost:\d+/p/[0-9a-f]{6}/', g(1)); ok(T('看板已由钩子开好'), u, g(1)); f = re.search(r'!\[[^\]]*\]\(<([^>]+)>\)', g(1)); ok(T('计划图已画好并给出写法'), f and os.path.isfile(f[1]), g(1)[-500:])
    ok(T('口语提问被退回'), '先别交给用户' in g(2) and '口语' in g(2), g(2)); ok(T('合格的提问发得出去'), 'accepted' in g(3), g(3)); import board; d = board.live(r, pdd.load(r)); ok(T('结束本轮后看板显示待答复'), d['state'] == 'ask' and '板块划分' in d['q'], d)
    o = turn('合适：按此实施', 'resume', '--last'); W = m.replies()[4:]; ok(T('答复后继续：计划已批准，检查先不通过'), pdd.load(r)['plan']['ok'] and '不通过' in g(0), g(0)); ok(T('改后检查通过，沙箱内登记成果并截图'), open(os.path.join(r, 'a.py')).read().strip() == 'a=2' and '两遍一致' in g(2), g(2)); ok(T('未确认前拦下推送'), '先别推送' in g(4), g(4)); ok(T('没有给用户看过的，沙箱内也不能自行确认'), '没有就它提过问' in g(5), g(5)); ok(T('普通命令照常执行'), '[0]' in g(6), g(6)); E = [x.get('k') or x['e'] for x in ev()]; ok(T('动静记全：提问、答复、改动、停下'), '问' in E and '说话' in E and '改' in E and E[-1] == '停', E)

try:
    if want in ('', '出图'): drawing()
    if want in ('', '钩子'): hooks()
    if want in ('', '运行'): [running(x) for x in (os.environ.get('PDD_CODEX_BOX') or 'unelevated').split(',')]
finally:
    for f in ends[::-1]: f()
for _ in range(20):
    if any(os.path.lexists(x) for x in links): print('链接没拆掉，不删临时文件夹：', links); break
    pdd.wipe(base)
    if not os.path.exists(base): break
    time.sleep(.3)
print(f'{n} 项，没过 {len(bad)} 项' + ('：' + '、'.join(bad) if bad else '')); sys.exit(1 if bad else 0)
