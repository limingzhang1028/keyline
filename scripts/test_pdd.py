# -*- coding: utf-8 -*-
"""工具自测：python test_pdd.py。改了 pdd.py 或 guard.py 之后跑一遍，约十几秒。"""
import os; os.environ.setdefault('PDD_LANG', 'zh')                              # 查中文的表现，装的是英文版也一样
import json, os, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True; import heard, pdd; [os.environ.pop(k, 0) for k in heard.WHO]          # 自测常在某个会话里运行，不能认成那个会话
H = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; bad = []; n = 0
env = dict(os.environ, PYTHONIOENCODING='utf-8', PDD_HOME=tempfile.mkdtemp(prefix='pdd home '))  # 不写进用户的登记

def go(root, *a): p = subprocess.run([PY, os.path.join(H, 'pdd.py'), *a], cwd=root, env=env, capture_output=True); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
def hook(cwd, tool, **q): p = subprocess.run([PY, os.path.join(H, 'guard.py')], input=json.dumps(dict(cwd=cwd, tool_name=tool, tool_input=q)).encode(), env=env, capture_output=True); return p.returncode, p.stderr.decode('utf-8', 'replace')
def ok(name, cond, info=''):
    global n; n += 1
    if not cond: bad.append(name); print('没过', name, '|', str(info)[-400:])
def put(root, f, s): os.makedirs(os.path.dirname(os.path.join(root, f)) or root, exist_ok=True); open(os.path.join(root, f), 'w', encoding='utf-8', newline='\n').write(s)
def git(root, *a): return subprocess.run(['git', '-C', root, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], capture_output=True)
ASK = lambda t: dict(questions=[dict(question=t, options=[])])

def story(use_git):
    base = tempfile.mkdtemp(prefix='pdd test '); root = os.path.join(base, '新项目 R&D (试)'); os.makedirs(root); tag = 'git ' if use_git else '无git '
    try:
        ok(tag + '没有记录时钩子放行', hook(root, 'AskUserQuestion', **ASK('选哪个'))[0] == 0)
        two = dict(questions=ASK('选哪个')['questions'] * 2); r, s = hook(root, 'AskUserQuestion', **two); ok(tag + '一次问两件要拦', r == 2 and '一次只问一件' in s, s)
        ok(tag + '超长要拦', hook(root, 'AskUserQuestion', **ASK('长' * 301))[0] == 2); r, s = hook(root, 'AskUserQuestion', **ASK('chk2 是否符合要求')); ok(tag + '内部编号要拦', r == 2 and '书面' in s, s)
        ok(tag + '路径里带 pdd 不拦', hook(root, 'AskUserQuestion', **ASK(r'图在 D:\\我的文件\\R&D\\x\\pdd\\粗样\\三个方向.png，选哪个'))[0] == 0)
        ok(tag + '用斜杠连着写也算字数', hook(root, 'AskUserQuestion', **ASK('是/' + '长' * 301))[0] == 2)
        ok(tag + '用户自己的编号不拦', hook(root, 'AskUserQuestion', **ASK('按 D130 开孔，SC2 柱子和椽条 R1、R3、C2 不动，U1 改短，没查 D4。是否符合要求'))[0] == 0)
        if use_git: git(root, 'init', '-q')
        r, s = go(root, 'init', '--what', '把零件排到板上', '--who', '车间', '--done', '省板 10%'); ok(tag + 'init', r == 0 and '省板' in s, s)
        go(root, 'unknown', 'add', '界面样式', '--risk', '低'); r, s = go(root, 'unknown', 'add', '能否旋转 90 度，未验证', '--risk', '高'); ok(tag + '最没把握的排前面', s.index('90') < s.index('界面'), s)
        ok(tag + '没有检查时可以问', hook(root, 'AskUserQuestion', **ASK('选哪个样子'))[0] == 0)
        r2 = os.path.join(base, '只有口头决定'); os.makedirs(r2); go(r2, 'init', '--what', '记工'); _, w2 = go(r2, 'decide', '--q', '用什么', '--a', '手机'); ok(tag + '没有依据时提醒假定不算决定', '自行假定' in w2 and '--replace dec1' in w2, w2); _, w2 = go(r2, 'unknown', 'add', '默认用手机，为假定', '--risk', '高', '--replace', 'dec1'); D2 = pdd.load(r2); ok(tag + '误记的决定可改为待明确', [x['status'] for x in D2['decisions']] == ['作废'] and [x['risk'] for x in D2['unknowns']] == ['高'], w2); ok(tag + '没有东西可查时不拦', hook(r2, 'AskUserQuestion', **ASK('能贴一天的消息吗'))[0] == 0)
        put(root, 'in.json', json.dumps(dict(sheet=dict(w=100, h=50), note='旧')))
        r, s = go(root, 'decide', '--q', '板多大', '--a', '按 100×50', '--basis', 'in.json::json:sheet', '--close', 'unk2'); ok(tag + 'decide', 'dec1' in s and '没有写依据' not in s, s)
        ok(tag + '有依据的决定要先查', hook(root, 'AskUserQuestion', **ASK('选哪个样子'))[0] == 2)
        r, s = go(root, 'decide', '--q', 'x', '--a', 'y', '--basis', 'in.json::json:nope'); ok(tag + '依据取不到要报', r != 0 and '核对' in s, s)
        r, s = go(root, 'decide', '--q', 'x', '--a', 'y', '--basis', '用户口述'); ok(tag + '口头定的不用写依据', r != 0 and '去掉 --basis' in s, s)
        put(root, 'app.py', 'import json,sys,os\nd=json.load(open("in.json",encoding="utf-8"));k=2\no=sys.argv[1];json.dump({"used":round(d["sheet"]["w"]*k/3,3),"parts":[1,2,3]},open(os.path.join(o,"data.json"),"w"))\n')
        put(root, 'chk.py', 'import re,sys\ns=open(sys.argv[1] if len(sys.argv)>1 else "app.py",encoding="utf-8").read()\nsys.exit(0 if "k=3" in s else "系数不对")\n')
        r, s = go(root, 'check', 'add', '--title', '系数是 3', '--cmd', 'python chk.py', '--from', 'dec1'); ok(tag + '先写检查应当不通过', '拦得住' in s and '系数不对' in s, s)
        r, s = go(root, 'check'); ok(tag + '有不通过返回 1', r == 1 and '不通过  chk1' in s, s)
        r, s = hook(root, 'AskUserQuestion', **ASK('是否符合要求')); ok(tag + '没通过时拦住卡片', r == 2 and '没通过' in s, s)
        ok(tag + '写明没通过就能问', hook(root, 'AskUserQuestion', **ASK('有一条没通过，因为板不够大，你定'))[0] == 0)
        put(root, 'app.py', open(os.path.join(root, 'app.py'), encoding='utf-8').read().replace('k=2', 'k=3'))
        r, s = hook(root, 'AskUserQuestion', **ASK('是否符合要求')); ok(tag + '改过没重查要拦', r == 2 and '重新查' in s, s)
        r, s = go(root, 'check'); ok(tag + '改到通过', r == 0, s); r, s = hook(root, 'AskUserQuestion', **ASK('是否符合要求')); ok(tag + '通过后放行', r == 0, s)
        put(root, 'loop.py', 'import subprocess,sys\nif len(sys.argv)>1:\n    while True: pass\nsubprocess.run([sys.executable,"loop.py","x"])\n'); t0 = time.time()
        r, s = go(root, 'check', 'add', '--title', '死循环', '--cmd', 'python loop.py', '--from', 'dec1', '--timeout', '3'); ok(tag + '死循环到时停掉', time.time() - t0 < 12 and '超过 3 秒' in s, (time.time() - t0, s)); go(root, 'check', 'drop', 'chk2')
        r, s = go(root, 'check', 'add', '--title', '还没写的程序', '--cmd', 'python later.py'); ok(tag + '不写来源也能登记', r == 0 and 'chk2' in s, s); ok(tag + '没跑起来不算证明', '没跑起来' in s and '拦得住。接着' not in s, s)
        go(root, 'check'); put(root, 'later.py', 'import sys\nsys.exit("短 3 毫米" if len(sys.argv) > 1 else 0)\n'); r, s = go(root, 'check'); ok(tag + '写好后通过但仍提醒', r == 0 and '提醒    chk2' in s, s)
        r, s = go(root, 'check', 'prove', 'chk2', '--cmd', 'python nothere.py'); ok(tag + '证明时没跑起来不算', r == 1 and '不算数' in s, s)
        r, s = go(root, 'check', 'prove', 'chk2', '--cmd', 'python later.py bad'); ok(tag + '改坏一处能证明', r == 0 and '拦得住' in s, s); r, s = go(root, 'check'); ok(tag + '证明过不再提醒', '提醒' not in s, s)
        go(root, 'check', 'drop', 'chk2'); os.remove(os.path.join(root, 'later.py')); go(root, 'check')
        put(root, 'rnd.py', 'import random,sys,os\nopen(os.path.join(sys.argv[1],"a.txt"),"w").write(str(random.random()*1e6))\n')
        ok(tag + '两遍不一样的不收', go(root, 'see', 'add', '--title', '随机', '--make', 'python rnd.py {out}')[0] != 0)
        r, s = go(root, 'see', 'add', '--title', '排板结果', '--make', 'python app.py {out}', '--from', 'dec1'); ok(tag + 'see add', r == 0 and 'chk2' in s, s)
        r, s = go(root, 'check'); ok(tag + '没看过算待确认', r == 0 and '待确认' in s, s)
        r, s = hook(root, 'Bash', command='git add -A && git push origin main'); ok(tag + '没看过不能推送', r == 2 and '还没看过' in s, s)
        ok(tag + '别的命令不管', hook(root, 'Bash', command='git status && echo push')[0] == 0); ok(tag + '引号里的不算', hook(root, 'Bash', command='echo "git push"')[0] == 0); ok(tag + 'git -C 也认', hook(base, 'Bash', command=f'git -C "{root}" push')[0] == 2)
        r, s = go(root, 'card', '--text', '排好了，是否符合要求？', '--picture', 'no.png'); ok(tag + '卡片缺项要报', r == 1 and '未检查' in s and '图不存在' in s, s)
        ok(tag + '卡片超长要报', '超过 300' in go(root, 'card', '--text', '长' * 301, '--no-picture', '样例')[1]); put(root, 'p.png', 'x')
        go(root, 'check'); r, s = go(root, 'card', '--text', '排好了，用了 100。没查：转角。是否符合要求？', '--picture', 'p.png'); ok(tag + '合格的卡片', r == 0, s)
        r, s = hook(root, 'AskUserQuestion', **ASK('排好了，是否符合要求')); ok(tag + '请确认却没说没查什么要拦', r == 2 and '没说没查什么' in s, s); ok(tag + '没问题不算说了', hook(root, 'AskUserQuestion', **ASK('排好了。没问题，就这样做'))[0] == 2)
        ok(tag + '说了没查什么就放行', hook(root, 'AskUserQuestion', **ASK('排好了，没查转角。是否符合要求'))[0] == 0); ok(tag + '问别的决定不拦', hook(root, 'AskUserQuestion', **ASK('板子用哪一种'))[0] == 0)
        ok(tag + '没测过也算写明', go(root, 'card', '--text', '数是编的，没用真实清单测过。是否符合要求？', '--picture', 'p.png')[0] == 0); r, s = go(root, 'card', '--text', '没查转角。是否符合要求？另外清单能给我吗？', '--picture', 'p.png'); ok(tag + '问两件要报', r == 1 and '不止一件' in s, s)
        r, s = go(root, 'reject', '零件 3 放反了', '--on', 'chk2'); ok(tag + '否决', 'rej1' in s, s); r, s = go(root, 'confirm', 'chk2', '--note', '对'); ok(tag + '否决没落实不能确认', r != 0 and 'rej1' in s, s)
        r, s = go(root, 'check'); ok(tag + '否决没写检查算不通过', r == 1 and 'rej1' in s, s)
        put(root, 'c2.py', 'import sys\nsys.exit(0 if "[3,2,1]" in open("app.py",encoding="utf-8").read() else "零件 3 还是反的")\n'); go(root, 'check', 'add', '--title', '零件 3 朝向', '--cmd', 'python c2.py', '--from', 'rej1')
        put(root, 'app.py', open(os.path.join(root, 'app.py'), encoding='utf-8').read().replace('[1,2,3]', '[3,2,1]')); ok(tag + '改好后都通过', go(root, 'check')[0] == 0)
        r, s = go(root, 'confirm', 'chk2', '--note', '对'); ok(tag + '改好后能确认', r == 0, s); r, s = go(root, 'check'); ok(tag + '确认后通过', r == 0 and '待确认 0' in s, s)
        if use_git: git(root, 'add', '-A'); git(root, 'commit', '-qm', 'x'); ok(tag + '提交本身不算改动', hook(root, 'Bash', command='git push')[0] == 0, hook(root, 'Bash', command='git push'))
        put(root, 'in.json', json.dumps(dict(sheet=dict(w=100, h=50), note='新'))); r, s = go(root, 'check'); ok(tag + '依据别处变不报', r == 0, s)
        put(root, 'in.json', json.dumps(dict(sheet=dict(w=120, h=50), note='新'))); r, s = go(root, 'check'); ok(tag + '依据变了报', r == 1 and 'dec1 依据变了' in s, s); ok(tag + '确认过的样子变了报', '和用户确认过的样子不同' in s and '100.0 → 120.0' in s, s)
        put(root, 'in.json', json.dumps(dict(sheet=dict(w=100.001, h=50), note='新'))); r, s = go(root, 'renew', 'dec1'); r, s = go(root, 'check'); ok(tag + '小数点后的差不误报', r == 0, s)
        r, s = go(root, 'check', 'add', '--title', '本来就对', '--cmd', 'python chk.py', '--from', 'dec1'); ok(tag + '一上来就通过要提醒', '证明不了' in s, s)
        put(root, 'broken.py', 'k=1'); ok(tag + 'prove 拦得住', go(root, 'check', 'prove', 'chk4', '--cmd', 'python chk.py broken.py')[0] == 0); ok(tag + 'prove 拦不住要报', go(root, 'check', 'prove', 'chk4', '--cmd', 'python chk.py app.py')[0] == 1)
        r, s = go(root, 'reject', '字写到框外面去了'); ok(tag + '没登记过的毛病也能记', r == 0 and 'rej2' in s, s); ok(tag + '没写检查前算不通过', go(root, 'check')[0] == 1)
        put(root, 'c6.py', 'import sys,os;sys.exit(0 if os.path.exists("fixed") else "出框 12")\n'); go(root, 'check', 'add', '--title', '字在框内', '--cmd', 'python c6.py', '--from', 'rej2'); ok(tag + '写了还没改好仍不通过', go(root, 'check')[0] == 1); put(root, 'fixed', ''); r, s = go(root, 'check'); ok(tag + '改好后自动算改好', r == 0 and json.load(open(os.path.join(root, 'pdd/pdd.json'), encoding='utf-8'))['rejections'][-1]['status'] == '改好了', s)
        put(root, 'c5.py', 'import sys;sys.exit("板子不够")\n'); go(root, 'check', 'add', '--title', '已知冲突', '--cmd', 'python c5.py', '--from', 'dec1'); ok(tag + '冲突先不通过', go(root, 'check')[0] == 1); go(root, 'decide', '--q', '冲突', '--a', '先不管'); go(root, 'accept', 'chk6', '--by', 'dec2')
        r, s = go(root, 'check'); ok(tag + '认下后不拦但仍列出', r == 0 and '已认下  chk6' in s, s)
        for i in range(3): go(root, 'queue', 'add', f'卡{i}')
        r, s = go(root, 'queue', 'add', '第四张'); ok(tag + '最多攒 3 张', r == 1 and '停下来' in s, s); ok(tag + '有攒着的卡不能推送', '攒着的卡' in hook(root, 'PowerShell', command='git push')[1])
        r, s = go(root, 'status'); ok(tag + 'status 一屏', r == 0 and len(s.splitlines()) < 25 and '把零件排到板上' in s, s)
        try:
            from PIL import Image
            put(root, 'img.py', 'import sys,os\nfrom PIL import Image\ni=Image.new("RGB",(200,100),"white");i.paste((200,30,30),(20,20,20+int(open("w.txt").read()),60));i.save(os.path.join(sys.argv[1],"v.png"))\n'); put(root, 'w.txt', '50')
            go(root, 'see', 'add', '--title', '画面', '--make', 'python img.py {out}'); go(root, 'confirm', 'chk7', '--note', '对'); ok(tag + '画面没变', go(root, 'check', 'run', 'chk7')[0] == 0); put(root, 'w.txt', '80'); r, s = go(root, 'check', 'run', 'chk7'); ok(tag + '画面变了报', r == 1 and '画面有' in s, s)
        except ImportError: print('没有 Pillow，跳过图片比对')
    finally: pdd.wipe(base); ok(tag + '自测不留垃圾', not os.path.exists(base))

import ast, collections, types; twice = [(f, k) for f in ('pdd.py', 'board.py', 'overview.py', 'live.py', 'guard.py', 'window.py') for k, c in collections.Counter(x.name for x in ast.parse(open(os.path.join(H, f), encoding='utf-8').read()).body if isinstance(x, (ast.FunctionDef, ast.ClassDef))).items() if c > 1]; ok('同一个文件里没有重名的函数，否则后写的会顶掉先写的', not twice, twice)
clash = [x for x in pdd.main.__code__.co_varnames if isinstance(getattr(pdd, x, None), types.FunctionType)]; ok('命令里的变量不与函数重名，否则用到该函数的其他命令会中断', not clash, clash)
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(2) as pool: list(pool.map(story, (True, False)))
try: # 关掉自测开起来的看板服务
    with open(os.path.join(env['PDD_HOME'], 'board.json'), encoding='utf-8') as f: import board; board.ask(json.load(f)['port'], '/quit', b'{}')
except (OSError, ValueError, KeyError): pass
time.sleep(.6); pdd.wipe(env['PDD_HOME'])
print(f'{n} 项，没过 {len(bad)} 项' + ('：' + '、'.join(bad) if bad else '')); sys.exit(1 if bad else 0)
