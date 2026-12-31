# -*- coding: utf-8 -*-
"""Keyline 的记录与检查工具。只用标准库；比对图片时有 Pillow 就按像素比，没有就按文件比。

记录都在项目的 pdd/ 里：pdd.json（目标、还不知道的事、决定、否决、检查、攒着的卡），seen/（用户确认过的样子）。

  pdd.py init --what 做什么 --who 给谁用 --done 怎样算成 --short 八个字以内的目标
  pdd.py unknown add 事情 [--risk 高|中|低]        unknown close unk1 [--by dec1]
  pdd.py decide --q 问题 --a 决定 [--basis 文件[::取哪部分]] [--close unk1] [--from rej1] [--moved 另一块=怎么变] [--replace dec1]
  pdd.py check add --title 标题 --cmd 命令 [--from dec1] [--not-checked 没查的事]   先写检查，这时应当不通过
  pdd.py check prove chk1 --cmd 命令                 现在就通过的检查，用改坏的样子证明它拦得住
  pdd.py see add --title 标题 --make 命令           命令里用 {out} 表示输出文件夹，例如 python 出图.py {out}/结果.png
  pdd.py check                                     全查一遍；有不通过的返回 1
  pdd.py card --text 卡片文字 --picture 图 [--part 块 --moved 另一块=怎么变]   交卡之前过一遍；分过块的会把小全貌拼在图上方
  pdd.py part add 名称 [--to 影响谁=影响什么]        把项目分成 4 到 8 块，按用户看得懂的成果分；--to 可以写多个
  pdd.py part put 名称 chk2 unk3 dec1              把记录归到这一块。登记时直接带 --part 名称 也行
  pdd.py part pic 名称 chk2/外观.png [--crop 0.6,0.1,0.3,0.3]   这一块用哪张画面；裁剪写左、上、宽、高，占整张的比例
  pdd.py part list | part drop 名称
  pdd.py board [--show]                            打开看板：能点能拖的关系图，记录一变自己更新，给出网址。--show：用户关过窗口、现在要看
  pdd.py work 名称 这一步要做什么                    动手之前说一声，看板上这一块会亮起来
  pdd.py shot 页面.html 图.png [--size 1280x860]    把项目里的页面或本机服务的网址截成图，沙箱里也能用
  pdd.py map [--now 块 --moved 另一块=怎么变]        没有浏览器面板时用：把全貌画成一张图
  pdd.py confirm chk2 --note 用户原话                 用户确认：当前样子存成基准。推送、继续这类要求不算确认
  pdd.py reject 用户原话 [--on chk2]                  用户说不对：记下，写成检查之前不能再交
  pdd.py accept chk3 --by dec4                         用户认下的已知问题，不再拦
  pdd.py renew dec1                                  依据变了，核对过不影响
  pdd.py queue add 题目 | queue done ask1            不急的卡先攒着，最多 3 张
  pdd.py mark 块名 修改中 [说明] [--note 用户原话]    不写代码的项目只用看板时：标明一块的进展，见 references/只用看板.md
  pdd.py ask 问题 [--option 选项 …]                 在聊天中提问之前核对一遍，并在看板上标示待答复；有提问框的环境不用
  pdd.py status                                    一屏看完现在的情况

--basis 的“取哪部分”：json:键.键.*.键　或　re:正则　或　line:起-止。只记用到的那部分，文件别处改动不算依据变了。
命令都在项目根目录执行；{py} 代表当前 Python。
"""
import argparse, contextlib, fnmatch, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lang; from lang import T, most, words; from live import put

QUEUE_MAX = 3
SAID = '没(?!问题).{0,10}[查试测做验核]|未.{0,6}[查试测做验核]|都查过|均已.{0,4}[查试测验核]' + r'|(?i:\bnot (?:yet )?(?:been )?(?:checked|verified|tested|covered|measured|confirmed)\b|\bun(?:checked|verified|tested)\b|\b(?:everything|all(?: items)?) (?:has been |have been |was |were )?(?:checked|verified|tested)\b)'       # 写明了没查什么
PLAN = '计划|框架|先后|顺序|划分|板块|这样分|分成|几块' + r'|(?i:\b(?:plan|framework|breakdown|order|sequence|blocks?|scope)\b)'                                       # 在问初步计划对不对
YESNO = '对吗|对不对|行吗|行不行|可以吗|好吗|合适吗|满意|确认|就这样|没问题|审阅|无误|是否(?:符合|正确|合适|满足|可行|可以|认可|同意|通过)' + r'|(?i:\b(?:looks?|(?:is|are) (?:it|they|everything|(?:this|that|these|those|the|your)(?: [\w-]+){0,5}?)) (?:all )?(?:right|good|fine|ok(?:ay)?|correct|acceptable|satisfactory|as expected)\b|\b(?:confirm|approve|sign off|acceptable|satisfied|happy with)\b|\bmeets? (?:the|your) (?:needs|requirements?|expectations?)\b|\bany (?:changes|corrections|objections)\b)'       # 在请用户确认成果
SKIP = {'.git', 'node_modules', '.venv', 'venv', '__pycache__', '.pytest_cache', 'dist', 'build'}


# ---------------------------------------------------------------- 记录
def find_root(start=None):
    p = os.path.abspath(start or os.getcwd())
    while True:
        if os.path.exists(os.path.join(p, 'pdd', 'pdd.json')): return p
        q = os.path.dirname(p)
        if q == p: return None
        p = q

def need_root():
    r = find_root()
    if not r: sys.exit(T('这里还没有 pdd/ 记录。先在项目根目录执行 init。'))
    return r

def load(root):
    with open(os.path.join(root, 'pdd', 'pdd.json'), encoding='utf-8') as f: d = json.load(f)
    d.setdefault('parts', []); d.setdefault('marks', []); return lang.unpack(d)

def save(root, d):
    p = os.path.join(root, 'pdd', 'pdd.json'); t = p + '.tmp'
    with open(t, 'w', encoding='utf-8', newline='\n') as f: json.dump(lang.pack(d), f, ensure_ascii=False, indent=1); f.write('\n')
    put(t, p)

def part_of(d, name):
    for p in d['parts']:
        if p['name'] == name: return p
    sys.exit(T('没有“{0}”这一块。', name) + (T('现有的：{0}', T("、").join(p["name"] for p in d["parts"])) if d['parts'] else T('还没分块，先用 part add 分成 4 到 8 块。')))

def put_in(d, name, ids):
    p = part_of(d, name)
    for i in ids:
        get(d, i)
        for q in d['parts']:
            if i in q['items']: q['items'].remove(i)
        p['items'].append(i)

def file_under(d, x, name, src=()):
    """新登记的记录归到哪一块；没写就跟着它的来源走，都没有就提醒"""
    if name: put_in(d, name, [x['id']]); return ''
    for p in d['parts']:
        if any(i in p['items'] for i in src): p['items'].append(x['id']); return ''
    return T('\n没说属于哪一块，全貌上看不到它：part put 名称 {0}', x["id"]) if d['parts'] else ''

def pairs(L):
    """“成本和售价=贵了 3,000” 拆成名字和说明"""
    return {a.strip(): b.strip() for a, _, b in (re.sub('＝', '=', x, count=1).partition('=') for x in L or [])}

def told(L):
    """--to、--moved 要写明传递或影响了什么，不然看板上那条线没有文字"""
    m = pairs(L); k = next((k for k, v in m.items() if not v), ''); k and sys.exit(T('请写明影响了什么，例如“{0}=每套增加 80”。不写，看板上的这条线就没有文字', k)); return m

def new_id(items, k): return k + str(1 + max([int(re.sub(r'\D', '', x['id'])) for x in items] or [0]))

def get(d, i):
    for k in ('unknowns', 'decisions', 'rejections', 'checks', 'queue', 'marks'):
        for x in d[k]:
            if x['id'] == i: return x
    sys.exit(T('没有 {0}。用 status 看现有的编号。', i))

def now(): return time.strftime('%Y-%m-%d %H:%M')

def wipe(p):
    """删自己建的文件夹；git 的只读文件先改成可写再删"""
    def again(f, q, _):
        try: os.chmod(q, 0o700); f(q)
        except OSError: pass
    if p and os.path.isdir(p): shutil.rmtree(p, **{'onexc' if sys.version_info >= (3, 12) else 'onerror': again})

def scratch(prefix):
    """临时文件夹。Windows 上不用 mkdtemp：Python 3.13 起它不继承上级权限，沙箱里的程序写不进去"""
    if os.name != 'nt': return tempfile.mkdtemp(prefix=prefix)
    p = os.path.join(tempfile.gettempdir(), prefix + os.urandom(6).hex()); os.mkdir(p); return p


# 看板、卡片上给用户看的文字按正式文档写。这些说法一出现就退回，并给出改法
CASUAL = [('能不能', '能否'), ('会不会', '是否会'), ('要不要', '是否需要'), ('是不是', '是否'), ('有没有', '有无'), ('对不对', '是否正确'), ('行不行', '是否可行'), ('好不好', '是否合适'), ('[对行好]吗|可以吗', '是否符合要求'), ('怎么样', '效果如何'), ('怎么', '如何'), ('为啥|干嘛', '为何'), ('啥', '何种'),
          ('弄清楚?', '明确'), ('搞定|弄好', '完成'), ('[搞弄]', '处理'), ('认得出|(?<!确)认出来?', '识别'), ('看得[到出清]', '可见'), ('没把握', '不确定'), ('悬着', '待明确'), ('点头', '批准'), ('毛病', '问题'), ('五花八门', '不统一'), ('干活', '作业'), ('拿给', '提交'), ('顺手', '一并'), ('照着', '按照'), ('扛', '承受'),
          ('[推掀接装放认看压拉撑塞够用拧]不(?:动|起|掉|上|下|住|出|清|到|了|着|开)|[接装放认压拉撑够做拼]得(?:上|下|住|出|到|起|了|动|清|着)', '~书面说法，例如“不可见”“无法安装”“承载力不足”')]
CASUAL_EN = [(r"(?i)\b(?:gonna|wanna|gotta|kinda|sorta|dunno|ain't)\b", '~the standard form'), (r'(?i)\b(?:stuff|thingy|things like (?:that|this))\b', '~the specific item'), (r'(?i)\b(?:super|totally|awfully|pretty) (?:much|easy|simple|fast|quick|slow|hard|nice|good|great|bad|big|small|cheap|clear|useful|important|fine|wrong|broken|annoying)\b', '~a measurable statement'), (r'(?i)\b(?:awesome|crappy|lousy|fishy|janky)\b', '~the specific property'),
             (r'(?i)\b(?:mess(?:ed|es)? up|screwed up|busted|borked|nuked?)\b', '~the specific defect'), (r'(?i)\ba (?:whole )?bunch of\b', '~a number'), (r'(?i)\b(?:figure|suss) out\b', 'determine'), (r'(?i)\b(?:no clue|no idea|not (?:so |too |really )?sure|iffy|up in the air)\b', 'unverified'), (r'(?i)\b(?:good to go|a no-brainer|piece of cake|the elephant in the room|low-hanging fruit)\b', '~a plain technical statement')]          # 只列不会和术语混淆的：cool、ton of、loads of 在工程里有正经用法
def casual(s):
    """口语说法和改法。引号里引用的原话不算"""
    s = re.sub(r'“[^”]*”|「[^」]*」|"[^"]*"', '', s or ''); L = []
    for p, w in CASUAL if lang.CJK.search(s) else CASUAL_EN:
        m = re.search(p, s)
        if m: L.append(T('“{0}”改为', m[0]) + (w[1:] if w[0] == '~' else T('“{0}”', w))); s = re.sub(p, '', s)
    return L

def formal(*texts):
    """登记到看板上的文字先过这一关，不过就什么都不写"""
    L = [x for t in texts for x in casual(t)]
    if L: sys.exit(T('用语偏口语：{0}。看板上的文字按正式文档写，改好再执行一次', T("，").join(dict.fromkeys(L))))

def wording(s):
    """给用户看的话有没有毛病：太长、带内部说法、太口语"""
    s = re.sub(r'(?:[A-Za-z]:[\\/]|(?<!\S)~?/(?=[A-Za-z]))[^\s，。；、（）"\'<>|]*', '', s)          # 文件路径不算字数，也不算内部说法
    why = []; n = words(s); j = sorted(set(re.findall(r'(?<![A-Za-z0-9])(?:chk|dec|rej|unk|ask)\d{1,3}(?![A-Za-z0-9])|\bpdd(?:\.py)?\b|预检|钩子|see add|check add', s)))
    if n > most('card'): why.append(T('{0} 字，超过 {1}。不要硬删，拆成两件事', n, most('card')))
    if j: why.append(T('用户看不懂的内部说法：{0}。改为用户能理解的书面表述，不提流程和工具', T("、").join(j)))
    if casual(s): why.append(T('用语偏口语：') + T('，').join(casual(s)))
    return why


# ---------------------------------------------------------------- 依据：只取用到的那部分内容
def take(root, spec):
    path, _, part = spec.partition('::'); p = os.path.join(root, path)
    if not os.path.exists(p): return None
    if not part:
        h = hashlib.md5()
        with open(p, 'rb') as f:
            for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
        return h.hexdigest()
    with open(p, encoding='utf-8-sig', errors='replace') as f: s = f.read()
    kind, _, arg = part.partition(':')
    if kind == 'json':
        v = [json.loads(s)]
        for k in arg.split('.'):
            w = []
            for x in v:
                if k == '*': w += list(x.values()) if isinstance(x, dict) else list(x)
                elif isinstance(x, list) and k.lstrip('-').isdigit() and -len(x) <= int(k) < len(x): w.append(x[int(k)])
                elif isinstance(x, dict) and k in x: w.append(x[k])
            v = w
        got = json.dumps(v, ensure_ascii=False, sort_keys=True) if v else ''
    elif kind == 're': got = '\n'.join(m.group(0) for m in re.finditer(arg, s))
    elif kind == 'line': a, _, b = arg.partition('-'); got = '\n'.join(s.splitlines()[int(a) - 1:int(b or a)])
    else: sys.exit(T('依据的取法不认识：{0}。可用 json: re: line:', part))
    return hashlib.md5(got.encode('utf-8')).hexdigest() if got else None

def basis(root, specs):
    out = []
    for s in specs or []:
        h = take(root, s)
        if h is None:
            f = s.partition('::')[0]
            sys.exit(T('依据取不到内容：{0}\n', s) + (T('{0} 里没有要取的那部分，核对“::”后面的取法。', f) if os.path.exists(os.path.join(root, f)) else T('依据要指到项目里的文件，例如 图纸.json::json:孔.*.位置。用户口头定的没有文件可指，去掉 --basis，直接写进 --a。')))
        out.append({'spec': s, 'md5': h})
    return out

def stale(root, x): return [b['spec'] for b in x.get('basis') or [] if take(root, b['spec']) != b['md5']]


# ---------------------------------------------------------------- 执行命令、比对样子
def leash(p):
    """Antigravity 的沙箱里 taskkill 会一直卡住，改用作业对象：它之后起的程序都归在里面，能一起停"""
    if os.name != 'nt' or not os.environ.get('ANTIGRAVITY_AGENT'): return None
    import ctypes; k = ctypes.windll.kernel32; k.CreateJobObjectW.restype = ctypes.c_void_p; j = k.CreateJobObjectW(None, None)
    return ctypes.c_void_p(j) if j and k.AssignProcessToJobObject(ctypes.c_void_p(j), ctypes.c_void_p(int(p._handle))) else None

def stop(p, j=None):
    """连同它起的程序一起停掉"""
    if j: import ctypes; ctypes.windll.kernel32.TerminateJobObject(j, 1); ctypes.windll.kernel32.CloseHandle(j)
    elif p.poll() is None and os.name == 'nt': subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif p.poll() is None and os.getpgid(p.pid) == p.pid: os.killpg(p.pid, 9)
    if p.poll() is None: p.kill()
    p.wait()

def sweep(root):
    """Antigravity 的沙箱里，测试用的浏览器写不了自己的目录，会在项目里留下 debug.log。整份都是浏览器日志格式的才清掉"""
    if not os.environ.get('ANTIGRAVITY_AGENT'): return
    f = os.path.join(root, 'debug.log')
    try:
        with open(f, encoding='utf-8', errors='replace') as g: L = [x for x in g.read(2000000).splitlines() if x.strip()]
        if L and all(re.match(r'\[(\d+:\d+:)?\d{4}/\d{6}\.\d+:(VERBOSE\d*|INFO|WARNING|ERROR|FATAL):[^\]]+\.cc:\d+\]', x) for x in L): os.remove(f)
    except OSError: pass

def named(d):
    """多数 Linux 和 macOS 上没有 python 这个命令，只有 python3：在 d 里放一个同名的转发脚本，检查命令写 python 也能跑。返回要用的 PATH"""
    f = os.path.join(d, 'python')
    with open(f, 'w', encoding='utf-8') as g: g.write(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
    os.chmod(f, 0o755); return d + os.pathsep + os.environ.get('PATH', '')

def run(root, cmd, timeout=120, out=None):
    cmd = re.sub(r'^pdd(?=\s)', lambda m: '{py} "' + os.path.abspath(__file__) + '"', cmd.strip()); cmd = cmd.replace('{py}', f'"{sys.executable}"').replace('{out}', f'"{out}"' if out else '')
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'); env.pop('ANTIGRAVITY_CONVERSATION_ID', None)      # 检查和出图里的截图不是给用户看的，不往会话目录里放
    a = f'cmd /d /s /c "{cmd}"' if os.name == 'nt' else ['/bin/sh', '-c', cmd]          # /d：不受本机命令行自动脚本影响
    with (contextlib.nullcontext() if os.name == 'nt' or shutil.which('python') else tempfile.TemporaryDirectory(prefix='pdd-')) as d, tempfile.TemporaryFile() as f:                       # 输出写文件不走管道：超时后里层程序还占着管道，会一直等下去
        if d: env['PATH'] = named(d)
        p = subprocess.Popen(a, cwd=root, env=env, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=os.name != 'nt')
        j = leash(p)
        try: r = p.wait(timeout); note = ''
        except subprocess.TimeoutExpired: r, note = 124, T('超过 {0} 秒没有结束，已停掉', timeout); stop(p, j)
        f.seek(0); b = f.read()
    sweep(root)
    try: s = b.decode('utf-8')
    except UnicodeDecodeError: s = b.decode('gbk', 'replace')
    return r, (s.strip() + '\n' + note).strip()

def broken(s):
    """检查自己没跑起来：缺程序、缺模块、语法错。这种不通过，不能证明它拦得住"""
    return bool(re.search(r"can't open file|No module named|SyntaxError|IndentationError|Cannot find module|不是内部或外部命令|is not recognized as an internal|command not found", s))

def flat(v, p=''):
    if isinstance(v, dict):
        for k in v: yield from flat(v[k], f'{p}.{k}' if p else str(k))
    elif isinstance(v, list):
        yield p + '#', len(v)
        for i, x in enumerate(v): yield from flat(x, f'{p}[{i}]')
    else: yield p, v

def near(a, b, tol):
    if isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float)) or not isinstance(b, (int, float)): return a == b
    return abs(a - b) <= max(tol, 1e-9 * max(abs(a), abs(b)))

def differ(old, new, tol, pix):
    """两份文件不一样时返回一句话，一样返回 None"""
    e = os.path.splitext(old)[1].lower()
    if e in ('.png', '.jpg', '.jpeg', '.bmp', '.webp'):
        try: from PIL import Image, ImageChops
        except ImportError: Image = None
        if Image:
            a, b = Image.open(old).convert('RGB'), Image.open(new).convert('RGB')
            if a.size != b.size: return T('图片大小由 {0}×{1} 变成 {2}×{3}', a.size[0], a.size[1], b.size[0], b.size[1])
            h = ImageChops.difference(a, b).convert('L').histogram(); r = sum(h[25:]) / (a.size[0] * a.size[1])
            return T('画面有 {0:.1%} 不同', r) if r > pix else None
    if e in ('.json', '.csv', '.tsv', '.txt', '.md', '.svg', '.html', '.xml'):
        with open(old, encoding='utf-8-sig', errors='replace') as f: s = f.read()
        with open(new, encoding='utf-8-sig', errors='replace') as f: t = f.read()
        if e == '.json': A, B = dict(flat(json.loads(s))), dict(flat(json.loads(t)))
        else:
            q = lambda x: {T('第 {0} 行第 {1} 项', i + 1, j + 1): (float(w) if re.fullmatch(r'-?\d+(\.\d+)?', w) else w)
                           for i, l in enumerate(x.replace('\r\n', '\n').rstrip('\n').split('\n')) for j, w in enumerate(re.findall(r'-?\d+(?:\.\d+)?|[^\s\d,;]+', l))}
            A, B = q(s), q(t)
        k = [x for x in list(A) + [y for y in B if y not in A] if x not in A or x not in B or not near(A[x], B[x], tol)]
        return T('{0} 处不同，例如 {1}：{2} → {3}', len(k), k[0].rstrip("#"), A.get(k[0], T("没有")), B.get(k[0], T("没有"))) if k else None
    with open(old, 'rb') as f, open(new, 'rb') as g: return None if f.read() == g.read() else T('内容不同')

def files(p): return sorted(os.path.relpath(os.path.join(a, f), p).replace('\\', '/') for a, _, fs in os.walk(p) for f in fs)

def make(root, c):
    out = scratch('pdd_'); r, s = run(root, c['make'], c.get('timeout', 120), out.replace('\\', '/'))
    if r or not files(out):
        wipe(out); return None, (T('做不出来：{0}', s[-300:]) if r else T('命令没有往 {out} 里写任何文件。{out} 是文件夹，脚本要的是文件名时写成 {out}/结果.png'))
    return out, ''

def compare(root, c, out):
    base = os.path.join(root, 'pdd', 'seen', c['id']); keep = lambda f: not any(fnmatch.fnmatch(f, g) for g in c.get('ignore') or [])
    A, B = [f for f in files(base) if keep(f)], [f for f in files(out) if keep(f)]
    bad = [T('少了 {0}', f) for f in A if f not in B] + [T('多了 {0}', f) for f in B if f not in A]
    for f in A:
        if f in B:
            w = differ(os.path.join(base, f), os.path.join(out, f), c.get('tol', 0.01), c.get('pix', 0.002))
            if w: bad.append(T('{0}：{1}', f, w))
    return bad


# ---------------------------------------------------------------- 工作区的样子：检查之后又改过代码，就要重查
OWN = ['pdd/pdd.json', 'pdd/.state.json', 'pdd/.gitignore', '全貌.html', 'overview.html', 'pdd/seen', 'pdd/.out']
def tree_mark(root):
    g = lambda *a, **k: subprocess.run(['git', '-C', root, '-c', 'core.quotepath=false', *a], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **k)
    own = OWN
    try: inside = g('rev-parse', '--show-toplevel').stdout.decode('utf-8', 'replace').strip()
    except OSError: inside = ''
    if inside and os.path.normcase(os.path.realpath(inside)) == os.path.normcase(os.path.realpath(root)):
        t = scratch('pdd_idx_')
        try:
            idx = os.path.join(t, 'index'); src = os.path.join(root, '.git', 'index'); os.mkdir(os.path.join(t, 'o'))
            try: shutil.copy2(src, idx)                                        # 时间也要带过来：git 靠它发现同一秒里改过、大小又没变的文件
            except OSError: pass                                               # 还没有索引，或别的会话正在提交：当作都是新文件，算出来一样
            # 只算不存：有的沙箱里 .git 不可写；另一个存放处用来放算出来的目录对象，用完就删
            env = dict(os.environ, GIT_INDEX_FILE=idx, GIT_OBJECT_DIRECTORY=os.path.join(t, 'o'), GIT_ALTERNATE_OBJECT_DIRECTORIES=os.path.abspath(os.path.join(root, g('rev-parse', '--git-path', 'objects').stdout.decode('utf-8', 'replace').strip())))
            ls = lambda *a: [f.rstrip('/') for f in g('ls-files', *a, '-z', '--exclude-standard', env=env).stdout.decode('utf-8', 'replace').split('\0') if f]; put = lambda L, *a: L and g('update-index', *a, '-z', '--stdin', env=env, input='\0'.join(L).encode())
            at = lambda f: os.path.join(root, f); new = [f for f in ls('-o', '-m') if os.path.lexists(at(f)) and not any(f == o or f.startswith(o + '/') for o in own)]; big = [f for f in new if os.path.isfile(at(f)) and os.path.getsize(at(f)) > 50e6]
            g('rm', '-r', '-q', '--cached', '--ignore-unmatch', '--', *own, env=env); put([f for f in ls('-d') if not os.path.isfile(at(f))], '--force-remove'); sub = [f for f in new if os.path.isdir(at(f)) and not os.path.islink(at(f))]; put([f for f in new if f not in big and f not in sub], '--info-only', '--add')
            for f in sub:                                                      # 内嵌的仓库只记它的版本，和 git add 一样
                h = subprocess.run(['git', '-C', at(f), 'rev-parse', 'HEAD'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode().strip(); re.fullmatch('[0-9a-f]{40}', h) and g('update-index', '--add', '--cacheinfo', f'160000,{h},{f}', env=env)
            h = g('write-tree', '--missing-ok', env=env).stdout.decode().strip()
            if h: return h + ''.join(f'|{f}:{os.path.getsize(os.path.join(root, f))}:{os.stat(os.path.join(root, f)).st_mtime_ns}' for f in big)
        finally: wipe(t)
    L = []
    for a, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x not in SKIP]
        for f in fs:
            p = os.path.join(a, f); q = os.path.relpath(p, root).replace('\\', '/')
            if any(q == o or q.startswith(o + '/') for o in own): continue
            try: s = os.stat(p); L.append(f'{q}:{s.st_size}:{s.st_mtime_ns}')
            except OSError: pass
    return hashlib.md5('\n'.join(sorted(L)).encode('utf-8', 'replace')).hexdigest()

def mark(root, s):
    with open(os.path.join(root, 'pdd', '.state.json'), 'w', encoding='utf-8') as f: json.dump(s, f, ensure_ascii=False)

def state(root):
    try:
        with open(os.path.join(root, 'pdd', '.state.json'), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return None


# ---------------------------------------------------------------- 确认须出自用户：成果变成现在的样子之后，他认可过没有
def stamp(c, out):
    """成果内容的指纹，不计排除在外的文件"""
    h = hashlib.md5()
    for f in files(out):
        if any(fnmatch.fnmatch(f, g) for g in c.get('ignore') or []): continue
        with open(os.path.join(out, f), 'rb') as g: h.update(f.encode() + b'\0' + hashlib.md5(g.read()).digest())
    return h.hexdigest()

def touched(root):
    """项目里的文件最后一次改动是什么时候。记录和看板自己的文件不算"""
    try: p = subprocess.run(['git', '-C', root, 'ls-files', '-c', '-o', '--exclude-standard', '-z'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); L = [f for f in p.stdout.decode('utf-8', 'replace').split('\0') if f]
    except OSError: L = []
    for a, ds, fs in () if L else os.walk(root): ds[:] = [x for x in ds if x not in SKIP]; L += [os.path.relpath(os.path.join(a, f), root).replace('\\', '/') for f in fs]          # 没有用 git 的
    t = 0
    for f in L:
        try: t = t if any(f == o or f.startswith(o + '/') for o in OWN) else max(t, os.path.getmtime(os.path.join(root, f)))
        except OSError: pass
    return min(t, time.time())

def since(root):
    """每份成果现在的样子是从什么时候起的，只存在本机"""
    try:
        with open(os.path.join(root, 'pdd', '.out', 'since.json'), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return {}

def versions(root, L):
    """L：编号、指纹、是否与基准相同，新登记的写 None。样子没变就沿用上次的时间，变了就从项目最后一次改动算起；没改过文件却变了，例如图上有日期，从上次看到旧样子算起"""
    D = since(root); when = None; f = os.path.join(root, 'pdd', '.out', 'since.json'); t = f'{f}.{os.getpid()}.tmp'
    for i, m, same in L:
        e = D.get(i) if same is not None else None
        if not e or e['md5'] != m: when = touched(root) if when is None else when; e = dict(md5=m, t=max(when, (e['last'] if e['same'] else e['t']) if e else 0))
        D[i] = dict(e, same=bool(same), last=time.time())
    try:
        own_ignore(root); os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(t, 'w', encoding='utf-8') as g: json.dump(D, g)
        put(t, f)
    except OSError: pass                                                       # 记不下就算了，不耽误检查
    return D

SHOW_IT = '先向用户出示成果和变化，就它单独提问，得到认可后再确认'
def unasked(root, c, out):
    """成果变成现在的样子之后，用户在本次会话里还没有认可过的，返回原因。与基准相同、认不出会话、说不准的都不拦"""
    import heard
    if out and c.get('confirmed') and not compare(root, c, out): return ''
    e = since(root).get(c['id'])
    if not e: return ''
    K = heard.since(root, versions(root, [(c['id'], stamp(c, out), False)])[c['id']]['t'] if out else e['t'])
    if K is None or '话' in K: return ''
    return T('{0} 变成现在的样子之后，用户还没有认可过：{1}。', c['id'], T('他的答复只是要求推送或继续') if '催' in K else T('没有就它提过问')) + T(SHOW_IT)


# ---------------------------------------------------------------- 全貌
NO_PARTS = '这个项目还没分块，用户只看得到一张张细节，看不到全貌。按他看得懂的成果分成 4 到 8 块：part add 名称 --to "影响谁=影响什么"；part put 名称 chk2 unk3 归记录；再用 board 开看板，在浏览器面板里打开或者把网址给他'
IMG = ('.png', '.jpg', '.jpeg', '.webp', '.bmp')

def title(root):
    """看板上显示的项目名称：用 init --name 写过的，没写过就用文件夹名"""
    try: return load(root).get('name') or os.path.basename(os.path.abspath(root))
    except (OSError, ValueError): return os.path.basename(os.path.abspath(root))

def picture_of(d, p):
    """这一块用哪张画面：指定过的，或者最近登记的那份成果"""
    if p.get('pic'): return p['pic']
    c = [c for c in d['checks'] if c['kind'] == 'seen' and c['id'] in p['items']]; return dict(see=c[-1]['id']) if c else None

def pictures(root, d, c, folder):
    """成果重做了，用到它的那几块换上新画面"""
    import overview
    for i, f in enumerate([f for f in files(folder) if f.lower().endswith(IMG)][:4]): overview.shrink(os.path.join(folder, f), os.path.join(root, 'pdd', '.out', 'pic', f'{c["id"]}_{i + 1}.jpg'))
    for p in d['parts']:
        q = picture_of(d, p)
        if q and q.get('see') == c['id']:
            L = [f for f in files(folder) if f.lower().endswith(IMG)]; f = q.get('file') if q.get('file') in L else (L[0] if L and not q.get('file') else None)
            if f: overview.thumbs(root, p, os.path.join(folder, f), q.get('crop'))

def fill(root, d, again=(), quick=False):
    """补齐还没有画面的块：先找确认过的，再找项目里的文件，都没有才现做"""
    import overview
    for p in d['parts']:
        q = picture_of(d, p)
        if not q or (os.path.isfile(os.path.join(root, 'pdd', '.out', 'pic', p['id'] + '.jpg')) and p['name'] not in again): continue
        if q.get('path'): f = os.path.join(root, q['path']); os.path.isfile(f) and overview.thumbs(root, p, f, q.get('crop')); continue
        c = next((c for c in d['checks'] if c['id'] == q['see']), None); s = os.path.join(root, 'pdd', 'seen', q['see'])
        if not c: continue
        if os.path.isdir(s) and files(s): pictures(root, d, c, s)
        elif not quick:
            out, _ = make(root, c)
            if out: pictures(root, d, c, out); wipe(out)

def backdate(root, d):
    """早先登记的检查和成果没存时间，从 pdd.json 的提交历史里找它第一次出现是什么时候"""
    L = {c['id']: c for c in d['checks'] if not c.get('date')}
    if not L: return
    g = lambda *a: subprocess.run(['git', '-C', root, *a], capture_output=True).stdout.decode('utf-8', 'replace')
    try: H = [x.split(' ', 1) for x in g('log', '--reverse', '--format=%h %ad', '--date=format:%Y-%m-%d %H:%M', '--', 'pdd/pdd.json').splitlines()][-400:]
    except OSError: H = []
    for h, day in H:
        if not L: break
        s = g('show', f'{h}:./pdd/pdd.json')
        for i in [i for i in L if f'"{i}"' in s]: L.pop(i)['date'] = day
    for c in L.values(): c['date'] = (c.get('confirmed') or {}).get('time') or now()

def place(d):
    """给用户看之前把位置定下来，以后加新块时老的不挪"""
    import overview
    if d['parts']: pos = overview.layout([p['name'] for p in d['parts']], [(p['name'], t['name']) for p in d['parts'] for t in p['to']], {p['name']: tuple(p['at']) for p in d['parts'] if p.get('at')}); [p.update(at=list(pos[p['name']])) for p in d['parts']]

def refresh(root, d):
    if not d['parts']: return
    try:
        import overview; own_ignore(root); overview.refresh(root, d, state(root), title(root))
    except Exception as e: print(T('全貌没更新成：{0}', e))                        # 画不出来不能耽误正事

def own_ignore(root):
    p = os.path.join(root, 'pdd', '.gitignore'); s = ''
    if os.path.isfile(p):
        with open(p, encoding='utf-8') as f: s = f.read()
    if '.out/' not in s:
        with open(p, 'w', encoding='utf-8', newline='\n') as f: f.write(s.rstrip('\n') + ('\n' if s.strip() else '') + '.out/\n')

def look(root, d, now, moved):
    """记下正在看哪一块、动了谁；名字不对就报"""
    if now: part_of(d, now)
    for k in moved: part_of(d, k)
    lost = [T('{0} 指到的“{1}”', p["name"], t["name"]) for p in d['parts'] for t in p['to'] if t['name'] not in {q['name'] for q in d['parts']}]
    if lost: sys.exit(T('这些块还没有，先 part add，或者改掉 --to：') + T('、').join(lost))
    d['at'] = dict(now=now, moved=moved)
    moves(d, now, moved)

def moves(d, now, moved, by=''):
    """谁牵动过谁，一次次攒下来：看板上牵动得越多线越粗"""
    for k, w in moved.items():
        part_of(d, k)
        if k != now and not any((m['from'], m['to'], m['why']) == (now, k, w) for m in d.setdefault('moves', [])[-12:]): d['moves'].append({'t': globals()['now'](), 'from': now, 'to': k, 'why': w, **({'by': by} if by else {})})

def unlinked(d, now, moved):
    """影响到的块还没有登记过关系：长期如此的要补上，不然全貌里看不到"""
    L = [k for k in moved if k != now and k not in {t['name'] for t in part_of(d, now)['to']}]
    return T('“{0}”与以下板块之间没有登记关系，全貌中不画线：{1}。属于长期关系的请补上：part add "{0}" --to "{2}=传递的内容"；仅此一次的不用补', now, T('、').join(L), L[0]) if L else ''

def log(root, part='', text='', kind='跑'):
    """这条命令也记进看板的动静里"""
    try: import live; live.note(root, e='做', k=kind, p=part, x=text)
    except OSError: pass

def also(root, d, now, moved):
    """提醒：这一块影响的、或者已经变了的，有没有漏写"""
    import overview
    p = part_of(d, now); st = state(root); a = [t['name'] for t in p['to'] if t['name'] not in moved]; b = [q['name'] for q in d['parts'] if q['name'] not in moved and q['name'] != now and overview.status(d, st, q) == '有变更，待复核']
    if b: print(T('这几块和用户确认过的样子不一样了，还没写进 --moved：{0}', T("、").join(b)))
    elif a: print(T('{0}会影响{1}。这次动到了就写进 --moved，没动到不用管', now, T("、").join(a)))
    s = unlinked(d, now, moved); s and print(s)


# ---------------------------------------------------------------- 全查一遍
def check_all(root, d, only=None, quiet=False):
    log(root, '', T('运行检查')); say = (lambda *a: None) if quiet else print; red, wait, warn, V = [], [], [], []; t0 = time.time()
    for c in d['checks']:
        if only and c['id'] not in only: continue
        old = stale(root, c); s = ''
        if c['kind'] == 'cmd':
            r, s = run(root, c['cmd'], c.get('timeout', 120)); ok = r == 0; why = [x for x in s.splitlines() if x.strip()][-6:] if not ok else []
        else:
            out, e = make(root, c)
            if out is None: ok, why = False, [e]
            elif not c.get('confirmed'): ok, why = None, [T('用户还没看过')]
            else: bad = compare(root, c, out); ok, why = not bad, [T('和用户确认过的样子不同')] + bad[:5] if bad else []
            if out: V.append((c['id'], stamp(c, out), bool(ok))); pictures(root, d, c, out); wipe(out)
        if old: ok, why = False, [T('依据变了：{0}', T("、").join(old))] + why
        if ok is False and c.get('accepted'): say(T('已认下  {0} {1}（{2}）', c["id"], c["title"], c["accepted"]["by"])); continue
        say(f'{T("通过  ") if ok else T("待确认") if ok is None else T("不通过")}  {c["id"]} {c["title"]}'); [say('          ' + x) for x in why]
        if ok is False: red.append(f'{c["id"]} {c["title"]}'); c['proved'] = c.get('proved') or (c['kind'] == 'cmd' and not old and not broken(s))
        elif ok is None: wait.append(f'{c["id"]} {c["title"]}')
        elif c['kind'] == 'cmd' and not c.get('proved'): warn.append(c['id'])
    if V: versions(root, V)
    if not only:
        for x in d['rejections']:
            mine = [c for c in d['checks'] if x['id'] in c['from']]
            if x['status'] == '未改好' and not x['on'] and mine and all(c.get('proved') for c in mine) and not any(r.startswith(c['id'] + ' ') for r in red for c in mine): x['status'] = '改好了'
        for x in d['decisions']:
            old = stale(root, x) if x['status'] == '有效' else []
            if old: red.append(T('{0} 依据变了', x["id"])); say(T('不通过  {0} 依据变了：{1}', x["id"], T("、").join(old))); say(T('          当时定的：{0}', x["a"][:80])); say(T('          核对后不影响用 renew，影响就重新问用户'))
        for x in d['rejections']:
            mine = [c for c in d['checks'] if x['id'] in c['from']]
            if x['status'] == '未改好' and not mine: red.append(T('{0} 否决还没写成检查', x["id"])); say(T('不通过  {0} 用户否决“{1}”，还没写成检查', x["id"], x["words"][:40]))
            elif x['status'] == '未改好' and not any(c.get('proved') for c in mine): red.append(T('{0} 的检查没失败过', x["id"])); say(T('不通过  {0} 的检查一次都没失败过，证明不了它拦得住', x["id"]))
        tree = tree_mark(root); was = state(root) or {}; mark(root, dict(time=now(), tree=tree, red=red, wait=wait, **({'card': tree} if was.get('card') == tree else {}))); refresh(root, d)
        if not d['parts'] and sum(len(d[k]) for k in ('checks', 'decisions', 'unknowns')) >= 8: say(T('提醒    {0}', T(NO_PARTS)))
    if warn: say(T('提醒    {0} 从没失败过，用 check prove 证明一次', T("、").join(warn)))
    say(T('共 {0} 条，不通过 {1}，待确认 {2}，用时 {3:.1f} 秒', len(d["checks"]) if not only else len(only), len(red), len(wait), time.time() - t0))
    if not only and not quiet: unseen(root, d)
    return red, wait

class Why(str):
    """不能交给用户的一条原因。kind 供程序判断，不靠文字：never 没跑过检查，stale 要重新查，red 没通过，look 推送之前要用户认可的成果"""
    def __new__(cls, s, kind): o = super().__new__(cls, s); o.kind = kind; return o
def has(why, *kinds): return any(getattr(w, 'kind', '') in kinds for w in why)

def gate(root, text='', push=False):
    """能不能把东西交给用户（push：能不能推送）。返回不能的原因，能就返回空。
    没通过的事可以拿去问用户怎么定，但要在 text 里写明“没通过”，不能瞒着。"""
    d = load(root); s = state(root); why = []; see = {c['id'] for c in d['checks'] if c['kind'] == 'seen'} if push else ()
    if d['checks'] or d['rejections'] or any(x.get('basis') for x in d['decisions']):          # 没有东西可查时不拦
        if not s: why.append(Why(T('还没跑过检查'), 'never'))
        elif s['tree'] != tree_mark(root): why.append(Why(T('检查之后又改过东西，要重新查一遍'), 'stale'))
        if push or not re.search(r'[没未]通过|(?i:\bfail(?:s|ed|ing|ures?)?\b|\bnot pass)', text): why += [Why(T('没通过：{0}', x), 'look' if x.split(' ')[0] in see else 'red') for x in (s or {}).get('red', [])]
    if push:
        w = (s or {}).get('wait', []); w = w + [f'{c["id"]} {c["title"]}' for c in d['checks'] if c['kind'] == 'seen' and not c.get('confirmed') and not any(x.startswith(c['id'] + ' ') for x in w)]        # 上次检查之后才登记的也算
        why += [Why(T('用户还没看过：{0}', x), 'look') for x in w] + [T('攒着的卡还没给用户看：{0}', q["title"]) for q in d['queue']]
    return why


# ---------------------------------------------------------------- 改写已有文字：只改说法，不改意思
def shown(d):
    """看板上显示的文字，按“写法=文字”列出来，改好原样传回 word 就行。用户的原话不列"""
    P = d.get('plan') or {}; at = d.get('at') or {}; L = [(T('目标'), d['goal'].get('what', '')), (T('计划'), P.get('title', ''))] + [(str(i), x['text']) for i, x in enumerate(P.get('steps', []), 1)]
    L += [(x['id'], x['text']) for x in d['marks']] + [(p['name'], p['name']) for p in d['parts']] + [(f'{p["name"]}>{t["name"]}', t.get('why', '')) for p in d['parts'] for t in p['to']] + [(f'{T("影响")}>{k}', w) for k, w in (at.get('moved') or {}).items()] + [(u['id'], u['text']) for u in d['unknowns']]
    L += [y for x in d['decisions'] for y in [(x['id'], x['a']), (x['id'] + '.q', x['q'])] + [(f'{x["id"]}>{k}', w) for k, w in (x.get('moved') or {}).items()]] + [y for c in d['checks'] for y in [(c['id'], c['title'])] + [(f'{c["id"]}.{i}', w) for i, w in enumerate(c.get('not_checked') or [], 1)]] + [(q['id'], q['title']) for q in d['queue']]
    return [(k, v) for k, v in L if v]

def rename(d, a, b):
    """板块改名，提到它的地方都跟着改"""
    import overview
    if overview.long(b): sys.exit(T('“{0}”太长，板块名 {1} 个字以内', b, most('name')))
    if a != b and any(p['name'] == b for p in d['parts']): sys.exit(T('“{0}”与现有板块重名', b))
    n = lambda x: b if x == a else x; key = lambda m: {n(k): v for k, v in (m or {}).items()}; part_of(d, a)['name'] = b
    for p in d['parts']: [t.update(name=n(t['name'])) for t in p['to']]
    for P in [x for x in [d.get('plan')] + (d.get('plans') or []) if x]: P.update(made=[n(x) for x in P['made']], links=[[n(x) for x in q] for q in P['links']], did=key(P['did'])); [x.update(part=n(x['part'])) for x in P['steps']]
    if d.get('at'): d['at'] = dict(now=n(d['at'].get('now', '')), moved=key(d['at'].get('moved')))
    for m in d.get('moves') or []: m.update({'from': n(m['from']), 'to': n(m['to'])})
    for x in d['decisions']: 'moved' in x and x.update(moved=key(x['moved']))

def reword(d, L):
    """按 (写法, 新文字) 改写，返回每一处的 [写法, 原文字]，倒着再改一遍就恢复原样"""
    new = {}; name = lambda x: new.get(x, x); U = []
    def swap(o, k, v, key):
        if o[k] != v: U.append([key, o[k]]); o[k] = v
    for k, v in L:
        a, _, b = (y.strip() for y in k.replace('＞', '>').partition('>')); i, _, j = a.partition('.'); P = (d.get('plan') or {}).get('steps', [])
        if i.startswith('rej') and i[3:].isdigit(): sys.exit(T('{0} 是用户的原话，不改写', i))
        rec = get(d, i) if re.fullmatch(r'(?:unk|dec|chk|ask|mark)\d+', i) else None
        if rec and b: name(b) in rec.get('moved', {}) or sys.exit(T('{0} 没有影响“{1}”', i, b)); swap(rec['moved'], name(b), v, f'{i}>{name(b)}')
        elif rec and j == 'q': swap(rec, 'q', v, a)
        elif rec and j: swap(rec['not_checked'], int(j) - 1, v, a)
        elif rec: swap(rec, 'text' if i[:3] in ('unk', 'mar') else 'a' if i[:3] == 'dec' else 'title', v, i)
        elif a in ('影响', T('影响')) and b: swap(d['at']['moved'], name(b), v, f'影响>{name(b)}')
        elif b: t = next((t for t in part_of(d, name(a))['to'] if t['name'] == name(b)), None) or sys.exit(T('“{0}”没有连到“{1}”', a, b)); swap(t, 'why', v, f'{name(a)}>{name(b)}')
        elif a in ('目标', T('目标')): swap(d['goal'], 'what', v, a)
        elif a in ('计划', T('计划')) and d.get('plan'): swap(d['plan'], 'title', v, a)
        elif a.isdigit() and 0 < int(a) <= len(P): swap(P[int(a) - 1], 'text', v, a)
        elif name(a) != v: U.append([v, name(a)]); rename(d, name(a), v); new[a] = v
    return U

def spoken(d): return [(k, v) for k, v in shown(d) if casual(v)]

def unseen(root, d, but=''):
    """检查通过了而用户还没看过的块：提醒先出卡。越晚给他看，猜错时返工越多"""
    import overview; st = state(root); L = [p['name'] for p in d['parts'] if p['name'] != but and not overview.marked(d, p) and overview.status(d, st, p) in ('已完成，未确认', '待确认', '已修改，待确认')]
    if L and not (st or {}).get('red'): print(T('用户还没看过：{0}。现在就登记成果并出卡，等他确认后再完善其他部分或做下一块', T("、").join(L)))

def remind(d):
    """旧项目的文字还没统一过：提示 AI 当场改一次，不用用户开口。改过、确认过的不再提"""
    n = 0 if d.get('worded') or not d['parts'] else len(spoken(d))
    if n: print(T('该项目的旧文字尚未统一为书面语，其中明显口语 {0} 处。先处理这件事再继续，不必询问用户：执行 word 列出全部，存成文件改写，再用 word --file 文件 写回。只改说法，数值、对象和结论不变；已是名词短语的板块名不改。完成后告知用户改写处数，并说明如需恢复原文可直接提出，不向他提及命令', n))

def reworded(root, d, a):
    if a.undo:
        U = (d.get('undo') or [None]).pop() or sys.exit(T('没有可恢复的改写')); reword(d, U[::-1]); d['worded'] = now(); save(root, d); refresh(root, d); print(T('已恢复 {0} 处原文', len(U))); return
    L = list(a.pairs)
    if a.file:
        try:
            with open(a.file, encoding='utf-8-sig') as f: L += [x for x in f.read().splitlines() if x.strip()]
        except OSError: sys.exit(T('找不到文件：{0}', a.file))
    was = dict(shown(d)); Q = []
    for x in L:
        k, _, v = (y.strip() for y in x.replace('＝', '=', 1).partition('=')); v = v.replace('⏎', '\n')
        if not k or not v: sys.exit(T('“{0}”写成 编号或板块名=新的文字。先单独执行 word 看现有的', x))
        if was.get(k) != v: Q.append((k, v))
    formal(*[v for _, v in Q]); U = reword(d, Q)
    if U: d['undo'] = (d.get('undo') or [])[-9:] + [U]
    R = [] if a.ok else spoken(d)
    if not R: d['worded'] = now()
    save(root, d); refresh(root, d); print(T('已改写 {0} 处', len(U)) + (T('，恢复原文用 word --undo') if U else ''))
    if R: print(T('仍有明显口语 {0} 处，一并改写；确需保留的，执行 word --ok 结束：', len(R)) + T('；').join(f'{k}={v}'.replace('\n', '⏎') for k, v in R[:20]))


# ---------------------------------------------------------------- 看板和初步计划
SHOW = '在消息里写成 [打开看板](sidecar://keyline/board/)，用户点击后在侧栏显示；插件未安装时改给网址' if os.environ.get('ANTIGRAVITY_AGENT') else '有浏览器面板就在面板里打开，放在对话旁边；没有就把网址给用户'
NO_BOARD = '看板未开启。请再执行一次 board；仍未开启且正在沙箱内运行时，申请在沙箱外执行一次，之后不再需要'
NO_PIC = '未生成图片：本机没有可用的浏览器，或沙箱不允许启动。沙箱内先用 board 开启看板再重试'
def viewed(root, force=False):
    """看板怎样给用户看：桌面应用里用独立窗口，别的环境照各自的办法"""
    import board, window
    s = window.tell(dict(root=root, open=True, born=window.born(), force=force), 3) if window.mine() and not board.boxed() else {}       # 沙箱里连不上看板服务，由钩子去开
    return T(SHOW) if not s else T('用户已关闭看板窗口，没有重新打开；用户要求查看时执行 pdd board --show') if s['shut'] and not force else T('已在独立窗口中显示，并自动切换到用户正在对话的项目，不必再用浏览器面板')

def open_board(root, d):
    import board
    for c in d['checks']:
        s = os.path.join(root, 'pdd', 'seen', c['id'])
        if c['kind'] == 'seen' and os.path.isdir(s) and not os.path.isfile(os.path.join(root, 'pdd', '.out', 'pic', c['id'] + '_1.jpg')): pictures(root, d, c, s)
    own_ignore(root); fill(root, d, quick=True); backdate(root, d); place(d); save(root, d)
    u = (board.handed(root) if board.boxed() else '') or board.launch(root)
    if u: refresh(root, d)
    return u

def hand(q):
    """告诉 AI 怎么把这张图给用户。Antigravity 只内嵌显示会话成果目录里的图：拷一份过去，给出现成的写法"""
    a, c = os.environ.get('ANTIGRAVITY_APP_DATA_DIR') or '', os.environ.get('ANTIGRAVITY_CONVERSATION_ID') or ''; n = os.path.splitext(os.path.basename(q))[0]
    if a and re.fullmatch(r'[\w\-]+', c):
        import pathlib; f = os.path.join(a, 'brain', c, f'{n}_{time.strftime("%H%M%S")}_{os.urandom(2).hex()}.png')
        try: os.makedirs(os.path.dirname(f), exist_ok=True); shutil.copyfile(q, f); return T('提问之前的消息里原样写这一行，图会直接显示：![{0}]({1})\n自己先看一遍：{2}', n, pathlib.Path(os.path.abspath(f)).as_uri(), q)
        except OSError: pass
    if os.environ.get('CODEX_THREAD_ID'): return T('提问前先自查图片。默认用 pdd ask 核对后在聊天中展示图和问题，等待用户答复。仅在用户要求时弹框并保持本轮运行。图片写法：![{0}](<{1}>)\n文件位置：{2}', n, os.path.abspath(q).replace(os.sep, "/"), q)
    return T('发这张图：{0}', q)

STEP_MAX = 8                                                     # 计划粗到这个程度，他一眼看得完
def undraft(d, old, names):
    """没点头的草稿整个重画：它加的块、线、没把握的事，新的里没有就去掉"""
    gone = {u['id'] for u in d['unknowns'] if u['id'] in old['asks'] and u['status'] == '没弄清'}; d['unknowns'] = [u for u in d['unknowns'] if u['id'] not in gone]
    for p in d['parts']: p['items'] = [i for i in p['items'] if i not in gone]; p['to'] = [t for t in p['to'] if [p['name'], t['name']] not in old['links']]
    out = {p['name'] for p in d['parts'] if p['name'] in old['made'] and p['name'] not in names and not p['items']}; d['parts'] = [p for p in d['parts'] if p['name'] not in out]
    for p in d['parts']: p['to'] = [t for t in p['to'] if t['name'] not in out]

def loose(d):
    I = {i for p in d['parts'] for i in p['items']}; L = [x['id'] for k in ('checks', 'decisions') for x in d[k] if x['id'] not in I and x.get('status') != '作废'] + [x['id'] for x in d['unknowns'] if x['id'] not in I and x['status'] == '没弄清']
    if L: print(T('没归块，块上看不到：{0}。用 part put 块名 {1} 归进去', " ".join(L), L[0]))

def left(root, d):
    import overview; return [T('{0}（{1}）', s["part"], s["text"]) for s in overview.steps(d, state(root)) if s['state'] != 'done']

def plan(root, d, a):
    """把初步计划放上看板：分成哪几块、谁影响谁、先后、哪里最没把握。写得不对就报，一点都不写进去"""
    import overview; S, L = [], []
    for x in a.step:
        k, _, v = (y.strip() for y in x.replace('＝', '=', 1).partition('=')); S.append((k, v))
        if not k or not v: sys.exit(T('“{0}”没写全，写成 块名=这一块要做出什么', x))
        if words(v) > most('step'): sys.exit(T('“{0}”有 {1} 字，一步压到 {2} 字以内', v, words(v), most('step')))
    if len(S) > STEP_MAX: sys.exit(T('写了 {0} 步，他看不完。先粗到 {1} 步以内，细的做到那一步再拆', len(S), STEP_MAX))
    for x in a.link or []:
        h, _, w = x.replace('＝', '=', 1).partition('='); m = re.fullmatch(r'\s*(.+?)\s*(?:->|[>→＞])\s*(.+?)\s*', h); L.append((m[1], m[2], w.strip()) if m and w.strip() else sys.exit(T('“{0}”写成 甲>乙=影响什么', x)))
    K = pairs(a.risk); names = list(dict.fromkeys([k for k, _ in S] + [n for u, v, _ in L for n in (u, v)] + list(K))); long = [n for n in names if overview.long(n)]
    if long: sys.exit(T('“{0}”太长，块名 {1} 个字以内，用他看得懂的说法', long[0], most('name')))
    old = d.get('plan'); same = bool(old) and old['title'] == a.title; made = []
    if old and not old['ok']: undraft(d, old, names); made = [n for n in old['made'] if n in {p['name'] for p in d['parts']}]
    elif old and not same:
        r = left(root, d); d.setdefault('plans', []).append(dict(old, end=now())); r and print(T('上一件事“{0}”尚有未完成：{1}。需继续的并入新计划，不再实施的告知用户', old["title"], T("、").join(r)))
    links, asks, have = [], [], {p['name'] for p in d['parts']}
    for n in names:
        if n not in have: d['parts'].append(dict(id=new_id(d['parts'], 'part'), name=n, to=[], items=[], date=now())); made.append(n)
    if len(d['parts']) > overview.PART_MAX: sys.exit(T('加起来有 {0} 块，看板最多放 {1} 块。把相近的合并', len(d["parts"]), overview.PART_MAX))
    for u, v, w in L:
        p = part_of(d, u); t = next((t for t in p['to'] if t['name'] == v), None)
        if t: t['why'] = w
        else: p['to'].append(dict(name=v, why=w)); links.append([u, v])
    for n, w in K.items():
        if any(u['text'] == w and u['status'] == '没弄清' for u in d['unknowns']): continue
        x = dict(id=new_id(d['unknowns'], 'unk'), text=w, risk='高', status='没弄清', date=now()); d['unknowns'].append(x); put_in(d, n, [x['id']]); asks.append(x['id'])
    yes = (same and old['ok']) or (now() if a.ok else ''); d['plan'] = dict(title=a.title, date=old['date'] if same else now(), ok=yes, steps=[dict(part=k, text=v) for k, v in S], made=made, links=links, asks=asks, did=old['did'] if same else {})
    d['at'] = dict(now='', moved={}); place(d); save(root, d); log(root, '', T('调整计划') if yes else T('制定初步计划'), '说'); u = open_board(root, d); q = overview.whole(root, d, state(root), title(root)); alone = [k for k, _ in S if len(names) > 1 and not any(t for p in d['parts'] for t in p['to'] if k in (p['name'], t['name']))]
    print(T('看板 {0}　{1}', u, viewed(root)) if u else T(NO_BOARD) + T('。先发图')); print(hand(q) if q else T('{0}；仍不行时，请用户打开 {1}', T(NO_PIC), os.path.join(root, T("全貌.html"))))
    if asks: print(T('写明的风险已登记为待明确事项：{0}，不必重复登记', T("、").join(asks)))
    loose(d)
    if alone: print(T('没连上别的块：{0}。有关系就补 --link，确实没关系就不管', T("、").join(alone)))
    if yes: print(T('计划此前已获批准，继续实施。') + (T('未完成：{0}', T("、").join(left(root, d))) if left(root, d) else ''))
    else: print(T('暂停，请用户确认：板块划分与实施顺序是否合适，并说明风险最高的一项。获批准之前只读不改。\n获批准：plan --ok。需调整：修改后重新执行 plan，未批准的草稿会整体重绘'))

def then(root, d):
    """确认完一步，报下一步"""
    import overview; P = d.get('plan'); S = overview.steps(d, state(root)) if P and P['ok'] else []; x = next((s for s in S if s['state'] != 'done'), None)
    if x: print(T('计划进度 {0} / {1}，下一步 {2}“{3}”：{4}', sum(s["state"] == "done" for s in S), len(S), x["n"], x["part"], x["text"]))
    elif S: print(T('计划已全部完成，告知用户，并用 plan --end 归档'))

def show_plan(root, d):
    import overview; P = d.get('plan')
    if P: print(T('计划：{0}', P["title"]) + ('' if P['ok'] else T('（待批准）'))); [print(T('  {0} {1}：{2}　{3}', s["n"], s["part"], s["text"], s["label"])) for s in overview.steps(d, state(root))]


# ---------------------------------------------------------------- 命令
def main(argv=None):
    for f in (sys.stdout, sys.stderr): getattr(f, 'reconfigure', lambda **k: 0)(encoding='utf-8')
    lang.at(find_root() or '')
    def as_risk(s): s = lang.risk(s); return s if s in lang.RISK else refuse(T('写 高、中、低 之一'))
    def as_state(s): s = lang.state(s); return s if s in lang.STATE else refuse(T('写 未开始、修改中、待确认、已完成、已确认 之一'))
    def refuse(s): raise argparse.ArgumentTypeError(s)
    ap = argparse.ArgumentParser(description=T(__doc__), formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest='do', required=True)
    p = sp.add_parser('init'); p.add_argument('--what', default=''); p.add_argument('--who', default=''); p.add_argument('--done', default=''); p.add_argument('--short', default=''); p.add_argument('--lang', choices=['zh', 'en'], help=T('看板和提示用哪种语言，不写就按目标文字认')); p.add_argument('--name', default='', help=T('看板上显示的项目名称，默认为文件夹名'))
    p = sp.add_parser('unknown'); p.add_argument('act', choices=['add', 'close', 'list']); p.add_argument('x', nargs='?'); p.add_argument('--risk', default='中', type=as_risk, metavar=T('高|中|低')); p.add_argument('--by', default=''); p.add_argument('--part'); p.add_argument('--replace', action='append', help=T('把误记成决定的假定改记到这里，例如 dec2'))
    p = sp.add_parser('decide'); p.add_argument('--q', required=True); p.add_argument('--a', required=True); p.add_argument('--by', default='用户'); p.add_argument('--basis', action='append'); p.add_argument('--close', action='append'); p.add_argument('--replace', action='append'); p.add_argument('--part'); p.add_argument('--from', dest='src', action='append', help=T('由哪条否决引出来的')); p.add_argument('--moved', action='append', help=T('这个决定牵动了谁：成本=每套成本增加'))
    p = sp.add_parser('check'); p.add_argument('act', nargs='?', default='run', choices=['run', 'add', 'prove', 'drop']); p.add_argument('id', nargs='*'); p.add_argument('--title'); p.add_argument('--cmd'); p.add_argument('--from', dest='src', action='append'); p.add_argument('--not-checked', action='append'); p.add_argument('--basis', action='append'); p.add_argument('--timeout', type=int, default=120); p.add_argument('--part')
    p = sp.add_parser('see'); p.add_argument('act', choices=['add']); p.add_argument('--title', required=True); p.add_argument('--make', required=True); p.add_argument('--from', dest='src', action='append'); p.add_argument('--not-checked', action='append'); p.add_argument('--ignore', action='append', help=T('不拿来比的文件，例如 *.png')); p.add_argument('--tol', type=float, default=0.01, help=T('数字允许差多少')); p.add_argument('--pix', type=float, default=0.002, help=T('图片允许多大比例的像素不同')); p.add_argument('--timeout', type=int, default=120); p.add_argument('--part')
    p = sp.add_parser('card'); p.add_argument('--text', required=True, help=T('卡片文字，或文字文件')); p.add_argument('--picture', action='append'); p.add_argument('--no-picture', help=T('没有图时写明用什么代替')); p.add_argument('--part', help=T('这张卡在看哪一块')); p.add_argument('--moved', action='append', help=T('动了它，另一块怎么变：成本和售价=每套增加 1,200'))
    p = sp.add_parser('part'); p.add_argument('act', choices=['add', 'put', 'pic', 'list', 'drop']); p.add_argument('name', nargs='?', default=''); p.add_argument('x', nargs='*'); p.add_argument('--to', action='append', help=T('影响谁=影响什么')); p.add_argument('--crop')
    p = sp.add_parser('plan'); p.add_argument('title', nargs='?', default='', help=T('这次要做成什么')); p.add_argument('--step', action='append', help=T('按先后写：块名=这一块要做出什么')); p.add_argument('--link', action='append', help=T('甲>乙=影响什么')); p.add_argument('--risk', action='append', help=T('块名=最没把握的是什么')); p.add_argument('--ok', action='store_true', help=T('他点头了')); p.add_argument('--end', action='store_true', help=T('这件事做完了'))
    p = sp.add_parser('board'); p.add_argument('--show', action='store_true', help=T('用户关闭过看板窗口、现在要求查看时用')); p = sp.add_parser('work'); p.add_argument('name'); p.add_argument('x', nargs='?', default='')
    p = sp.add_parser('word'); p.add_argument('pairs', nargs='*', help=T('编号、板块名、甲>乙 或计划步骤的序号=新的文字；不写就列出现有的')); p.add_argument('--file', help=T('整份改好的清单，没改的行自动略过')); p.add_argument('--ok', action='store_true', help=T('其余保持原样，不再提示')); p.add_argument('--undo', action='store_true', help=T('恢复上一次改写之前的文字'))
    p = sp.add_parser('shot'); p.add_argument('page', help=T('项目里的页面文件，或本机服务的网址')); p.add_argument('out'); p.add_argument('--size', default='1280x860'); p.add_argument('--scale', type=float, default=1, help=T('清晰度，1 到 4')); p.add_argument('--wait', type=int, default=0, help=T('等页面加载多少毫秒')); p.add_argument('--three', action='store_true', help=T('三维画面'))
    p = sp.add_parser('map'); p.add_argument('--now', default=''); p.add_argument('--moved', action='append')
    p = sp.add_parser('confirm'); p.add_argument('id'); p.add_argument('--by', default='用户'); p.add_argument('--note', default='', help=T('用户认可这份成果的原话，必须写。推送、继续这类要求不算'))
    p = sp.add_parser('reject'); p.add_argument('words'); p.add_argument('--on', default='', help=T('说的是哪个登记过的样子，例如 chk2'))
    p = sp.add_parser('accept'); p.add_argument('id'); p.add_argument('--by', required=True)
    p = sp.add_parser('renew'); p.add_argument('id'); p.add_argument('--note', default='')
    p = sp.add_parser('queue'); p.add_argument('act', choices=['add', 'done', 'list']); p.add_argument('x', nargs='?')
    p = sp.add_parser('ask', help=T('核对聊天问题并在看板上标记待答复')); p.add_argument('question'); p.add_argument('--option', action='append', default=[])
    p = sp.add_parser('mark', help=T('只用看板的项目：标明一块的进展')); p.add_argument('name'); p.add_argument('state', type=as_state, metavar=T('未开始|修改中|待确认|已完成|已确认')); p.add_argument('x', nargs='?', default=''); p.add_argument('--note', default='', help=T('标为已确认时附上用户的原话'))
    sp.add_parser('status'); a = ap.parse_args(argv)

    if a.do == 'init':
        root = os.getcwd(); f = os.path.join(root, 'pdd', 'pdd.json')
        if os.path.exists(f): d = load(root)
        else:
            os.makedirs(os.path.join(root, 'pdd', 'seen'), exist_ok=True); d = dict(worded=now(), goal=dict(what='', who='', done=''), unknowns=[], decisions=[], rejections=[], checks=[], queue=[], parts=[])
            with open(os.path.join(root, 'pdd', '.gitignore'), 'w', encoding='utf-8', newline='\n') as g: g.write('.state.json\n.out/\n')
        for k in ('what', 'who', 'done', 'short'):
            if getattr(a, k): d['goal'][k] = getattr(a, k)
        t = ''.join(d['goal'].values()); d['lang'] = lang.use(a.lang or d.get('lang') or (lang.of(d) if d['parts'] or d['unknowns'] else lang.like(t)))
        if a.name: d['name'] = a.name if words(a.name) <= most('title') else sys.exit(T('项目名称压到 {0} 个字以内', most('title')))
        for k, n in (('what', '做什么'), ('who', '给谁用'), ('done', '怎样算成')):
            if words(d['goal'][k]) > most('goal'): print(T('“{0}”有 {1} 字，压到 {2} 字以内', n, words(d["goal"][k]), most('goal')))
        save(root, d); print(T('目标：') + T('；').join(x for x in d['goal'].values() if x) if any(d['goal'].values()) else T('已建好 pdd/，还没写目标')); return 0

    root = need_root(); d = load(root)
    if a.do == 'ask':
        import guard, live
        said = a.question.strip()
        if not said or len(re.findall('[？?]', said)) > 1:
            print(T('请填写一个问题，一次只问一件。'))
            return 1
        question = dict(question=said, options=[dict(label=x) for x in a.option])
        event = dict(tool_name='AskUserQuestion', tool_input=dict(questions=[question]), cwd=root)
        why = guard.judge(event)
        if why:
            print(why)
            return 1
        sid = os.environ.get('CODEX_THREAD_ID')
        if sid:
            live.main(dict(event, hook_event_name='PreToolUse', session_id=sid))
        print(T('请在聊天中展示成果和以下问题，等待用户答复。'), said, *a.option, sep='\n')
        return 0
    seen_ = dict(unknown=['x'], queue=['x'], decide=['q', 'a'], work=['x'], mark=['x'], part=['name', 'to'], plan=['title', 'step', 'link', 'risk'], see=['title'], check=['title']).get(a.do, []) + ['not_checked', 'moved']          # 会显示到看板上的
    if getattr(a, 'act', 'add') in ('add', 'run'): formal(*[y for k in seen_ for x in [getattr(a, k, None)] for y in (x if isinstance(x, list) else [x])])
    if a.do == 'unknown':
        if a.act == 'add':
            x = dict(id=new_id(d['unknowns'], 'unk'), text=a.x, risk=a.risk, status='没弄清', date=now()); d['unknowns'].append(x); [get(d, i).update(status='作废', replaced_by=x['id']) for i in a.replace or []]; t = file_under(d, x, a.part, a.replace or ()); save(root, d); t and print(t.strip())
        elif a.act == 'close': x = get(d, a.x); x.update(status='弄清了', by=a.by, closed=now()); save(root, d)
        refresh(root, d)
        o = sorted([x for x in d['unknowns'] if x['status'] == '没弄清'], key=lambda x: '高中低'.index(x['risk']))
        print(T('待明确事项 {0} 项，已明确 {1} 项', len(o), len(d["unknowns"]) - len(o))); [print(f'  {x["id"]} [{T(x["risk"])}] {x["text"]}') for x in o]
    elif a.do == 'decide':
        x = dict(id=new_id(d['decisions'], 'dec'), date=now(), by=a.by, q=a.q, a=a.a, basis=basis(root, a.basis), status='有效')
        m = told(a.moved); [part_of(d, k) for k in m]; [get(d, i) for i in a.src or []]; x.update(**({'from': a.src} if a.src else {}), **({'moved': m} if m else {}))
        for i in a.replace or []: get(d, i).update(status='作废', replaced_by=x['id'])
        for i in a.close or []: get(d, i).update(status='弄清了', by=x['id'], closed=now())
        d['decisions'].append(x); t = file_under(d, x, a.part, a.close or a.replace or a.src or ()); w = next((p['name'] for p in d['parts'] if x['id'] in p['items']), ''); w and m and (moves(d, w, m, x['id']), d.update(at=dict(now=w, moved=m))); save(root, d); refresh(root, d); print(T('{0} 已记下。', x["id"]) + ('' if x['basis'] else T('没有写依据。根据某份资料定的，用 --basis 指到用到的那部分；用户口头定的不用补。自行假定的规则不是决定，改记为待明确事项并请用户定：unknown add "…，为假定" --risk 高 --replace ') + x['id'] + T('。')) + t); s = unlinked(d, w, m) if w and m else ''; s and print(s); (d.get('plan') or {}).get('ok') and print(T('该决定是否影响计划：增减板块、调整顺序？有影响的，重新执行 plan，并在下一次确认时说明'))
    elif a.do == 'check' and a.act == 'add':
        if not (a.title and a.cmd): sys.exit(T('要写 --title 和 --cmd。来自某条决定或否决的，再加 --from dec1'))
        [get(d, i) for i in a.src or []]; c = dict(id=new_id(d['checks'], 'chk'), date=now(), kind='cmd', title=a.title, cmd=a.cmd, **{'from': a.src or []}, not_checked=a.not_checked or [], basis=basis(root, a.basis), timeout=a.timeout)
        r, s = run(root, a.cmd, a.timeout); no = broken(s); c['proved'] = r != 0 and not no; d['checks'].append(c); t = file_under(d, c, a.part, a.src or ()); save(root, d); t and print(t.strip()); tail = '\n'.join('    ' + x for x in s.splitlines()[-6:])
        if no: print(T('{0} 已登记，但它没跑起来，多半是程序还没写好，不能证明它拦得住。做好之后故意改坏一处，用 check prove {1} --cmd … 跑一次。\n{2}', c["id"], c["id"], tail))
        else: print(T('{0} 现在不通过，说明它拦得住。接着改到通过。\n{1}', c["id"], tail) if r else T('{0} 现在就通过，还证明不了它拦得住。拿改之前的或故意改坏的样子跑一次：check prove {1} --cmd …', c["id"], c["id"]))
    elif a.do == 'check' and a.act == 'prove':
        c = get(d, a.id[0]); r, s = run(root, a.cmd or sys.exit(T('要写 --cmd：拿改坏的样子跑这条检查')), a.timeout)
        if broken(s): print(T('{0} 没跑起来，不算数。先让它能跑：\n', c["id"]) + '\n'.join('    ' + x for x in s.splitlines()[-4:])); return 1
        if r: c['proved'] = True; save(root, d); print(T('{0} 对改坏的样子报了不通过，拦得住。', c["id"]))
        else: print(T('{0} 对改坏的样子也通过，拦不住，这条检查要重写。', c["id"])); return 1
    elif a.do == 'check' and a.act == 'drop':
        c = get(d, a.id[0]); out = c['kind'] == 'seen' and c.get('confirmed') and make(root, c)[0]; why = out and unasked(root, c, out); wipe(out or '')          # 确认过又变了的，不能去掉登记来放行
        if why: sys.exit(why)
        d['checks'].remove(c); [p['items'].remove(c['id']) for p in d['parts'] if c['id'] in p['items']]; save(root, d); wipe(os.path.join(root, 'pdd', 'seen', c['id'])); print(T('{0} 已去掉', c["id"]))
    elif a.do == 'check':
        red, _ = check_all(root, d, a.id or None); save(root, d); return 1 if red else 0
    elif a.do == 'see':
        c = dict(id=new_id(d['checks'], 'chk'), date=now(), kind='seen', title=a.title, make=a.make, **{'from': a.src or []}, not_checked=a.not_checked or [], ignore=a.ignore or [], tol=a.tol, pix=a.pix, timeout=a.timeout)
        out, e = make(root, c)
        if out is None: sys.exit(e)
        L = files(out); o2, e = make(root, c); same = o2 and all(f in files(o2) and not differ(os.path.join(out, f), os.path.join(o2, f), a.tol, a.pix) for f in L if not any(fnmatch.fnmatch(f, g) for g in c['ignore']))
        m = stamp(c, out); wipe(out); wipe(o2 or '')
        if not same: sys.exit(T('同一份代码做两遍，结果不一样，没法拿来比。先固定随机数、时间这类会变的东西，或用 --ignore 排除。'))
        d['checks'].append(c); versions(root, [(c['id'], m, None)]); t = file_under(d, c, a.part, a.src or ()); save(root, d); fill(root, d, [p['name'] for p in d['parts'] if c['id'] in p['items']]); refresh(root, d); print(T('{0} 产出 {1}，两遍一致。给用户看过再 confirm。', c["id"], T("、").join(L[:5])) + t)
    elif a.do == 'card':
        s = a.text
        if len(s) < 250 and os.path.isfile(s):
            with open(s, encoding='utf-8') as f: s = f.read()
        n = words(s); why = gate(root, s) + wording(s)
        if len(re.findall('[？?]', s)) > 1: why.append(T('像是问了不止一件事。一张卡只问一件，要他给资料也算一件'))
        if not re.search(SAID, s): why.append(T('未写明未检查的内容。均已检查的，写“均已检查”'))
        for q in a.picture or []:
            if not os.path.isfile(q): why.append(T('图不存在：{0}', q))
        if d['parts'] and a.picture and not a.part: why.append(T('没写这张卡在看哪一块：--part，可选 {0}', T("、").join(p["name"] for p in d["parts"])))
        if not a.picture and not a.no_picture: why.append(T('没有图。确实没有画面的，用 --no-picture 写明拿什么代替，例如一组真实的输入和输出'))
        if not why and d['parts'] and a.part:
            import overview
            m = told(a.moved); look(root, d, a.part, m); place(d); save(root, d); log(root, a.part, T('准备提交确认')); refresh(root, d); q = overview.strip(root, d, state(root), (a.picture or [''])[0], a.part); mark(root, dict(state(root) or dict(time='', tree=tree_mark(root), red=[], wait=[]), card=tree_mark(root)))
            print(hand(q) if q else T(NO_PIC) + T('；仍不行时照原图发，并写明当前板块')); also(root, d, a.part, m)
        elif not why and (os.environ.get('ANTIGRAVITY_AGENT') or os.environ.get('CODEX_THREAD_ID')): [print(hand(q)) for q in a.picture or []]
        bare = [x for x in d['decisions'] if x['status'] == '有效' and not x.get('basis') and not x.get('told')]
        if bare and not why: print(T('登记为决定、但没有依据：') + T('；').join(f'{x["id"]} {x["a"]}' for x in bare) + T('。用户没有亲口定过的属于你的假定，在提问里写明并请他定')); [x.update(told=now()) for x in bare]; save(root, d)
        print(T('可以交，{0} 字。交之前自己先看一遍图，数一数图里的东西和文字说的对不对得上。', n) if not why else T('先别交：\n') + '\n'.join('  ' + x for x in why) + (T('\n  没通过的事要用户来定时，在卡片里写明哪条没通过、为什么') if has(why, 'red') else '')); return 1 if why else 0
    elif a.do == 'confirm':
        c = get(d, a.id)
        if c.get('kind') != 'seen': sys.exit(T('{0} 是命令检查，不用确认。确认针对的是用 see add 登记的样子。', a.id))
        import heard; k = heard.kind(a.note)
        if k == '空': sys.exit(T('确认须附用户的原话：--note "…"。用户没有明确认可过的，先出示成果并提问，不要代为拟写'))
        if k == '催': sys.exit(T('“{0}”只是要求推送或继续，没有说成果是否符合要求，不能据此确认。', a.note) + T(SHOW_IT))
        bad = [r for r in d['rejections'] if r['on'] == c['id'] and r['status'] == '未改好']
        for r in bad:
            mine = [x for x in d['checks'] if r['id'] in x['from']]
            if not mine or not all(run(root, x['cmd'], x.get('timeout', 120))[0] == 0 for x in mine): sys.exit(T('{0} 否决的事还没写成检查并改到通过，不能存成基准。', r["id"]))
        out, e = make(root, c)
        if out is None: sys.exit(e)
        why = unasked(root, c, out)
        if why: wipe(out); sys.exit(why)
        p = os.path.join(root, 'pdd', 'seen', c['id']); wipe(p); shutil.copytree(out, p); wipe(out)
        versions(root, [(c['id'], stamp(c, p), True)]); c['confirmed'] = dict(time=now(), by=a.by, note=a.note); [r.update(status='改好了') for r in bad]; save(root, d); s = state(root); s and mark(root, dict(s, red=[x for x in s['red'] if not x.startswith(c['id'] + ' ')], wait=[x for x in s['wait'] if not x.startswith(c['id'] + ' ')])); pictures(root, d, c, p); refresh(root, d); print(T('{0} 已存成基准，以后变了会报。', c["id"])); then(root, d)
    elif a.do == 'reject':
        a.on and get(d, a.on); r = dict(id=new_id(d['rejections'], 'rej'), date=now(), on=a.on, words=a.words, status='未改好'); d['rejections'].append(r); file_under(d, r, '', [a.on]); save(root, d); refresh(root, d)
        print(T('{0} 已记下。动代码之前先写检查：check add --from {1} --title … --cmd …，它现在应当不通过。', r["id"], r["id"]))
    elif a.do == 'part':
        import overview
        if a.act == 'add':
            p = next((p for p in d['parts'] if p['name'] == a.name), None); t = [dict(name=k, why=v) for k, v in told(a.to).items()]
            if not a.name or overview.long(a.name): sys.exit(T('名字要写，{0} 个字以内，用他看得懂的说法', most('name')))
            if not p:
                if len(d['parts']) >= overview.PART_MAX: sys.exit(T('已经有 {0} 块，看板放不下了。把相近的合并，或者先 part drop', overview.PART_MAX))
                p = dict(id=new_id(d['parts'], 'part'), name=a.name, to=[], items=[], date=now()); d['parts'].append(p)
            p['to'] = [x for x in p['to'] if x['name'] not in {y['name'] for y in t}] + t
        elif a.act == 'put': put_in(d, a.name, a.x)
        elif a.act == 'pic':
            p = part_of(d, a.name); x, _, f = (a.x or [''])[0].replace('\\', '/').partition('/'); q = dict(see=x, file=f) if any(c['id'] == x and c['kind'] == 'seen' for c in d['checks']) else dict(path=a.x[0].replace('\\', '/')) if a.x and os.path.isfile(os.path.join(root, a.x[0])) else sys.exit(T('写登记过的成果，例如 chk2 或 chk2/外观.png；或者项目里的图片路径'))
            if a.crop:
                try: q['crop'] = [float(v) for v in re.split('[,，]', a.crop)]; assert len(q['crop']) == 4 and all(0 <= v <= 1 for v in q['crop']) and q['crop'][2] > 0 and q['crop'][3] > 0
                except (ValueError, AssertionError): sys.exit(T('--crop 写四个 0 到 1 之间的数：左、上、宽、高，例如 0.6,0.1,0.3,0.3'))
            p['pic'] = {k: v for k, v in q.items() if v}; f = os.path.join(root, 'pdd', '.out', 'pic', p['id'] + '.jpg'); os.path.isfile(f) and os.remove(f); fill(root, d, [a.name])
            if not os.path.isfile(f): sys.exit(T('没取到画面，核对成果里有没有这个文件'))
            k = overview.ratio(root, p)
            if q.get('crop') and k and not 1.1 < k < 2.5: print(T('裁出来的宽是高的 {0:.1f} 倍，看板上的画面约 2 倍，边上会被切掉。重裁一下', k))
        elif a.act == 'drop':
            p = part_of(d, a.name); d['parts'].remove(p)
            for q in d['parts']: q['to'] = [t for t in q['to'] if t['name'] != a.name]
            if (d.get('at') or {}).get('now') == a.name: d['at'] = dict(now='', moved={})
            if d.get('plan'): d['plan']['steps'] = [x for x in d['plan']['steps'] if x['part'] != a.name]
        if any(p.get('at') for p in d['parts']) and all(t['name'] in {q['name'] for q in d['parts']} for p in d['parts'] for t in p['to']): place(d)
        save(root, d); s = state(root); a.act == 'add' and len(d['parts']) > 8 and print(T('已经 {0} 块了。看板放得下，但先想想有没有能合并的', len(d["parts"])))
        if all(t['name'] in {q['name'] for q in d['parts']} for p in d['parts'] for t in p['to']): refresh(root, d)
        for p in d['parts']: h = len(overview.hanging(d, p)); print(T('{0}：{1}', p["name"], overview.status(d, s, p)) + (T('，高风险 {0} 项', h) if h else '') + (T('，影响 {0}', T("、").join(t["name"] for t in p["to"])) if p['to'] else '') + T('，记录 {0} 条', len(p["items"])))
    elif a.do == 'mark':
        import overview; m = overview.mine(d, part_of(d, a.name))
        if m['checks'] or m['rejections']: sys.exit(T('“{0}”登记过检查、成果或修改意见，状态由它们得出，不能手工标注', a.name))
        if a.state == '已确认' and not a.note: sys.exit(T('标为已确认须附用户的原话：--note "…"。他没有明确说过的，标为待确认'))
        x = dict(id=new_id(d['marks'], 'mark'), state=a.state, text=a.x, date=now(), note=a.note); d['marks'].append(x); put_in(d, a.name, [x['id']]); save(root, d); refresh(root, d); log(root, a.name, a.x or a.state, '说'); print(T('看板已更新：“{0}”{1}', a.name, a.state)); remind(d)
    elif a.do == 'work':
        part_of(d, a.name); d['at'] = dict(now=a.name, moved={}); P = d.get('plan') or {}; P.get('ok') and P['did'].setdefault(a.name, now()); save(root, d); log(root, a.name, a.x, '说'); print(T('看板已标示“{0}”', a.name))
        if P and not P['ok']: print(T('初步计划尚未获批准。已获批准的先执行 plan --ok，否则暂停等待用户'))
        elif P and a.name not in {x['part'] for x in P['steps']}: print(T('“{0}”不在计划里。计划变了就改一遍 plan，下一张卡里带一句', a.name))
        unseen(root, d, a.name); remind(d)
    elif a.do == 'plan':
        P = d.get('plan')
        if a.step or a.title: plan(root, d, a) if a.step and a.title else sys.exit(T('要写这次做什么，再按先后写每一步：plan "按安装顺序装箱" --step "读箱单=识别每件的尺寸" --link "读箱单>排箱=尺寸"'))
        elif not P: sys.exit(T('现在没有计划。plan "这次做什么" --step "块名=要做出什么" --link "甲>乙=影响什么"'))
        elif a.ok: P['ok'] = P['ok'] or now(); save(root, d); refresh(root, d); print(T('已记录批准。未完成：{0}。动手前用 work 说在哪一块', T("、").join(left(root, d))))
        elif a.end: r = left(root, d); d.setdefault('plans', []).append(dict(d.pop('plan'), end=now())); save(root, d); refresh(root, d); print(T('“{0}”已归档。', P["title"]) + (T('未完成：{0}，告知用户', T("、").join(r)) if r else ''))
        else: show_plan(root, d)
    elif a.do == 'board':
        u = open_board(root, d) or sys.exit(T(NO_BOARD) + T('。仍无法开启时，用 map 画成图给用户看'))
        print(T('看板 {0}\n所有项目 {1}/\n{2}。开一次就行，之后它自己更新', u, u.split("/p/")[0], viewed(root, a.show)))
        if not d['parts']: print(T(NO_PARTS))
        remind(d)
    elif a.do == 'shot':
        import overview; m = re.fullmatch(r'(\d{2,4})[xX×*](\d{2,5})', a.size) or sys.exit(T('尺寸写成 宽x高，例如 1280x860'))
        a.page = a.page if '://' in a.page else os.path.join(os.getcwd(), a.page)
        if not overview.address(root, a.page): sys.exit(T('找不到页面：{0}。只能截取项目文件夹内的页面，或本机服务的网址，例如 http://localhost:5173/', a.page))
        out = os.path.abspath(a.out); print(T('已截图：{0}', out)) if overview.capture(root, a.page, out, int(m[1]), int(m[2]), a.scale, a.wait, a.three) else sys.exit(T(NO_PIC)); s = hand(out); '](' in s and print(T('需要给用户看时，') + s)
    elif a.do == 'map':
        import overview
        if not d['parts']: sys.exit(T(NO_PARTS))
        look(root, d, a.now, told(a.moved)); fill(root, d); place(d); save(root, d); q = overview.whole(root, d, state(root), title(root)); refresh(root, d); s, h = overview.summary(d, state(root)); print(T('{0}；高风险 {1} 项', s, h))
        loose(d)
        if len(d['parts']) < 4: print(T('只有 ') + str(len(d['parts'])) + T(' 块。项目不小的话再分细一点'))
        print(hand(q) if q else T('{0}；仍不行时，请用户打开 {1}', T(NO_PIC), os.path.join(root, T("全貌.html")))); a.now and also(root, d, a.now, pairs(a.moved)); print(T('发之前自己先看一遍：字有没有压在一起，画面看不看得出是什么。看不出就用 part pic 裁到要紧的地方'))
    elif a.do == 'word':
        if a.pairs or a.file or a.ok or a.undo: reworded(root, d, a)
        else: [print(f'{k}={v}'.replace('\n', '⏎')) for k, v in shown(d)]
    elif a.do == 'accept':
        c = get(d, a.id); x = get(d, a.by)
        if c.get('kind') == 'seen':                                              # 成果要用户看过才能放行，不能借认下绕过去
            import heard; out, _ = make(root, c); why = T('“{0}”只是要求推送或继续，没有说成果是否符合要求，不能据此确认。', x['a']) + T(SHOW_IT) if heard.kind(x.get('a')) == '催' else unasked(root, c, out); wipe(out or '')
            if why: sys.exit(why)
        c['accepted'] = dict(by=a.by, date=now()); save(root, d); print(T('{0} 由 {1} 认下，不再拦，每次仍会列出来。', a.id, a.by))
    elif a.do == 'renew':
        x = get(d, a.id); x['basis'] = basis(root, [b['spec'] for b in x.get('basis') or []]); x.setdefault('renewed', []).append(dict(date=now(), note=a.note)); save(root, d); print(T('{0} 的依据已按现在的内容更新。', a.id))
    elif a.do == 'queue':
        if a.act == 'add':
            if len(d['queue']) >= QUEUE_MAX: print(T('已经攒了 {0} 张，停下来，先把这些给用户看：', QUEUE_MAX)); [print(f'  {q["id"]} {q["title"]}') for q in d['queue']]; return 1
            d['queue'].append(dict(id=new_id(d['queue'], 'ask'), title=a.x, date=now()))
        elif a.act == 'done': d['queue'].remove(get(d, a.x))
        save(root, d); print(T('攒着 {0} 张', len(d["queue"]))); [print(f'  {q["id"]} {q["title"]}') for q in d['queue']]
    elif a.do == 'status':
        s = state(root); o = sorted([x for x in d['unknowns'] if x['status'] == '没弄清'], key=lambda x: '高中低'.index(x['risk'])); L = [x for x in d['decisions'] if x['status'] == '有效']
        print(T('目标：') + (T('；').join(x for x in d['goal'].values() if x) or T('还没写'))); show_plan(root, d)
        print(T('待明确事项 {0} 项，已明确 {1} 项', len(o), len(d["unknowns"]) - len(o)) + (T('，下一件：{0} {1}', o[0]["id"], o[0]["text"]) if o else ''))
        print(T('有效决定 {0} 条', len(L)) + ''.join(f'\n  {x["id"]} {x["a"][:60]}' for x in L[-3:]))
        c = [x for x in d['checks'] if x['kind'] == 'cmd']; v = [x for x in d['checks'] if x['kind'] == 'seen']; print(T('检查 {0} 条，确认过的样子 {1} / {2}', len(c), sum(bool(x.get("confirmed")) for x in v), len(v)))
        if s: print(T('上次检查 {0}，不通过 {1}', s["time"], len(s["red"])) + (T('，之后又改过东西') if s['tree'] != tree_mark(root) else '') + ''.join(f'\n  {x}' for x in s['red']))
        elif d['checks']: print(T('还没跑过检查'))
        if d['parts']:
            import overview; t, h = overview.summary(d, s); print(T('{0}；高风险 {1} 项。回到项目先发一次全貌：map', t, h)); unseen(root, d)
        elif sum(len(d[k]) for k in ('checks', 'decisions', 'unknowns')) >= 8: print(T('提醒    {0}', T(NO_PARTS)))
        remind(d)
        if d['queue']: print(T('攒着的卡 {0} 张', len(d["queue"])) + ''.join(f'\n  {q["id"]} {q["title"]}' for q in d['queue']))
    return 0

if __name__ == '__main__':
    try: r = main()
    finally:                                                                   # 命令出错也一样：看板停了就顺手开回来
        try: import live; live.wake(find_root() or '')
        except Exception: pass
    sys.exit(r)
