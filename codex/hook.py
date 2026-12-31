# -*- coding: utf-8 -*-
"""Codex 钩子：说明何时加载技能、交付前核对、AI 动态、看板常开。判断都在 ../scripts 的 guard.py、live.py、board.py 里，这里只把工具名和事件换成它们认识的写法。
由 Codex 在沙箱外运行，每次事件一个进程，所以只挂必要的事件，启动也精简（-S -E，只用标准库）。放行时什么都不输出；出错一律放行。"""
import json, os, re, sys, time
sys.dont_write_bytecode = True
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.realpath(D), 'scripts')); import lang
HOME = os.environ.get('PDD_HOME') or os.path.join(os.path.expanduser('~'), '.claude', 'keyline')       # 与 board.py 相同
BOARD_TTL = 300                                                                # 看板确认在运行后，五分钟内不再确认
RULE = '''用户提出开发任务时，先读取 keyline 技能，再查看或修改文件，并按它的流程执行。文件位置：{0}
从头开始的项目、新增功能、用户指出哪里不对，都属于开发任务；看起来只需改一行的也先读取，由该技能判断是否属于小事。只问答、只读代码、写文档、制作演示文稿时不读取。由其他智能体分派的子任务不读取，直接完成。'''

def turn(e):
    """换成 Claude Code 的写法。一个补丁可能改几个文件，一个文件一条"""
    t = str(e.get('tool_name') or ''); a = e.get('tool_input'); a = a if isinstance(a, dict) else {}; cwd = e.get('cwd') or ''; ev = e.get('hook_event_name')
    pick = lambda o: dict(label=str(o.get('label', '')), description=str(o.get('description', ''))) if isinstance(o, dict) else dict(label=str(o))
    if t.startswith('request_user_input'): L = [('AskUserQuestion', dict(questions=[dict(question=str(x.get('question') or x.get('title') or ''), options=[pick(o) for o in x.get('options') or []]) for x in a.get('questions') or []]))]
    elif t == 'Bash': L = [('PowerShell' if os.name == 'nt' else 'Bash', dict(command=str(a.get('command') or '')))]
    elif t == 'apply_patch': L = [('Edit', dict(file_path=os.path.join(cwd, f))) for f in re.findall(r'^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$', str(a.get('command') or ''), re.M)[:6]]
    else: L = []
    return [dict(hook_event_name={'Interrupt': 'Stop'}.get(ev, ev), tool_name=n, tool_input=q, cwd=cwd, session_id=e.get('session_id') or '', agent_id=e.get('agent_id') or '') for n, q in L or [('', {})]]

def using(sid, add=False):
    """这个会话有没有在用本技能：读过正文、点过名或跑过它的命令。单独记一份，会话记录里本来就写着技能的位置，查不准"""
    f = os.path.join(HOME, 'codex.json')
    try:
        with open(f, encoding='utf-8') as g: L = json.load(g)
    except (OSError, ValueError): L = []
    if not add or sid in L: return sid in L
    os.makedirs(HOME, exist_ok=True); t = f'{f}.{os.getpid()}.tmp'
    with open(t, 'w', encoding='utf-8') as g: json.dump((L + [sid])[-300:], g)
    os.replace(t, f); return True

def main():
    e = json.loads(sys.stdin.buffer.read().decode('utf-8', 'replace') or '{}'); ev = e.get('hook_event_name'); t = str(e.get('tool_name') or ''); sid = str(e.get('session_id') or ''); import live
    def front(opening=False, force=False):                                     # 让独立看板窗口显示这个项目。另起进程去说，不拖慢会话
        import window; r = window.able() and live.near(e.get('cwd') or os.getcwd())
        if r: live.detach([sys.executable, window.__file__, json.dumps(dict(root=r, open=opening, born=window.born() if opening else 0, force=force))])
    if ev == 'SessionStart': live.main(turn(e)[0]); front(True); return dict(hookSpecificOutput=dict(hookEventName=ev, additionalContext=lang.T(RULE, os.path.join(D, 'SKILL.md'))))
    if ev == 'PostToolUse' and t.endswith('_async'): return                    # 只是发出去了，用户还没答
    if ev == 'UserPromptSubmit': front()
    here = live.find_root(e.get('cwd') or os.getcwd())
    if ev == 'Stop' and here and live.asked(here, sid): return                 # 提问后结束本轮，看板仍要显示待答复
    E = turn(e); root = next((r for r in [live.main(x) for x in E] if r), None); cmd = str(E[0]['tool_input'].get('command', '')) if t == 'Bash' else ''
    if sid and (re.search(r'(?:keyline|progressive-dev)[\\/]+(SKILL\.md|scripts[\\/]+pdd\.py)', cmd) or ev == 'UserPromptSubmit' and re.search(r'[$/](?:keyline|progressive-dev)\b', str(e.get('prompt') or ''))): using(sid, True)
    if ev != 'PreToolUse': return
    at = root or (E[0]['cwd'] if re.search(r'pdd\.py["\']?\s+init\b', cmd) and os.path.isdir(E[0]['cwd']) else '')       # 建立记录和定计划常写在一条命令里
    if at and 'pdd.py' in cmd:                                                 # 沙箱里起不了服务，由这里开好
        f = os.path.join(at, 'pdd', '.out', 'board.url')
        if not os.path.isfile(f) or time.time() - os.path.getmtime(f) > BOARD_TTL: import board; board.launch(at)
        if re.search(r'\bboard\b', cmd): front(True, '--show' in cmd)
    if (E[0]['tool_name'] == 'AskUserQuestion' or re.search(r'\bgit\b.*\bpush\b', cmd, re.S)) and using(sid):
        import guard; why = guard.judge(E[0])
        if why: return dict(hookSpecificOutput=dict(hookEventName=ev, permissionDecision='deny', permissionDecisionReason=why))

if __name__ == '__main__':
    try: r = main()
    except Exception: r = None
    if r: sys.stdout.buffer.write(json.dumps(r, ensure_ascii=False).encode()); sys.stdout.flush()
