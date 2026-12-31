# -*- coding: utf-8 -*-
"""中英文共用一套程序：程序里写中文原文，英文按原文在 ../locale/en.json 里查。

每个项目在 pdd.json 里记着自己的语言，没记的按内容认；还没有项目时，跟着装的是哪种语言的 SKILL.md。
程序内部的状态取值一律用中文；英文项目存盘时换成英文，读进来再换回，见 pack 和 unpack。
"""
import contextvars, functools, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CJK = re.compile('[\u4e00-\u9fff]'); NOW = contextvars.ContextVar('lang', default='')          # 看板服务一个线程答一个项目，不能用全局变量
RISK = dict(高='high', 中='medium', 低='low'); STATE = dict(未开始='not-started', 修改中='in-progress', 待确认='needs-review', 已完成='done', 已确认='confirmed')
USER = dict(用户='user'); STATUS = dict(没弄清='open', 弄清了='closed', 有效='active', 作废='superseded', 未改好='unresolved', 改好了='fixed')
WORDS = dict(risk=RISK, state=STATE, status=STATUS, by=USER)                     # 记录里存取值的几项。一种记录可以取代另一种，所以状态不按记录的种类分开列

@functools.lru_cache(None)
def table():
    with open(os.path.join(ROOT, 'locale', 'en.json'), encoding='utf-8') as f: return json.load(f)

@functools.lru_cache(None)
def installed():
    for r in (ROOT, os.path.dirname(os.path.dirname(os.path.realpath(__file__)))): # 只链接了子文件夹时，SKILL.md 在真正的位置
        try:
            with open(os.path.join(r, 'SKILL.md'), encoding='utf-8') as f: return 'zh' if CJK.search(f.read()) else 'en'
        except OSError: pass
    return 'en'

def default(): return os.environ.get('PDD_LANG') or installed()
def lang(): return NOW.get() or default()
def use(x): NOW.set(x or ''); return lang()
def like(s): return 'zh' if CJK.search(s) else 'en' if len(re.findall(r'\b[A-Za-z]{2,}\b', s)) > 2 else default()          # 一段文字是哪种语言。只有型号、缩写的不算英文
def of(d): return d.get('lang') or ('zh' if CJK.search(json.dumps(d, ensure_ascii=False)) else default())

def T(s, *a):
    """当前语言的文字。带参数的按 {0}、{1} 填；参数正好是内部状态取值的，一并换过来"""
    if lang() != 'en': return s.format(*a) if a else s
    E = table(); t = E.get(s, s); return t.format(*[E.get('=' + x, x) if isinstance(x, str) else x for x in a]) if a else E.get('=' + s, t)

def swap(d, back):
    T_ = {f: {v: u for u, v in m.items()} if back else m for f, m in WORDS.items()}
    for k in ('unknowns', 'decisions', 'rejections', 'checks', 'marks'):
        for x in d.get(k) or []:
            for y, F in ((x, ('risk', 'state', 'status') + (('by',) if k == 'decisions' else ())), (x.get('confirmed') or {}, ('by',))):          # 待明确事项的 by 写的是怎么弄清的，不是谁
                for f in F:
                    if y.get(f) in T_[f]: y[f] = T_[f][y[f]]
    return d
def unpack(d): return swap(d, True)
def pack(d): return swap(json.loads(json.dumps(d)), False) if d.get('lang') == 'en' else d

def risk(s): return {v: k for k, v in RISK.items()}.get(s.lower(), s)                                             # 命令里两种写法都认
def state(s): return {v: k for k, v in STATE.items()}.get(s.lower(), s)

LIMIT = dict(card=(300, 200), name=(8, 4), step=(30, 16), goal=(50, 30), title=(12, 6))                          # 中文按字数，英文按词数
def most(k): return LIMIT[k][lang() == 'en']
def at(root):
    """换成这个项目的语言"""
    try:
        with open(os.path.join(root, 'pdd', 'pdd.json'), encoding='utf-8') as f: return use(of(json.load(f)))
    except (OSError, ValueError, TypeError): return use('')
def words(s): return len(re.findall(r'[\u4e00-\u9fff]', s)) + len(re.findall(r'[A-Za-z0-9_.\-]+', s))
