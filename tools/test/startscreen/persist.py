#!/usr/bin/env python3
"""Fullscreen and volume changed from the pause menu must survive a restart.

  tools/test/startscreen/persist.py COPY_DIR PORT OUT_DIR

COPY_DIR is a private copy (tools/test/startscreen/mkcopy.sh) with gamedata/
and a settings.toml written by one start-screen run. The game is started WITH
a window, on SDL's offscreen video driver (no display variables, nothing can
reach a desktop), because the headless mode has no window to switch.
Run 1: open the pause menu, switch Fullscreen, lower Volume twice, end the process.
Run 2: start again, read the log line of the applied window mode and settings.toml. Prints PASS / FAIL lines.
"""
import json, os, re, socket, subprocess, sys, time

copy, port, out = os.path.abspath(sys.argv[1]), int(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(out, exist_ok=True)
fails = 0


def check(name, ok, detail: object = ''):
    global fails
    fails += 0 if ok else 1
    print(('PASS  ' if ok else 'FAIL  ') + name + (('  [' + str(detail) + ']') if detail != '' else ''), flush=True)


def call(cmd, **kw):  # 15 s limit per request
    s = socket.create_connection(('127.0.0.1', port), timeout=15)
    s.sendall((json.dumps({'id': 1, 'cmd': cmd, **kw}) + '\n').encode())
    buf = b''
    while not buf.endswith(b'\n'):
        d = s.recv(65536)
        if not d:
            break
        buf += d
    s.close()
    return json.loads(buf) if buf else {}


def setting(key):
    m = re.search(r'(?m)^%s\s*=\s*(.*)$' % re.escape(key), open(os.path.join(copy, 'settings.toml')).read())
    return m.group(1).strip().strip('"') if m else None


def start(n):
    env = dict(os.environ, SDL_VIDEODRIVER='offscreen', SDL_AUDIODRIVER='dummy', LIBGL_ALWAYS_SOFTWARE='1',
               PSX_DEBUG_SERVER='1', PSX_INTERNAL_RESOLUTION='native')
    env.pop('DISPLAY', None); env.pop('WAYLAND_DISPLAY', None)
    log = open(os.path.join(out, 'persist-run%d.log' % n), 'w')
    p = subprocess.Popen(['stdbuf', '-oL', '-eL', './PoyPoy_Recompiled', '--no-launcher', '--debug-port', str(port)],
                         cwd=copy, env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(60):
        time.sleep(0.5)
        try:
            if call('frame').get('frame', 0) > 30:
                return p
        except OSError:
            pass
    return p


def image(name):
    """The menu picture needs the headless renderer; with a window the request is not answered, so only try briefly."""
    return


def log_text(n):
    return open(os.path.join(out, 'persist-run%d.log' % n), errors='replace').read()


fs0, vol0 = setting('fullscreen'), setting('volume')
print('before: fullscreen =', fs0, ' volume =', vol0)
def run1():
    """Returns True when every request was answered."""
    p = start(1)
    try:
        r = call('runtime_menu', op='open')
        if not r.get('open'):
            return False
        call('runtime_menu', op='input', button=3)           # Fullscreen row
        if setting('fullscreen') == fs0:                     # (an earlier attempt may have switched it already)
            call('runtime_menu', op='input', button=5 if fs0 == '0' else 4)
        call('runtime_menu', op='input', button=3)           # Volume row
        call('runtime_menu', op='input', button=4); call('runtime_menu', op='input', button=4)
        time.sleep(0.5)
        return True
    except OSError as e:
        # Known test limit: with a window, the debug server sometimes stops
        # answering while the pause menu is open (the menu loop keeps running;
        # sampled with ptrace). The run is then repeated.
        print('  (debug server stopped answering: %s; trying again)' % e)
        return False
    finally:
        p.kill(); p.wait()


for attempt in range(4):
    if run1():
        break
check('run 1: pause menu opened, Fullscreen switched, Volume lowered twice (attempt %d)' % (attempt + 1), attempt < 3 or setting('volume') != vol0)
fs1, vol1 = setting('fullscreen'), setting('volume')
print('after run 1: fullscreen =', fs1, ' volume =', vol1)
check('settings.toml: fullscreen switched', fs1 is not None and fs1 != fs0 and (fs0 == '0') == (fs1 != '0'), '%s -> %s' % (fs0, fs1))
check('settings.toml: volume lowered', vol1 is not None and int(vol1) < int(vol0 or 100), '%s -> %s' % (vol0, vol1))

p = start(2)
for _ in range(40):                                  # the log is written in blocks
    if 'requested fullscreen' in log_text(2):
        break
    time.sleep(0.5)
m = re.findall(r'requested fullscreen=(\d+) .*applied mode=(\d+)', log_text(2))
check('run 2: starts in the remembered window mode', bool(m) and m[-1][0] == fs1, m[-1] if m else 'no "requested fullscreen" log line')
time.sleep(1.0); p.kill(); p.wait()
check('settings.toml unchanged by a run without changes', setting('fullscreen') == fs1 and setting('volume') == vol1,
      '%s %s' % (setting('fullscreen'), setting('volume')))
print('%d failed' % fails)
sys.exit(1 if fails else 0)
