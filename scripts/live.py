# -*- coding: utf-8 -*-
"""钩子：AI 每次动手记一笔，看板靠它显示正在哪几块干活。只往 pdd/.out/live.jsonl 里添一行，不出声、不拦任何事。"""
import json, os, re, sys, time
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lang; from lang import T
HOME = os.environ.get('PDD_HOME') or os.path.join(os.path.expanduser('~'), '.claude', 'keyline')          # 看板服务的登记放在这里
KIND = dict(Edit='改', Write='改', MultiEdit='改', NotebookEdit='改', Read='看', Grep='找', Glob='找', Bash='跑', PowerShell='跑', AskUserQuestion='问', Agent='派', Task='派', SendUserFile='发', TodoWrite='计划', WebSearch='查', WebFetch='查', Skill='')

def find_root(p):
    p = os.path.abspath(p)
    while True:
        if os.path.exists(os.path.join(p, 'pdd', 'pdd.json')): return p
        q = os.path.dirname(p)
        if q == p: return None
        p = q

def note(root, **e):
    d = os.path.join(root, 'pdd', '.out'); f = os.path.join(d, 'live.jsonl'); os.makedirs(d, exist_ok=True)
    try:
        if os.path.getsize(f) > 1500000:                                       # 太长时只留后面一段
            with open(f, 'rb') as g: g.seek(-300000, 2); g.readline(); b = g.read()
            with open(f, 'wb') as g: g.write(b)
    except OSError: pass
    with open(f, 'ab') as g: g.write((json.dumps(dict(t=round(time.time(), 1), **{k: v for k, v in e.items() if v}), ensure_ascii=False) + '\n').encode())

def put(t, p):
    """把写好的临时文件换上去。杀毒软件或网盘正在读原来那份时会被拒绝，稍候再试"""
    for i in range(16):
        try: return os.replace(t, p)
        except PermissionError:
            if i == 15: raise
            time.sleep(.1)

def detach(a):
    """在后台起一个程序：不弹窗、不等它、不占着调用者的输出；能脱离就脱离"""
    import subprocess; k = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, cwd=os.path.expanduser('~'))
    if os.name != 'nt': subprocess.Popen(a, start_new_session=True, **k); return
    for f in (0x08000000 | 0x00000200 | 0x01000000, 0x08000000 | 0x00000200):
        try: subprocess.Popen(a, creationflags=f, **k); return
        except OSError: continue

def hold():
    """占住看板服务的位置。占得到，说明没有服务在运行；占不到返回空。随文件关闭或进程结束放开"""
    f = open(os.path.join(HOME, 'board.lock'), 'a+b')
    try:
        if os.name == 'nt': import msvcrt; f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else: import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError: f.close(); return None

same = lambda p: os.path.normcase(os.path.realpath(p))
def reg(name):
    """读看板服务的登记，读不到当作没有"""
    try:
        with open(os.path.join(HOME, name), encoding='utf-8') as f: d = json.load(f); return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}

def near(cwd):
    """这个文件夹对应哪个开过看板的项目：它所在的那个；不在项目里的，看它下一级是不是正好有一个。说不准就当没有"""
    c = same(cwd); L = [r for r in reg('projects.json').values() if os.path.isfile(os.path.join(r, 'pdd', 'pdd.json'))]; up = [r for r in L if (c + os.sep).startswith(same(r) + os.sep)]; kids = [r for r in L if os.path.dirname(same(r)) == c]
    return max(up, key=len) if up else kids[0] if len(kids) == 1 else None

def wake(root):
    """看板服务会随客户端重启而停，也会闲置退出。开过看板的项目一有动静就在后台开回来，不用谁去重开"""
    try: lock = same(root) in map(same, reg('projects.json').values()) and hold()
    except OSError: return                                                     # 在沙箱里写不了登记目录
    if lock: lock.close(); detach([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'board.py'), 'open', root])

def greet(e):
    """会话打开或用户发消息时，让独立看板窗口显示这个项目，见 window.py。返回要告诉 AI 的话。只在桌面应用里做"""
    root = os.environ.get('CLAUDE_CODE_ENTRYPOINT') == 'claude-desktop' and near(e.get('cwd') or os.getcwd()); opening = e.get('hook_event_name') == 'SessionStart'
    if not root: return ''
    lang.at(root); import window; again = T('本会话用过 keyline 技能的，用 Skill 工具重新调用一次：重新打开后，它的交付前核对和看板动态不再生效。随后接着原来的进度继续，不从头执行流程')
    if window.able():
        window.tell(dict(root=root, open=opening, born=window.born() if opening else 0), 16)
        return T('本会话刚重新打开。先完成这一项，再继续处理用户的消息，不必向用户说明：{0}。看板显示在独立窗口中，由程序自动打开和切换，不必再用浏览器面板。', again) if e.get('source') == 'resume' else ''
    if not opening: return ''
    import board; end = time.time() + 16                                       # 开不了独立窗口的系统：等看板答得上，再请 AI 在面板里打开，免得是空白页
    while not (p := board.alive()[0]) and time.time() < end: time.sleep(.3)
    show = (T('让用户看到项目看板：先调用 mcp__Claude_Browser__preview_start，url 为 http://localhost:{0}/p/{1}/', p, board.key(root)) if p else T('看板尚未就绪：先在项目目录执行 `pdd board` 取得网址，用 mcp__Claude_Browser__preview_start 打开')) + T('；再调用 mcp__ccd_view__show_pane，pane 为 preview。两步都要做，尚未加载的用 ToolSearch 一次加载；没有这两个工具时，把网址写进回复')
    if e.get('source') != 'resume': return T('本项目有看板。先完成这一项，再继续处理用户的消息，不必向用户说明：{0}。', show)
    return T('本会话刚重新打开，浏览器面板没有保留。先完成以下两项，再继续处理用户的消息，不必向用户说明：\n1. {0}。\n2. {1}。', show, again)

def asked(root, sid):
    """这个会话最后做的一件事是不是向用户提问。有的软件提问后就结束本轮，答复到下一轮才来"""
    try:
        with open(os.path.join(root, 'pdd', '.out', 'live.jsonl'), 'rb') as f: f.seek(0, 2); f.seek(max(0, f.tell() - 20000)); L = f.read().decode('utf-8', 'replace').splitlines()
    except OSError: return False
    for x in reversed(L):
        try: e = json.loads(x)
        except ValueError: continue
        if e.get('s') == sid[:8]: return e.get('k') == '问'
    return False

def main(e=None):
    """记一笔，返回所在项目的目录。其他智能体的插件把事件换成同样的写法后直接调用"""
    e = e if e is not None else json.loads(sys.stdin.buffer.read().decode('utf-8', 'replace') or '{}'); q = e.get('tool_input') or {}; tool = e.get('tool_name') or ''; ev = e.get('hook_event_name') or ''; cwd = e.get('cwd') or os.getcwd(); cmd = str(q.get('command', ''))
    path = str(q.get('file_path') or q.get('notebook_path') or q.get('path') or ''); root = find_root(os.path.dirname(path) if os.path.isabs(path) else cwd) if path else None
    if not root and cmd:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from guard import places
        root = next((r for r in (find_root(p) for p in places(cwd, cmd) if os.path.isdir(p)) if r), None)
    root = root or find_root(cwd) or (near(cwd) if ev in ('SessionStart', 'UserPromptSubmit', 'Stop', 'SessionEnd') else None)
    if root: jot(e, root, ev, tool, q, path, cmd)
    if root and ev in ('UserPromptSubmit', 'SessionStart'): wake(root)         # 打开会话要在用户的设置里另挂一条，见 references/Claude-Code.md
    return root

def jot(e, root, ev, tool, q, path, cmd):
    who = dict(s=str(e.get('session_id') or '')[:8], a=str(e.get('agent_id') or '')[:8], m=e.get('mute'))          # m：用户点停止时，那个软件不会通知钩子
    if ev in ('Stop', 'SubagentStop', 'SessionEnd'): return note(root, e='停', **who)
    if ev == 'UserPromptSubmit': return note(root, e='说话', **who)
    if ev == 'PostToolUse': return note(root, e='答', **who) if tool == 'AskUserQuestion' else None
    k = '计划' if tool.endswith('update_plan') else KIND.get(tool, '')
    if not k: return
    rel = lambda p: os.path.relpath(p, root).replace('\\', '/') if os.path.isabs(p) and os.path.splitdrive(os.path.abspath(p))[0].lower() == os.path.splitdrive(root)[0].lower() else p.replace('\\', '/')
    f = [rel(path)] if path and os.path.splitext(path)[1] else []; x = ''; plan = None
    if k == '跑':
        if re.search(r'pdd\.py["\']?\s', cmd): return                          # pdd.py 自己会记，写得更准
        x = str(q.get('description') or '')[:60]; f = sorted({m.replace('\\', '/') for m in re.findall(r'[^\s"\'|&;<>()=,]+\.[A-Za-z0-9]{1,5}\b', cmd) if os.path.isfile(os.path.join(root, m))})[:6]
    elif k == '问': x = '\n'.join(str(i.get('question', '')) for i in q.get('questions') or [])[:300]
    elif k == '派': x = str(q.get('description') or '')[:60]
    elif k == '发': lang.at(root); x = T('、').join(os.path.basename(str(p).replace('\\', '/')) for p in q.get('files') or [])[:80]
    elif k == '计划':
        L = q.get('items') or q.get('todos'); plan = dict(L=[[str(i.get('content', ''))[:40], str(i.get('status', ''))[:1]] for i in L]) if L else {j: q[j] for j in ('advance', 'done', 'start') if q.get(j)}
        if not plan: return
    if f and f[0].startswith('..'): f = []
    if k in '改看找' and not f: return
    note(root, e='做', k=k, f=f, x=x, plan=plan, **who)

if __name__ == '__main__':
    try:
        e = json.loads(sys.stdin.buffer.read().decode('utf-8', 'replace') or '{}'); main(e); s = greet(e) if e.get('hook_event_name') in ('SessionStart', 'UserPromptSubmit') else ''
        if s: print(json.dumps(dict(hookSpecificOutput=dict(hookEventName='SessionStart', additionalContext=s))))
    except Exception: pass                                                     # 记不成就算了，不能耽误干活
