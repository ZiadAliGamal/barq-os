#!/bin/bash
# The system's own programs that are newer than the release, built with the NDK against the release's own libraries:
#   programs.sh TREE SOURCES SYSTEM OUT
# TREE has the patched device/pc/pc_x86_64, packages/apps/PcInstaller and PcDisks; SOURCES has boringssl, tinyalsa,
# hardware_interfaces, libbase and frameworks_native; SYSTEM is the release's mounted image. Needs ANDROID_HOME with NDK and
# build-tools (aidl). build.sh calls it, and builds pc-prepare, which is linked statically, in its container.
set -euo pipefail
TREE=$(cd "$1" && pwd) SOURCES=$(cd "$2" && pwd) SYSTEM=$(cd "$3" && pwd)/system
mkdir -p "$4"
OUT=$(cd "$4" && pwd)
DEVICE=$TREE/device/pc/pc_x86_64
TOOLS=$ANDROID_HOME/ndk/${NDK:-29.0.14206865}/toolchains/llvm/prebuilt/linux-x86_64
AIDL=$ANDROID_HOME/build-tools/37.0.0/aidl
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

# The same result wherever it is built.
PLACES=("-ffile-prefix-map=$WORK=barq" "-ffile-prefix-map=$TREE=barq" "-ffile-prefix-map=$SOURCES=barq" "-ffile-prefix-map=$TOOLS=ndk")
HARDENED=("${PLACES[@]}" -O2 -fstack-protector-strong -D_FORTIFY_SOURCE=2 -Wall -Wextra)
LINK=(-s "-Wl,-z,now" "-Wl,--allow-shlib-undefined")

c() { # program, then sources, libraries and options
    local name=$1
    shift
    "$TOOLS/bin/x86_64-linux-android35-clang" -std=gnu11 "${HARDENED[@]}" "${LINK[@]}" -o "$OUT/$name" "$@" -ldl
}

c pc-installd -I "$SOURCES/boringssl/include" "$TREE"/packages/apps/PcInstaller/installd/src/*.c "$SYSTEM/lib64/libcrypto.so"
c pc-disksd -I "$SOURCES/boringssl/include" "$TREE"/packages/apps/PcDisks/daemon/src/*.c "$SYSTEM/lib64/libcrypto.so"
c pc-mixer -I "$SOURCES/tinyalsa/include" "$DEVICE/audio/pc-mixer.c" "$SYSTEM/vendor/lib64/libtinyalsa.so"
c pc-gles-probe "$DEVICE/gles/pc_gles_probe.c"

# The shape of numbers in every text: digits.py puts it in front of the system's own text library.
for kind in x86_64:lib64 i686:lib; do
    "$TOOLS/bin/${kind%:*}-linux-android35-clang++" -std=c++20 "${HARDENED[@]}" "${LINK[@]}" -fvisibility=hidden -fno-exceptions -fno-rtti \
        -nostdlib++ -shared -Wl,-soname,libbarqdigits.so -Wl,-z,max-page-size=16384 -Wl,--no-undefined \
        -o "$OUT/libbarqdigits-${kind#*:}.so" "$TREE/vendor/barq/ui/digits/digits.cpp" "$SYSTEM/${kind#*:}/libminikin.so"
done

# The power service: C++ against the platform's libc++, whose names are in std::__1 where the NDK's are in std::__ndk1.
POWER=$SOURCES/hardware_interfaces/power/aidl/aidl_api/android.hardware.power/7
COMMON=$SOURCES/hardware_interfaces/common/aidl/aidl_api/android.hardware.common/2
QUEUE=$SOURCES/hardware_interfaces/common/fmq/aidl/aidl_api/android.hardware.common.fmq/1
mkdir -p "$WORK"/{include,generated,objects,config}
interface() { # folder version other folders...
    local folder=$1 version=$2 files search=()
    shift 2
    for files in "$folder" "$@"; do search+=(-I "$files"); done
    mapfile -t files < <(find "$folder" -name '*.aidl')
    "$AIDL" --lang=ndk --structured --stability vintf --min_sdk_version 35 -v "$version" --hash "$(tail -1 "$folder/.hash")" \
        -h "$WORK/include" -o "$WORK/generated" "${search[@]}" "${files[@]}"
}
interface "$COMMON" 2
interface "$QUEUE" 1 "$COMMON"
interface "$POWER" 7 "$QUEUE" "$COMMON"
sed 's/^#define _LIBCPP_ABI_NAMESPACE .*/#define _LIBCPP_ABI_NAMESPACE __1/' "$TOOLS/sysroot/usr/include/c++/v1/__config_site" \
    >"$WORK/config/__config_site"
NATIVE=$SOURCES/frameworks_native/libs/binder/ndk
for file in "$DEVICE"/power/*.cpp; do
    "$TOOLS/bin/x86_64-linux-android35-clang++" "${PLACES[@]}" -std=gnu++2b -fno-rtti -fno-exceptions -O2 -fPIE -fstack-protector-strong \
        -D_FORTIFY_SOURCE=2 -Wall -I "$WORK/config" -I "$WORK/include" -I "$SOURCES/libbase/include" \
        -I "$NATIVE/include_cpp" -I "$NATIVE/include_platform" -I "$NATIVE/include_ndk" \
        -D__ANDROID_VENDOR__ -D__ANDROID_VENDOR_API__=202604 \
        -nostdinc++ -isystem "$WORK/config" -isystem "$TOOLS/sysroot/usr/include/c++/v1" \
        -c "$file" -o "$WORK/objects/$(basename "$file" .cpp).o" &
    (($(jobs -r | wc -l) < $(nproc))) || wait -n
done
wait
LIBRARIES=()
for name in libbase liblog libbinder_ndk android.hardware.power-V7-ndk android.hardware.common-V2-ndk \
    android.hardware.common.fmq-V1-ndk libc++; do
    found=
    for folder in vendor/lib64 lib64 system_ext/lib64; do
        [[ -z $found && -e $SYSTEM/$folder/$name.so ]] && found=$SYSTEM/$folder/$name.so
    done
    LIBRARIES+=("${found:?the release has no $name}")
done
"$TOOLS/bin/x86_64-linux-android35-clang++" -nostdlib++ -pie "${LINK[@]}" -Wl,--no-undefined-version \
    -o "$OUT/android.hardware.power-service.pc" "$WORK"/objects/*.o "${LIBRARIES[@]}"
