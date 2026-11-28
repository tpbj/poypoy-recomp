#!/usr/bin/env python3
"""Pause menu of the standalone build, on a headless instance (debug port).

  tools/test/startscreen/pause_menu.py PORT OUT_DIR [quit|start_screen]

Opens the menu through the debug server (`runtime_menu`), writes one picture
per selected row (the menu's own 640x480 image, converted to PNG with
ImageMagick), changes Fullscreen and Volume, and with `quit` chooses Quit game
and checks that the process ends. Menu inputs: 1 back, 2 up, 3 down, 4 left,
5 right, 6 accept.
"""
import json, os, socket, subprocess, sys, time

port = int(sys.argv[1]); out = sys.argv[2]; leave = sys.argv[3] if len(sys.argv) > 3 else ''
os.makedirs(out, exist_ok=True)


def call(cmd, **kw):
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


def image(name):
    ppm = os.path.join(out, name + '.ppm')
    r = call('runtime_menu', op='image', path=ppm)
    assert r.get('ok'), r
    subprocess.check_call(['convert', ppm, os.path.join(out, name + '.png')])
    os.remove(ppm)


def press(button):
    return call('runtime_menu', op='input', button=button)


print('frame before', call('frame'))
r = call('runtime_menu', op='open'); print('open', r); assert r['open']
image('pause_1_resume')
press(3); image('pause_2_fullscreen')
press(5); image('pause_2_fullscreen_changed')     # right: Off -> On (headless: no window, refused)
press(3); image('pause_3_volume')
press(4); image('pause_3_volume_lower')           # left: volume down 5
press(5)
press(3); image('pause_4_start_screen')
press(3); image('pause_5_quit')
f1 = call('frame')['frame']; time.sleep(1.0); f2 = call('frame')['frame']
print('game frames while the menu is open:', f1, f2, '(paused)' if f1 == f2 else '(NOT paused)')
if leave == 'quit':
    press(6)
    time.sleep(2.0)
    try:
        call('frame'); print('still running after Quit game: FAIL')
    except OSError:
        print('process ended after Quit game: ok')
elif leave == 'start_screen':
    press(2); press(6)
    time.sleep(2.0)
    try:
        call('frame'); print('still running after Start screen: FAIL')
    except OSError:
        print('process ended after Start screen (headless: no restart is made): ok')
else:
    press(1)                                       # back: resume
    time.sleep(0.5)
    r = call('runtime_menu', op='status'); print('after back', r)
    f1 = call('frame')['frame']; time.sleep(1.0); f2 = call('frame')['frame']
    print('game frames after resume:', f1, f2, '(running)' if f2 > f1 else '(NOT running)')
