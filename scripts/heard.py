# -*- coding: utf-8 -*-
"""确认须出自用户：用户在本次会话里说过什么，是对成果的认可，还是只在催促推送、发布或继续。确认成果时用来核对。

话从会话记录里读，只读当前会话那一份，不保存内容，也不外传。认不出是哪个会话、读不到记录时一律当作不知道，不拦。
只认中文和英文。说不准的不算催促：宁可少拦，不能让用户把说过的话再说一遍。
DeepSeek Harness 的记录是压缩的，由插件在确认之前把用户的话交过来：python heard.py 项目目录，标准输入为 {"s": 会话, "said": [[时刻, 话], …]}，只记下时刻和判断结果。"""
import glob, json, os, re, sys
from datetime import datetime
sys.dont_write_bytecode = True

# ---------------------------------------------------------------- 一句话是认可还是催促：拆成小句，先找认可，都没有再看是不是催促
DO = r'(?:(?:推送|发布|上线|部署|上传|提交)(?=$|\s|[了吧啊呀啦到至给这它并再后和即就看试]|一下|上去|出去|代码|仓库|远程|远端|线上|云端|服务器)|推(?=$|[到上去吧了]|一下)|公开(?=仓库|代码|出去|发布|到)|合并(?=$|到?主|分支|代码|进主|入主)|同步(?=$|到|上去|一下)|(?:push|commit|deploy|publish|release|merge)\b)'
GO = r'(?:(?:继续|推进|接着(?:做|来|干|弄|往下)|往下(?:做|走|来|干|推进)|(?:做|进行|进入|开始)?下一(?:步|个|项|块|件|张|阶段))(?=$|\s|[了吧啊呀啦做来干走]|进行|推进|完成|实施|下一|后面|后续|剩|其余|其他|往下|即可|就行)|抓紧$|快点|开工$|开始[吧做]?$)'
LEAD = r'(?:那么?|就|请|麻烦|帮[我忙]|给我|替我|先|现在|直接|马上|立[即刻]|赶[紧快]|尽快|抓紧|再|然后|接着|随后|顺便|一并|都|全部|只要?|你|您|[我咱]们?|要求?|需要|想要?|可以|能|同意|批准|允许|授权|确认|继续|用户|说|让|希望|还是|尽管|统一|不用等|别等|但是?|不过|好|行|嗯|对|[把将][^把将]{1,20}?|\s)*'
MAY = r'(?:可以|能|确认|同意|批准|允许|授权)(?:了|先|直接|现在|马上|立[即刻]|你|再|就|[把将][^把将]{1,12}?|\s)*(?=' + DO + ')'          # 准许的是推送，没有说成果
NOT = r'(?<![不没未别非否无再待等后需])(?<!没有)(?<!不太)(?<!不够)(?<!不是)(?<!不用)(?<!不必)(?<!需要)(?<!跳过)'
YES = [NOT + r'(?:符合|合适|正确|满意|认可|同意|批准|赞成|接受|采用|采纳|可以|可行|达标|定稿|定版|完美|漂亮|就这[样么]|就[按用选]|[按照]此|[按照]这|按[图新改现第]|用着|挺好|很好|不错|确认(?!一下|下|是否|有|远程|分支|地址|权限|后|之后)|通过(?=$|[了吧])|看过?了?(?=$|了))',
       r'(?<!有)没(?:有|什么|啥)?(?:问题|毛病|意见|异议)|问题不大|无(?:误|异议|意见|问题)|(?:不用|不必|不需要?|无[需须])再?(?:改|调整|修改)|以.{1,12}为准|为准$|存为?基准|作为?.{0,4}(?:基准|结果)|[👍👌✅]',
       r'^(?:嗯+|[对好行是成中妥赞可])[的了吧啊呀哒嘞滴哦呢啦]*$|^(?:好[的了吧]|行[吧了]|[对是]的|嗯)|^[好行对](?=先|继续|推|发布|提交|部署|上线|下一|往下|接着|就)|(?<![不没未核校比相面应绝针])对[的了]?$',
       r'^[就选用要]*(?:采用|选择)?(?:方案|选项|图|第|layout|option|version|draft|number|no|#)?\s*(?:[a-e]|\d{1,2}|[一二两三四五六七八九十]+|(?:the )?(?:first|second|third|left|right))\s*(?:号|种|个|版|款|张|方案|项|one|option|version|layout)?$']
VOID = r'[?？吗么呢]$|是否|能否|可否|能不能|可不可以|要不要|有没有|会不会|是不是|怎么|为什么|如何|什么时候|晚上|明天|稍后|回头|待会|过会|晚点|改天|有空|\b(?:later|tonight|tomorrow)\b'          # 反问，或者说的是以后
DO_E = r'(?:push|publish|releas|deploy|ship|upload|commit|merg|sync|submit)(?:e|es|s|t?ed|p?ed|t?ing|p?ing)?'
GO_E = r"(?:continue|proceed|resume|go ahead|go on|go live|go for it|carry on|move on|keep going|(?:start |do |on to )?(?:the )?next(?: (?:step|one|task|item|block|part|card))?$|skip(?: (?:it|this|that))?$)"
LEAD_E = r"(?:(?:ok(?:ay)?|yes|please|pls|just|now|first|also|simply|well|let'?s|let us|you|we|i|i'd|it'?s|that'?s|user|can|could|would|will|may|should|must|need|needs|want|wants|wanted|asked|said|think|guess|looks like|seems like|like|have|has|had|is|be|feel free|ready|fine|good|free|time|try|approved?|confirm|accept|go ahead|go|to|for|me|us|immediately|directly|quickly|still|only|then|it|this|that|them|everything|all|the|a|the \w+|my \w+|as is)\s+)*"
MAY_E = r"\b(?:ok(?:ay)?|good|fine|free|clear(?:ed)?|approved|ready|safe|confirmed) (?:to|for) " + DO_E + r"\b|\b(?:approve|confirm|accept|ok)(?:e?d)? (?:the |this |your |a )?" + DO_E + r"\b"
YES_E = r"\b(?:yes|yep|yeah|yup|ok|okay|lgtm|perfect|excellent|great|awesome|nice|exactly|agreed?|approve[ds]?|accept(?:ed|able|s)?|satisf(?:ied|actory|ies)|confirm(?:ed|s)?(?! (?:whether|if|that|with)\b)|correct(?! (?:the|this|that|it|them|any|an?|all|your|my)\b)|right(?! (?:now|away|after|before|here|there|side|click|branch|remote)\b)|good|fine|sure|meets?|match(?:es)?|as (?:expected|intended)|works for me|that'?s it|go with|keep (?:it|this|that|the)|use (?:it|this|that)|(?:love|like|prefer|happy with) (?:it|this|that|the)|no (?:changes|objections?|problems?|issues?|complaints?)|reviewed|(?:seen|checked) (?:it|this|that|them|the))\b"
NOT_E = r"(?:\b(?:not|never|no|without|hardly|cannot|make|be|will|let me|need to|have to|going to)|n't|'ll)\s+(?:[\w']+\s+){0,2}$"
NOUN_E = r"(?![ -](?:buttons?|notifications?|messages?|bar|icon|page|screen|form|time|date|notes?|rate|plan|name|title|label|history|log)\b)"
C = lambda *p: re.compile('|'.join(p)); YES, YES_E, MAY, MAY_E, VOID = C(*YES), C(YES_E), C(MAY), C(MAY_E), C(VOID)
URGE = C('^' + LEAD + '(?:' + DO + '|' + GO + ')', '^.{1,20}(?:后|完|再|就|直接|先|并)' + DO, '^' + LEAD_E + '(?:' + DO_E + r'\b' + NOUN_E + '|' + GO_E + r'(?!\w))')
IF = C(r'^(?:如果|要是|假如|只要|若|等|待).*?(?:就|再|才|$)', r'^.*的话', r'^(?:都|要)?(?:没有?问题|可以|行|好了?|对了?|通过|合适|符合要求?|ok)了?\s?就(?=' + LEAD + '(?:' + DO + '|' + GO + '))', r'(?:^|\s)(?:if|once|when(?:ever)?|after|before|unless|until|as soon as|as long as|provided|assuming)\b.*$')          # 有条件的不算认可：“没问题就推送”是把判断交给了 AI

def parts(s):
    """去掉软件附带的标签内容，拆成小句，条件从句略去"""
    s = re.sub(r'<command-args>(.*?)</command-args>', r' \1 ', s or '', flags=re.S); s = re.sub(r'<([A-Za-z][\w-]*)\b[^>]*>.*?</\1\s*>|<[/!]?[A-Za-z][^>]*>|\(recommended\)|（推荐）', ' ', s, flags=re.S | re.I).strip()
    if not re.search(r'[^\W_]|[👍👌✅]', s) or re.match(r'\[(?:SYSTEM NOTIFICATION|Request interrupted|User did not answer)|This session is being continued from a previous|# AGENTS\.md instructions', s): return []
    L = re.split(r"(?<=[?？])|[，,。；;！!：:、\n\r…|/]+|\.(?!\d)|\s[-–—]+\s|—+|\b(?:and then|then|and|but|so)\b", s.replace('’', "'").lower())
    return [IF.sub(' ', re.sub(r'(?<=[a-z\d])(?=[\u4e00-\u9fff])|(?<=[\u4e00-\u9fff])(?=[a-z])', ' ', c.strip(' \t"\'“”‘’()（）[]【】*`~'))).strip() for c in L]
def approves(c): d = MAY_E.sub(' ', MAY.sub(' ', c)); return not VOID.search(c) and bool(YES.search(d) or any(not re.search(NOT_E, d[:m.start()]) for m in YES_E.finditer(d)))
def yes(s): return any(map(approves, parts(s)))
def kind(s):
    """催：只要求推送、发布或继续，没有说成果如何。话：其余的话。空：不是用户说的，例如软件自动发来的通知"""
    L = parts(s); return '空' if not L else '催' if not any(map(approves, L)) and any(map(URGE.search, L)) else '话'


# ---------------------------------------------------------------- 会话记录：各家的写法不同，都换成 (时刻, 话)
def when(s): return datetime.fromisoformat(re.sub(r'(\.\d{6})\d+', r'\1', s).replace('Z', '+00:00')).timestamp()
def leaves(x): return [x] if isinstance(x, str) else [y for v in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else ()) for y in leaves(v)]
def plain(c): return c if isinstance(c, str) else '\n'.join(x.get('text') or '' for x in c or [] if isinstance(x, dict) and x.get('type') in ('text', 'input_text'))
LONG = 100_000_000
def rows(f, *has):
    """逐行读，只解析带有这些字样的行。记录可能有几百兆，只看最后一段；返回这一段从什么时候起，早于它的说不准"""
    with open(f, 'rb') as g: n = g.seek(0, 2); g.seek(max(0, n - LONG)); L = g.read().split(b'\n')[1 if n > LONG else 0:]
    m = n > LONG and next((m for m in (re.search(rb'"(?:timestamp|created_at)":"([^"]+)"', l) for l in L) if m), None); D = []
    for l in L:
        if any(h in l for h in has):
            try: D.append(json.loads(l))
            except ValueError: pass
    return when(m[1].decode()) if m else 0, D

def claude(sid):
    t0, D = rows(glob.glob(os.path.join(glob.escape(os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')), 'projects', '*', sid + '.jsonl'))[0], b'"type":"user"', b'"type": "user"', b'"queued_command"'); L = []
    for e in D:
        r, c, a = e.get('toolUseResult'), (e.get('message') or {}).get('content'), e.get('attachment') or {}
        if e.get('isMeta') or e.get('isSidechain') or e.get('isCompactSummary'): continue
        if isinstance(r, dict) and isinstance(r.get('answers'), dict): s = '\n'.join(leaves(r['answers']) + leaves([x.get('notes') for x in (r.get('annotations') or {}).values() if isinstance(x, dict)]))
        elif e.get('type') == 'user' and not (isinstance(c, list) and any(isinstance(x, dict) and x.get('type') == 'tool_result' for x in c)): s = plain(c)
        elif a.get('type') == 'queued_command': s = plain(a.get('prompt'))
        else: continue
        L.append((when(e['timestamp']), s))
    return t0, L

def codex(sid):
    t0, D = rows(glob.glob(os.path.join(glob.escape(os.environ.get('CODEX_HOME') or os.path.join(os.path.expanduser('~'), '.codex')), 'sessions', '**', f'rollout-*{sid}.jsonl'), recursive=True)[0], b'"role":"user"', b'request_user_input', b'_call_output"'); L = []; ask = set()
    for e in D:
        p = e.get('payload') or {}
        if p.get('type') == 'function_call' and str(p.get('name')).startswith('request_user_input'): ask.add(p.get('call_id'))
        elif p.get('type') == 'function_call_output' and p.get('call_id') in ask:
            try: L.append((when(e['timestamp']), '\n'.join(leaves(json.loads(p['output'])['answers']))))
            except (ValueError, KeyError, TypeError): pass                     # 只是说明已经发出，答复在下一条消息里
        elif p.get('type') == 'message' and p.get('role') == 'user':
            s = plain(p.get('content')); m = re.search(r'<send_user_message_question_reply>(.*?)</send_user_message_question_reply>', s, re.S)          # 提问框的答复也是一条消息，包在标签里
            L.append((when(e['timestamp']), '\n'.join(str(x.get('answer') or '') for x in json.loads(m[1])) if m else s))
    return t0, L

def antigravity(sid):
    t0, D = rows(os.path.join(os.environ['ANTIGRAVITY_APP_DATA_DIR'], 'brain', sid, '.system_generated', 'logs', 'transcript.jsonl'), b'"USER_INPUT"', b'"ask_question"', b'\\nA1: '); L = []; ask = False
    for e in D:
        s = str(e.get('content') or '')
        if e.get('type') == 'USER_INPUT': L.append((when(e['created_at']), '\n'.join(re.findall(r'<USER_REQUEST>(.*?)</USER_REQUEST>', s, re.S)) or s))
        elif any(c.get('name') == 'ask_question' for c in e.get('tool_calls') or []): ask = True; continue
        elif ask: L.append((when(e['created_at']), '\n'.join(re.findall(r'(?m)^A\d+: (.*)$', s))))
        ask = False
    return t0, L

def deepseek(sid, root):
    with open(os.path.join(root, 'pdd', '.out', 'heard.json'), encoding='utf-8') as f: d = json.load(f)
    if d['s'] != sid: raise KeyError(sid)
    return 0, d['said']

WHO = dict(CLAUDE_CODE_SESSION_ID=claude, CODEX_THREAD_ID=codex, ANTIGRAVITY_CONVERSATION_ID=antigravity, DSH_SESSION_ID=deepseek)          # 各家在命令的环境里写明是哪个会话
def since(root, t):
    """这个时刻之后，用户在本次会话里每次发言的判断结果：话、催、空。不知道时返回 None"""
    K = []; known = False
    for v, read in WHO.items():
        sid = os.environ.get(v) or ''
        if not re.fullmatch(r'[\w\-]{8,}', sid): continue
        try: t0, L = read(sid, root) if read is deepseek else read(sid)
        except Exception: continue                                             # 记录的写法随各家更新而变，读不懂就当不知道
        if t0 <= t: known = True; K += [x if read is deepseek else kind(x) for q, x in L if q >= t]
    return K if known else None

if __name__ == '__main__':
    root = sys.argv[1]; d = json.loads(sys.stdin.buffer.read().decode('utf-8', 'replace')); o = os.path.join(root, 'pdd', '.out'); os.makedirs(o, exist_ok=True); f = os.path.join(o, 'heard.json')
    with open(f + '.tmp', 'w', encoding='utf-8') as g: json.dump(dict(s=d['s'], said=[[t, kind(x)] for t, x in d['said']][-300:]), g, ensure_ascii=False)
    os.replace(f + '.tmp', f)
