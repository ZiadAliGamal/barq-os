#!/bin/bash
# The service for fingerprint readers with the drivers of libfprint, built with the NDK (barq_device_pc_x86_64/fingerprint):
#   fingerprint.sh SOURCES SYSTEM OUT WORK [DRIVERS]
# SOURCES has boringssl; SYSTEM is the release's mounted image; WORK keeps the libraries that it downloads, each at the commit of its
# .wrap file. DRIVERS as libfprint calls them: "all" makes a program for tests, with readers that need no hardware. Needs ANDROID_HOME
# with an NDK, build-tools and a platform, git, meson and ninja. build.sh calls it.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
SOURCES=$(cd "$1" && pwd) SYSTEM=$(cd "$2" && pwd)/system
mkdir -p "$3" "$4"
OUT=$(cd "$3" && pwd) WORK=$(cd "$4" && pwd) DRIVERS=${5:-default}
TOOLS=$ANDROID_HOME/ndk/${NDK:-29.0.14206865}/toolchains/llvm/prebuilt/linux-x86_64
AIDL=$(printf '%s\n' "$ANDROID_HOME"/build-tools/*/aidl | sort -V | tail -1)
# What the NDK leaves out of its headers for services.
HELPERS=$(printf '%s\n' "$ANDROID_HOME"/platforms/*/optional/libbinder_ndk_cpp | sort -V | tail -1)
NAME=android.hardware.biometrics.fingerprint-service.barq

# The build writes beside its sources.
mkdir -p "$WORK/source"
cp -r "$ROOT/barq_device_pc_x86_64/fingerprint/." "$WORK/source/"

rm -rf "$WORK/interface"
interface() { # name version
    local from=$WORK/source/aidl
    "$AIDL" --lang=ndk --structured --stability=vintf --version "$2" --hash "$(<"$from/$1/.hash")" --min_sdk_version 35 -I "$from/fingerprint" -I "$from/common" \
        -I "$from/keymaster" -h "$WORK/interface/include" -o "$WORK/interface/$1" $(find "$from/$1" -name '*.aidl' | sort)
}
interface keymaster 4
interface common 4
interface fingerprint 5

cat >"$WORK/android.ini" <<END
[constants]
tools = '$TOOLS/bin/'
[binaries]
c = tools + 'x86_64-linux-android35-clang'
cpp = tools + 'x86_64-linux-android35-clang++'
ar = tools + 'llvm-ar'
strip = tools + 'llvm-strip'
pkg-config = 'false'
[built-in options]
c_args = ['-fstack-protector-strong', '-D_FORTIFY_SOURCE=2', '-ffunction-sections', '-fdata-sections', '-ffile-prefix-map=$WORK=barq', '-ffile-prefix-map=$TOOLS=ndk']
cpp_args = c_args + ['-isystem', '$HELPERS']
[host_machine]
system = 'android'
cpu_family = 'x86_64'
cpu = 'x86_64'
endian = 'little'
END
# The sources, each at its commit. A server that is busy for a moment gets another try.
for try in 1 2 3; do
    (cd "$WORK/source" && meson subprojects download) >"$WORK/download.log" 2>&1 && break
    ((try < 3)) || { tail -20 "$WORK/download.log" >&2; exit 1; }
    sleep $((try * 20))
done
rm -rf "$WORK/build"
meson setup "$WORK/build" "$WORK/source" --cross-file "$WORK/android.ini" -Dinterface="$WORK/interface" -Dboringssl="$SOURCES/boringssl/include" \
    -Dsystem="$SYSTEM/vendor/lib64" -Ddrivers="$DRIVERS" >"$WORK/setup.log" || { tail -40 "$WORK/setup.log" >&2; exit 1; }
ninja -C "$WORK/build" "$NAME" >"$WORK/build.log" || { grep -vE '^\[[0-9]+/[0-9]+\]' "$WORK/build.log" | tail -60 >&2; exit 1; }
"$TOOLS/bin/llvm-strip" -o "$OUT/$NAME" "$WORK/build/$NAME"
# The licenses of what is in it go along.
rm -rf "$OUT/fingerprint-licenses"
mkdir "$OUT/fingerprint-licenses"
for part in libfprint glib json-glib gusb libusb libffi pcre2 pixman proxy-libintl; do
    cat "$WORK/source/subprojects/$part"/{COPYING*,LICEN[CS]E*} 2>/dev/null >"$OUT/fingerprint-licenses/$part.txt" || true
    [[ -s $OUT/fingerprint-licenses/$part.txt ]]
done
