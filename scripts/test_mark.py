# -*- coding: utf-8 -*-
"""“只用看板”的自测：python test_mark.py。论文、方案这类不写代码的项目没有检查可跑，进展由 AI 标注，已确认的要附用户原话。改了 pdd.py 的 mark、overview.py 的 status 之后跑一遍。界面部分要有 playwright 和 Edge。"""
import os; os.environ.setdefault('PDD_LANG', 'zh')                              # 查中文的表现，装的是英文版也一样
import json, os, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True; sys.stdout.reconfigure(encoding='utf-8')
H = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; bad = []; n = 0; base = tempfile.mkdtemp(prefix='pdd mark '); os.environ.update(PDD_HOME=os.path.join(base, '登记'), PDD_BROWSER='none'); os.environ.pop('CODEX_THREAD_ID', None); env = dict(os.environ, PYTHONIOENCODING='utf-8'); r = os.path.join(base, '学位论文 R&D'); os.makedirs(r); sys.path.insert(0, H); import board, guard, pdd
def ok(name, cond, info=''):
    global n; n += 1
    if not cond: bad.append(name); print('没过', name, '|', str(info)[-420:])
def go(*a): p = subprocess.run([PY, os.path.join(H, 'pdd.py'), *a], cwd=r, env=env, capture_output=True); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
def part(name): m = board.model(r); p = next(x for x in m['parts'] if x['name'] == name); return p['status'], p['look'], [i for i in m['items'] if i['part'] == name]
try:
    go('init', '--what', '用户手册修订', '--short', '手册修订'); [go('part', 'add', *x) for x in (('创新点一',), ('第三章 试验', '--to', '创新点一=提供试验依据'), ('第四章 模型', '--to', '创新点一=提供理论依据'), ('第五章 验证',))]
    ok('没写名称时用文件夹名', board.model(r)['name'] == '学位论文 R&D', board.model(r)['name']); go('init', '--name', '用户手册'); board.register(r); ok('可以另写看板上显示的名称，目标不变', board.model(r)['name'] == '用户手册' and [x['name'] for x in board.everyone()] == ['用户手册'] and board.model(r)['goal']['what'] == '用户手册修订', board.model(r)['name'])
    c, t = go('mark', '第三章 试验', '修改中', '压缩文献综述'); ok('可以标注一块的进展', c == 0 and '第三章 试验' in t and '修改中' in t, t); s = part('第三章 试验'); ok('看板显示标注的状态和说明', s[:2] == ('修改中', 'o') and [i['text'] for i in s[2]] == ['压缩文献综述'], s)
    c, t = go('mark', '第三章 试验', '已确认', '结构调整完成'); ok('没有用户原话不能标为已确认', c and '原话' in t and part('第三章 试验')[0] == '修改中', t); c, t = go('mark', '第三章 试验', '已确认', '结构调整完成', '--note', '第三章就这样'); s = part('第三章 试验'); ok('附上原话后为已确认，较早的进展归为旧记录', c == 0 and s[:2] == ('已确认', 'g') and [i.get('old') for i in s[2]] == [True, False] and s[2][1]['by'] == '第三章就这样', (t, s))
    go('mark', '第四章 模型', '已完成'); ok('已完成显示为尚未确认', part('第四章 模型')[:2] == ('已完成，未确认', 'b'), part('第四章 模型')); ok('没标注的仍为未开始', part('第五章 验证')[0] == '未开始', part('第五章 验证')); c, t = go('mark', '第九章', '修改中'); ok('没有这一块时列出现有的', c and '第三章 试验' in t, t); c, t = go('mark', '第五章 验证', '修改中', '误差能不能压住，没把握'); ok('说明同样要求书面语', c and part('第五章 验证')[0] == '未开始', t)
    c, t = go('mark', '第五章 验证', '待确认', '补充误差分析'); c2, t2 = go('work', '创新点一', '核对依据'); ok('不催着登记成果和出卡', '出卡' not in t + t2 and '登记成果' not in t + t2, t + t2); q = lambda x: guard.judge(dict(tool_name='AskUserQuestion', cwd=r, tool_input=dict(questions=[dict(question=x, options=[dict(label='合适'), dict(label='需要调整')])]))); ok('提问不要求先跑检查、先出小全貌', q('第五章的误差分析是否合适？') == '', q('第五章的误差分析是否合适？'))
    c, t = go('word'); ok('进展的文字可以统一改写，用户原话不列', 'mark1=压缩文献综述' in t and '就这样' not in t, t); go('word', 'mark1=精简文献综述'); ok('改写生效', part('第三章 试验')[2][0]['text'] == '精简文献综述', part('第三章 试验')[2])
    go('plan', '送审前修改', '--step', '第三章 试验=精简综述', '--step', '第五章 验证=补充误差分析', '--ok'); time.sleep(1); go('mark', '第五章 验证', '已完成', '误差分析已补充'); go('mark', '创新点一', '待确认', '表述待审阅'); L = board.model(r)['plan']['steps']; ok('有计划时，步骤跟着标注走', [(x['part'], x['state']) for x in L][1] == ('第五章 验证', 'done'), L)
    open(os.path.join(r, '查.py'), 'w', encoding='utf-8').write('import sys; sys.exit(0)'); go('check', 'add', '--title', '公式编号连续', '--cmd', 'python 查.py', '--not-checked', '附录', '--part', '第四章 模型'); go('check'); c, t = go('mark', '第四章 模型', '修改中'); ok('登记过检查的块不能手工标注，状态由检查得出', c and '检查' in t and part('第四章 模型')[0] == '已完成，未确认', (t, part('第四章 模型')))
    try: from playwright.sync_api import sync_playwright
    except ImportError: sync_playwright = None; print('没装 playwright，界面部分没有跑')
    if sync_playwright:
        go('board'); p = board.read('board.json')['port']
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel='msedge'); g = b.new_page(viewport=dict(width=1360, height=860)); err = []; g.on('pageerror', lambda e: err.append(str(e))); g.goto(f'http://localhost:{p}/p/{board.key(r)}/'); g.locator('.card').first.wait_for(); g.wait_for_timeout(500); g.locator('.card', has_text='第三章').first.click(); g.wait_for_timeout(900); ok('侧栏写明待确认，不称新成果；标题为项目名称', '新成果' not in g.locator('#rail').inner_text() and g.title().endswith('用户手册 · Keyline'), (g.title(), g.locator('#rail').inner_text())); t = g.locator('.fc').inner_text(); ok('放大后列出进展', '进展 2' in t and '结构调整完成' in t and '精简文献综述' in t, t); g.locator('.rc', has_text='结构调整完成').click(); g.wait_for_timeout(300); t = g.locator('#rail').inner_text(); ok('点开一条能看到用户意见', '第三章就这样' in t and '用户意见' in t, t); g.locator('#play').click(); g.wait_for_timeout(1500); ok('回放和页面都没有报错', not err, err); b.close()
finally:
    p = board.read('board.json').get('port'); p and board.ask(p, '/quit', b'{}'); time.sleep(1); pdd.wipe(base)
print(f'{n} 项，没过 {len(bad)} 项' + ('：' + '、'.join(bad) if bad else '')); sys.exit(1 if bad else 0)
