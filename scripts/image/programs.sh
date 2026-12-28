#!/bin/bash
# The system's own programs that we change, built with the NDK against the release's own libraries:
#   programs.sh TREE SOURCES SYSTEM OUT
# TREE has the patched packages/apps/PcInstaller, PcDisks and PcTerminal; SOURCES has boringssl and zstd; SYSTEM is the release's mounted image. Needs
# ANDROID_HOME with an NDK. build.sh calls it, and builds pc-prepare, which is linked statically, in its container.
set -euo pipefail
TREE=$(cd "$1" && pwd) SOURCES=$(cd "$2" && pwd) SYSTEM=$(cd "$3" && pwd)/system
mkdir -p "$4"
OUT=$(cd "$4" && pwd)
TOOLS=$ANDROID_HOME/ndk/${NDK:-29.0.14206865}/toolchains/llvm/prebuilt/linux-x86_64

# The same result wherever it is built.
PLACES=("-ffile-prefix-map=$TREE=barq" "-ffile-prefix-map=$SOURCES=barq" "-ffile-prefix-map=$TOOLS=ndk")
HARDENED=("${PLACES[@]}" -O2 -fstack-protector-strong -D_FORTIFY_SOURCE=2 -Wall -Wextra)
LINK=(-s "-Wl,-z,now" "-Wl,--allow-shlib-undefined")

c() { # program, then sources, libraries and options
    local name=$1
    shift
    "$TOOLS/bin/x86_64-linux-android35-clang" -std=gnu11 "${HARDENED[@]}" "${LINK[@]}" -o "$OUT/$name" "$@" -ldl
}

c pc-installd -I "$SOURCES/boringssl/include" "$TREE"/packages/apps/PcInstaller/installd/src/*.c "$SYSTEM/lib64/libcrypto.so"
c pc-containerd -I "$SOURCES/zstd/lib" "$TREE"/packages/apps/PcTerminal/containerd/src/*.c "$SYSTEM/lib64/libzstd.so"
c pc-disksd -I "$SOURCES/boringssl/include" "$TREE"/packages/apps/PcDisks/daemon/src/*.c "$SYSTEM/lib64/libcrypto.so"

# The shape of numbers in every text: digits.py puts it in front of the system's own text library.
for kind in x86_64:lib64 i686:lib; do
    "$TOOLS/bin/${kind%:*}-linux-android35-clang++" -std=c++20 "${HARDENED[@]}" "${LINK[@]}" -fvisibility=hidden -fno-exceptions -fno-rtti \
        -nostdlib++ -shared -Wl,-soname,libbarqdigits.so -Wl,-z,max-page-size=16384 -Wl,--no-undefined \
        -o "$OUT/libbarqdigits-${kind#*:}.so" "$TREE/vendor/barq/ui/digits/digits.cpp" "$SYSTEM/${kind#*:}/libminikin.so"
done
