# -*- coding: utf-8 -*-
"""Antigravity 钩子：交付前核对、AI 动态、看板常开。判断都在 ../scripts 的 guard.py、live.py、board.py 里，这里只把工具名和事件换成它们认识的写法。
由 Antigravity 在沙箱外运行，每次事件一个进程，所以只挂必要的事件，启动也精简（-S -E，只用标准库）。它要求退出码为 0 并回一段 JSON，否则当作没有这个钩子；放行时回空的 {}，不写 allow，免得替用户批准。出错一律放行。"""
import json, os, re, sys, time
sys.dont_write_bytecode = True
S = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'scripts'); sys.path.insert(0, S)
TOOLS = dict(ask_question='AskUserQuestion', run_command='PowerShell' if os.name == 'nt' else 'Bash', read_file='Read', write_file='Write', edit_file='Edit', invoke_subagent='Agent', update_steps='TodoWrite', search_web='WebSearch')
HOME = os.environ.get('PDD_HOME') or os.path.join(os.path.expanduser('~'), '.claude', 'keyline')       # 与 board.py 相同
BOARD_TTL = 300                                                                # 看板确认在运行后，五分钟内不再确认

def turn(e):
    c = e.get('toolCall') or {}; t = c.get('name') or ''; a = c.get('args') or {}; s = e.get('conversationId') or ''; r = e.get('rootConversationId') or s
    if t == 'ask_question': q = dict(questions=[dict(question=x.get('question', ''), options=[dict(label=str(o)) for o in x.get('options') or []]) for x in a.get('questions') or []])
    elif t == 'run_command': q = dict(command=a.get('CommandLine') or '', description=a.get('toolSummary') or '')
    elif t == 'update_steps': q = dict(todos=[dict(content=x.get('title', ''), status=dict(done='completed', skipped='completed').get(x.get('status'), x.get('status') or '')) for x in a.get('steps') or []])
    elif t == 'invoke_subagent': q = dict(description=a.get('Role') or ', '.join(str(x.get('Role', '')) for x in a.get('Subagents') or []))
    else: q = dict(file_path=a.get('Path') or '')
    return dict(hook_event_name=e.get('hookEventName'), tool_name=TOOLS.get(t, ''), tool_input=q, cwd=e.get('cwd') or next(iter(e.get('workspacePaths') or []), ''), session_id=r, agent_id='' if s == r else s, mute=1)

def uses(log):
    """这个会话读过本技能没有。只提到名字不算"""
    try:
        with open(log, encoding='utf-8', errors='replace') as f: return any(re.search(r'(?:keyline|progressive-dev)[\\/]+SKILL\.md|<USER_REQUEST>\\n/(?:keyline|progressive-dev)', x) for x in f)
    except OSError: return False

def remember(conv, root):
    """记下这个会话在哪个项目里干活，侧栏看板靠它找项目：工作区可能是上一级文件夹"""
    f = os.path.join(HOME, 'agy.json')
    try:
        with open(f, encoding='utf-8') as g: d = json.load(g)
    except (OSError, ValueError): d = {}
    if d.get(conv) == root: return
    d.pop(conv, None); d[conv] = root; os.makedirs(HOME, exist_ok=True); t = f'{f}.{os.getpid()}.tmp'
    with open(t, 'w', encoding='utf-8') as g: json.dump(dict(list(d.items())[-300:]), g, ensure_ascii=False, indent=1)
    os.replace(t, f)

def main():
    e = json.loads(sys.stdin.buffer.read().decode('utf-8', 'replace') or '{}'); ev = e.get('hookEventName')
    if ev == 'Stop' and e.get('fullyIdle') is False: return {}                 # 后台还有任务，不算停
    import live; E = turn(e); root = live.main(E); cmd = E['tool_input'].get('command', '')
    if root and E['session_id']: remember(E['session_id'], root)
    if ev != 'PreToolUse': return {}
    at = root or (E['cwd'] if re.search(r'pdd\.py["\']?\s+init\b', cmd) and os.path.isdir(E['cwd']) else '')       # 建立记录和定计划常写在一条命令里
    if at and 'pdd.py' in cmd:                                                 # 沙箱里起不了服务，由这里开好
        f = os.path.join(at, 'pdd', '.out', 'board.url')
        if not os.path.isfile(f) or time.time() - os.path.getmtime(f) > BOARD_TTL: import board; board.launch(at)
    if (E['tool_name'] == 'AskUserQuestion' or re.search(r'\bgit\b.*\bpush\b', cmd, re.S)) and uses(e.get('transcriptPath') or ''):
        import guard; why = guard.judge(E)
        if why: return dict(decision='deny', reason=why)
    return {}

if __name__ == '__main__':
    try: r = main()
    except Exception: r = {}
    sys.stdout.buffer.write(json.dumps(r, ensure_ascii=False).encode()); sys.stdout.flush()
