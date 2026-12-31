# -*- coding: utf-8 -*-
"""独立看板窗口：所有项目共用一个。打开会话时自动出现，用户在哪个项目发消息就切到哪个项目。

不放在会话旁的面板里，是因为面板只能由 AI 打开，要十秒以上，其间用户切到别的会话就打不开，离开半小时还会被客户端关掉。窗口由看板服务来开，不经过 AI。
Desk 在看板服务里用；able、mine、born、tell 给钩子和命令用。只在 Windows 上开 Edge 或 Chrome 的应用窗口，别的系统仍由 AI 在面板里打开。
"""
import json, os, subprocess, sys, threading, time
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from live import HOME, detach, reg

def exe():
    """用哪个浏览器。另设登记目录的隔离环境一律不开，免得自测时弹到用户屏幕上"""
    if os.name != 'nt' or os.environ.get('PDD_HOME'): return None
    L = [os.path.join(os.environ.get(e) or '', *q) for q in (('Microsoft', 'Edge', 'Application', 'msedge.exe'), ('Google', 'Chrome', 'Application', 'chrome.exe')) for e in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA')]
    return next((x for x in L if os.path.isfile(x)), None)

def able(): return bool(os.environ.get('PDD_WINDOW') or exe())

def mine():
    """现在这个环境的看板是不是用独立窗口显示：Claude 桌面应用和 Codex 是；DeepSeek Harness、Antigravity 有自己的侧栏，命令行里只给网址"""
    return able() and (os.environ.get('CLAUDE_CODE_ENTRYPOINT') == 'claude-desktop' or bool(os.environ.get('CODEX_THREAD_ID')))

def pop(port):
    """开窗口，返回开没开。没有标签页和地址栏；单独一份浏览器配置，与用户平时用的互不影响；经资源管理器启动，不随客户端退出而关闭"""
    url = f'http://localhost:{port}/?w=1'; log = os.environ.get('PDD_WINDOW'); x = exe()
    if log:                                                                    # 自测用：只记下网址
        with open(log, 'a', encoding='utf-8') as f: f.write(url + '\n')
        return True
    if not x: return False
    base = os.path.abspath(HOME); prof = os.path.join(base, 'window'); lnk = os.path.join(base, 'board.lnk')              # 路径里混着正斜杠时，资源管理器认不出，会改开“文档”文件夹
    size = '' if os.path.isdir(prof) else ' --window-size=1280,860'    # 第一次给个大小，以后沿用用户自己拖成的位置和大小
    a = f'--app={url} --user-data-dir="{prof}" --no-first-run --no-default-browser-check --disable-sync --disable-background-mode --disk-cache-size=20000000{size}'
    try:
        os.path.isfile(lnk) and os.remove(lnk); subprocess.run(['powershell', '-NoProfile', '-Command', '$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:PDD_LNK);$s.TargetPath=$env:PDD_EXE;$s.Arguments=$env:PDD_ARGS;$s.Save()'], env=dict(os.environ, PDD_LNK=lnk, PDD_EXE=x, PDD_ARGS=a), timeout=30, creationflags=0x08000000, capture_output=True)
        if os.path.isfile(lnk):
            not size and threading.Thread(target=calm, args=(time.time(),), daemon=True).start(); subprocess.Popen(['explorer.exe', lnk]); return True     # 第一次打开时直接弹到前面，好让用户看到它在哪里
    except (OSError, subprocess.SubprocessError): pass
    return False

class Desk:
    """看板服务记着的窗口情形。窗口的页面一直连着服务：连着就是开着，断开几秒没连回来就是用户关了"""
    def __init__(self, port, write):
        self.port, self.write = port, write; self.c = threading.Condition(); self.one = threading.Lock(); self.n = self.turn = 0; self.key = ''; d = reg('window.json')
        self.left = float(d.get('left') or 0); self.due = time.time() + 8 if d.get('open') else 0                       # 服务换新之前窗口开着的，等它连回来
    def save(self):
        try: self.write('window.json', dict(open=self.n > 0, left=self.left))
        except OSError: pass
    def shut(self, born=0): return not self.n and bool(self.left) and (self.left > born if born else time.time() - self.left < 6 * 3600)    # 用户关了，而且客户端之后没有重启过
    def state(self, born=0): return dict(open=self.n > 0, shut=self.shut(born))
    def front(self, key, opening=False, born=0, force=False):
        with self.c: self.key = key; self.turn += 1; self.c.notify_all()
        if opening: threading.Thread(target=self.rise, args=(born, force), daemon=True).start()
    def rise(self, born, force):
        """窗口没开着就开一个。几个会话一起打开时只开一个；用户关掉的，重启客户端之前不再自己弹出来"""
        with self.one:
            while not self.n and time.time() < max(self.due, self.left + 4): time.sleep(.1)                             # 刚开、页面正在跳转、服务刚换新的，等它连上
            if not self.n and (force or not self.shut(born)) and pop(self.port): self.due = time.time() + 25
    def watch(self, first, done):
        """窗口的页面连上来：该换项目时给出编号，没事时给空，好让服务知道页面还在不在"""
        with self.c: self.n += 1; self.left = self.due = 0; t = self.turn - bool(first and self.key); self.save()
        try:
            while not done():
                with self.c: self.c.wait_for(lambda: self.turn != t, 1); k = self.key if self.turn != t else ''; t = self.turn
                yield k
        finally:
            with self.c:
                self.n -= 1
                if not self.n and not done(): self.left = time.time(); self.save()

def tell(q, wait=0):
    """告诉看板服务该显示哪个项目：root 项目，open 没开着就开一个，force 用户关过也开。服务可能还在启动，最多等 wait 秒。返回窗口的情形，没说上话返回空"""
    import http.client; end = time.time() + wait
    while True:
        try:
            c = http.client.HTTPConnection('127.0.0.1', reg('board.json').get('port') or 1, timeout=3); c.request('POST', '/front', json.dumps(q)); r = c.getresponse(); b = r.read(); c.close()
            if r.status in (200, 404): return json.loads(b) if r.status == 200 else {}
        except (OSError, ValueError, http.client.HTTPException): pass
        if time.time() > end: return {}
        time.sleep(.3)

def began(pid):
    """一个进程是什么时候启动的，查不到返回 0"""
    import ctypes, ctypes.wintypes as W; k = ctypes.WinDLL('kernel32'); k.OpenProcess.restype = W.HANDLE; h = W.HANDLE(k.OpenProcess(0x1000, False, pid)); T = [W.FILETIME() for _ in range(4)]
    if not h.value: return 0
    good = k.GetProcessTimes(h, *map(ctypes.byref, T)); k.CloseHandle(h); return (T[0].dwHighDateTime << 32 | T[0].dwLowDateTime) / 1e7 - 11644473600 if good else 0

def calm(t0, wait=20):
    """新窗口出现时会抢走输入焦点，而用户可能正在打字：立刻还给原来的窗口。它启动完还会再抢一次，所以头两秒一直看着。只认 t0 之后才启动的浏览器，用户自己切换窗口的不管"""
    import ctypes, ctypes.wintypes as W; u = ctypes.WinDLL('user32'); u.GetForegroundWindow.restype = W.HWND; was = u.GetForegroundWindow(); end = time.time() + wait; seen = 0; c = ctypes.create_unicode_buffer(40); q = W.DWORD()
    while time.time() < (seen + 2 if seen else end):
        time.sleep(.02); h = u.GetForegroundWindow()
        if not h or h == was: continue
        u.GetWindowThreadProcessId(W.HWND(h), ctypes.byref(q)); u.GetClassNameW(W.HWND(h), c, 40)
        if not c.value.startswith('Chrome_WidgetWin') or began(q.value) < t0 - 1: was = h; continue
        seen = seen or time.time()
        if was and not u.SetForegroundWindow(W.HWND(was)): u.keybd_event(0x12, 0, 1, 0); u.keybd_event(0x12, 0, 3, 0); u.SetForegroundWindow(W.HWND(was))    # 系统不准后台程序换前台窗口时，先在新窗口里按一下 Alt 才准

def born():
    """客户端是什么时候启动的：沿父进程往上，到资源管理器之前的最后一个。查不到返回 0"""
    if os.name != 'nt': return 0
    import ctypes, ctypes.wintypes as W; k = ctypes.WinDLL('kernel32'); P = {}
    class E(ctypes.Structure): _fields_ = [('size', W.DWORD), ('use', W.DWORD), ('pid', W.DWORD), ('heap', ctypes.c_void_p), ('mod', W.DWORD), ('threads', W.DWORD), ('up', W.DWORD), ('pri', W.LONG), ('flags', W.DWORD), ('name', W.WCHAR * 260)]
    k.CreateToolhelp32Snapshot.restype = W.HANDLE; s = W.HANDLE(k.CreateToolhelp32Snapshot(2, 0)); e = E(); e.size = ctypes.sizeof(E); more = k.Process32FirstW(s, ctypes.byref(e))
    while more: P[e.pid] = e.up, e.name.lower(); more = k.Process32NextW(s, ctypes.byref(e))
    k.CloseHandle(s)
    p = os.getpid(); t = began(p)
    while p in P:
        q = P[p][0]; u = began(q) if q in P and P[q][1] not in ('explorer.exe', 'svchost.exe', 'services.exe') else 0
        if not u or u > t + 1: break                                           # 父进程已退出、编号被别的程序用掉的，启动时间会比子进程晚
        p, t = q, u
    return t

if __name__ == '__main__': tell(json.loads(sys.argv[1]), 16)
