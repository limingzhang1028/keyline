# -*- coding: utf-8 -*-
"""用语检查：python test_words.py，一秒内跑完。看板文字要正式，不用口语和套话。
看板、小全貌条、快照里会显示的每一处文字都要过一遍；代码注释和说明不管。"""
import os; os.environ.setdefault('PDD_LANG', 'zh')                              # 查中文的表现，装的是英文版也一样
import ast, json, os, re, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True; sys.stdout.reconfigure(encoding='utf-8'); H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import pdd
n = 0; bad = []
def ok(name, good, why=''):
    global n; n += 1
    if not good: bad.append(name); print('没过', name, '｜', str(why)[:600])
SAY = re.compile('你|咱|我|没|悬|弄|点头|动静|停着|在这|来过|做好|做出来|定了|定过|过了|看全|自己|摆|攒|打算|怎么|来龙去脉|当时|不急|干活|动过|动手|拿给|跑|样子|说过|回到|让 AI 开|再开|变了|改好|在改|在做|新做|认下|换一张|吗|呢|吧|啦|哪')
KEEP = {'没弄清', '弄清了', '未改好', '改好了', '跑'}                            # 记录文件里存的值，不显示
def words_of_html():
    s = open(os.path.join(H, 'board.html'), encoding='utf-8').read(); s = re.sub(r'<!--.*?-->|/\*.*?\*/', '', s, flags=re.S); s = re.sub(r'(?m)(^|[^:"\'])//[^\n]*', r'\1', s)
    return {next(x for x in m.groups() if x is not None) for m in re.finditer(r"'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"|`((?:[^`\\]|\\.)*)`|>([^<>{}\n]*)<", s)}
def words_of_py(f):
    T = ast.parse(open(os.path.join(H, f), encoding='utf-8').read()); D = {id(x.body[0].value) for x in ast.walk(T) if isinstance(x, (ast.FunctionDef, ast.ClassDef, ast.Module)) and x.body and isinstance(x.body[0], ast.Expr) and isinstance(x.body[0].value, ast.Constant)}
    return {x.value for x in ast.walk(T) if isinstance(x, ast.Constant) and isinstance(x.value, str) and id(x) not in D}
for f, W in (('board.html', words_of_html()), ('overview.py', words_of_py('overview.py')), ('board.py', words_of_py('board.py'))):
    L = sorted(w for w in W if re.search('[\u4e00-\u9fff]', w) and w not in KEEP and SAY.search(w)); ok(f'{f} 里显示的文字都是书面语', not L, f'{len(L)} 处：' + '｜'.join(L))
import board
v = board.live(H, dict(parts=[], checks=[]), now=1000, events=[dict(t=990, e='做', k='说', p='', x='定初步计划', s='a'), dict(t=995, e='做', k='跑', p='', x='跑检查', s='a')]); ok('早先日志里的说法，显示时也换成书面的', [x['what'] for x in v['feed']] == ['运行检查', '制定初步计划'], v['feed'])
# AI 往看板上写的内容，登记时就把关
base = tempfile.mkdtemp(prefix='pdd test '); env = dict(os.environ, PYTHONIOENCODING='utf-8', PDD_BROWSER='none', PDD_HOME=os.path.join(base, 'h'))
def go(*a): p = subprocess.run([sys.executable, os.path.join(H, 'pdd.py'), *a], cwd=base, env=env, capture_output=True); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
def ask(t): p = subprocess.run([sys.executable, os.path.join(H, 'guard.py')], input=json.dumps(dict(cwd=base, tool_name='AskUserQuestion', tool_input=dict(questions=[dict(question=t, options=[])]))).encode(), env=env, capture_output=True); return p.returncode, p.stderr.decode('utf-8', 'replace')
try:
    r, s = ask('装箱结果如图。未检查：超重。这样行吗？'); ok('提问写得口语会退回', r == 2 and '改为' in s, s); r, s = ask('装箱结果如图，共 3 箱。未检查：超重。是否符合要求？'); ok('书面的提问放行', r == 0, s); r, s = ask('针对“能不能放大一点”这条意见，字号已由 12 调至 14。未检查：打印效果。是否符合要求？'); ok('引号里引用的原话不算', r == 0, s)
    go('init', '--what', '构件按安装顺序装箱'); go('part', 'add', '尺寸识别'); was = json.dumps(pdd.load(base), ensure_ascii=False)
    for name, a in dict(待明确事项=('unknown', 'add', '一箱能不能装满', '--risk', '高', '--part', '尺寸识别'), 计划=('plan', '按安装顺序装箱', '--step', '尺寸识别=认得出每件的尺寸'), 板块=('part', 'add', '怎么装箱'), 成果名=('see', 'add', '--title', '看得到的装箱样子', '--make', 'x', '--part', '尺寸识别'), 检查名=('check', 'add', '--title', '会不会超重', '--cmd', 'x'), 进展=('work', '尺寸识别', '搞定尺寸'), 结果补语=('part', 'add', '外壳', '--to', '尺寸识别=盖子压不住'), 得字句=('unknown', 'add', '立柱接得上', '--part', '尺寸识别')).items():
        r, s = go(*a); ok(f'{name}写得口语会退回，并给出改法', r != 0 and '改为' in s, s)
    ok('退回的一点都没写进去', json.dumps(pdd.load(base), ensure_ascii=False) == was); r, s = go('unknown', 'add', '装载率能否达到 80%，未验证', '--risk', '高', '--part', '尺寸识别'); ok('书面语正常登记', r == 0, s); r, s = go('part', 'add', '外壳扣紧', '--to', '尺寸识别=板厚'); go('plan', '外壳连接', '--step', '外壳扣紧=抗跌落强度', '--risk', '外壳扣紧=抗跌落强度未计算'); go('plan', '--ok'); go('work', '外壳扣紧', '计算')
    r, s = go('word'); ok('列得出看板上的全部文字', r == 0 and '外壳扣紧' in s and 'unk1' in s and '抗跌落强度未计算' in s, s); r, s = go('word', '外壳扣紧=外壳固定', 'unk1=装载率能否达到 80%，待试算', '外壳固定>尺寸识别=外壳板厚度'); d = pdd.load(base); P = {p['name']: p for p in d['parts']}
    ok('一次改写多处', r == 0 and set(P) == {'尺寸识别', '外壳固定'} and d['unknowns'][0]['text'] == '装载率能否达到 80%，待试算' and P['外壳固定']['to'] == [{'name': '尺寸识别', 'why': '外壳板厚度'}], (s, d['parts'])); ok('板块改名，计划和进度跟着改', d['plan']['steps'][0]['part'] == '外壳固定' and list(d['plan']['did']) == ['外壳固定'] and d['at']['now'] == '外壳固定', d['plan'])
    r, s = go('word', '1=识别构件外形与重量'); ok('计划步骤的文字按序号改', r == 0 and pdd.load(base)['plan']['steps'][0]['text'] == '识别构件外形与重量', s); was = json.dumps(pdd.load(base), ensure_ascii=False); r, s = go('word', 'unk1=能不能装满'); r2, s2 = go('word', 'unk99=试'); r3, s3 = go('word', '外壳固定=尺寸识别'); ok('改写也要过用语关；没有的编号、重名都要报', r and r2 and r3 and '改为' in s and 'unk99' in s2 and '重名' in s3 and json.dumps(pdd.load(base), ensure_ascii=False) == was, (s, s2, s3))
    r, s = go('reject', '这里怎么没对齐'); q = go('word', 'rej1=对齐偏差'); ok('用户的原话不许改写', q[0] != 0 and '原话' in q[1], q); ok('用户的原话照记，不改', r == 0, s)
    # 旧项目：以前写进去的口语，打开项目时由 AI 统一改写一次，不用用户开口
    HINT = '尚未统一为书面语'; r, s = go('status'); ok('新项目不提示', HINT not in s, s); f = os.path.join(base, 'pdd', 'pdd.json'); d = pdd.load(base); d.pop('worded', 0); d.pop('undo', 0)
    d['parts'][0]['name'] = '读箱单'; d['unknowns'] = [dict(id='unk1', text='一箱能不能装满', risk='高', status='没弄清', date='2026-12-01 10:00'), dict(id='unk2', text='尺寸数据缺失', risk='中', status='没弄清', date='2026-12-01 10:00')]; d['parts'] = [d['parts'][0], dict(id='part9', name='排箱', to=[dict(name='读箱单', why='盖子压不住')], items=[], date='2026-12-01 10:00')]; d['decisions'] = [dict(id='dec1', date='', by='用户', q='怎么排', a='先装的\n放上面', basis=[], status='有效', moved={'排箱': '多装一层'})]; d['checks'] = []; d['rejections'] = [dict(id='rej1', date='', on='', words='这里怎么没对齐', status='改好了')]; d['plan'] = dict(title='把箱子弄好', date='2026-12-01 10:00', ok='2026-12-01 10:00', steps=[dict(part='排箱', text='看得到每件')], made=[], links=[], asks=[], did={}); d['at'] = dict(now='', moved={}); d.pop('moves', 0); pdd.save(base, d)
    for a in (['status'], ['board'], ['work', '排箱', '计算装载率']): r, s = go(*a); ok(f'旧项目执行 {a[0]} 时提示统一一次，并给出处数', HINT in s and '处' in s and 'word' in s, s)
    r, s = go('check'); ok('运行检查时不插话', HINT not in s, s); d = pdd.load(base); d['at'] = dict(now='', moved={}); d['plan']['did'] = {}; pdd.save(base, d); old = json.dumps(pdd.load(base), ensure_ascii=False, sort_keys=True); r, s = go('word'); t = os.path.join(base, 'a.txt'); L = s.strip().splitlines(); ok('换行也列在一行里', 'dec1=先装的⏎放上面' in L, L)
    N = {'unk1=一箱能不能装满': 'unk1=装载率能否达标，未验证', '读箱单=读箱单': '读箱单=箱单读取', '排箱>读箱单=盖子压不住': '排箱>读箱单=抗跌落', 'dec1=先装的⏎放上面': 'dec1=先安装的构件⏎置于上层', 'dec1.q=怎么排': 'dec1.q=装箱排布方式'}
    open(t, 'w', encoding='utf-8').write('\n'.join(N.get(x, x) for x in L)); r, s = go('word', '--file', t); d = pdd.load(base); ok('整份写回，只算改过的', r == 0 and '5 处' in s, s); ok('写回的内容正确', d['unknowns'][0]['text'] == '装载率能否达标，未验证' and d['unknowns'][1]['text'] == '尺寸数据缺失' and d['decisions'][0]['a'] == '先安装的构件\n置于上层' and d['parts'][1]['to'] == [{'name': '箱单读取', 'why': '抗跌落'}] and d['rejections'][0]['words'] == '这里怎么没对齐', d)
    ok('没改完会列出剩下的，提示仍在', '把箱子弄好' in s and '看得到每件' in s and HINT in go('status')[1], s); r, s = go('word', '计划=完成装箱', '1=显示每件位置'); ok('改完就不再提示', r == 0 and HINT not in go('status')[1] and HINT not in go('board')[1], s)
    r, s = go('word', '--undo'); r2, s2 = go('word', '--undo'); d = pdd.load(base); [d.pop(k, 0) for k in ('worded', 'undo')]; ok('能逐次恢复原文，和改写前一模一样', r == r2 == 0 and json.dumps(d, ensure_ascii=False, sort_keys=True) == old, (s, s2)); ok('没有可恢复的要说明', go('word', '--undo')[0] != 0)
    ok('恢复之后不再自动提示，尊重用户的选择', HINT not in go('status')[1]); d = pdd.load(base); d.pop('worded', 0); pdd.save(base, d); r, s = go('word', '--ok'); ok('确认无需改写也只问一次', r == 0 and HINT not in go('status')[1], s); d = pdd.load(base); d.pop('worded', 0); d['unknowns'][0]['text'] = '装载率未验证'; d['parts'][1]['to'][0]['why'] = '尺寸'; d['decisions'][0]['q'] = '排布'; d['plan'].update(title='装箱', steps=[]); pdd.save(base, d); ok('旧项目本来就规范的，不打扰', HINT not in go('status')[1])
finally:
    try:
        with open(os.path.join(base, 'h', 'board.json'), encoding='utf-8') as f: import board; board.ask(json.load(f)['port'], '/quit', b'{}')
    except (OSError, ValueError): pass
    for _ in range(30):                                                        # 服务正在退出时还占着登记目录里的文件，等它放开再删
        pdd.wipe(base)
        if not os.path.exists(base): break
        time.sleep(.2)
print(f'{n} 项，没过 {len(bad)} 项' + ('：' + '、'.join(bad) if bad else '')); sys.exit(1 if bad else 0)
