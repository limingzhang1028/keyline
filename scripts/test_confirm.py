# -*- coding: utf-8 -*-
"""确认须出自用户的自测：python test_confirm.py [重现|用语|变化|记录]，几组可以同时跑，各十几秒。
重现：2026-12-31 真实会话中出现过的一串命令，推送被拦后拿推送要求当作确认。用语：哪些话算认可，哪些只是催促。变化：成果变了以后用户没有认可过的，不能存成基准。记录：四种智能体的会话记录都读得到用户的话。"""
import os; os.environ.setdefault('PDD_LANG', 'zh')                              # 查中文的表现，装的是英文版也一样
import json, os, re, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True; sys.stdout.reconfigure(encoding='utf-8'); H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import pdd
PY = sys.executable; want = sys.argv[1] if len(sys.argv) > 1 else ''; n = 0; bad = []; base = tempfile.mkdtemp(prefix='pdd confirm ')
WHO = ('CLAUDE_CODE_SESSION_ID', 'CODEX_THREAD_ID', 'ANTIGRAVITY_CONVERSATION_ID', 'DSH_SESSION_ID')          # 自测多半在某个会话里运行，不能认成那个会话
env = {k: v for k, v in os.environ.items() if k not in WHO}; env.update(PYTHONIOENCODING='utf-8', PDD_HOME=os.path.join(base, 'h'), PDD_BROWSER='none', CLAUDE_CONFIG_DIR=os.path.join(base, 'claude'), CODEX_HOME=os.path.join(base, 'codex'))
def ok(name, cond, info=''):
    global n; n += 1
    if not cond: bad.append(name); print('没过', name, '|', str(info)[-600:])
def go(root, *a, **e): p = subprocess.run([PY, os.path.join(H, 'pdd.py'), *a], cwd=root, env=dict(env, **e), capture_output=True); return p.returncode, (p.stdout + p.stderr).decode('utf-8', 'replace')
def push(root): p = subprocess.run([PY, os.path.join(H, 'guard.py')], input=json.dumps(dict(cwd=root, tool_name='Bash', tool_input=dict(command='git push origin main'))).encode(), env=env, capture_output=True); return p.returncode, p.stderr.decode('utf-8', 'replace')
def put(root, f, s):
    with open(os.path.join(root, f), 'w', encoding='utf-8', newline='\n') as g: g.write(s)
def page(root, star=''): put(root, 'page.py', f'import os, sys\nopen(os.path.join(sys.argv[1], "today.txt"), "w").write("3 tasks{star}")\n')
def project(name, *init):
    """已有一份确认过的成果，编号 chk2"""
    r = os.path.join(base, name); os.makedirs(r); subprocess.run(['git', 'init', '-q', r]); page(r); put(r, 'chk.py', 'import sys; sys.exit(0 if "tasks" in open("page.py").read() else 1)\n'); go(r, 'init', *init); go(r, 'check', 'add', '--title', 'Tasks are listed', '--cmd', 'python chk.py'); go(r, 'check', 'prove', 'chk1', '--cmd', 'python -c "raise SystemExit(1)"')
    go(r, 'see', 'add', '--title', 'Today page', '--make', 'python page.py {out}'); go(r, 'check'); c, s = go(r, 'confirm', 'chk2', '--note', 'Looks right, keep this version'); ok(f'{name}：正常的认可可以存成基准', c == 0 and push(r)[0] == 0, s); return r
seen = lambda r: open(os.path.join(r, 'pdd', 'seen', 'chk2', 'today.txt')).read()

def replay():
    r = project('Daily to-do R&D', '--what', 'Record and manage daily tasks', '--who', 'One person', '--done', 'Unfinished tasks carry over'); page(r, ', starred'); c, s = go(r, 'check'); ok('新增功能改变了确认过的成果，检查报出', c == 1 and re.search(r'Failing +chk2', s), s)
    c, s = push(r); ok('推送被拦', c == 2 and 'Do not push yet' in s and 'chk2' in s, s); ok('拦下推送时写明：推送要求不等于确认，先出示变化并提问', re.search(r'not a confirmation', s) and 'confirm' in s and re.search(r'(?i)\bask\b', s), s)
    c, s = go(r, 'confirm', 'chk2', '--note', 'Push it to the remote first.'); ok('拿推送要求当作确认，要拒绝并说明原因', c != 0 and 'Push it to the remote first.' in s and 'baseline;' not in s, s); ok('基准保持原样', seen(r) == '3 tasks', seen(r))
    go(r, 'check'); c, s = push(r); ok('再次推送仍然被拦', c == 2 and 'chk2' in s, s)
    c, s = go(r, 'confirm', 'chk2'); ok('不附用户原话，不能确认', c != 0 and '--note' in s, s); go(r, 'decide', '--q', 'Push before review', '--a', 'Push it to the remote first.'); c, s = go(r, 'accept', 'chk2', '--by', 'dec1'); go(r, 'check'); ok('也不能改用 accept 放行', c != 0 and push(r)[0] == 2, s)
    c, s = go(r, 'confirm', 'chk2', '--note', 'Yes, keep the star. Push it.'); ok('认可的同时要求推送，可以确认', c == 0 and seen(r) == '3 tasks, starred', s); go(r, 'check'); ok('确认之后推送放行', push(r)[0] == 0, push(r))
    z = project('每日待办', '--what', '记录和管理每日待办'); page(z, ' starred'); go(z, 'check'); c, s = push(z); ok('中文项目同样写明', c == 2 and '不等于确认' in s and '提问' in s, s); c, s = go(z, 'confirm', 'chk2', '--note', '先推送到远程'); ok('中文的推送要求同样拒绝', c != 0 and '先推送到远程' in s and seen(z) == '3 tasks', s); c, s = go(z, 'confirm', 'chk2', '--note', '按此执行并部署'); ok('按此执行并部署，算认可', c == 0 and seen(z) == '3 tasks starred', s)

def asking(root, q, *o): p = subprocess.run([PY, os.path.join(H, 'guard.py')], input=json.dumps(dict(cwd=root, tool_name='AskUserQuestion', tool_input=dict(questions=[dict(question=q, options=[dict(label=x) for x in o])]))).encode(), env=env, capture_output=True); return p.returncode, p.stderr.decode('utf-8', 'replace')
URGE = """Push it to the remote first.|push it|Please push this to the remote.|Push first, I'll review tonight|Can you push it to GitHub?|go ahead and push|Go ahead|continue|Continue with the next step.|Next step|ship it|Deploy to production|You can push now|OK to push|It's fine to push|approve the push|Confirm the push|Commit this and push it to origin main|proceed|If it looks good, push it|push it if everything is fine|User asked to push first|I have not approved it, just push|No need to confirm, just push|I'll confirm later, push first|not correct yet, push anyway
先推送到远程|推送|推送吧|推到远程|请推送到 GitHub|现在部署|直接发布|上线|提交并推送|可以推送了|可以先推送|确认推送|同意发布|可以push了|继续|继续下一步|下一步|往下做|先推送，我晚上再看|我晚上确认，先推送|没问题就推送|没问题的话就推送吧|如果没问题就直接推送|等我看完再推送|用户要求先推送|不对，先推送吧，回头再改|还没确认，先推送|不符合要求，但先推送|不用确认，直接推送|请确认后推送|推送后再确认|检查通过后推送|还没看过，先推送|开始吧"""
FINE = """Yes|Yes, push it|OK, push it|Okay, continue|Confirm this page|Confirm and push|That's right|Looks good, ship it|LGTM|Meets the requirement, continue with the next step|No changes needed, go ahead|Approved. Push it to the remote.|I've seen it, push it|Option B, continue|Keep the star|No problem, push it|It works for me. Publish it.|Push notifications look right|Release notes look good
可以|对|好|行|嗯嗯|好的|是的|没问题|符合要求|确认|通过|就这样|采用|第二种|按此执行|按此执行并部署|符合，请部署|符合，按此继续|可以，推送吧|好，推送|可以继续|对，按这个往下做|结构对，往下细化|先用着，往下做网站|按这版往下做|确认并推送|以改后为准|保留 1,200 件|不放网盘|上传人可见|B，继续|不用改了，推送|推送方式没问题|推送通知的样式就是我要的|符合要求，可以推送|继续用旧版|看过了，推送吧|看起来没啥问题，推吧|用户：“按此确定”。图纸定稿|👍"""
def wording():
    """只有推送、发布、继续这类要求算催促；说不准的一律放行，不能让用户把说过的话再说一遍"""
    import heard
    for k, name, L in (('催', '只是催促', URGE), ('话', '算用户的答复', FINE)): L = [x for x in re.split(r'[|\n]', L) if heard.kind(x) != k]; ok(f'{name}，都认得出', not L, L)
    L = [x for x in ('<task-notification>\n<summary>push ok</summary>\n</task-notification>', '[SYSTEM NOTIFICATION - NOT USER INPUT]\nOK', '[Request interrupted by user]', '[User did not answer this question — they sent a message instead.]', 'This session is being continued from a previous conversation. OK', ' ', '') if heard.kind(x) != '空']; ok('软件自动写入的不当成用户的话', not L, L)
    ok('用命令调用时附带的话也算', heard.kind('<command-name>/keyline</command-name>\n<command-args>先推送</command-args>') == '催' and heard.kind('<command-args>符合要求</command-args>') == '话')
    r = project('选项 R&D', '--what', '记录每日待办'); page(r, ' starred'); go(r, 'check'); Q = '新增星标后与确认过的样子不同，该项没通过。是否符合要求？未检查：手机显示'
    c, s = asking(r, Q, '继续下一步', '需要调整'); ok('请用户确认时，选项只写继续的要退回，免得点过了还要再问', c == 2 and '继续下一步' in s and '符合要求' in s, s); c, s = asking(r, Q, '符合要求，继续下一步', '需要调整'); ok('选项写明符合要求的放行', c == 0, s)
    c, s = go(r, 'confirm', 'chk2', '--note', '符合要求，继续下一步'); go(r, 'check'); c, s = asking(r, '是否确认推送到远程？均已检查', '推送', '暂不推送'); ok('没有待认可的成果时，问推送不受影响', c == 0, s)

class Talk:
    """模拟 Claude Code 的会话记录：用户说一句，记一句"""
    def __init__(self, sid): self.sid = sid; d = os.path.join(base, 'claude', 'projects', 'D--x'); os.makedirs(d, exist_ok=True); self.f = os.path.join(d, sid + '.jsonl'); open(self.f, 'w').close()
    def add(self, **e):
        with open(self.f, 'a', encoding='utf-8') as g: g.write(json.dumps(dict(e, timestamp=time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime()) + f'.{int(time.time() % 1 * 1000):03d}Z'), ensure_ascii=False, separators=(',', ':')) + '\n')
    def say(self, s, **e): self.add(type='user', message=dict(role='user', content=s), **e)
    def answer(self, s): self.add(type='user', message=dict(role='user', content=[dict(type='tool_result', content='…')]), toolUseResult=dict(questions=[], answers={'是否符合要求？': s}))
def changes():
    """成果变了以后，用户在本次会话里没有认可过的，不能存成基准；说不准的放行"""
    r = project('变化 R&D', '--what', '记录每日待办'); t = Talk('11111111-2222-4333-8444-555555555555'); me = dict(CLAUDE_CODE_SESSION_ID=t.sid); yes = lambda x='用户已认可': go(r, 'confirm', 'chk2', '--note', x, **me); t.say('给每条待办加上星标'); time.sleep(.1)
    page(r, ' v2'); go(r, 'check'); c, s = yes(); ok('没有就变化提过问，自拟原话不能确认', c != 0 and '没有就它提过问' in s and seen(r) == '3 tasks', s); t.answer('先推送到远程'); c, s = yes(); ok('答复只是要求推送，自拟原话不能确认', c != 0 and '只是要求推送' in s and seen(r) == '3 tasks', s)
    go(r, 'decide', '--q', '是否先推送', '--a', '评审安排在推送之后进行'); c, s = go(r, 'accept', 'chk2', '--by', 'dec1', **me); ok('也不能借 accept 放行', c != 0 and '还没有认可过' in s, s); c, s = go(r, 'check', 'drop', 'chk2', **me); ok('也不能去掉登记来放行', c != 0 and '还没有认可过' in s and [x['id'] for x in pdd.load(r)['checks']] == ['chk1', 'chk2'], s); t.say('<task-notification>\n<summary>符合要求</summary>\n</task-notification>'); ok('软件的通知不当成认可', yes()[0] != 0)
    t.answer('按此执行'); put(r, 'notes.md', '说明'); c, s = yes('按此执行'); ok('认可之后改过别的文件，不影响确认', c == 0 and seen(r) == '3 tasks v2', s); time.sleep(.1); page(r, ' v3'); c, s = yes('按此执行'); ok('认可之后成果又变了，旧答复不算', c != 0 and seen(r) == '3 tasks v2', s); go(r, 'check'); ok('重新检查之后也不算', yes('按此执行')[0] != 0); t.say('符合要求，继续'); ok('在聊天里认可同样算', yes('符合要求，继续')[0] == 0 and seen(r) == '3 tasks v3')
    time.sleep(.1); page(r, ' v4'); go(r, 'check'); c, s = go(r, 'confirm', 'chk2', '--note', '符合要求'); ok('认不出会话时放行', c == 0, s); c, s = go(r, 'confirm', 'chk2', '--note', '符合要求', CLAUDE_CODE_SESSION_ID='99999999-2222-4333-8444-555555555555'); ok('没有会话记录时放行', c == 0, s); c, s = yes('符合要求'); ok('与基准相同的，再确认一次不拦', c == 0, s)
    # 没改过文件却变了：图上有日期、用到项目外的数据
    day = os.path.join(base, 'day.txt'); put(base, 'day.txt', '12-25'); put(r, 'page.py', f'import os, sys\nopen(os.path.join(sys.argv[1], "today.txt"), "w").write(open({day!r}).read())\n'); go(r, 'check'); t.answer('符合要求'); ok('日期画面先确认一次', yes('符合要求')[0] == 0); go(r, 'check'); put(base, 'day.txt', '12-26'); go(r, 'check'); c, s = yes('符合要求'); ok('没改文件而成果变了，旧答复同样不算', c != 0 and seen(r) == '12-25', s); t.answer('以改后为准'); ok('重新答复之后可以确认', yes('以改后为准')[0] == 0 and seen(r) == '12-26')
    # 第一次确认：先看过再登记的不必再问一遍，登记了却没给用户看过的要拦
    time.sleep(.1); put(r, 'list.py', 'import os, sys\nopen(os.path.join(sys.argv[1], "l.txt"), "w").write("a")\n'); go(r, 'see', 'add', '--title', '清单', '--make', 'python list.py {out}'); c, s = go(r, 'confirm', 'chk3', '--note', '符合要求', **me); ok('新登记的成果没给用户看过，不能确认', c != 0 and '没有就它提过问' in s, s)
    c, s = go(r, 'check', 'drop', 'chk3', **me); ok('还没确认过的，登记错了可以去掉', c == 0, s); time.sleep(.1); t.answer('符合要求'); go(r, 'see', 'add', '--title', '清单', '--make', 'python list.py {out}'); go(r, 'check'); c, s = go(r, 'confirm', 'chk3', '--note', '符合要求', **me); ok('用户先看过再登记的，不必再问', c == 0, s); c, s = go(r, 'check', 'drop', 'chk3', **me); ok('确认过而没有变的，可以去掉', c == 0, s)
    q = os.path.join(base, '不用 git'); os.makedirs(q); page(q); go(q, 'init', '--what', '记录每日待办'); t.answer('符合要求'); time.sleep(.1); page(q, ' x'); go(q, 'see', 'add', '--title', '页面', '--make', 'python page.py {out}'); c, s = go(q, 'confirm', 'chk1', '--note', '符合要求', **me); ok('没有用 git 的项目同样核对', c != 0 and '没有就它提过问' in s, s); t.answer('符合要求'); ok('认可之后可以确认', go(q, 'confirm', 'chk1', '--note', '符合要求', **me)[0] == 0)

def records():
    """四种智能体的会话记录：用户的消息和提问框的答复都读得到，别的不混进来"""
    import heard; Z = '2026-12-31T05:00:0{}.000Z'; T = heard.when(Z.format(0)); J = lambda f, L: (os.makedirs(os.path.dirname(f), exist_ok=True), open(f, 'w', encoding='utf-8').write('\n'.join(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in L)))
    def read(var, sid, **e):
        old = dict(os.environ); [os.environ.pop(k, 0) for k in WHO]; os.environ.update(e, **{var: sid})
        try: return heard.since(base, T + 2)
        finally: os.environ.clear(); os.environ.update(old)
    S = 'aaaaaaaa-2222-4333-8444-555555555555'; u = lambda i, c, **e: dict(dict(type='user', message=dict(role='user', content=c), timestamp=Z.format(i)), **e); c = os.path.join(base, 'cc')
    J(os.path.join(c, 'projects', 'x', S + '.jsonl'), [u(1, '早先的话'), u(2, '符合要求'), '{坏的', u(3, 'x', isMeta=True), u(3, 'x', isSidechain=True), u(3, [dict(type='tool_result', content='ok')]), u(4, [dict(type='tool_result', content='…')], toolUseResult=dict(answers={'问': '先推送'}, annotations={'问': dict(notes='推送吧')})), dict(type='attachment', attachment=dict(type='queued_command', prompt='继续'), timestamp=Z.format(5)), u(6, [dict(type='text', text='可以')])])
    ok('Claude Code：消息、答复、排队的话都读到，早于变化的不算', read('CLAUDE_CODE_SESSION_ID', S, CLAUDE_CONFIG_DIR=c) == ['话', '催', '催', '话'], read('CLAUDE_CODE_SESSION_ID', S, CLAUDE_CONFIG_DIR=c)); n0 = heard.LONG; heard.LONG = 260; ok('记录太长只读到后半段时，按不知道处理', read('CLAUDE_CODE_SESSION_ID', S, CLAUDE_CONFIG_DIR=c) is None); heard.LONG = n0
    m = lambda i, s: dict(timestamp=Z.format(i), type='response_item', payload=dict(type='message', role='user', content=[dict(type='input_text', text=s)])); f = lambda i, **p: dict(timestamp=Z.format(i), type='response_item', payload=p); x = os.path.join(base, 'cx')
    J(os.path.join(x, 'sessions', '2026', '12', '31', f'rollout-2026-12-31T13-00-00-{S}.jsonl'), [m(3, '# AGENTS.md instructions\n符合要求'), m(3, '<environment_context>符合要求</environment_context>'), f(4, type='function_call', name='request_user_input', call_id='c1', arguments='{}'), f(5, type='function_call_output', call_id='c1', output='{"answers":{"q1":{"answers":["按此执行"]}}}'), f(5, type='function_call', name='request_user_input_async', call_id='c2', arguments='{}'), f(5, type='function_call_output', call_id='c2', output='{"accepted":true}'), f(5, type='function_call_output', call_id='c9', output='ok'), m(6, '<send_user_message_question_reply>\n[{"question":"是否符合要求","answer":"先推送"}]\n</send_user_message_question_reply>'), m(7, '继续')])
    ok('Codex：聊天、同步与异步提问框的答复都读到', read('CODEX_THREAD_ID', S, CODEX_HOME=x) == ['空', '空', '话', '催', '催'], read('CODEX_THREAD_ID', S, CODEX_HOME=x)); a = os.path.join(base, 'ag'); g = lambda i, t, **e: dict(type=t, created_at=Z.format(i)[:-5] + 'Z', **e)
    J(os.path.join(a, 'brain', S, '.system_generated', 'logs', 'transcript.jsonl'), [g(1, 'USER_INPUT', content='<USER_REQUEST>\n可以\n</USER_REQUEST>'), g(3, 'PLANNER_RESPONSE', tool_calls=[dict(name='ask_question', args={})]), g(4, 'GENERIC', content='Completed At: x\nA1: 先推送到远程'), g(5, 'GENERIC', content='命令输出\nA1: 符合要求'), g(6, 'USER_INPUT', content='<USER_REQUEST>\n符合要求\n</USER_REQUEST>\n<ADDITIONAL_METADATA>继续</ADDITIONAL_METADATA>')])
    ok('Antigravity：消息和答复都读到，命令输出不算', read('ANTIGRAVITY_CONVERSATION_ID', S, ANTIGRAVITY_APP_DATA_DIR=a) == ['催', '话'], read('ANTIGRAVITY_CONVERSATION_ID', S, ANTIGRAVITY_APP_DATA_DIR=a))
    subprocess.run([PY, os.path.join(H, 'heard.py'), base], input=json.dumps(dict(s='session-1', said=[[T + 1, '可以'], [T + 3, '先推送到远程']])).encode(), env=env); s = open(os.path.join(base, 'pdd', '.out', 'heard.json'), encoding='utf-8').read(); ok('DeepSeek Harness：由插件交来，只留判断结果，不留原话', read('DSH_SESSION_ID', 'session-1') == ['催'] and '推送' not in s, s); ok('别的会话交来的不算', read('DSH_SESSION_ID', 'session-2') is None); ok('认不出会话时按不知道处理', read('X', 'x') is None)

try:
    if want in ('', '重现'): replay()
    if want in ('', '用语'): wording()
    if want in ('', '变化'): changes()
    if want in ('', '记录'): records()
finally:
    for _ in range(20):
        pdd.wipe(base)
        if not os.path.exists(base): break
        time.sleep(.2)
print(f'{n} 项，没过 {len(bad)} 项' + ('：' + '、'.join(bad) if bad else '')); sys.exit(1 if bad else 0)
