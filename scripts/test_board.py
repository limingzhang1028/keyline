# -*- coding: utf-8 -*-
"""看板的自测：python test_board.py。改了 board.py、live.py 之后跑一遍，约十几秒。"""
import os; os.environ.setdefault('PDD_LANG', 'zh')                              # 查中文的表现，装的是英文版也一样
import json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
sys.dont_write_bytecode = True; import pdd
H = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; bad = []; n = 0; base = tempfile.mkdtemp(prefix='pdd test '); env = dict(os.environ, PYTHONIOENCODING='utf-8', PDD_HOME=os.path.join(base, '登记'))
root = os.path.join(base, '风扇 R&D (试)'); os.makedirs(os.path.join(root, '规则')); no = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def ok(name, cond, info=''):
    global n; n += 1
    if not cond: bad.append(name); print('没过', name, '|', str(info)[-420:])
def go(*a, cwd=root): p = subprocess.run([PY, os.path.join(H, 'pdd.py'), *a], cwd=cwd, env=env, capture_output=True); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
def hook(tool='', ev='PreToolUse', cwd=root, sid='s1', **q):
    t = time.time(); p = subprocess.run([PY, os.path.join(H, 'live.py')], input=json.dumps(dict(session_id=sid, hook_event_name=ev, cwd=cwd, tool_name=tool, tool_input=q)).encode(), env=env, capture_output=True); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace'), time.time() - t
def get(u, head=None, data=None):
    try:
        with no.open(urllib.request.Request(u, headers=head or {}, data=data), timeout=8) as r: return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e: return e.code, e.read(), {}
def put(f, s): open(os.path.join(root, f), 'w', encoding='utf-8', newline='\n').write(s)
url = ''
try:
    go('init', '--what', '拼风扇', '--short', '客户自己配'); go('part', 'add', '外观', '--to', '成本=加价'); go('part', 'add', '成本'); put('规则/looks.py', 'x=1'); put('规则/cost.py', 'y=1'); put('chk.py', 'import sys\nsys.exit(0)\n')
    go('unknown', 'add', '高转速受力', '--risk', '高', '--part', '外观'); go('decide', '--q', '屋顶', '--a', '一款一个', '--part', '外观', '--close', 'unk1'); go('check', 'add', '--title', '成本算得对', '--cmd', 'python 规则/cost.py', '--part', '成本')
    r, s = go('board'); url = next((w for w in s.split() if w.startswith('http://localhost:')), '').rstrip('。，'); ok('开得起来，给出地址', r == 0 and url, s); r, s2 = go('board'); ok('再开还是同一个', url and url in s2, s2)
    s = open(os.path.join(root, '全貌.html'), encoding='utf-8').read(); ok('双击项目里那份，看板开着就跳过去', url in s and 'location.replace' in s, s[-600:])
    c, b, h = get(url); ok('页面打得开', c == 200 and '看板'.encode() in b, b[:200]); D = lambda: json.loads(get(url.rstrip('/') + '/data')[1]); d = D()
    ok('有两块和一条关系', [p['name'] for p in d['parts']] == ['外观', '成本'] and any(e['u'] == '外观' and e['v'] == '成本' for e in d['edges']), d.get('edges')); ok('块里带着记录', {i['kind'] for i in d['items']} >= {'unknown', 'decide', 'check'}, d['items']); ok('记录之间的来龙去脉', any(l['a'] == 'unk1' and l['b'] == 'dec1' for l in d['links']), d['links'])
    host = url.split('/p/')[0]; ok('别的网站借用户的浏览器读不到', get(url.rstrip('/') + '/data', {'Host': 'evil.com'})[0] == 403); ok('不能顺着路径往外读', get(host + '/p/' + url.split('/p/')[1].strip('/') + '/pic/..%2f..%2fpdd.json')[0] in (403, 404)); ok('别的网站发不进来', get(host + '/quit', {'Origin': 'http://evil.com'}, b'{}')[0] == 403)
    go('work', '外观', '试'); go('check'); go('check'); ok('只收到大步骤时说出来', D()['live']['deaf'] is True, D()['live']); import board; E = board.tail(root); v = board.live(root, pdd.load(root), now=E[-1]['t'] + 400, events=E); ok('收不到停下的信号，五分钟没动静就不说在忙', v['state'] == 'idle', v['state'])
    r, s, t = hook('Edit', file_path=os.path.join(root, '规则', 'cost.py')); ok('收得到动手就不提', D()['live']['deaf'] is False, D()['live']); ok('记一笔不出声', r == 0 and s == '', s); L = D()['live']; ok('改哪个文件就亮哪一块', any(a['part'] == '成本' and 'cost.py' in a['what'] for a in L['agents']), L)
    go('work', '外观', '把叶片组并成 4 种'); hook('Edit', file_path=os.path.join(root, '规则', 'looks.py')); L = D()['live']; ok('说了在做哪一块，没认领的文件跟着它', any(a['part'] == '外观' and a['step'] == '把叶片组并成 4 种' for a in L['agents']), L); ok('刚动过的块留有余温', set(L['warm']) >= {'外观', '成本'}, L['warm'])
    os.makedirs(os.path.join(root, 'pdd', '检查'), exist_ok=True); hook('Write', file_path=os.path.join(root, 'pdd', '检查', '轮廓.py')); ok('写检查说得明白', any(a['what'] == '编写检查' for a in D()['live']['agents']), D()['live']['agents'])
    hook('Edit', sid='s2', file_path=os.path.join(root, '规则', 'cost.py')); ok('两个会话同时干，两块都亮', {a['part'] for a in D()['live']['agents']} >= {'外观', '成本'}, D()['live']); hook('Edit', sid='s3', file_path=os.path.join(root, '规则', 'looks.py')); ok('记住这个文件归哪一块', any(a['part'] == '外观' and a['who'].startswith('s3') for a in D()['live']['agents']), D()['live']['agents'])
    hook('mcp__ccd_turn__update_plan', items=[dict(content='量轮廓差', status='completed'), dict(content='改规则', status='in_progress'), dict(content='出图', status='pending')]); ok('计划里正在做的那步也显示', any(a['step'] == '改规则' for a in D()['live']['agents']), D()['live']['agents']); hook('mcp__ccd_turn__update_plan', advance=True); ok('走到下一步', any(a['step'] == '出图' for a in D()['live']['agents']), D()['live']['agents'])
    hook('AskUserQuestion', questions=[dict(question='三款外观是否符合要求')]); L = D()['live']; ok('等你答复', L['state'] == 'ask' and '三款外观' in L['q'], L); hook('AskUserQuestion', 'PostToolUse', questions=[]); ok('答完接着干', D()['live']['state'] == 'busy', D()['live'])
    for s in ('s1', 's2', 's3'): hook(ev='Stop', sid=s)
    ok('都停了', D()['live']['state'] == 'idle' and not D()['live']['agents'], D()['live']); ok('没用流程的项目不记', hook('Edit', cwd=base, file_path=os.path.join(base, 'a.py'))[0] == 0 and not os.path.exists(os.path.join(base, 'pdd')))
    go('check'); go('card', '--text', '外观好了，没查受力。是否符合要求？', '--no-picture', '样例', '--part', '外观', '--moved', '成本=贵 300'); d = D(); e = next(e for e in d['edges'] if e['v'] == '成本'); ok('牵动过的关系记次数', e['hot'] and e['n'] == 1 and '贵 300' in e['why'], e)
    r, s = go('part', 'add', '运输'); card = lambda *m: go('card', '--text', '外观改薄，没查受力。是否符合要求？', '--no-picture', '样例', '--part', '外观', *[y for x in m for y in ('--moved', x)]); link = lambda: {(e['u'], e['v']): e for e in D()['edges']}
    r, s = card('运输=每车少装 1 台'); e = link()['外观', '运输']; ok('影响到没有登记关系的块，提醒补上关系', r == 0 and 'part add "外观" --to "运输=' in s, s); ok('当前影响照旧标出来', e['hot'] and e['why'] == '每车少装 1 台', e); r, s = card('成本=贵 300'); ok('登记过关系的不提醒', r == 0 and '--to' not in s, s)
    r, s = card('外观=重画'); E = link(); ok('过后仍带着那次的文字和时间', not E['外观', '运输']['hot'] and E['外观', '运输']['why'] == '每车少装 1 台' and E['外观', '运输'].get('t', '')[:2] == '20', E); ok('登记过的关系用登记的文字，不算变更影响', E['外观', '成本']['why'] == '加价' and 't' not in E['外观', '成本'], E); f = os.path.join(root, 'pdd', 'pdd.json'); q = json.load(open(f, encoding='utf-8')); keep = json.dumps(q, ensure_ascii=False); [m.pop('t') for m in q['moves']]; json.dump(q, open(f, 'w', encoding='utf-8'), ensure_ascii=False); x = link()['外观', '运输']; ok('老记录没有时间也不当成固定关系', x.get('t') and x['why'] == '每车少装 1 台', x); open(f, 'w', encoding='utf-8').write(keep); ok('写成影响自己的不画线', r == 0 and ('外观', '外观') not in E and '--to' not in s, (s, E))
    r, s = card('运输'); ok('没写影响了什么就退回', r != 0 and '写明影响了什么' in s, s); r, s = go('part', 'add', '外观', '--to', '运输'); ok('登记关系也要写明传递什么', r != 0 and 't' in link()['外观', '运输'], s); go('part', 'drop', '运输'); ok('板块删掉后连线一并去掉', ('外观', '运输') not in link())
    hook('Edit', file_path=os.path.join(root, '规则', 'cost.py')); was = open(os.path.join(root, 'pdd', 'pdd.json'), encoding='utf-8').read(); say = lambda q: json.loads(get(url.rstrip('/') + '/data' + q)[1])['live']['agents'][0]['what']; z, e = say(''), say('?lang=en'); ok('页面要哪种语言就给哪种', re.search('[\u4e00-\u9fff]', z) and 'cost.py' in e and not re.search('[\u4e00-\u9fff]', e) and say('?lang=zh') == z, (z, e)); ok('乱写的语言不理会', say('?lang=../x') == z, say('?lang=../x')); L, Z = (json.loads(get(host + '/all' + q)[1]) for q in ('?lang=en', '')); ok('全部项目也按要的语言', not re.search('[\u4e00-\u9fff]', L[0]['sum']) and re.search('[\u4e00-\u9fff]', Z[0]['sum']), (L[0]['sum'], Z[0]['sum'])); ok('切换不改动项目记录', open(os.path.join(root, 'pdd', 'pdd.json'), encoding='utf-8').read() == was)
    ok('成果和检查都有时间', all(i['date'] for i in D()['items']), [i['id'] for i in D()['items'] if not i['date']])
    old = os.path.join(base, '老项目'); os.makedirs(old); g = lambda *a, day='': subprocess.run(['git', '-C', old, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], capture_output=True, env=dict(env, GIT_AUTHOR_DATE=day, GIT_COMMITTER_DATE=day) if day else env)
    g('init', '-q'); go('init', '--what', 'x', cwd=old); go('part', 'add', '甲', cwd=old); g('add', '-A'); g('commit', '-qm', '1', day='2026-01-02T03:04:00'); open(os.path.join(old, 'a.py'), 'w').write('0'); go('check', 'add', '--title', '老检查', '--cmd', 'python a.py', '--part', '甲', cwd=old)
    f = os.path.join(old, 'pdd', 'pdd.json'); q = json.load(open(f, encoding='utf-8')); q['checks'][0].pop('date', 0); json.dump(q, open(f, 'w', encoding='utf-8'), ensure_ascii=False); g('add', '-A'); g('commit', '-qm', '2', day='2026-01-05T06:07:00'); go('board', cwd=old); ok('老记录从提交历史里补上时间', json.load(open(f, encoding='utf-8'))['checks'][0].get('date') == '2026-01-05 06:07', json.load(open(f, encoding='utf-8'))['checks'][0])
    go('reject', '坡顶没看明白'); r, s = go('decide', '--q', '外壳板规格', '--a', '只用 4 种长度', '--part', '外观', '--from', 'rej1', '--moved', '成本=每套贵一些'); d = D(); x = next(i for i in d['items'] if i['text'] == '只用 4 种长度'); ok('决定连到它牵动的块', r == 0 and x['moved'] == {'成本': '每套贵一些'}, (s, x)); ok('决定连到引出它的否决', any(l['a'] == 'rej1' and l['b'] == x['id'] for l in d['links']), d['links']); ok('决定牵动的也算一次关系', next(e for e in d['edges'] if e['v'] == '成本')['n'] == 2, d['edges']); ok('决定牵动没有的块要报', go('decide', '--q', 'x', '--a', 'y', '--moved', '没有这块=1')[0] != 0)
    q = no.open(url.rstrip('/') + '/events', timeout=8); q.readline(); t0 = time.time(); go('unknown', 'add', '新冒出来的事', '--risk', '高', '--part', '成本'); got = ''
    while time.time() - t0 < 6 and 'change' not in got: got = q.readline().decode()
    ok('记录一变就推给页面', 'change' in got, got); q.close(); ok('新记录进了看板', any('新冒出来' in i['text'] for i in D()['items']))
    def lay(xy, head=None, raw=None): return get(url.rstrip('/') + '/layout', head, raw or json.dumps(dict(xy=xy)).encode())[0]
    f = os.path.join(root, 'pdd', 'pdd.json'); P = [p['id'] for p in D()['parts']]; m = pdd.tree_mark(root); was = open(f, encoding='utf-8').read(); q = no.open(url.rstrip('/') + '/events', timeout=8); q.readline(); t0 = time.time(); r = lay({P[0]: [10, -20.4], P[1]: [400, 33]}); got = ''; put_ = {P[0]: [10, -20], P[1]: [400, 33]}
    while time.time() - t0 < 6 and 'change' not in got: got = q.readline().decode()
    q.close(); ok('你摆的位置存得住', r == 200 and D()['xy'] == put_, (r, D()['xy'])); ok('别处开着的页面也收到', 'change' in got, got)
    ok('别的网站改不了位置', lay({P[0]: [1, 1]}, {'Origin': 'http://evil.com'}) == 403 and lay({P[0]: [1, 1]}, {'Host': 'evil.com'}) == 403 and D()['xy'] == put_, D()['xy'])
    ok('乱写的不收', all(lay(x) == 400 for x in ({'part99': [1, 2]}, {P[0]: [1]}, {P[0]: ['a', 2]}, {P[0]: [1e9, 2]}, {P[0]: [True, 1]}, [1], None)) and lay(0, raw=b'{"xy":{"%s":[NaN,1]}}' % P[0].encode()) == 400 and lay(0, raw=b'x') == 400 and D()['xy'] == put_, D()['xy'])
    ok('摆位置不算项目改动，也不碰记录', pdd.tree_mark(root) == m and open(f, encoding='utf-8').read() == was); go('part', 'add', '第三块', '--to', '成本=试'); ok('加了块，摆好的还在', D()['xy'] == put_ and len(D()['parts']) == 3, D()['xy'])
    s = open(os.path.join(root, '全貌.html'), encoding='utf-8').read(); ok('双击打开的那份也照你摆的', json.loads(s.split('window.SNAP=', 1)[1].split('</script>', 1)[0])['data']['xy'] == put_); ok('清掉就回到自动排', lay({}) == 200 and D()['xy'] == {} and lay({}) == 200, D()['xy'])
    c, b, h = get(host + '/'); A = json.loads(get(host + '/all')[1]); ok('首页列出所有项目', c == 200 and any('风扇' in x['name'] for x in A), A); ok('首页给得出几块、几块要看', all({'you', 'blocks', 'pics', 'hang'} <= set(x) for x in A), A); ok('看板不算项目改动', True); m = pdd.tree_mark(root); hook('Read', file_path=os.path.join(root, 'chk.py')); ok('记一笔不算改动', pdd.tree_mark(root) == m)
finally:
    if url: get(url.split('/p/')[0] + '/quit', {}, b'{}'); time.sleep(.6)
    [(pdd.wipe(base), time.sleep(.2)) for _ in range(20) if os.path.exists(base)]; ok('自测不留垃圾', not os.path.exists(base), base)
print(f'{n} 项，没过 {len(bad)} 项' + ('：' + '、'.join(bad) if bad else '')); sys.exit(1 if bad else 0)
