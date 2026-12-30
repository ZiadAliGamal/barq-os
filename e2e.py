"""The newest parts as a person uses them, in a virtual computer with internet: the pale icon, the browser with Ubuntu, and the files of the systems."""
import re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, 'scripts/image')
import start_test as t
iso, folder = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
folder.mkdir(parents=True, exist_ok=True)
M = Path('/tmp/media'); M.mkdir(exist_ok=True)
def run(c): print(subprocess.run(c, shell=True, capture_output=True, text=True, cwd=M).stderr[-300:])
src = '-f lavfi -i testsrc2=size=1920x1080:rate=30:duration=4'
run(f'ffmpeg -y -loglevel error {src} -c:v libx264 -pix_fmt yuv420p a-h264.mp4')
run(f'ffmpeg -y -loglevel error {src} -c:v libx265 -tag:v hvc1 -pix_fmt yuv420p b-hevc.mp4')
run(f'ffmpeg -y -loglevel error {src} -c:v libx265 -tag:v hvc1 -pix_fmt yuv420p10le c-hevc10.mp4')
run(f'ffmpeg -y -loglevel error {src} -c:v libvpx-vp9 -b:v 2M -cpu-used 8 -deadline realtime d-vp9.webm')
run(f'ffmpeg -y -loglevel error {src} -frames:v 1 e-photo.jpg')
run(f'ffmpeg -y -loglevel error {src} -frames:v 1 f-photo.png')
run(f'ffmpeg -y -loglevel error {src} -frames:v 1 g-photo.webp')
run('heif-enc -q 80 e-photo.jpg -o h-photo.heic; heif-enc -A -q 60 e-photo.jpg -o i-photo.avif')
run(f'ffmpeg -y -loglevel error -f lavfi -i testsrc2=size=1080x1920:rate=30:duration=3 -c:v libx264 -pix_fmt yuv420p j-portrait.mp4')
run('head -c 150000000 /dev/urandom > z-big.bin; (cd /tmp/media && zip -q -0 k-pack.zip z-big.bin)')
run('dd if=/dev/zero of=/tmp/small.img bs=1M count=64 status=none; mkfs.vfat -n SMALL /tmp/small.img')
run('dd if=/dev/zero of=/tmp/media.img bs=1M count=700 status=none; mkfs.vfat -F32 -n MEDIA /tmp/media.img; mcopy -i /tmp/media.img /tmp/media/* ::/')
listing = subprocess.run('ls -la /tmp/media; mdir -i /tmp/media.img ::/ 2>&1', shell=True, capture_output=True, text=True).stdout
real = subprocess.Popen
def bigger(command, *a, **k):
    if command[0] == 'qemu-system-x86_64':
        command = [('11500' if command[i - 1] == '-m' else c).replace('user,id=net', 'user,id=net,hostfwd=tcp:127.0.0.1:6555-:5555') for i, c in enumerate(command)] + ['-device', 'qemu-xhci,id=xx']
    return real(command, *a, **k)
t.subprocess.Popen = bigger
keys = t.Monitor.key
def key(self, *names):
    keys(self, *(('up', 'ret') if names == ('up', 'up', 'ret') else names))
t.Monitor.key = key
began = time.time()
def say(x): print(f'::notice::{time.time() - began:.0f} s: {x}', flush=True)
def adb(*words, seconds=60):
    try:
        r = subprocess.run(['adb', '-s', '127.0.0.1:6555', *words], capture_output=True, text=True, timeout=seconds)
        return (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return ''
def sh(line, seconds=60): return adb('shell', line, seconds=seconds)
def shot(name):
    try: t.picture(monitor, folder, name)
    except Exception as e: print('no picture', name, e)
def mouse(x, y):
    size = re.match(rb'P6\s+(\d+)\s+(\d+)', raw_shot())
    w, h = int(size[1]), int(size[2])
    at = [{'type': 'abs', 'data': {'axis': 'x', 'value': x * 32767 // w}}, {'type': 'abs', 'data': {'axis': 'y', 'value': y * 32767 // h}}]
    monitor.ask('input-send-event', events=at); time.sleep(.4)
    for down in (True, False):
        monitor.ask('input-send-event', events=[{'type': 'btn', 'data': {'down': down, 'button': 'left'}}]); time.sleep(.15)
def raw_shot():
    raw = folder / 'now.ppm'
    monitor.ask('screendump', filename=str(raw)); time.sleep(1)
    return raw.read_bytes()
def words():
    raw_shot()
    subprocess.run(['convert', str(folder / 'now.ppm'), '-resize', '200%', str(folder / 'now.png')])
    table = subprocess.run(['tesseract', str(folder / 'now.png'), '-', '--psm', '11', 'tsv'], capture_output=True, text=True).stdout
    found = []
    for line in table.splitlines()[1:]:
        c = line.split('\t')
        if len(c) > 11 and c[11].strip():
            found.append((c[11].strip(), (int(c[6]) + int(c[8]) // 2) // 2, (int(c[7]) + int(c[9]) // 2) // 2))
    return found
def press(word, last=True, below=0):
    all_ = words()
    found = [w for w in all_ if w[0].strip('.,?') == word and w[2] > below]
    print('press', word, found, '|', ' '.join(w[0] for w in all_)[:400], flush=True)
    if not found: return False
    mouse(*found[-1 if last else 0][1:]); time.sleep(1.5)
    return True
def nodes():
    sh('uiautomator dump /data/local/tmp/ui.xml', 40)
    text = sh('cat /data/local/tmp/ui.xml')
    return [(m[1], m[2], [int(x) for x in re.findall(r'\d+', m[3])]) for m in re.finditer(r'text="([^"]*)"[^>]*?content-desc="([^"]*)"[^>]*?bounds="([^"]*)"', text)]
def tap(*words, last=False):
    found = [b for a, d, b in nodes() if a in words or d in words]
    if not found: return False
    x1, y1, x2, y2 = found[-1 if last else 0]
    sh(f'input tap {(x1 + x2) // 2} {(y1 + y2) // 2}')
    return True
computer, monitor = t.start(iso, 'uefi', folder, 40)
try:
    time.sleep(110)
    for _ in range(4):
        subprocess.run('adb kill-server; adb connect 127.0.0.1:6555', shell=True, timeout=40)
        sh('true', 10); time.sleep(6); shot('0-adb')
        mouse(414, 400); mouse(867, 462)
        time.sleep(3)
        if 'uid' in sh('id', 15): break
    say('adb: ' + sh('id'))
    say(sh('df -h /data | tail -1; free -m | sed -n 2p'))
    user = sh('am get-current-user')
    keys(monitor, 'esc')
    sh('logcat -c')
    sh(f'am start --user {user} -n org.lineageos.pcfiles/.MainActivity'); time.sleep(10); keys(monitor, 'f11'); time.sleep(4); shot('f1')
    keys(monitor, 'f11'); time.sleep(3)
    keys(monitor, ('meta_l', 'b')); time.sleep(12); mouse(803, 438); time.sleep(6)
    for i in range(40):
        time.sleep(12)
        if 'pcwayland' in sh('dumpsys activity activities | grep -m1 topResumed', 20): break
    time.sleep(20); keys(monitor, 'ret'); time.sleep(12); keys(monitor, 'ret'); time.sleep(30); mouse(916, 706); time.sleep(12); shot('f2')
    keys(monitor, 'f11'); time.sleep(6); shot('f3')
    say(sh('dumpsys activity activities | grep -E "topResumed|mWindowingMode|fullscreen" | head -12')[-900:])
    keys(monitor, 'f11'); time.sleep(6); shot('f4')
    say(' ~ '.join(sh('logcat -d | grep -iE "pcwayland|fullscreen" | cut -c20-190 | tail -14').splitlines()))
finally:
    (folder / 'logcat.txt').write_text(adb('logcat', '-d', '-v', 'time', seconds=120))
    log = (folder / 'logcat.txt').read_text()
    for line in [l for l in log.splitlines() if re.search(r'CCodec: allocate|Created component|FrameDecoder|Metadata|gralloc|minigbm|HeifDec|ColorConverter|SimpleC2|FATAL', l)][-60:]: print(line)
    computer.kill()
