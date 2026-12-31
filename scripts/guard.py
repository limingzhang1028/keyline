# -*- coding: utf-8 -*-
"""钩子：检查没通过，不能瞒着把卡片交给用户，也不能推送；请他确认成果时要说没查什么，图上方要带小全貌；一次只问一件事，不超过 300 字，不带内部说法。随 keyline skill 一起生效；没有 pdd/ 记录的项目只管后三条。
自己出错时放行，不耽误正常工作。"""
import json, os, re, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lang; from lang import T

def places(cwd, cmd):
    """命令实际在哪个目录里执行：cd、git -C 指到别处的也算"""
    out = [cwd]
    for m in re.finditer(r'(?:\bcd|\bSet-Location|\bpushd|\s-C)\s+("[^"]+"|\'[^\']+\'|[^\s;&|]+)', cmd):
        p = m.group(1).strip('"\''); q = re.match(r'^/([a-zA-Z])/(.*)', p); out.append(os.path.join(out[-1], f'{q.group(1)}:/{q.group(2)}' if q and os.name == 'nt' else p))
    return out[::-1]

def judge(e):
    """该拦下时返回要告诉 AI 的话，放行返回空。其他智能体的插件把事件换成同样的写法后直接调用"""
    q = e.get('tool_input') or {}; cmd = str(q.get('command', ''))
    bare = re.sub(r'"[^"]*"|\'[^\']*\'', 'Q', cmd)                   # 引号里的内容不算命令，路径里带 & 也不受影响
    push = bool(re.search(r'\bgit\b[^\n;&|]*\spush\b', bare)) and '--dry-run' not in bare
    if e.get('tool_name') != 'AskUserQuestion' and not push: return ''
    import pdd
    root = next((r for r in (pdd.find_root(p) for p in places(e.get('cwd') or os.getcwd(), cmd) if os.path.isdir(p)) if r), None); lang.at(root or '')
    ask = q.get('questions') or []; text = '\n'.join([str(x.get('question', '')) + ''.join(f"\n{o.get('label', '')} {o.get('description', '')}" for o in x.get('options') or []) for x in ask])
    P = (pdd.load(root).get('plan') or {}) if root and not push else {}; draft = bool(P) and not P['ok'] and bool(re.search(pdd.PLAN, text))          # 在问初步计划：未开始，没有成果可查
    why = pdd.gate(root, text, push) if root and not draft else []
    if not push:
        if len(ask) > 1: why.append(T('一次问了 {0} 件事，拆开，一次只问一件', len(ask)))
        why += pdd.wording(text)
        st = (pdd.state(root) or {}) if root and not draft else {}
        if st.get('wait') and re.search(pdd.YESNO, text) and pdd.load(root)['parts'] and st.get('card') != st.get('tree') and not pdd.has(why, 'never', 'stale'):
            why.append(T('图上方没带小全貌，他不知道在看哪一块。先跑 pdd.py card --picture 图 --part 块名 --moved "另一块=怎么变"，把它给出的那张图发给用户'))
        if st.get('wait') and re.search(pdd.YESNO, text) and not re.search(pdd.SAID, text):
            why.append(T('在请用户确认成果，却没说没查什么。他可能只看得到提问框，加一句“未检查：…”，均已检查的写“均已检查”'))
        if re.search(pdd.YESNO, text) and any(c['kind'] == 'seen' and x.startswith(c['id'] + ' ') for x in (st.get('wait') or []) + (st.get('red') or []) for c in pdd.load(root)['checks']):
            import heard; L = [str(o.get('label', '')) for x in ask for o in x.get('options') or []]; w = next((o for o in L if heard.kind(o) == '催'), '')
            if w and not any(map(heard.yes, L)): why.append(T('选项“{0}”没有说成果是否符合要求，用户选了它也不能据此确认，写成“符合要求，{0}”', w))          # 不然用户点过了，还得再问他一遍
    if not why: return ''
    if push: end = ('' if all(getattr(w, 'kind', '') == 'look' for w in why) else T('改到都通过，并让用户看过，再推送。')) + (T('确认过的成果变了，属无意造成的，改回原样；其余须由用户看过并认可，不能自行确认。用户要求推送，不等于确认成果，不得当作确认的原话。') + T(pdd.SHOW_IT) + T('。') if pdd.has(why, 'look') else '')
    else: end = T('检查没通过的，跑 pdd.py check 并改到通过；没通过的事正是要用户来定的，在问题里写明哪条没通过、为什么。') if pdd.has(why, 'never', 'stale', 'red') else T('改好再问。')
    return (T('先别推送：') if push else T('先别交给用户：')) + T('；').join(why) + T('。') + '\n' + end

def main():
    s = judge(json.loads(sys.stdin.buffer.read().decode('utf-8', 'replace') or '{}'))
    if not s: return 0
    sys.stderr.reconfigure(encoding='utf-8'); print(s, file=sys.stderr); return 2

if __name__ == '__main__':
    try: r = main()
    except Exception: r = 0
    sys.exit(r)
