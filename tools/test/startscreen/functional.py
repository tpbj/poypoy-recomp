#!/usr/bin/env python3
"""Start-screen functions of the standalone build, off-screen: saves (new,
rename, delete, add the included save, import a whole file and a single save,
export), "Open saves folder", Settings (Fullscreen / Windowed, a game option),
first run with and without game data, and the game loading the marked save.

  POYPOY_CHD=/path/poypoy.chd tools/test/startscreen/functional.py OUT_DIR [BUILD_DIR]

Every run uses a private copy under $POYPOY_SCRATCH/sa/fn (never the
owner's build or saves). Prints one PASS / FAIL line per check.
Click coordinates are for the 880x704 window the off-screen driver gives.
"""
import hashlib, os, re, shutil, socket, subprocess, sys, tempfile, time, json

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = os.path.abspath(sys.argv[1]); BUILD = sys.argv[2] if len(sys.argv) > 2 else 'build-release'
TMP = os.path.join(os.environ.get('POYPOY_SCRATCH') or os.path.join(tempfile.gettempdir(), 'poypoy-test'), 'sa', 'fn')
CHD = os.environ['POYPOY_CHD']
HOME = os.path.join(TMP, 'home')
os.makedirs(OUT, exist_ok=True)
results = []


def check(name, ok, detail=''):
    results.append((name, bool(ok)))
    print(('PASS  ' if ok else 'FAIL  ') + name + (('  [' + detail + ']') if detail else ''), flush=True)


def sha(path):
    return hashlib.sha1(open(path, 'rb').read()).hexdigest()


def mk(name, data=True):
    d = os.path.join(TMP, name)
    subprocess.check_call([os.path.join(ROOT, 'tools/test/startscreen/mkcopy.sh'), d, BUILD], stdout=subprocess.DEVNULL)
    toml = open(os.path.join(d, 'game.toml')).read()
    open(os.path.join(d, 'game.toml'), 'w').write(re.sub(r'(?m)^disc = .*\n', '', toml))
    if data:
        os.makedirs(os.path.join(d, 'gamedata'))
        os.link(CHD, os.path.join(d, 'gamedata', 'poypoy.chd'))
    return d


def ui(copy, script, shot=None):
    if shot:
        script += ';wait:4;shot:%s/%s.png;dump:%s/%s.txt;wait:2' % (OUT, shot, OUT, shot)
    env = dict(os.environ, NO_DISC='1', FAKE_HOME=HOME)
    p = subprocess.run([os.path.join(ROOT, 'tools/test/startscreen/ui.sh'), copy, 'wait:25;' + script + ';quit'],
                       env=env, capture_output=True, text=True, cwd=TMP)
    return p.stdout + p.stderr


def text(shot):
    try:
        return open('%s/%s.txt' % (OUT, shot)).read()
    except OSError:
        return ''


def setting(copy, key):
    m = re.search(r'(?m)^%s\s*=\s*(.*)$' % re.escape(key), open(os.path.join(copy, 'settings.toml')).read())
    return m.group(1).strip().strip('"') if m else None


def saves(copy):
    d = os.path.join(copy, 'saves', 'player')
    return sorted(f for f in os.listdir(d) if not f.startswith('.')) if os.path.isdir(d) else []


shutil.rmtree(TMP, ignore_errors=True); os.makedirs(HOME)

# ---- first run, data present / absent ---------------------------------------
c = mk('first')
log = ui(c, 'wait:2', 'fn_first_run_data_present')
t = text('fn_first_run_data_present')
check('first run with game data: no prompt, PLAY offered', 'Game data is missing' not in t and 'PLAY' in t and 'game data: ' in log)
check('first run: a save is created and marked', saves(c) == ['New save.sav'] and setting(c, 'card1') == 'saves/player/New save.sav', str(saves(c)))
check('first run: fullscreen is the default', setting(c, 'fullscreen') == '1' and setting(c, 'plain_defaults') == '1')
check('first run: no pad shortcuts saved', all(setting(c, k) == '0' for k in ('rewind_pad', 'save_state_menu_pad', 'fast_forward_pad')))

c = mk('nodata', data=False)
ui(c, 'wait:2', 'fn_first_run_data_absent')
t = text('fn_first_run_data_absent')
check('first run without game data: one plain message', 'Game data is missing' in t and 'poypoy.chd' in t and os.path.join(c, 'gamedata') in t)
# put the file there while the prompt is up is not scriptable; a second start finds it
os.makedirs(os.path.join(c, 'gamedata'), exist_ok=True); os.link(CHD, os.path.join(c, 'gamedata', 'poypoy.chd'))
ui(c, 'wait:2', 'fn_data_added_then_start')
check('after putting the file in the folder: no prompt', 'Game data is missing' not in text('fn_data_added_then_start'))
c = mk('nodata_wrong', data=False)
open(os.path.join(HOME, 'wrong.chd'), 'w').write('not game data\n')
ui(c, 'click:487,417;wait:10;click:460,582;wait:3;text:%s;wait:3;click:194,640;wait:12' % os.path.join(HOME, 'wrong.chd'), 'fn_wrong_data_file')
t = text('fn_wrong_data_file')
check('a wrong file is refused in plain words', 'That file cannot be used' in t and 'not the game data' in t, t[-200:].replace('\n', ' | ') if 'cannot' not in t else '')
c = mk('nodata_pick', data=False)
shutil.copy(CHD, os.path.join(HOME, 'elsewhere.chd'))
ui(c, 'click:487,417;wait:10;click:460,582;wait:3;text:%s;wait:3;click:194,640;wait:25' % os.path.join(HOME, 'elsewhere.chd'), 'fn_pick_data_file')
t = text('fn_pick_data_file')
check('"Choose the file..." accepts the data from elsewhere', 'Game data is missing' not in t and 'Game data found' in t, setting(c, 'path') or '')
os.remove(os.path.join(HOME, 'elsewhere.chd'))

# ---- saves --------------------------------------------------------------------
c = mk('new')
ui(c, 'click:96,288;wait:6;text:Anna;wait:3;click:485,407;wait:8', 'fn_new_save')
check('New save: file created and marked', 'Anna.sav' in saves(c) and setting(c, 'card1') == 'saves/player/Anna.sav', str(saves(c)))

c = mk('rename')
ui(c, 'wait:2')
ui(c, 'click:594,288;wait:6;text:Bert;wait:3;click:486,410;wait:8', 'fn_rename')
check('Rename: file renamed, still marked', saves(c) == ['Bert.sav'] and setting(c, 'card1') == 'saves/player/Bert.sav', str(saves(c)))

c = mk('delete')
ui(c, 'wait:2')
before = sha(os.path.join(c, 'saves/player/New save.sav'))
ui(c, 'click:719,288;wait:6;click:456,432;wait:8', 'fn_delete')
trash = os.path.join(c, 'saves/player/Deleted')
kept = os.listdir(trash) if os.path.isdir(trash) else []
check('Delete: file kept in Deleted/, a fresh save marked', len(kept) == 1 and kept[0].endswith('.sav') and sha(os.path.join(trash, kept[0])) == before
      and saves(c) == ['Deleted', 'New save.sav'], str(kept) + str(saves(c)))

c = mk('bundled')
ui(c, 'click:757,383;wait:8', 'fn_add_included')
check('Add the included 100% save: file added and marked', 'Complete game (100%).sav' in saves(c) and
      setting(c, 'card1') == 'saves/player/Complete game (100%).sav', str(saves(c)))
complete_copy = c

c = mk('import_whole')
src = os.path.join(HOME, 'From a friend.mcd')
shutil.copy(os.path.join(ROOT, 'completion/03-master-cup.mcd'), src)
h = sha(src)
ui(c, 'click:232,288;wait:10;click:460,582;wait:3;text:%s;wait:3;click:194,640;wait:10' % src, 'fn_import_whole')
dst = os.path.join(c, 'saves/player/From a friend.sav')
check('Import a whole save file (.mcd): added as .sav, marked, source untouched', os.path.exists(dst) and sha(dst) == h and sha(src) == h and
      setting(c, 'card1') == 'saves/player/From a friend.sav', str(saves(c)))
check('Import: the list reads the save', 'MASTER' in text('fn_import_whole'))
import_copy = c

c = mk('import_single')
card = open(os.path.join(ROOT, 'completion/04-king-beaten.mcd'), 'rb').read()
single = os.path.join(HOME, 'single.mcs')
open(single, 'wb').write(card[128:256] + card[8192:16384])       # directory frame + the one block
ui(c, 'click:232,288;wait:10;click:460,582;wait:3;text:%s;wait:3;click:194,640;wait:10' % single, 'fn_import_single')
dst = os.path.join(c, 'saves/player/single.sav')
check('Import a single save (.mcs): a new save file is made from it', os.path.exists(dst) and os.path.getsize(dst) == 131072 and
      'KING' in text('fn_import_single'), str(saves(c)))

c = mk('export')
ui(c, 'click:757,383;wait:8')                                     # the included save, so there is content
src = os.path.join(c, 'saves/player/Complete game (100%).sav')
log = ui(c, 'click:468,340;wait:10;click:194,625;wait:10', 'fn_export')
exported = os.path.join(HOME, 'Complete game (100%).sav')
check('Export: a byte-identical .sav where the player chose', os.path.exists(exported) and sha(exported) == sha(src), str(os.listdir(HOME)))
ui(c, 'click:468,340;wait:10;click:194,625;wait:10', 'fn_export_again')
check('Export over an existing file asks first', 'already exists' in text('fn_export_again'))

c = mk('openfolder')
log = ui(c, 'click:132,564;wait:6', 'fn_open_saves_folder')
want = 'SDL_OpenURL("file://%s")' % os.path.join(c, 'saves/player')
check('Open saves folder: asks the system to open the folder (logged, not run: no desktop here)', want in log and 'Opened your saves folder' in text('fn_open_saves_folder'),
      re.findall(r'open folder.*', log)[0] if 'open folder' in log else 'no log line')

# ---- settings -----------------------------------------------------------------
c = mk('settings')
ui(c, 'view:options;wait:6;click:384,198;wait:6', 'fn_settings_windowed')
check('Settings: Windowed is remembered', setting(c, 'fullscreen') == '0')
ui(c, 'view:options;wait:6', 'fn_settings_windowed_next_start')
ui(c, 'view:options;wait:6;click:278,198;wait:6', 'fn_settings_fullscreen')
check('Settings: Fullscreen is remembered', setting(c, 'fullscreen') == '1')
ui(c, 'view:options;wait:6;scroll:400;wait:4;click:408,418;wait:6', 'fn_settings_dive')
state = os.path.join(c, 'mods/state.toml')
st = open(state).read() if os.path.exists(state) else ''
m = re.search(r'id = "easier-dive"\nenabled = (\w+)\n\[feature.values\]\nwindow = "(\w+)"', st)
check('Settings: "Easier dive: A little easier" is stored without pressing PLAY', bool(m) and m.group(1) == 'true' and m.group(2) == 'mild',
      m.group(0).replace('\n', ' ') if m else 'no easier-dive entry in mods/state.toml')

# ---- the game loads the marked save -------------------------------------------
def game(copy, port, shot):
    env = dict(os.environ)
    p = subprocess.Popen([os.path.join(ROOT, 'tools/test/startscreen/game.sh'), copy, str(port), '240'], env=env)
    time.sleep(6)
    try:
        out = subprocess.run([sys.executable, os.path.join(ROOT, 'tools/test/startscreen/which_save.py'), str(port),
                              os.path.join(OUT, shot + '.png')], capture_output=True, text=True, timeout=220,
                             env=dict(os.environ, PYTHONPATH=os.environ.get('PYTHONPATH', ''))).stdout
    except subprocess.TimeoutExpired:
        out = 'timeout'
    pid = subprocess.run(['pgrep', '-f', '--', '--debug-port %d' % port], capture_output=True, text=True).stdout.split()
    for x in pid:
        try:
            if 'PoyPoy_Recompiled' in open('/proc/%s/cmdline' % x).read() and copy in os.readlink('/proc/%s/cwd' % x):
                os.kill(int(x), 9)
        except OSError:
            pass
    p.wait()
    return out.strip()


if '--no-game' not in sys.argv:
    out = game(complete_copy, 4384, 'fn_game_included_save')
    check('game (no --disc, data from gamedata/) loads the marked included save', 'CLASS KING' in out and 'GLOVES 74' in out, out)
    out = game(import_copy, 4385, 'fn_game_imported_save')
    check('game loads the marked imported save instead', 'CLASS MASTER' in out, out)

bad = [n for n, ok in results if not ok]
print('\n%d checks, %d failed' % (len(results), len(bad)))
sys.exit(1 if bad else 0)
