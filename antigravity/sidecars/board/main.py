# -*- coding: utf-8 -*-
"""侧栏看板：Antigravity 启动的本机服务，经它带凭证的网关显示在侧栏。页面和数据都由 scripts/board.py 提供，这里只管找到当前会话属于哪个项目。"""
import http.server, json, os, sys, threading, time, urllib.parse
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts')); import board, lang, pdd; from lang import T

SHELL = """<!doctype html><html lang="@lang"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>@title</title>
<style>body{margin:0;height:100vh;display:grid;place-items:center;background:#fff;color:#161616;font:15px/1.7 "IBM Plex Sans","Source Han Sans SC","Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif}div{max-width:22em;padding:24px;text-align:center}b{display:block;font-size:17px;margin-bottom:6px}span{color:#5B6663}a{display:inline-block;margin-top:18px;color:#2B7563;text-underline-offset:4px}</style>
<div hidden><b>@none</b><span>@how</span><br><a>@all</a></div>
<script>
const Q=new URLSearchParams(location.search),T=Q.get('token')||'',C=Q.get('conversationId')||'',N=document.querySelector('div');let U=[];
const to=(p,k={})=>p+'?'+new URLSearchParams({...k,token:T,conversationId:C});N.querySelector('a').href=to('/',{all:1});
async function look(){const q=new URLSearchParams({conversationId:C,token:T});U.forEach(u=>q.append('uri',u));try{const d=await(await fetch('/where?'+q)).json();if(d.key)return location.replace(to('/p/'+d.key+'/'))}catch{}setTimeout(()=>N.hidden=false,900)}
addEventListener('message',e=>{if(e.data&&e.data.type=='workspace-change'){U=(e.data.payload||{}).workspaceUris||[];look()}});look();setInterval(look,2000)
</script>"""
def shell():
    s = SHELL
    for k, v in dict(lang=lang.default(), title=T('项目看板'), none=T('当前文件夹尚无项目记录'), how=T('提出开发需求并确定初步计划后，看板将在此自动显示'), all=T('查看全部项目')).items(): s = s.replace('@' + k, v)
    return s
LOCAL = ('localhost', '127.0.0.1', '[::1]')

def path_of(uri):
    p = urllib.parse.unquote(urllib.parse.urlsplit(uri).path); return p.lstrip('/') if os.name == 'nt' else p

def where(conv, uris):
    r = board.read('agy.json').get(conv) or ''
    if not os.path.isfile(os.path.join(r, 'pdd', 'pdd.json')): r = next((x for x in (pdd.find_root(p) for p in map(path_of, uris) if os.path.isdir(p)) if x), None)
    return dict(key=board.register(r), name=pdd.title(r)) if r else {}

class Panel(board.Web):
    csp = "default-src 'self' plugin: 'unsafe-inline' data:"
    def mine(self):
        """请求由网关转来，端口是网关的；桌面版的页面来自 plugin://"""
        name = lambda x: (x or '').rsplit(':', 1)[0]; o = self.headers.get('Origin'); return name(self.headers.get('Host')) in LOCAL and (not o or o.startswith('plugin://') or name(o.split('://')[-1]) in LOCAL)
    def do_GET(self):
        u = urllib.parse.urlsplit(self.path); q = urllib.parse.parse_qs(u.query)
        if u.path not in ('/', '/where') or q.get('all'): return super().do_GET()
        if not self.mine(): return self.send(403)
        if u.path == '/': return self.send(200, shell(), 'text/html; charset=utf-8')
        self.send(200, json.dumps(where((q.get('conversationId') or [''])[0], q.get('uri') or []), ensure_ascii=False), 'application/json')
    def do_POST(self):
        self.path = urllib.parse.urlsplit(self.path).path; return super().do_POST() if self.path.endswith('/layout') else self.send(404)

def watch(ver):
    """技能更新后重启自己；Antigravity 已经不在了就退出"""
    import socket; a = os.environ.get('ANTIGRAVITY_LS_ADDRESS') or ''; a = a.split('://')[-1].rstrip('/'); gone = 0
    while True:
        time.sleep(20)
        try:
            if board.version() != ver: os._exit(3)
        except OSError: pass                                                    # 正在更新，文件暂时读不到
        if ':' in a:
            try: socket.create_connection((a.rsplit(':', 1)[0], int(a.rsplit(':', 1)[1])), 3).close(); gone = 0
            except OSError: gone += 1
            if gone > 5: os._exit(0)

if __name__ == '__main__':
    s = http.server.ThreadingHTTPServer(('127.0.0.1', int(os.environ['ANTIGRAVITY_SIDECAR_WEB_PORT'])), Panel); s.daemon_threads = True; s.seen = time.time(); s.ver = board.version(); s.done = False; s.main = s
    threading.Thread(target=watch, args=(s.ver,), daemon=True).start(); s.serve_forever(.3)
