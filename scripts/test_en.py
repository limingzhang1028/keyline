# -*- coding: utf-8 -*-
"""英文版的自测：python test_en.py [表|命令|拦截|界面]，几组可以同时跑。英文项目里看得到的每个字都是英文，中文项目不受影响。界面一组要有 playwright 和 Edge。"""
import ast, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
sys.dont_write_bytecode = True; sys.stdout.reconfigure(encoding='utf-8'); H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H); sys.path.insert(0, H)
T0 = time.time(); only = sys.argv[1] if len(sys.argv) > 1 else ''; n = 0; bad = []; ZH = re.compile('[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef“”]'); os.environ.pop('PDD_LANG', None)
def ok(name, good, why=''):
    global n; n += 1
    if not good: bad.append(name); print('没过', name, '｜', str(why)[:700])
base = tempfile.mkdtemp(prefix='pdd en '); env = dict(os.environ, PDD_HOME=os.path.join(base, 'h'), PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', PDD_BROWSER='none'); [env.pop(k, None) for k in ('CLAUDE_CODE_ENTRYPOINT', *__import__('heard').WHO)]          # 自测常在某个会话里运行，不能认成那个会话
def run(f, a, cwd, b=None, **k):
    if 'v' in sys.argv: print(round(time.time() - T0, 1), f, *a[:3], flush=True)
    p = subprocess.run([sys.executable, os.path.join(H, f), *a], input=b, cwd=cwd, env=dict(env, **k), capture_output=True); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace').replace('\r', '')
def new(name):
    r = os.path.join(base, name); os.makedirs(r)
    with open(os.path.join(r, 'label.py'), 'w') as f: f.write("import os, sys\nos.makedirs(sys.argv[1], exist_ok=True); open(os.path.join(sys.argv[1], 'label.txt'), 'w').write('6 parts')\n")
    with open(os.path.join(r, 'check.py'), 'w') as f: f.write("import sys; sys.exit(0 if '6 parts' in open('label.py').read() else 'parts missing')\n")
    return r
def rec(r):
    with open(os.path.join(r, 'pdd', 'pdd.json'), encoding='utf-8') as f: return json.load(f)

if only in ('', '表'):
    with open(os.path.join(R, 'locale', 'en.json'), encoding='utf-8') as f: E = json.load(f)
    used = {}; holes = lambda s: sorted(re.findall(r'\{\d[^}]*\}', s))
    for f in ('pdd', 'overview', 'board', 'live', 'guard', 'window', '../codex/hook', '../antigravity/hook', '../antigravity/sidecars/board/main'):
        with open(os.path.join(H, f + '.py'), encoding='utf-8') as g: t = ast.parse(g.read())
        V = {x.targets[0].id: x.value for x in ast.walk(t) if isinstance(x, ast.Assign) and len(x.targets) == 1 and isinstance(x.targets[0], ast.Name)}; text = lambda x: [c.value for c in ast.walk(x) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
        for x in ast.walk(t):
            if isinstance(x, ast.Call) and x.args and (isinstance(x.func, ast.Name) and x.func.id == 'T' or isinstance(x.func, ast.Attribute) and x.func.attr == 'T'):
                a = x.args[0]; a = V.get(a.id, a) if isinstance(a, ast.Name) else V.get(a.value.id, a) if isinstance(a, ast.Subscript) and isinstance(a.value, ast.Name) else a
                for s in [ast.get_docstring(t, clean=False)] if isinstance(a, ast.Name) and a.id == '__doc__' else text(a): used[s] = f
    miss = [(f, s[:40]) for s, f in used.items() if ZH.search(s) and s not in E]; ok('程序里的每处文字都有英文', not miss, miss)
    old = [k for k in E if not k.startswith('=') and k not in used]; ok('没有多余的词条', not old, old)
    ok('英文里没有中文', not [v for v in E.values() if ZH.search(v)], [v[:60] for v in E.values() if ZH.search(v)]); ok('参数一个不多、一个不少', not [k for k, v in E.items() if holes(k) != holes(v)], [k[:40] for k, v in E.items() if holes(k) != holes(v)])
    import lang; PAIR = dict(zip(('从头开始', '已有项目', '写检查', '出图办法', '只用看板', 'Claude-Code', 'Codex', 'Antigravity', 'DeepSeek-Harness'), ('new-project', 'existing-project', 'writing-checks', 'pictures', 'board-only', 'Claude-Code', 'Codex', 'Antigravity', 'DeepSeek-Harness')))
    if os.path.isdir(os.path.join(R, 'en')):                                   # 只有开发库里两种说明都在：改了一种，另一种要跟着改
        def shape(f):
            with open(os.path.join(R, f), encoding='utf-8') as g: t = g.read()
            return dict(标题=len(re.findall(r'(?m)^#+ ', t)), 列表=len(re.findall(r'(?m)^\s*(?:-|\d+\.) ', t)), 表格=len(re.findall(r'(?m)^\s*\|', t)), 命令=len(re.findall(r'\bpdd [a-z]+', t)), 代码=t.count('```'))
        for a, b in [('SKILL.md', 'en/SKILL.en.md'), ('README.md', 'en/README.md'), ('SECURITY.md', 'en/SECURITY.md')] + [(f'references/{z}.md', f'en/references/{e}.md') for z, e in PAIR.items()]: x, y = shape(a), shape(b); ok(f'{a} 与英文版结构一致', x == y, [(k, x[k], y[k]) for k in x if x[k] != y[k]])
    codes = {k for m in lang.WORDS.values() for k in m} | set(__import__('overview').LOOK); ok('每个状态取值都有英文', all('=' + k in E for k in codes), [k for k in codes if '=' + k not in E])
    with open(os.path.join(H, 'board.html'), encoding='utf-8') as f: s = f.read()
    P = json.loads(re.search(r'const EN=(\{.*?\});\n', s)[1]); j = re.sub(r'const EN=\{.*?\};\n', '', s); j = re.sub(r'(?m)(?<=[;}\s,])//[^\n]*$', '', re.sub(r'/\*.*?\*/|<!--.*?-->|<style>.*?</style>', '', j, flags=re.S)); W = {m for m in re.findall(r"'((?:[^'\\\n]|\\.)*)'", j) if re.search('[\u4e00-\u9fff]', m)} | {m for m in re.findall(r'(?:title|aria-label)="([^"]*[\u4e00-\u9fff][^"]*)"', j)} | set(re.findall(r'>([^<>{}\n;]*[\u4e00-\u9fff][^<>{}\n;]*)<', j))
    CODE = {'待确认|修改中', '已确认|已完成未确认', ' 步', '中文'}; ok('页面上的每处文字都有英文', not W - set(P) - CODE, W - set(P) - CODE); ok('页面的英文里没有中文，参数对得上', not [k for k, v in P.items() if ZH.search(v) or holes(k) != holes(v)], [k for k, v in P.items() if ZH.search(v) or holes(k) != holes(v)])
    D = os.path.join(R, 'en') if os.path.isdir(os.path.join(R, 'en')) else R if lang.installed() == 'en' else ''          # 英文说明：开发库在 en/ 下，公开仓库的英文版就在根目录
    for f in ('SKILL.md', 'README.md', 'SECURITY.md', *('references/' + x for x in os.listdir(os.path.join(D, 'references')))) if D else ():
        q = os.path.join(D, 'SKILL.en.md' if f == 'SKILL.md' and D != R else f)          # 开发库里不叫 SKILL.md，免得有的智能体把它当成另一个技能
        if os.path.isfile(q):
            with open(q, encoding='utf-8') as g: t = g.read()
            L = [x[:60] for x in t.splitlines() if ZH.search(x) and '[中文]' not in x]; ok(f'英文说明 {f} 里没有中文', not L, L)

if only in ('', '命令'):
    r = new('Crate packing'); out = []
    def go(*a, **k): c, s = run('pdd.py', a, r, **k); out.append((a[:2], s)); return c, s
    c, s = go('status', PDD_LANG='en'); ok('还没有项目时，跟着所装的语言', c and 'Run init' in s, s)
    go('init', '--what', 'Pack crates by installation order', '--who', 'Workshop staff', '--done', 'Every crate stays within the load limit', '--short', 'Crate packing'); ok('按目标的文字认出英文', rec(r)['lang'] == 'en', rec(r))
    c, s = go('plan', 'Pack crates by installation order', '--step', 'Packing list=identify every part', '--step', 'Crate layout=layers in installation order', '--link', 'Packing list>Crate layout=part sizes', '--risk', 'Crate layout=fill rate not verified'); ok('定计划', not c and 'Approved: plan --ok' in s, s)
    c, s = go('plan', 'x', '--step', 'A block name that is far too long to read=x'); ok('块名过长会退回', c and 'at most 4 words' in s, s); c, s = go('plan', 'x', '--step', 'Layout=' + 'word ' * 17); ok('步骤过长会退回', c and '17 words' in s, s)
    go('plan', '--ok'); go('work', 'Crate layout', 'draw one crate'); c, s = go('unknown', 'add', 'Maximum weight, assumed to be 800 kg', '--risk', 'high', '--part', 'Crate layout'); ok('风险写英文', not c and '[high]' in s, s); c, s = go('unknown', 'add', 'x', '--risk', '低'); ok('风险写中文也认', not c and '[low]' in s, s)
    c, s = go('unknown', 'add', 'x', '--risk', 'huge'); ok('写错时用英文说明', c == 2 and 'use high, medium or low' in s, s)
    go('reject', 'The names run outside the frame'); c, s = go('check', 'add', '--from', 'rej1', '--title', 'All parts are listed', '--cmd', 'python check.py', '--part', 'Crate layout', '--not-checked', 'more than 8 parts'); go('check', 'prove', 'chk1', '--cmd', 'python -c "raise SystemExit(1)"')
    go('see', 'add', '--title', 'Crate label', '--make', 'python label.py {out}', '--part', 'Crate layout'); c, s = go('check'); ok('检查结果', not c and 'Passing' in s and 'Needs review' in s, s)
    c, s = go('card', '--text', 'The label lists 6 parts. Not checked: more than 8 parts.', '--no-picture', 'label.txt', '--part', 'Crate layout', '--moved', 'Packing list=limits the parts per crate'); ok('卡片可以交', not c and 'Ready to deliver, 11 words' in s, s)
    c, s = go('card', '--text', 'The label lists 6 parts.', '--no-picture', 'label.txt', '--part', 'Crate layout'); ok('没说没查什么会退回', c and 'What was not checked is not stated' in s, s); c, s = go('card', '--text', 'word ' * 201 + 'Everything was checked.', '--no-picture', 'x', '--part', 'Crate layout'); ok('超过 200 词会退回', c and 'over the limit of 200' in s, s)
    go('unknown', 'add', 'Crate sizes', '--part', 'Crate layout'); go('unknown', 'add', 'Crate sizes and number', '--replace', 'unk4'); go('decide', '--q', 'Sizes', '--a', 'two', '--replace', 'unk5', '--close', 'rej1'); t = json.dumps(rec(r), ensure_ascii=False); ok('拿一种记录取代另一种，状态也是英文', not ZH.search(t) and '"status": "superseded"' in t, ZH.findall(t)); go('reject', 'The label is too small'); t = rec(r); ok('未解决的修改意见和未明确的事项，写法分得开', t['rejections'][-1]['status'] == 'unresolved' and t['unknowns'][1]['status'] == 'open', t['rejections']); run('pdd.py', ('check', 'add', '--from', 'rej2', '--title', 'Label size', '--cmd', 'python check.py'), r); run('pdd.py', ('check', 'prove', 'chk3', '--cmd', 'python -c "raise SystemExit(1)"'), r); go('check')
    go('confirm', 'chk2', '--note', 'Yes, this is correct'); go('decide', '--q', 'Maximum weight', '--a', '800 kg', '--close', 'unk1', '--part', 'Crate layout'); go('check'); go('queue', 'add', 'Font of the label'); go('part', 'list'); c, s = go('mark', 'Packing list', 'in-progress', 'sizes of 12 parts read'); ok('进展写英文', not c and 'In progress' in s, s)
    c, s = go('mark', 'Packing list', 'finished'); ok('进展写错时用英文说明', c == 2 and 'use not-started' in s, s); go('mark', 'Packing list', 'confirmed'); go('status'); go('map'); go('accept', 'chk1', '--by', 'dec1'); go('renew', 'dec1'); go('plan', '--end'); go('frobnicate'); go('--help')
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as X: list(X.map(lambda k: go(k, '--help'), ('init', 'unknown', 'decide', 'check', 'see', 'card', 'part', 'plan', 'board', 'work', 'word', 'shot', 'map', 'confirm', 'reject', 'accept', 'queue', 'ask', 'mark')))
    L = [(a, x) for a, s in out for x in s.splitlines() if ZH.search(x)]; ok('输出里没有中文', not L, L)
    c, s = go('word'); ok('列出文字，编号是英文', 'goal=Pack crates' in s and not ZH.search(s), s); c, s = go('word', 'goal=Pack all crates by installation order', 'Packing list>Crate layout=sizes and weights'); d = rec(r); ok('改写文字', not c and d['goal']['what'].startswith('Pack all') and d['parts'][0]['to'][0]['why'] == 'sizes and weights', s)
    c, s = go('word', '--file', 'nothing.txt'); ok('改写用的文件不存在时说清楚', c == 1 and 'File not found' in s and 'Traceback' not in s, s)
    for a, w in ((('unknown', 'add', "We gotta make this super easy, it's awesome"), 'informal'), (('part', 'add', 'Cool stuff'), 'informal')): c, s = go(*a); ok(f'口语会退回：{a[2]}', c and w in s, s)
    t = json.dumps(rec(r), ensure_ascii=False); ok('存下来的取值是英文', not ZH.search(t) and '"risk": "high"' in t and '"status": "closed"' in t and '"by": "user"' in t and '"state": "in-progress"' in t, ZH.findall(t)); F = [f for _, D, L in os.walk(r) for f in L + D]; ok('文件名是英文', 'overview.html' in F and not [f for f in F if ZH.search(f)], F)
    # 中文项目：不写 --lang 时和以前一样，装的是英文版也一样
    z = new('装箱'); c, s = run('pdd.py', ('init', '--what', '按安装顺序装箱'), z, PDD_LANG='en'); run('pdd.py', ('unknown', 'add', '每箱重量上限', '--risk', '高'), z, PDD_LANG='en'); c, s2 = run('pdd.py', ('status',), z, PDD_LANG='en'); d = rec(z); ok('中文目标建成中文项目', d['lang'] == 'zh' and d['unknowns'][0]['risk'] == '高' and '目标：' in s2, s2)
    d.pop('lang'); json.dump(d, open(os.path.join(z, 'pdd', 'pdd.json'), 'w', encoding='utf-8'), ensure_ascii=False); c, s = run('pdd.py', ('unknown', 'add', '箱子尺寸', '--risk', 'low'), z, PDD_LANG='en'); d = rec(z); ok('没记语言的老项目按内容认，不改它的写法', not c and '待明确事项' in s and d['unknowns'][1]['risk'] == '低' and 'lang' not in d, (s, d))
    for i, (what, own, want) in enumerate((('WPD101', 'zh', 'zh'), ('WPD101', 'en', 'en'), ('Pack crates by order', 'zh', 'en'), ('Pack crates 装箱', 'en', 'zh'))): x = new(f'P{i}'); run('pdd.py', ('init', '--what', what), x, PDD_LANG=own); ok(f'{own} 版里目标写“{what}”，建成 {want} 项目', rec(x)['lang'] == want, rec(x)['lang'])
    y = new('Mixed'); run('pdd.py', ('init', '--what', 'Crate packing', '--lang', 'zh'), y); c, s = run('pdd.py', ('status',), y); ok('可以指定语言', rec(y)['lang'] == 'zh' and '目标：' in s, s)

if only in ('', '拦截'):
    r = new('Crate packing'); z = new('装箱'); run('pdd.py', ('init', '--what', 'Pack crates by installation order'), r); run('pdd.py', ('init', '--what', '按安装顺序装箱'), z); [run('pdd.py', a, x) for x in (r, z) for a in (('see', 'add', '--title', 'Label' if x == r else '标签', '--make', 'python label.py {out}'), ('check',))]
    def ask(t, cwd=r, opts=()): return run('guard.py', (), base, json.dumps(dict(cwd=cwd, tool_name='AskUserQuestion', tool_input=dict(questions=[dict(question=t, header='', options=[dict(label=o, description='') for o in opts])]))).encode())
    for t in ('The label is shown above. Does it look right?', 'Is this result correct?', 'Does the layout meet the requirement?', 'Please confirm the label.', 'Are the six labels acceptable?', 'Are you happy with this version?'):
        c, s = ask(t); ok('请求确认却没说没查什么，要拦：' + t, c == 2 and 'what was not checked' in s and not ZH.search(s), (c, s))
    for t in ('The label is shown above. Not checked: more than 8 parts. Does it look right?', 'Is this result correct? Everything was checked.', 'Which of the three layouts should be used?', 'What is the maximum weight per crate?', 'Which order is right for the fourth floor: A or B?', 'Does the layout meet the requirement? The load limit was not verified.'):
        c, s = ask(t); ok('写明的、只是选择的放行：' + t, not c, (c, s))
    c, s = ask('这样对吗？', r, ('对', '不对')); ok('英文项目里用中文问也拦得住', c == 2, s); c, s = ask('Does the label look right?', z, ('Yes', 'No')); ok('中文项目里用英文问也拦得住', c == 2 and '未检查' in s, s); c, s = ask('The label is awesome, gonna ship it? Not checked: weight.'); ok('提问写得口语会退回', c == 2 and 'informal' in s, s)
    run('pdd.py', ('check', 'add', '--title', 'Parts are listed', '--cmd', 'python missing.py'), r); run('pdd.py', ('check',), r); c, s = run('guard.py', (), base, json.dumps(dict(cwd=r, tool_name='Bash', tool_input=dict(command='git push'))).encode()); ok('检查没通过不能推送', c == 2 and 'Do not push yet' in s and not ZH.search(s), s)
    c, s = ask('The check "Parts are listed" fails because the list is incomplete. Not checked: weight. Continue with the remaining parts?'); ok('写明哪条没通过，可以问', not c, s)
    for a in ('SessionStart', 'UserPromptSubmit'):
        c, s = run('../codex/hook.py', (), r, json.dumps(dict(hook_event_name=a, cwd=r, session_id='s1', source='startup', prompt='x')).encode(), PDD_LANG='en'); s = json.loads(s)['hookSpecificOutput']['additionalContext'] if a == 'SessionStart' else s; ok(f'Codex 钩子 {a} 用英文', not ZH.search(s.replace(R, '')) and (a != 'SessionStart' or 'read the keyline skill' in s and 'SKILL.md' in s), s)
if only in ('', '界面'):
    try: from playwright.sync_api import sync_playwright
    except ImportError: print('没装 playwright，界面一组没有跑'); sys.exit(2)
    import board, overview, pdd, lang; r = new('Crate packing'); z = new('装箱'); T1 = '2026-12-28 10:00'; T2 = '2026-12-28 15:30'; pic = os.path.join(r, 'pdd', '.out', 'pic'); os.makedirs(pic); os.makedirs(os.path.join(z, 'pdd'))
    try:
        from PIL import Image; [Image.new('RGB', (900, 500), c).save(os.path.join(pic, f)) for f, c in (('chk2_1.jpg', '#dfe9e5'), ('chk2_2.jpg', '#e8ded0'), ('chk3_1.jpg', '#e5e5ee'), ('part3.jpg', '#dfe9e5'), ('part2.jpg', '#e8ded0'))]
    except ImportError: pass
    P = lambda i, name, at, items, to=(): dict(id=f'part{i}', name=name, at=at, items=items, to=[dict(name=a, why=w) for a, w in to], date=T1); U = lambda i, t, risk, **k: dict(id=f'unk{i}', text=t, risk=risk, status='没弄清', date=T1, **k)
    d = pdd.empty() if hasattr(pdd, 'empty') else {}
    d.update(lang='en', goal=dict(what='Pack crates by installation order', who='Workshop staff', done='Every crate stays within the load limit', short='Crate packing'), unknowns=[U(1, 'Whether installation order and fill rate can both be met', '高'), U(2, 'Number of crate sizes', '中'), U(3, 'Colour of the label', '低'), dict(U(4, 'Maximum weight per crate', '高'), status='弄清了', by='dec1', closed=T2)],
        decisions=[dict(id='dec1', date=T1, by='用户', q='Maximum weight per crate', a='800 kg', basis=[], status='有效', moved={'Crate label': 'weight shown'}), dict(id='dec2', date=T1, by='用户', q='Crate length', a='6 m', basis=[], status='作废', replaced_by='dec1')], rejections=[dict(id='rej1', date=T1, on='chk2', words='The names run outside the frame', status='改好了'), dict(id='rej2', date=T2, on='', words='The font is too small', status='未改好')],
        checks=[dict(id='chk1', date=T1, kind='cmd', title='All parts are listed', cmd='python check.py', not_checked=['more than 8 parts'], basis=[], **{'from': ['rej1']}, timeout=9, proved=True), dict(id='chk2', date=T1, kind='seen', title='Crate label', make='python label.py {out}', not_checked=['print quality'], ignore=[], tol=.01, pix=.002, timeout=9, confirmed=dict(time=T2, by='用户', note='Yes'), **{'from': []}), dict(id='chk3', date=T2, kind='seen', title='Crate layout, first draft', make='python label.py {out}', not_checked=[], ignore=[], tol=.01, pix=.002, timeout=9, **{'from': []}), dict(id='chk4', date=T1, kind='cmd', title='Load limit', cmd='python check.py', not_checked=[], basis=[], accepted=dict(by='dec1', date=T2), **{'from': []}, timeout=9), dict(id='chk5', date=T1, kind='cmd', title='Names inside the frame', cmd='python check.py', not_checked=[], basis=[], **{'from': []}, timeout=9)],
        queue=[dict(id='ask1', title='Font of the label', date=T1)], marks=[dict(id='mark1', text='sizes of 12 parts read', state='修改中', note='', date=T1), dict(id='mark2', text='', state='已完成', note='', date=T2)], moves=[{'from': 'Crate layout', 'to': 'Crate label', 'by': 'dec1', 'date': T1}], at=dict(now='Crate layout', moved={'Crate label': 'size limits the parts per crate'}),
        parts=[P(1, 'Packing list', [0, 0], ['mark1', 'mark2'], [('Crate layout', 'part sizes')]), P(2, 'Crate layout', [1, 0], ['unk1', 'chk3', 'dec1', 'dec2', 'unk4'], [('Crate label', 'part positions')]), P(3, 'Crate label', [2, 0], ['chk1', 'chk2', 'rej1', 'unk3', 'chk4']), P(4, 'Loading sheet', [2, 1], ['unk2', 'chk5', 'rej2']), P(5, 'Transport', [0, 1], [])],
        plan=dict(title='Pack crates by installation order', date=T1, ok=T1, did=[], made=['Loading sheet'], links=[['Packing list', 'Crate layout']], steps=[dict(part='Packing list', text='identify every part'), dict(part='Crate layout', text='layers in installation order'), dict(part='Transport', text='loading order of the lorry')]))
    pdd.save(r, d); t = time.time(); L = [dict(t=t - 400, e='做', k='改', f=['label.py'], s='a1'), dict(t=t - 300, e='做', k='看', f=['label.py'], s='a1'), dict(t=t - 260, e='做', k='找', f=['label.py'], s='a1'), dict(t=t - 200, e='做', k='改', f=['pdd/checks/label.py'], s='a1'), dict(t=t - 150, e='做', k='改', f=['pdd/pdd.json'], s='a1'), dict(t=t - 120, e='做', k='看', f=['pdd/pdd.json'], s='a1'), dict(t=t - 90, e='做', k='跑', x='Run the layout', s='a1'), dict(t=t - 80, e='做', k='跑', f=['label.py'], s='a1'), dict(t=t - 70, e='做', k='跑', s='a1'), dict(t=t - 60, e='做', k='跑', x='整理文件', s='a1'), dict(t=t - 9, e='做', k='说', p='Crate layout', x='place the heavy parts first', s='a1'), dict(t=t - 5, e='做', k='说', p='Crate label', x='', s='b2')]
    log = os.path.join(r, 'pdd', '.out', 'live.jsonl')
    def say(E):
        with open(log, 'w', encoding='utf-8') as f: f.write(''.join(json.dumps(x, ensure_ascii=False) + chr(10) for x in E))
    say(L); json.dump(dict(time=T2, tree='x', red=['chk5 没通过'], wait=['chk3 用户还没看过']), open(os.path.join(r, 'pdd', '.state.json'), 'w', encoding='utf-8'), ensure_ascii=False); run('pdd.py', ('init', '--what', '按安装顺序装箱'), z); c, s = run('board.py', ('open', r), base); port = s.strip(); run('board.py', ('open', z), base); K = {v: k for k, v in json.load(open(os.path.join(env['PDD_HOME'], 'projects.json'), encoding='utf-8')).items()}; url = f'http://localhost:{port}'; SEEN = {}
    TXT = "()=>{const o=new Set(),w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);for(let n;n=w.nextNode();){const p=n.parentElement;if(!['SCRIPT','STYLE'].includes(p.tagName)&&n.textContent.trim())o.add(n.textContent.trim())}for(const e of document.querySelectorAll('[title],[aria-label],[placeholder]'))for(const k of ['title','aria-label','placeholder'])if(e.getAttribute(k))o.add(e.getAttribute(k));o.add(document.title);return[...o]}"
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel='msedge'); x = b.new_context(viewport=dict(width=1360, height=860), locale='en-US', reduced_motion='reduce'); g = x.new_page(); err = []; g.on('pageerror', lambda e: err.append(str(e)))
        def look(where): SEEN[where] = g.evaluate(TXT); L = [t for t in SEEN[where] if ZH.search(t) and t != '中文']; ok(f'{where}：没有中文', not L, L)
        g.goto(f'{url}/p/{K[r]}/', wait_until='domcontentloaded'); g.wait_for_selector('.card'); g.wait_for_timeout(500); look('全貌'); g.fill('#q', 'label'); g.wait_for_timeout(500); look('搜索结果'); ok('英文搜索有结果', g.locator('#rail .gh').count() > 0); g.fill('#q', 'zzzz'); g.wait_for_timeout(300); look('搜索无结果'); ok('切换按钮写着中文', g.locator('#lang').inner_text() == '中文'); ok('搜索框的提示是英文', not ZH.search(g.get_attribute('#q', 'placeholder') + g.get_attribute('#q', 'aria-label'))); g.fill('#q', ''); ok('页面标明是英文', g.evaluate('document.documentElement.lang') == 'en'); say(L[:6]); g.wait_for_timeout(1300); look('前几条动静'); say(L); g.wait_for_timeout(1300); J = ' '.join(SEEN['全貌'] + SEEN['前几条动静']); W = ('Needs review', 'Confirmed', 'Not started', 'Current plan', 'Recent activity', 'Editing label.py', 'Reading label.py', 'Writing a check', 'Updating records', 'Reading records', 'Searching label.py', 'Running a command', 'Running label.py', 'Run the layout', 'High-risk questions', 'Queued for review'); ok('状态、计划和动静都显示出来了', all(w in J for w in W), [w for w in W if w not in J])
        for p in d['parts']: g.evaluate('i=>zoom(i,null,true)', p['id']); g.wait_for_timeout(60); look('放大 ' + p['name'])
        g.evaluate('()=>leave()')
        for i in [q['id'] for k in ('unknowns', 'decisions', 'rejections', 'checks', 'marks') for q in d[k]]: g.evaluate('i=>{sel=i;rail()}', i); look('记录 ' + i)
        g.evaluate('()=>{sel=null;rail()}'); g.evaluate("()=>$('play').click()"); g.wait_for_timeout(300); look('回放'); g.evaluate("()=>$('run').click()"); g.wait_for_timeout(100); look('回放中'); g.evaluate("()=>$('quit').click()")
        say(L + [dict(t=time.time(), e='做', k='问', x='Does the label meet the requirement?', s='a1')]); g.wait_for_timeout(1500); look('待答复'); ok('提问显示在看板上', 'Does the label meet the requirement?' in ' '.join(SEEN['待答复']) and 'Waiting for you' in ' '.join(SEEN['待答复']), SEEN['待答复'][:20]); say([dict(q, s='') for q in L[-4:]]); g.wait_for_timeout(1200); look('动静不全'); say([]); g.wait_for_timeout(1200); look('空闲')
        e = dict(d, plan=dict(d['plan'], ok='')); pdd.save(r, e); g.wait_for_timeout(1500); look('计划待批准'); pdd.save(r, dict(d, parts=[], plan=None, at={})); g.wait_for_timeout(1500); look('没分块'); pdd.save(r, d)
        g.goto(url + '/', wait_until='domcontentloaded'); g.wait_for_selector('a[href*="/p/"]'); g.wait_for_timeout(300); L2 = [t for t in g.evaluate(TXT) if ZH.search(t) and '装箱' not in t and t != '中文']; ok('全部项目页：英文浏览器看到英文', not L2, L2); y = b.new_context(locale='zh-CN').new_page(); y.goto(url + '/', wait_until='domcontentloaded'); y.wait_for_selector('a[href*="/p/"]'); ok('全部项目页：中文浏览器看到中文', '全部项目' in y.evaluate(TXT)); y.goto(f'{url}/p/{K[z]}/', wait_until='domcontentloaded'); y.wait_for_timeout(500); ok('同一个看板里，中文项目仍是中文', y.evaluate('document.documentElement.lang') == 'zh' and '适应窗口' in y.evaluate(TXT))
        lang.use('en'); st = pdd.state(r); s = overview.page(r, d, st, 'Crate packing').replace('location.replace', 'void '); f = os.path.join(r, 'snap.html'); open(f, 'w', encoding='utf-8').write(s); g.goto('file:///' + f.replace(chr(92), '/'), wait_until='domcontentloaded'); g.wait_for_selector('.card'); look('快照'); s, h = overview.tiles(d, st, 'Crate layout', {'Crate label': 'x'}, 1); s = re.sub('<style>.*?</style>', '', s); ok('小全貌条里没有中文', not ZH.search(s) and 'Affected' in s and 'Current block' in s, s)
        ok('没有报错', not err, err); b.close()

try:                                                                          # 关掉自测开的看板服务
    with open(os.path.join(env['PDD_HOME'], 'board.json'), encoding='utf-8') as f: p = json.load(f)['port']
    urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(f'http://127.0.0.1:{p}/quit', b'{}', method='POST'), timeout=5).close(); time.sleep(.5)
except (OSError, ValueError, KeyError): pass
print(f'{n} 项，没过 {len(bad)} 项' + ('：' + '、'.join(bad) if bad else ''), flush=True); shutil.rmtree(base, ignore_errors=True); sys.exit(1 if bad else 0)
