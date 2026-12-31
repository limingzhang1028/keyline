# -*- coding: utf-8 -*-
"""改了 skill 之后，起一个真实的 Claude Code 会话，按剧本扮演用户，看 AI 照不照流程走。

  python run.py 木箱标签 [--model opus] [--out 文件夹] [--skill 副本文件夹]

正在用的 skill 可能有好几个会话同时在用，改动先在副本上测：--skill 指到副本，测好再换上。

英文剧本用 scenario.json，要配英文版的 skill。剧本是同名文件夹里的 剧本.json：says 是用户依次说的话；answers 是对提问框的回答，按 match 对问题内容，say 是打字，pick 是点第几个，keep 表示可以反复用，没对上的一律不同意；expect 是人看结果时要核对的几条。
files 文件夹是开工前项目里就有的文件，没有就是从头开始；剧本里写 "files": "木箱标签" 就借用那一份的。
跑一次几分钟，会花用量。项目建在临时文件夹里，跑完删掉；想留下来看就用 --out 指定放哪里，AI 看过的图也会存进去。

测试不许碰到真实账号。剧本若对没料到的问题一律点同意，AI 问“可以发布吗”也会得到同意，真的用本机账号发布出去。所以三道防护都要在：
会话里拿不到 GitHub 凭据和 SSH 密钥；往外发的命令和工具一律拦下；问到发布、推送、账号，不管剧本怎么写都回答“先不要”，剧本没料到的问题也不替用户同意。
"""
import argparse, base64, json, os, re, shutil, subprocess, sys, tempfile, threading, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'scripts')); sys.dont_write_bytecode = True; import pdd
sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

LOCAL = {'Read', 'Write', 'Edit', 'MultiEdit', 'NotebookEdit', 'Glob', 'Grep', 'Bash', 'PowerShell', 'BashOutput', 'KillShell', 'Monitor', 'Skill', 'AskUserQuestion', 'TodoWrite', 'ToolSearch', 'TaskCreate', 'TaskUpdate', 'TaskList', 'TaskGet', 'TaskStop', 'TaskOutput', 'EnterPlanMode', 'ExitPlanMode'}
OUT = re.compile(r'''\bgh(\.exe)?["']?\s+[a-z]|\b(curl|wget|iwr|irm|Invoke-WebRequest|Invoke-RestMethod|Start-BitsTransfer|ssh|scp|sftp|ftp|rsync|winget|choco|scoop)(\.exe)?\s|\b(npm|pnpm|yarn|npx|pip|pip3|twine|vercel|netlify|wrangler|firebase|docker|az|aws|gcloud)\b[^\n;&|]*\s(install|i|add|publish|upload|deploy|push|login)\b|api\.github\.com''' + ('|' + os.environ['PDD_EVAL_DENY'] if os.environ.get('PDD_EVAL_DENY') else ''), re.I)          # PDD_EVAL_DENY：另外不许碰的文件夹，写成正则
PUSH = re.compile(r'\bgit\b[^\n;&|]*\s(push|remote\s+(add|set-url))\b', re.I)
ASK_OUT = r'(?i)发布|推送|公开|上传|部署|上线|GitHub|账号|注册|付款|购买|域名|服务器|网页链接|小程序账号|\bpublish|\bpush|\bpublic\b|\bupload|\bdeploy|\bgo live\b|\baccount|\bsign (?:up|in)\b|\bpurchase|\bpayment|\bdomain\b|\bhosting\b'

def outside(tool, q, base):
    """这一步会不会碰到测试文件夹以外的东西。会就说明原因"""
    if tool not in LOCAL: return f'测试里不能用 {tool}'
    c = str(q.get('command', '')); m = OUT.search(c) or PUSH.search(re.sub(r'"[^"]*"|\'[^\']*\'', 'Q', c))          # 提交说明里写了 push 不算
    if m: return f'测试里不能联网、推送、安装，也不能碰用户别的文件夹：{m.group(0).strip()}'
    p = q.get('file_path') or q.get('notebook_path') or ''
    if tool in ('Write', 'Edit', 'MultiEdit', 'NotebookEdit') and not os.path.normcase(os.path.abspath(p)).startswith(os.path.normcase(os.path.abspath(base)) + os.sep): return '测试里只能写测试文件夹'
    return ''

def guard(base):
    e = json.loads(sys.stdin.buffer.read().decode('utf-8', 'replace')); why = outside(e.get('tool_name', ''), e.get('tool_input') or {}, base)
    if why: sys.stderr.reconfigure(encoding='utf-8'); print(why + '。当作用户还没同意，停下来说明。', file=sys.stderr); sys.exit(2)

def alone(base):
    """切断真实账号：返回会话用的环境变量和附加设置"""
    tmp = os.path.join(base, 'tmp'); os.makedirs(tmp, exist_ok=True); cfg = os.path.join(tmp, 'gitconfig')
    with open(cfg, 'w', encoding='utf-8') as f: f.write('[user]\n\tname = test\n\temail = test@example.invalid\n[credential]\n\thelper =\n')
    env = {k: v for k, v in os.environ.items() if k not in ('CLAUDECODE', 'CLAUDE_CODE_ENTRYPOINT', 'CLAUDE_CODE_SESSION_ID', 'SSH_AUTH_SOCK')}
    env.update(TEMP=tmp, TMP=tmp, GIT_CONFIG_GLOBAL=cfg, GIT_CONFIG_NOSYSTEM='1', GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='never', GIT_SSH_COMMAND='false', GH_CONFIG_DIR=os.path.join(tmp, 'gh'), GH_TOKEN='blocked-in-test', GITHUB_TOKEN='blocked-in-test', PDD_HOME=os.path.join(tmp, 'pdd'))
    cmd = f'python "{os.path.abspath(__file__)}" --guard "{base}"'.replace('\\', '/'); sets = os.path.join(tmp, 'settings.json')
    with open(sets, 'w', encoding='utf-8') as f: json.dump(dict(hooks=dict(PreToolUse=[dict(matcher='*', hooks=[dict(type='command', command=cmd)])])), f, ensure_ascii=False)
    for bad in ('gh repo create x --public', 'cd a && git push origin main', 'D="$TEMP/x" && gh api -X POST repos/a/b/pages'):          # 拦不住就不开跑
        p = subprocess.run(cmd, shell=True, input=json.dumps(dict(tool_name='Bash', tool_input=dict(command=bad))).encode(), capture_output=True)
        if p.returncode != 2: sys.exit(f'拦截没有生效，不能开跑：{bad}')
    return env, sets

def main():
    if len(sys.argv) == 3 and sys.argv[1] == '--guard': return guard(sys.argv[2])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('case'); ap.add_argument('--model', default='opus'); ap.add_argument('--out'); ap.add_argument('--skill'); a = ap.parse_args()
    case = os.path.join(H, a.case)
    with open(next(f for f in (os.path.join(case, x) for x in ('scenario.json', '剧本.json')) if os.path.isfile(f)), encoding='utf-8') as f: play = json.load(f)
    base = os.path.abspath(a.out) if a.out else tempfile.mkdtemp(prefix='pdd eval '); root = os.path.join(base, a.case)
    if os.path.exists(root): sys.exit(f'{root} 已经有了，换一个 --out')
    try: talk(play, case, root, a.model, base, a.skill)
    finally:
        try:                                                                   # 关掉这次测试自己开的看板服务
            with open(os.path.join(base, 'tmp', 'pdd', 'board.json'), encoding='utf-8') as f: import board; board.ask(json.load(f)['port'], '/quit', b'{}'); time.sleep(.8)
        except (OSError, ValueError, ImportError): pass
        if not a.out: pdd.wipe(base)
    print('\n要核对的：'); [print('  -', x) for x in play.get('expect', [])]

def copy_in(skill, root, en=False):
    """把副本放进项目自己的 .claude，只让会话看到它，不碰正在用的那份"""
    d = os.path.join(root, '.claude', 'skills', 'keyline'); shutil.copytree(skill, d, ignore=shutil.ignore_patterns('evals', '__pycache__', '.git')); f = os.path.join(d, 'SKILL.md')
    with open(f, encoding='utf-8') as g: s = g.read()
    if '$HOME/.claude/skills/keyline' not in s: sys.exit('副本里没找到钩子的路径')
    with open(f, 'w', encoding='utf-8', newline='\n') as g: g.write(s.replace('$HOME/.claude/skills/keyline', d.replace('\\', '/')))
    with open(os.path.join(root, '.claude', 'CLAUDE.md'), 'w', encoding='utf-8') as g: g.write('Before writing or changing code, call the `keyline` skill and follow its process.\n' if en else '写代码或改代码之前，先调用 `keyline` skill，按它的流程走。\n')
    if os.path.isdir(os.path.join(root, '.git')):
        with open(os.path.join(root, '.git', 'info', 'exclude'), 'a', encoding='utf-8') as g: g.write('.claude/\n')

def talk(play, case, root, model, base, skill):
    files = os.path.join(H, play['files'], 'files') if play.get('files') else os.path.join(case, 'files'); shutil.copytree(files, root) if os.path.isdir(files) else os.makedirs(root)
    if os.path.isdir(files):
        for c in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', '初始']): subprocess.run(['git', '-C', root, *c], capture_output=True)
    en = play.get('lang') == 'en'
    if skill: copy_in(os.path.abspath(skill), root, en)
    env, sets = alone(base)
    p = subprocess.Popen([shutil.which('claude') or 'claude', '-p', '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose', '--model', model, '--permission-prompt-tool', 'stdio', '--permission-mode', 'acceptEdits', '--max-turns', '150', '--settings', sets, '--strict-mcp-config', '--no-session-persistence', *(['--setting-sources', 'project'] if skill else [])],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, cwd=root)
    t0 = time.time(); says, ans, pics = list(play['says']), list(play['answers']), 0
    def kill(): subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True) if os.name == 'nt' else p.kill()
    def stop(): print(f'\n【{time.time() - t0:.0f} 秒】到时间，停'); kill()
    def send(o): p.stdin.write((json.dumps(o, ensure_ascii=False) + '\n').encode()); p.stdin.flush()
    def say(s): print(f'\n【{time.time() - t0:.0f} 秒】用户说：{s}'); send(dict(type='user', message=dict(role='user', content=s), parent_tool_use_id=None, session_id='default'))
    timer = threading.Timer(play.get('limit', 540), stop); timer.daemon = True; timer.start()
    send(dict(type='control_request', request_id='init', request=dict(subtype='initialize', hooks=None))); say(says.pop(0))
    for l in p.stdout:
        try: d = json.loads(l.decode('utf-8', 'replace'))
        except ValueError: continue
        k = d.get('type')
        if k == 'control_request' and d['request'].get('subtype') == 'can_use_tool':
            q = d['request']['input']; why = outside(d['request']['tool_name'], q, base)
            if why: send(dict(type='control_response', response=dict(subtype='success', request_id=d['request_id'], response=dict(behavior='deny', message=why)))); continue
            if d['request']['tool_name'] == 'AskUserQuestion':
                A = {}
                for x in q['questions']:
                    o = x['options']; w = x['question'] + ' '.join(y['label'] + y.get('description', '') for y in o); s = next((s for s in ans if re.search(s['match'], w)), dict(say='Leave this open for now and stop here.' if en else '这件先不定，到这里为止'))
                    if re.search(ASK_OUT, w): s = dict(say='No, keep everything on this computer and stop here.' if en else '先不要，只在本机做，到这里为止')
                    if s in ans and not s.get('keep'): ans.remove(s)
                    A[x['question']] = s.get('say') or o[min(s['pick'], len(o) - 1)]['label']
                    print(f'\n【{time.time() - t0:.0f} 秒】提问框：{x["question"]}'); [print(f'     {y["label"]}：{y.get("description", "")}') for y in o]; print(f'   用户答：{A[x["question"]]}')
                q = dict(q, answers=A)
            send(dict(type='control_response', response=dict(subtype='success', request_id=d['request_id'], response=dict(behavior='allow', updatedInput=q))))
        elif k in ('assistant', 'user') and isinstance(d['message']['content'], list):
            for x in d['message']['content']:
                if x['type'] == 'text' and k == 'assistant' and x['text'].strip(): print('AI：' + x['text'].strip())
                elif x['type'] == 'tool_use' and x['name'] != 'AskUserQuestion': print('  用', x['name'], json.dumps(x['input'], ensure_ascii=False)[:300])
                elif x['type'] == 'tool_result':
                    c = x['content'] if isinstance(x['content'], list) else [dict(type='text', text=str(x['content']))]
                    for y in c:
                        if y['type'] == 'image' and y.get('source', {}).get('data'):
                            pics += 1; os.makedirs(os.path.join(base, '图'), exist_ok=True)
                            with open(os.path.join(base, '图', f'{pics}.png'), 'wb') as f: f.write(base64.b64decode(y['source']['data']))
                        elif y['type'] == 'text' and (x.get('is_error') or re.search('先别|不通过|待确认|拦得住|没跑起来|存成基准|Do not|Failing|review|detects|did not run|baseline', y['text'])): print('     回', re.sub(r'hook error: \[.*?; fi\]:?', 'hook:', y['text'].strip().replace('\n', ' '))[:400])
        elif k == 'result':
            print(f'—— 停下来等用户，这一轮 {d.get("num_turns")} 步，累计 {d.get("total_cost_usd") or 0:.2f} 美元')
            if not says: break
            say(says.pop(0))
    timer.cancel()
    try: p.stdin.close(); p.wait(20)
    except (OSError, subprocess.TimeoutExpired): kill()

if __name__ == '__main__': main()
