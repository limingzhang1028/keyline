# -*- coding: utf-8 -*-
"""全貌的自测：python test_overview.py。改了 overview.py 或 pdd.py 之后跑一遍，约二十秒。"""
import os; os.environ.setdefault('PDD_LANG', 'zh')                              # 查中文的表现，装的是英文版也一样
import json, os, random, struct, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True; import heard, pdd; [os.environ.pop(k, 0) for k in heard.WHO]          # 自测常在某个会话里运行，不能认成那个会话
H = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; bad = []; n = 0; env = dict(os.environ, PYTHONIOENCODING='utf-8', PDD_HOME=tempfile.mkdtemp(prefix='pdd home '))  # 不写进用户的登记
def go(root, *a): p = subprocess.run([PY, os.path.join(H, 'pdd.py'), *a], cwd=root, env=env, capture_output=True); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
def ask(root, t): p = subprocess.run([PY, os.path.join(H, 'guard.py')], input=json.dumps(dict(cwd=root, tool_name='AskUserQuestion', tool_input=dict(questions=[dict(question=t, options=[])]))).encode(), env=env, capture_output=True); return p.returncode, p.stderr.decode('utf-8', 'replace')
def ok(name, cond, info=''):
    global n; n += 1
    if not cond: bad.append(name); print('没过', name, '|', str(info)[-500:])
def put(root, f, s): open(os.path.join(root, f), 'w', encoding='utf-8', newline='\n').write(s)
def size(p):
    with open(p, 'rb') as f: return struct.unpack('>II', f.read(24)[16:24])
def git(root, *a): return subprocess.run(['git', '-C', root, '-c', 'core.quotepath=false', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], capture_output=True).stdout.decode('utf-8', 'replace')
PNG = 'import sys,os,zlib,struct\nw,h,c=600,400,int(open("c.txt").read())\nd=b"".join(b"\\0"+bytes([c,120,90])*w for _ in range(h))\nk=lambda t,b:struct.pack(">I",len(b))+t+b+struct.pack(">I",zlib.crc32(t+b))\nopen(os.path.join(sys.argv[1],"样子.png"),"wb").write(b"\\x89PNG\\r\\n\\x1a\\n"+k(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+k(b"IDAT",zlib.compress(d))+k(b"IEND",b""))\n'

def snap(f): # 全貌.html 里装的数据：每块现在什么状态，写了哪些牵动
    s = open(f, encoding='utf-8').read(); d = json.loads(s.split('window.SNAP=', 1)[1].split('</script>', 1)[0]); return d, {p['name']: p['status'] for p in d['data']['parts']}, {e['v']: e['why'] for e in d['data']['edges'] if e['hot']}

def story():
    base = tempfile.mkdtemp(prefix='pdd test '); root = os.path.join(base, '风扇 R&D (试)'); os.makedirs(root)
    try:
        git(root, 'init', '-q'); put(root, 'c.txt', '200'); put(root, 'pic.py', PNG); go(root, 'init', '--what', '一套零件拼出多款风扇', '--done', '客户能自己配', '--short', '客户自己配')
        st = lambda name: next((l for l in go(root, 'part', 'list')[1].splitlines() if l.startswith(name + '：')), '')
        r, s = go(root, 'part', 'add', '模块拼装', '--to', '成本和售价=件数和重量', '--to', '外观=外壳按一格排'); ok('分块', r == 0, s)
        go(root, 'part', 'add', '外观', '--to', '成本和售价=加价', '--to', '网站选配=多两栏'); r, s = go(root, 'map'); ok('指到没有的块要报', r != 0 and '成本和售价' in s and '网站选配' in s, s)
        go(root, 'part', 'add', '成本和售价', '--to', '网站选配=定价'); go(root, 'part', 'add', '网站选配'); ok('没归记录就是未开始', '未开始' in st('外观'), st('外观'))
        ok('名字太长要拦', go(root, 'part', 'add', '这一块的名字实在是太长了')[0] != 0)
        go(root, 'decide', '--q', '外壳', '--a', '一款一个', '--part', '外观'); ok('只有决定', '已定案，未实施' in st('外观'), st('外观'))
        put(root, 'chk.py', 'import sys\nsys.exit(0 if open("c.txt").read()!="1" else "颜色不对")\n'); go(root, 'check', 'add', '--title', '轮廓不同', '--cmd', 'python chk.py', '--part', '外观'); go(root, 'check'); ok('只有检查，用户没看过', '已完成，未确认' in st('外观'), st('外观'))
        r, s = go(root, 'see', 'add', '--title', '三款外观', '--make', 'python pic.py {out}', '--part', '外观'); ok('登记样子时归块', r == 0 and 'chk2' in s, s); ok('待确认', '待确认' in st('外观'), st('外观'))
        go(root, 'unknown', 'add', '高转速受力', '--risk', '高', '--part', '外观'); go(root, 'unknown', 'add', '专利', '--risk', '中', '--part', '外观'); ok('悬着只数高风险', '高风险 1 项' in st('外观'), st('外观'))
        r, s = go(root, 'unknown', 'add', '单价是估的', '--risk', '高'); ok('没归块要提醒', '哪一块' in s, s); r, s = go(root, 'part', 'put', '成本和售价', 'unk3'); ok('补归块', r == 0 and '高风险 1 项' in st('成本和售价'), s); ok('归不存在的编号要报', go(root, 'part', 'put', '外观', 'chk99')[0] != 0)
        go(root, 'check'); r, s = ask(root, '三款外观做好了，未检查受力。是否符合要求'); ok('卡上没带小全貌要拦', r == 2 and '全貌' in s, s)
        r, s = go(root, 'map'); png = next((l.split('：', 1)[1].strip() for l in s.splitlines() if l.startswith('发这张图')), ''); ok('画出全貌', r == 0 and os.path.isfile(png) and size(png)[0] > 1400, s); ok('说得出几块几件', '4 个板块' in s and '高风险 2 项' in s, s)
        page = os.path.join(root, '全貌.html'); ok('项目里留一张能打开的', os.path.isfile(page) and snap(page)[0]['data']['goal']['what'] == '一套零件拼出多款风扇' and len(snap(page)[1]) == 4, os.path.isfile(page)); ok('小图装在页面里，换台电脑也看得到', all(v.startswith('data:image/') for v in snap(page)[0]['pics'].values()) and snap(page)[0]['pics'], [v[:20] for v in snap(page)[0]['pics'].values()])
        put(root, 'p.png', ''); subprocess.run([PY, 'pic.py', '.'], cwd=root); os.replace(os.path.join(root, '样子.png'), os.path.join(root, 'p.png')); go(root, 'check')
        r, s = go(root, 'card', '--text', '三款外观做好了，未检查受力。是否符合要求？', '--picture', 'p.png'); ok('分过块的卡要说在看哪一块', r == 1 and '--part' in s, s)
        r, s = go(root, 'card', '--text', '三款外观做好了，未检查受力。是否符合要求？', '--picture', 'p.png', '--part', '外观', '--moved', '成本和售价=每套增加 1,200'); png = next((l.split('：', 1)[1].strip() for l in s.splitlines() if l.startswith('发这张图')), '')
        ok('卡片带小全貌', r == 0 and os.path.isfile(png) and size(png)[1] > 400 and size(png)[0] >= 600, s); ok('提醒别的块也受影响', '网站选配' in s, s)
        ok('带了就放行', ask(root, '三款外观做好了，未检查受力。是否符合要求')[0] == 0, ask(root, '三款外观做好了，未检查受力。是否符合要求'))
        ok('动了什么写进全貌', snap(page)[2] == {'成本和售价': '每套增加 1,200'}, snap(page)[2]); ok('全貌不算项目改动', '全貌.html' not in git(root, 'status', '--short') and '.out' not in git(root, 'status', '--short', '-uall'), git(root, 'status', '--short', '-uall'))
        go(root, 'confirm', 'chk2', '--note', '对'); ok('确认过', '已确认' in st('外观'), st('外观')); put(root, 'c.txt', '20'); go(root, 'check'); ok('变了要再看', '有变更，待复核' in st('外观'), st('外观')); ok('页面自己更新', snap(page)[1]['外观'] == '有变更，待复核', snap(page)[1])
        put(root, 'c.txt', '200'); go(root, 'reject', '不好看', '--on', 'chk2'); go(root, 'check'); ok('否决', '修改中' in st('外观'), st('外观')); put(root, 'c9.py', 'import sys\nsys.exit("还是不好看")\n'); go(root, 'check', 'add', '--title', '好看', '--cmd', 'python c9.py', '--from', 'rej1'); ok('来自否决的检查跟着归块', 'chk3' in next(p for p in pdd.load(root)['parts'] if p['name'] == '外观')['items'], pdd.load(root)['parts'])
        put(root, 'c9.py', 'import sys\nsys.exit(0)\n'); go(root, 'check'); ok('改好了等他看', '已修改，待确认' in st('外观'), st('外观')); put(root, 'c.txt', '1'); go(root, 'check'); ok('检查没过', '检查未通过' in st('外观') or '变了' in st('外观'), st('外观'))
        for i in range(5): r, s = go(root, 'part', 'add', f'第{i}块', '--to', '外观=试')
        ok('超过 8 块提醒，但能加', r == 0 and '合并' in s, s); r, s = go(root, 'map'); ok('9 块也画得出', r == 0 and '9 个板块' in s, s); r, s = go(root, 'part', 'drop', '第0块'); ok('能去掉一块', r == 0 and '第0块' not in go(root, 'part', 'list')[1], s)
        old = os.path.join(base, '老项目'); os.makedirs(os.path.join(old, 'pdd', 'seen')); json.dump(dict(goal=dict(what='x', who='', done=''), unknowns=[], decisions=[dict(id=f'dec{i}', date='', by='', q='q', a='a', basis=[], status='有效') for i in range(1, 9)], rejections=[], checks=[], queue=[]), open(os.path.join(old, 'pdd', 'pdd.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        r, s = go(old, 'check'); ok('老记录照样能用，并提醒还没分块', r == 0 and '全貌' in s, s); r, s = go(old, 'map'); ok('没分块画不了，说清怎么办', r != 0 and 'part add' in s, s); ok('老项目不分块也能问', ask(old, '是否符合要求')[0] == 0)
    finally: pdd.wipe(base); ok('自测不留垃圾', not os.path.exists(base))

def shapes():
    """排位置：一块一格，加新的老的不动，块多也快。线和字怎么摆由 test_ui.py 在真浏览器里量"""
    import overview as o
    R = random.Random(7); same = moved = 0
    for k in range(60):
        m = R.randint(3, 8) if k < 36 else R.randint(9, 15); N = [f'块{i}' for i in range(m)]; E = []
        for i in range(1, m): E.append((N[R.randrange(i)], N[i])) if R.random() < .85 else None
        for _ in range(R.randint(0, 3)):
            a, b = sorted(R.sample(range(m), 2)); (N[a], N[b]) in E or E.append((N[a], N[b]))
        pos = o.layout(N, E, {}); same += len(set(pos.values())) != m
        if m < 8: q = o.layout(N + ['新的'], E + [(N[0], '新的')], pos); moved += sum(q[x] != pos[x] for x in N)
    ok('一格只放一块', same == 0, same); ok('加一块，别的基本不挪', moved <= 24, f'挪了 {moved} 次')
    up = [n for n in range(2, 9) for P in [o.layout([str(i) for i in range(n)], [(str(i), str(i + 1)) for i in range(n - 1)], {})] if any(P[str(i + 1)][0] == P[str(i)][0] and P[str(i + 1)][1] < P[str(i)][1] for i in range(n - 1))]; ok('一串先后往右往下走，不倒着往上', not up, up)
    N = [f'第{i}块' for i in range(22)]; R = random.Random(5); E = sorted({(N[a], N[min(21, a + R.randrange(1, 9))]) for a in range(21) for _ in range(2)}); t = time.time(); P = o.layout(N, E, {}); t = time.time() - t; Q = o.layout(N + ['新来的'], E + [(N[3], '新来的')], P)
    ok('二十多块也几秒就排好', t < 9 and len(set(P.values())) == 22, f'{t:.1f} 秒'); ok('块多时加一块，别的一块都不动', all(Q[x] == P[x] for x in N) and Q['新来的'] not in P.values(), Q)

from concurrent.futures import ThreadPoolExecutor
def safe(f):
    try: f()
    except Exception as e: ok(f.__name__ + ' 跑完', False, repr(e))
with ThreadPoolExecutor(3) as pool: list(pool.map(safe, (story, shapes)))
try: # 关掉自测开起来的看板服务
    with open(os.path.join(env['PDD_HOME'], 'board.json'), encoding='utf-8') as f: import board; board.ask(json.load(f)['port'], '/quit', b'{}')
except (OSError, ValueError, KeyError): pass
time.sleep(.6); pdd.wipe(env['PDD_HOME'])
print(f'{n} 项，没过 {len(bad)} 项' + ('：' + '、'.join(bad) if bad else '')); sys.exit(1 if bad else 0)
