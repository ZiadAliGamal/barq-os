#!/bin/bash
# programs-log.sh: what programs for Windows and Mac write while they run, and what they left when they ended by themselves, as one file
# to send. For the Ubuntu terminal of Barq OS:
#
#   curl -fsSL https://raw.githubusercontent.com/ZiadAliGamal/barq-os/main/scripts/programs-log.sh -o /tmp/log.sh; bash /tmp/log.sh
#
# It opens Chrome for Windows, then Chrome for Mac, then a program that the person names, each with its own log, and waits until the person
# has seen what goes wrong. Nothing is sent anywhere. The logs have the addresses of the pages that were opened meanwhile.
set -u
export PATH=/usr/local/bin:/usr/bin:/bin:$PATH
if [ "$(id -u)" = 0 ]; then
    person=$(getent passwd 1000 | cut -d: -f1)
    chmod 644 "$0"
    exec setpriv --reuid 1000 --regid 1000 --init-groups env HOME="$(getent passwd 1000 | cut -d: -f6)" USER="$person" bash "$0" "$@"
fi

# The programs of the start menu get along where the screen, the sound and the person's files are. A terminal may not have that.
for number in $(pgrep -u "$(id -u)" -f 'pc-portal|pc-autostart|dbus-daemon' 2>/dev/null) $(pgrep -u "$(id -u)" 2>/dev/null); do
    while IFS= read -r -d '' pair; do
        case $pair in
            DISPLAY=* | WAYLAND_DISPLAY=* | XDG_RUNTIME_DIR=* | DBUS_SESSION_BUS_ADDRESS=* | PULSE_SERVER=* | PIPEWIRE_*=* | PC_*=* | LANG=* | XDG_DATA_HOME=* | LIBVA_*=* | VK_*=* | MESA_*=*)
                name=${pair%%=*}
                [ -n "${!name:-}" ] || export "${pair?}" ;;
        esac
    done 2>/dev/null <"/proc/$number/environ"
    [ -z "${DISPLAY:-}" ] || break
done
export DISPLAY=${DISPLAY:-:0}

windows=/var/lib/barq/windows
export WINEPREFIX=$windows
chrome="$windows/drive_c/Program Files/Google/Chrome/Application/chrome.exe"
mac=/var/lib/barq/mac/.darling
out=$(mktemp -d /tmp/barq-log.XXXXXX)
say() { printf '\n\033[1;36m%s\033[0m\n' "$*"; }
wait_for_person() { printf '\033[1;33m%s\033[0m ' "$1"; read -r _ </dev/tty; }

say 'بجمع معلومات الجهاز…'
{
    date
    env | grep -E '^(DISPLAY|WAYLAND_DISPLAY|XDG|LANG|PC_|PULSE|LIBVA|VK_|MESA|DBUS)' | sort
    uname -a
    df -h / /var/lib/barq "$HOME" /tmp
    free -m
    ls -la /var/lib/barq /usr/local/lib/barq /dev/dri /dev/fuse 2>&1
    dpkg-query -W -f='${Package} ${Version}\n' 'wine*' 'mesa*' 'libva*' 'libgl*' 'libegl*' xwayland 2>/dev/null
} >"$out/about.txt" 2>&1
timeout 30 vulkaninfo --summary >"$out/vulkan.txt" 2>&1
timeout 30 vainfo >"$out/vaapi.txt" 2>&1
for file in /var/log/barq-apps.log /var/tmp/pc-portal.log; do [ -r "$file" ] && tail -c 400000 "$file" >"$out/${file##*/}"; done
{ for what in settings parts drives list programs; do echo "== $what"; timeout 60 barq-windows "$what"; done; } >"$out/windows.txt" 2>&1
{ grep -A40 -iE '^\[(Control Panel..Desktop|Software..Wine..(X11 Driver|DllOverrides|Drivers|AppDefaults)|Software..Google)' "$windows/user.reg"; } >"$out/windows-registry.txt" 2>&1
timeout 60 barq-mac list >"$out/mac.txt" 2>&1

# Where the windows are, every few seconds, while a program runs.
watch_windows() {
    while sleep 3; do
        date +%T
        xwininfo -root -tree 2>/dev/null | grep -E '^ +0x' | grep -v '1x1+' | head -40
        for one in $(xprop -root _NET_CLIENT_LIST 2>/dev/null | grep -oE '0x[0-9a-f]+'); do
            xprop -id "$one" WM_CLASS WM_NAME _NET_WM_STATE _NET_FRAME_EXTENTS _MOTIF_WM_HINTS WM_NORMAL_HINTS 2>/dev/null
        done
    done
}
# A log can grow by gigabytes. Its beginning and its end say enough.
short() {
    local size
    size=$(stat -c %s "$1" 2>/dev/null || echo 0)
    if [ "$size" -gt 60000000 ]; then { head -c 20000000 "$1"; echo; echo '[…]'; tail -c 40000000 "$1"; } >"$1.short" && mv "$1.short" "$1"; fi
}
watched() { # NAME, then the command
    local name=$1 watcher
    shift
    watch_windows >"$out/$name-windows.txt" 2>&1 &
    watcher=$!
    (setsid nohup "$@" >"$out/$name.txt" 2>&1 </dev/null &)
    wait_for_person 'بعد ما تعمل اللي بيبوّظ، ارجع هنا واضغط Enter:'
    kill "$watcher" 2>/dev/null
    ps -eo pid,etimes,time,rss,args --sort=-rss | head -60 >"$out/$name-processes.txt"
}
export WINEDEBUG=fixme-all,err+all,warn+seh,trace+seh,+timestamp,+pid

if [ -e "$chrome" ]; then
    say '1) بفتح Chrome بتاع Windows.'
    echo 'كبّر النافذة ورجّعها، وابحث، وافتح فيديو عادي وفيديو محمي، واعمل أي حاجة بتبوّظ عندك. النافذة السودا اللي معاه بتاعة السجل.'
    cd "$(dirname "$chrome")" || exit 1
    watched chrome-windows wine start /unix "$chrome" --enable-logging --v=1
    cp "$windows"/drive_c/users/*/AppData/Local/Google/Chrome/User\ Data/chrome_debug.log "$out/chrome-windows-own.txt" 2>/dev/null
fi

if barq-mac list 2>/dev/null | grep -q '^Google Chrome.app'; then
    say '2) بفتح Chrome بتاع Mac. لو مفتوح من قبل كده اقفله الأول.'
    echo 'ابحث زي ما عملت لما قفل، ولو قفل لوحده يبقى ده المطلوب.'
    cd / || exit 1
    HOME=/var/lib/barq/mac PATH=/opt/darling/bin:$PATH watched chrome-mac darling shell sh -c 'cd / && exec "$@"' sh \
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' --no-first-run --enable-logging=stderr --v=1
fi

say '3) برنامج أو لعبة تانية (زي PES من الفلاشة)'
games=()
while IFS= read -r file; do games+=("$file"); done < <(
    for letter in "$windows"/dosdevices/[d-y]:; do [ -d "$letter/" ] && printf '%s\0' "$(readlink -f "$letter")"; done |
        xargs -0 -r -I{} timeout 40 find {} -maxdepth 5 -iname '*.exe' -size +300k 2>/dev/null |
        grep -viE '/(\.|_?redist|directx|dotnet|support|unins)|vcredist|vc_redist|dxsetup|unins[0-9]|crash' | sort -u | head -60)
for i in "${!games[@]}"; do printf '%3d) %s\n' $((i + 1)) "${games[$i]}"; done
printf '\033[1;33m%s\033[0m ' 'اكتب رقم البرنامج (أو مكانه كامل)، أو اضغط Enter من غير حاجة علشان تعدّي:'
read -r choice </dev/tty
if [[ $choice =~ ^[0-9]+$ ]]; then choice=${games[$((choice - 1))]:-}; fi
if [ -n "$choice" ] && [ -e "$choice" ]; then
    { file -b "$choice" 2>/dev/null; ls -la "$(dirname "$choice")"; } >"$out/program-folder.txt" 2>&1
    DXVK_LOG_LEVEL=info DXVK_LOG_PATH=$out VKD3D_DEBUG=warn WINEDEBUG=$WINEDEBUG,err+module,warn+module \
        watched program barq-windows open "$choice"
fi

say 'بجمّع الملف…'
# What the browsers wrote when they ended by themselves, also earlier. The newest three of each.
mkdir -p "$out/crashes-windows" "$out/crashes-mac"
find "$windows/drive_c/users" -name '*.dmp' -size -30M -printf '%T@ %p\n' 2>/dev/null | sort -rn | head -3 | cut -d' ' -f2- |
    while IFS= read -r file; do cp -p "$file" "$out/crashes-windows/"; done
find "$mac" /var/lib/barq/mac -name '*.dmp' -size -30M -printf '%T@ %p\n' 2>/dev/null | sort -rn | awk '!seen[$2]++' | head -3 | cut -d' ' -f2- |
    while IFS= read -r file; do cp -p "$file" "$out/crashes-mac/"; done
for file in "$out"/*.txt "$out"/*.log; do [ -e "$file" ] && short "$file"; done

for place in "${PC_STORAGE:-/nowhere}/Download" "$HOME/Download" "$HOME/Downloads" "$HOME"; do [ -d "$place" ] && [ -w "$place" ] && break; done
file=$place/barq-programs-$(date +%Y%m%d-%H%M).tar.gz
tar -C "$out" -czf "$file" . && rm -rf "${out:?}"
say "تم. ابعت الملف ده: $(basename "$file") ($(du -h "$file" | cut -f1)) من مجلد التنزيلات."
