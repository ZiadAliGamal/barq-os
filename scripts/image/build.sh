#!/bin/bash
# Build Barq OS' ISO out of the finished release of its base system (docs/licenses.md), without compiling Android again.
#   sudo -E scripts/image/build.sh [--work DIR] [--stamp YYYYMMDDHHMM] [STAGE...]
#
# Stages, in this order; without names all of them run, and each skips what it finds done:
#   base      the release (2.2 GB) and the fixes made for it since
#   fetch     the sources of what changes, at fixed versions, and the tools that are not packages
#   tools     the container with GRUB, signing and disk tools; mkfs.erofs
#   programs  the system's own programs that change (programs.sh), and the preparation screen
#   windows   the libraries mended for Windows and Mac programs, and the test program for all systems, which the App center carries,
#             and the bridge that brings the windows of Windows programs to the desktop
#   apps      our own: the computer's side of Barq Connect with the remote control, and the App center
#   art       wallpapers, start screen
#   system    system.img (remaster.py; most of the time goes here, into packing), and a key for the kernel's modules
#   kernel    our names, our crash screen and that key's certificate in the kernel
#   iso       the ISO, signed, checked for what is left of the base, and its checksum
#   update    the package with which installed computers go to this version, and the list that tells them about it
#
# For Ubuntu 24.04 on x86_64, as root: 8 GB of RAM, 35 GB of disk, about an hour on two cores. --work (default: ./work) is
# where everything goes; nothing of it belongs in Git. Three things have to be there before:
#   ANDROID_HOME   an Android SDK with build-tools;37.0.0, platforms;android-37.0, ndk;29.0.14206865 and accepted licenses
#   meson, ninja   and Python's packaging, newer than those of Ubuntu: pip install meson ninja packaging
#   BARQ_KEYS      the folder of your Secure Boot key (default: ~/barq-keys, made on the first run). Back it up: installed
#                  computers only take updates that are signed with it. It may not be inside a Git repository.
#
# scripts/build_barq_iso_vm.sh is the other way, everything from source, on a much larger computer.
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)

# The release, and what its makers fixed since: packages of files for exactly this release.
RELEASE=20261227-2101
# The package that updates take. Its makers delete it a day or two after they publish the next one, so .github/workflows/base.yml
# fetches it as soon as this file changes and keeps it for the builds. When it is gone from there too: take the next release, with
# its checksum (updates.json of their server), the commits below, and the patches that were made for them.
PACKAGE=lineage-pc-update-$RELEASE-microg.tar
PACKAGE_URLS=("https://download.capivapp.com.br/OTA/$PACKAGE" "https://downloads.sourceforge.net/project/capivaos/OTA/$PACKAGE")
PACKAGE_SHA256=c4dbbf1c91dfe3bd586ed37d2f01539e716f924e87ff762a2babad2033d2b99e
FIXES_URL=https://download.capivapp.com.br/patches/lineage-pc-patch-$RELEASE
# name=checksum; none for this release yet
declare -A FIXES=()
# Its sources.
BASE=https://github.com/mateusseiboth
DEVICE_COMMIT=ad1aa7d8e1dfc31a0482a20fd5129a15371ec5a9
INSTALLER_COMMIT=e0c3337d2508d6a8aab927efdb8e32c7b1655c1d
CONNECT_COMMIT=56cceee38e20c6cadbb5d3980dca900a423f929b
DISKS_COMMIT=22376e0c5dc0fa4ab31fd86c7aef9ecad7c5fcab
TERMINAL_COMMIT=5c1ccbb012913612376d962d847d83ef559eba1d
# Android's own: headers, the tool for sealed images, and the keys that everybody has.
AOSP=https://android.googlesource.com/platform
AOSP_TAG=android-17.0.0_r1
AVBTOOL_SHA256=1aa6f2b462aa67aa3fdf488bee83ab517de8ad9d8228c7b45c35267ab2cf6781
declare -A TEST_KEYS=(
    [build:target/product/security/platform.pk8]=1ad8ef556870edb70f69a9d3c112544c07de5162ba440d84d33f8bb0c5962875
    [build:target/product/security/platform.x509.pem]=9837de028f460c35cc8d3fa45f14eecce30f6fbfe4b93d399aef1acb80c20d14
    [build:target/product/security/testkey.pk8]=495675d32e89a149d5abe191f4e9c0e218b9068714e9b53a7c91e164a0741a23
    [build:target/product/security/testkey.x509.pem]=a4384ba815b9499a5ce349b4e33c1755278873fe2eac150a068823f526e6dbde
    [build:target/product/security/media.pk8]=ab578e1fcc9297cc33202dd1806bd33575c405a5daba34d096da7d7fe30752fc
    [build:target/product/security/media.x509.pem]=84c279d163d2ff27b63d1b63bb648bc413216f4a97bf716023d1fe480020dddc
    [bionic:apex/com.android.runtime.pem]=6bc04adcbb98a83399ac98132d23dd4cb29502b1910dc48d36aecd504a64e68d
    [bionic:apex/com.android.runtime.pk8]=7a944eca84fe03a70e19326f62d337f5a201caca0fa85fb70390cc16180fa122
    [bionic:apex/com.android.runtime.x509.pem]=7102dde2542890cffcb8e585d644684987ef275688a6f3e6f1ca1645c8b57736
    [packages/modules/Virtualization:build/apex/com.android.virt.pem]=43a29e72e5693c047ccf84465b56245a80c5341072b67836d734e9e2386e3fdc
    [packages/modules/Virtualization:build/apex/com.android.virt.pk8]=d8048360fdcfa2e149c0eb153b1b49e0e0c077b393e8d6be7c2f086329536d32
    [packages/modules/Virtualization:build/apex/com.android.virt.x509.pem]=e619752b181c63085fda793067122881b75d22a117c7333ae885f23fefd5eddb
)
# smali, which takes apps' code apart and puts it together again.
GOOGLE_MAVEN=https://dl.google.com/android/maven2/com/android/tools/smali
MAVEN=https://repo1.maven.org/maven2
declare -A SMALI=(
    [$GOOGLE_MAVEN/smali/3.0.9/smali-3.0.9.jar]=98e917b1b1e4f5aa48e74c97fee786645725e9b79e9842e3d7e50f65896553f1
    [$GOOGLE_MAVEN/smali-baksmali/3.0.9/smali-baksmali-3.0.9.jar]=e7d0166945565a87f3997d1aea8779202dbb6cb0585a39ee20bab8a2f5ba87f6
    [$GOOGLE_MAVEN/smali-dexlib2/3.0.9/smali-dexlib2-3.0.9.jar]=8b547506f62f91d74b70f4beb4989b99e1ff61fc50b2525e9796ca35f0a351dc
    [$GOOGLE_MAVEN/smali-util/3.0.9/smali-util-3.0.9.jar]=4673762894ba4156081fc5c642f74d6e78aef8b1a9c7702d691e3171d8cc1153
    [$MAVEN/org/antlr/ST4/4.0.8/ST4-4.0.8.jar]=58caabc40c9f74b0b5993fd868e0f64a50c0759094e6a251aaafad98edfc7a3b
    [$MAVEN/org/antlr/antlr-runtime/3.5.2/antlr-runtime-3.5.2.jar]=ce3fc8ecb10f39e9a3cddcbb2ce350d272d9cd3d0b1e18e6fe73c3b9389c8734
    [$MAVEN/com/google/guava/failureaccess/1.0.1/failureaccess-1.0.1.jar]=a171ee4c734dd2da837e4b16be9df4661afab72a41adaf31eb84dfdaf936ca26
    [$MAVEN/com/google/guava/guava/31.1-jre/guava-31.1-jre.jar]=a42edc9cab792e39fe39bb94f3fca655ed157ff87a8af78e1d6ba5b07c4a00ab
    [$MAVEN/com/beust/jcommander/1.64/jcommander-1.64.jar]=156be736199c990321d9ff77090b199629cfc9865e2d6c13f7cd291bb1641817
    [$MAVEN/com/google/code/findbugs/jsr305/3.0.2/jsr305-3.0.2.jar]=766ad2a0783f2687962c8ad74ceecc38a28b9f72a2d085ee438b7813e928d0c7
)
BORINGSSL_URL=https://github.com/google/boringssl
BORINGSSL_COMMIT=9ad24e37bd811266de61a78e96e79b115c74ce1a
# Its headers alone; the release has the library.
ZSTD_URL=https://github.com/facebook/zstd
ZSTD_TAG=v1.5.7
EROFS_URL=https://github.com/erofs/erofs-utils
EROFS_TAG=v1.9.4
FIRMWARE_URL=https://gitlab.com/kernel-firmware/linux-firmware.git
FIRMWARE_TAG=20261124
# The translator for apps made only for ARM, built by its makers for this Android out of open sources (SOURCES.json in it).
DIGITALIS=android17-2026-11-23-5d66dd11
DIGITALIS_URL=https://github.com/DigitalisX64/digitalis-prebuilts/releases/download/$DIGITALIS/digitalis-prebuilts-$DIGITALIS.tar.gz
DIGITALIS_SHA256=682125b347789f65559669d3cfccb6ce84b59900c9923b89d3c092a19b8e7725
export NDK=29.0.14206865
CONTAINER=barq-image

WORK=$PWD/work
STAMP=$(date -u +%Y%m%d%H%M)
STAGES=()
while (($#)); do
    case $1 in
    --work) WORK=$2; shift 2 ;;
    --stamp) STAMP=$2; shift 2 ;;
    -h | --help) sed -n '2,/^set /p' "$0" | sed '$d; s/^# \{0,1\}//'; exit ;;
    base | fetch | tools | programs | windows | apps | art | system | kernel | iso | update) STAGES+=("$1"); shift ;;
    *) echo "build.sh: what is $1? See --help" >&2; exit 2 ;;
    esac
done
((${#STAGES[@]})) || STAGES=(base fetch tools programs windows apps art system kernel iso update)

mkdir -p "$WORK"
WORK=$(cd "$WORK" && pwd)
TREE=$WORK/tree SOURCES=$WORK/sources MODULE_KEY=$WORK/module-key
KEYS=${BARQ_KEYS:-$HOME/barq-keys}
DEVICE=$TREE/device/pc/pc_x86_64
VERSION=$(<"$ROOT/barq_vendor_pc_ui/VERSION")
# With the time: there can be more than one version in a day.
NAME=$VERSION-${STAMP:0:8}-${STAMP:8}
OUT=$WORK/dist/BarqOS-$NAME-x86_64.iso
# Where the files of a version are, once .github/workflows/release.yml has published it: installed computers look there.
RELEASE_FILES=https://github.com/ZiadAliGamal/barq-os/releases/download/v$NAME
ENGINE=$(command -v docker || command -v podman || true)

say() { printf '\n==== %s\n' "$*"; }
die() { echo "build.sh: $*" >&2; exit 1; }
need() { for tool; do command -v "$tool" >/dev/null || die "$tool is missing"; done; }

# Our folders are links in the tree, so the container sees them under the same path.
in_container() {
    "$ENGINE" run --rm --network none -v "$ROOT:$ROOT:ro" -v "$WORK:$WORK" -v "$KEYS:/keys:ro" -e PYTHONDONTWRITEBYTECODE=1 "$@"
}

# A folder or file remembers what it was made from: when that changes, it is made again.
is_from() { # FILE TEXT
    [[ -e $1 && $(<"$1") == "$2" ]]
}

sum_of() { # FILE OR FOLDER...: one checksum for all files in them, with their names
    find "$@" -type f | LC_ALL=C sort | xargs -d '\n' sha256sum | sed "s|  $ROOT/|  |" | sha256sum | cut -d ' ' -f 1
}

checkout() { # folder url commit [paths...]
    local folder=$1 url=$2 commit=$3
    shift 3
    is_from "$folder/.barq-done" "$commit $*" && return
    rm -rf "${folder:?}"
    git init -q "$folder"
    git -C "$folder" remote add origin "$url"
    if (($#)); then git -C "$folder" sparse-checkout set --no-cone "$@"; fi
    git -C "$folder" fetch -q --depth 1 --filter=blob:none origin "$commit"
    git -C "$folder" checkout -q FETCH_HEAD
    echo "$commit $*" >"$folder/.barq-done"
}

patched() { # folder url commit: the same with our patches, whose folder has the same path
    local from
    from="$3 $(sum_of "$ROOT/barq_device_pc_x86_64/patches/$1")"
    is_from "$TREE/$1/.barq-done" "$from" && return
    rm -f "$TREE/$1/.barq-done"
    checkout "$TREE/$1" "$2" "$3"
    rm "$TREE/$1/.barq-done"
    git -C "$TREE/$1" -c user.name=barq -c user.email=barq@localhost am -q "$ROOT/barq_device_pc_x86_64/patches/$1"/*.patch
    echo "$from" >"$TREE/$1/.barq-done"
}

get() { # file sha256 url...: a download that is what it was; with more than one address each gets its turn
    [[ -e $1 ]] && sha256sum -c --quiet --status <<<"$2  $1" && return
    mkdir -p "${1%/*}"
    # Google's source server hands out files packed as text.
    if [[ $3 == *"?format=TEXT" ]]; then
        curl -fsSL --retry 5 "$3" | base64 -d >"$1.part"
    else
        # A large file from a slow server: go on where the connection broke. A server that is busy (5xx, 429) gets time; when a file is
        # not there, three times are enough.
        local urls=("${@:3}") try code=000 refused=0 is_here=
        # All of it may be here from a run that ended before it had its name.
        if [[ -e $1.part ]] && sha256sum -c --quiet --status <<<"$2  $1.part"; then mv "$1.part" "$1"; return; fi
        for try in {0..59}; do
            code=$(curl -fL --no-progress-meter --connect-timeout 30 --speed-limit 1000 --speed-time 60 -C - -o "$1.part" \
                -w '%{http_code}' "${urls[try % ${#urls[@]}]}") && is_here=1 && break
            # Nothing comes after its end: what is here is as long as the file, but is not it.
            [[ $code != 416 ]] || rm -f "$1.part"
            if [[ $code == 4?? && $code != 429 ]] && ((++refused >= 3 * ${#urls[@]})); then break; fi
            sleep $((try < 15 ? try : 15))
        done
        [[ $is_here ]] || die "${1##*/} cannot be downloaded (the last answer was HTTP $code) from: ${urls[*]}"
    fi
    if ! sha256sum -c --quiet <<<"$2  $1.part"; then
        # Not to be continued the next time.
        rm -f "$1.part"
        die "${1##*/} from ${*:3} is not the file it was: its checksum is another one"
    fi
    mv "$1.part" "$1"
}

stage_base() {
    need curl
    local name
    get "$WORK/release/$PACKAGE" "$PACKAGE_SHA256" "${PACKAGE_URLS[@]}"
    for name in "${!FIXES[@]}"; do
        get "$WORK/fixes/$RELEASE-$name.tar" "${FIXES[$name]}" "$FIXES_URL-$name.tar"
    done
}

stage_fetch() {
    need git curl base64 zstd openssl java python3
    python3 -c "import cryptography, numpy, PIL" || die "python3-cryptography, python3-numpy or python3-pil is missing"
    local path
    patched device/pc/pc_x86_64 "$BASE/android_device_pc_x86_64" "$DEVICE_COMMIT"
    patched packages/apps/PcInstaller "$BASE/android_packages_apps_PcInstaller" "$INSTALLER_COMMIT"
    patched packages/apps/PcDisks "$BASE/android_packages_apps_PcDisks" "$DISKS_COMMIT"
    patched packages/apps/BarqConnect "$BASE/android_packages_apps_CapivaConnect" "$CONNECT_COMMIT"
    patched packages/apps/PcTerminal "$BASE/android_packages_apps_PcTerminal" "$TERMINAL_COMMIT"
    checkout "$SOURCES/boringssl" "$BORINGSSL_URL" "$BORINGSSL_COMMIT" /include/
    checkout "$SOURCES/zstd" "$ZSTD_URL" "refs/tags/$ZSTD_TAG" '/lib/*.h'
    get "$WORK/digitalis.tar.gz" "$DIGITALIS_SHA256" "$DIGITALIS_URL"
    [[ -e $WORK/digitalis-prebuilts/SHA256SUMS ]] || tar -C "$WORK" -xzf "$WORK/digitalis.tar.gz"
    checkout "$WORK/erofs-utils" "$EROFS_URL" "refs/tags/$EROFS_TAG"
    # The licenses of the firmware in the image have to come along with it.
    checkout "$WORK/linux-firmware" "$FIRMWARE_URL" "refs/tags/$FIRMWARE_TAG" /LICENSE /LICENSES/ /WHENCE
    mkdir -p "$TREE/device/barq" "$TREE/vendor/barq"
    ln -sfn "$ROOT/barq_device_pc_x86_64" "$TREE/device/barq/barq_x86_64"
    ln -sfn "$ROOT/barq_vendor_pc_ui" "$TREE/vendor/barq/ui"
    for path in "${!TEST_KEYS[@]}"; do
        get "$HERE/keys/${path##*/}" "${TEST_KEYS[$path]}" "$AOSP/${path%%:*}/+/refs/tags/$AOSP_TAG/${path#*:}?format=TEXT"
    done
    get "$WORK/avbtool.py" "$AVBTOOL_SHA256" "$AOSP/external/avb/+/refs/tags/$AOSP_TAG/avbtool.py?format=TEXT"
    for path in "${!SMALI[@]}"; do
        get "$WORK/smali/${path##*/}" "${SMALI[$path]}" "$path"
    done
    # Processor microcode and the signed first boot loader: the device's scripts have the checksums.
    [[ -e $TREE/out/microcode/LICENSE.intel-ucode ]] || (cd "$TREE" && "$DEVICE/kernel/fetch_microcode.sh")
}

stage_tools() {
    [[ -n $ENGINE ]] || die "docker or podman is missing"
    "$ENGINE" build -t "$CONTAINER" -f "$HERE/Containerfile" "$HERE"
    if [[ ! -e $TREE/out/secureboot/shim/shimx64.efi ]]; then
        "$ENGINE" run --rm -v "$WORK:$WORK" -w "$TREE" "$CONTAINER" "$DEVICE/secureboot/fetch_shim.sh"
    fi
    mkdir -p "$WORK/licenses/linux-firmware"
    cp -r "$WORK"/linux-firmware/{LICENSE,LICENSES,WHENCE} "$WORK/licenses/linux-firmware/"
    cp "$TREE/out/microcode/LICENSE.intel-ucode" "$WORK/licenses/"
    if [[ ! -e $KEYS/pc-secureboot.key ]]; then
        need openssl
        PC_SECUREBOOT_KEYS=$KEYS "$DEVICE/secureboot/make_keys.sh"
    fi
    if [[ ! -x $WORK/erofs-utils/mkfs/mkfs.erofs ]]; then
        need autoreconf make gcc pkg-config
        (cd "$WORK/erofs-utils" && patch -p1 -N <"$HERE/erofs-utils-1.9.4-hints.patch" && ./autogen.sh >/dev/null &&
            ./configure --quiet --enable-lz4 --enable-lzma --with-libzstd --disable-fuse && make -s -j"$(nproc)")
    fi
    if ! is_from "$WORK/release/unpacked" "$PACKAGE_SHA256" || [[ ! -e $WORK/release/kernel || ! -e $WORK/release/system.img ]]; then
        while mountpoint -q "$WORK/mounted"; do umount "$WORK/mounted"; done
        rm -f "$WORK/release/unpacked"
        tar -C "$WORK/release" -xf "$WORK/release/$PACKAGE" kernel system.img.zst
        zstd -dfq --rm "$WORK/release/system.img.zst" -o "$WORK/release/system.img.part"
        mv "$WORK/release/system.img.part" "$WORK/release/system.img"
        echo "$PACKAGE_SHA256" >"$WORK/release/unpacked"
    fi
}

# Runs a command with the release's system mounted at $WORK/mounted.
with_release() {
    mkdir -p "$WORK/mounted"
    # One that a run before left behind may be of another release.
    while mountpoint -q "$WORK/mounted"; do umount "$WORK/mounted"; done
    mount -o loop,ro "$WORK/release/system.img" "$WORK/mounted"
    trap 'umount "$WORK/mounted"' EXIT
    "$@"
    trap - EXIT
    umount "$WORK/mounted"
}

stage_programs() {
    [[ -d ${ANDROID_HOME:-}/ndk/$NDK ]] || die "ANDROID_HOME has no ndk/$NDK"
    need meson ninja
    python3 -c "import packaging" || die "python3-packaging is missing"
    mkdir -p "$WORK/programs" "$TREE/external/roboto-fonts/font/3.015"
    with_release "$HERE/programs.sh" "$TREE" "$SOURCES" "$WORK/mounted" "$WORK/programs"
    with_release "$HERE/fingerprint.sh" "$SOURCES" "$WORK/mounted" "$WORK/programs" "$WORK/fingerprint"
    # The start menu of the computer and the preparation screen are written with the system's own font.
    with_release cp "$WORK/mounted/system/fonts/Roboto-Regular.ttf" "$TREE/external/roboto-fonts/font/3.015/"
    with_release cp "$WORK/mounted/system/fonts/RobotoStatic-Regular.ttf" "$TREE/external/roboto-fonts/"
    in_container -w "$DEVICE/bootlog" "$CONTAINER" g++ -std=c++20 -O2 -Wall -static -s -o "$WORK/programs/pc-prepare" \
        pc_prepare.cpp prepare_scene.cpp bootlog_model.cpp bootlog_render.cpp -lpng -lz -lm
}

stage_windows() {
    local app=$ROOT/barq_vendor_pc_ui/apps/BarqApps from
    from=$(sum_of "$app"/mended/{build.sh,missing.pl,windows.patch})
    if [[ ! -e $WORK/mended.tar.xz ]] || ! is_from "$WORK/mended.from" "$from"; then
        "$ENGINE" run --rm -v "$app/mended:/mended:ro" -v "$WORK:/out" docker.io/library/ubuntu:26.04 /mended/build.sh /out/mended.tar.xz
        echo "$from" >"$WORK/mended.from"
    fi
    cp "$WORK/mended.tar.xz" "$app/assets/"
    # The compiler for Mac and Windows programs, kept for both.
    export ZIG=$WORK/zig
    from=$(sum_of "$app/mended/mac" "$app/mended/zig.sh")
    if [[ ! -e $WORK/mac-parts.tar.xz ]] || ! is_from "$WORK/mac-parts.from" "$from"; then
        "$app/mended/mac/build.sh" "$WORK/mac-parts.tar.xz"
        echo "$from" >"$WORK/mac-parts.from"
    fi
    cp "$WORK/mac-parts.tar.xz" "$app/assets/"
    from="$(sum_of "$app/speed" "$app/mended/zig.sh") $NDK"
    if [[ ! -e $WORK/speed/speed.tar.xz ]] || ! is_from "$WORK/speed/from" "$from"; then
        NDK_ROOT=$ANDROID_HOME/ndk/$NDK "$app/speed/build.sh" "$WORK/speed"
        echo "$from" >"$WORK/speed/from"
    fi
    cp "$WORK/speed/speed.tar.xz" "$app/assets/"
    # What these three were made from: the App center compares it with what a computer already has (Setup.kt).
    cat "$WORK/mended.from" "$WORK/mac-parts.from" "$WORK/speed/from" >"$app/assets/origins.txt"
    mkdir -p "$WORK/programs"
    cp "$WORK"/speed/barq-speed* "$WORK/programs/"
    from=$(sum_of "$HERE/bridge")
    if [[ ! -e $WORK/programs/xwayland-satellite ]] || ! is_from "$WORK/bridge.from" "$from"; then
        "$ENGINE" run --rm -v "$HERE/bridge:/bridge:ro" -v "$WORK/programs:/out" docker.io/library/rust:1.91-bookworm /bridge/build.sh /out/xwayland-satellite
        echo "$from" >"$WORK/bridge.from"
    fi
}

stage_apps() {
    [[ -d ${ANDROID_HOME:-}/platforms/android-37.0 ]] || die "ANDROID_HOME has no platforms/android-37.0"
    need java
    # The SDK once more, with an android.jar that has the few internal members the app uses.
    local sdk=$WORK/sdk asm app
    if [[ ! -e $sdk/platforms/android-37.0/android.jar ]]; then
        mkdir -p "$sdk/platforms"
        cp -r "$ANDROID_HOME/platforms/android-37.0" "$sdk/platforms/"
        ln -sfn "$ANDROID_HOME/build-tools" "$sdk/build-tools"
        ln -sfn "$ANDROID_HOME/licenses" "$sdk/licenses"
        asm=$(find "$ANDROID_HOME/cmdline-tools" -name 'asm-9*.jar' | head -1)
        java -cp "$asm" "$HERE/apps/HiddenApi.java" "$ANDROID_HOME/platforms/android-37.0/android.jar" \
            "$sdk/platforms/android-37.0/android.jar"
    fi
    mkdir -p "$WORK/apps"
    for app in "$TREE/packages/apps/BarqConnect" "$ROOT/barq_vendor_pc_ui/apps/"{BarqApps,BarqBrowser}; do
        # The old name of the same setting must not say something else.
        env -u ANDROID_SDK_ROOT ANDROID_HOME="$sdk" "$ROOT/barq_connect_android/gradlew" -p "$HERE/apps" -Psrc="$app" \
            --console=plain assembleRelease
    done
    cp "$HERE/apps/build/org.barqos.connect.pc/outputs/apk/release/app-release-unsigned.apk" "$WORK/apps/BarqConnect.apk"
    cp "$HERE/apps/build/org.barqos.apps/outputs/apk/release/app-release-unsigned.apk" "$WORK/apps/BarqApps.apk"
    cp "$HERE/apps/build/org.barqos.browser/outputs/apk/release/app-release-unsigned.apk" "$WORK/apps/BarqBrowser.apk"
}

stage_art() {
    local ui=$ROOT/barq_vendor_pc_ui
    [[ -e $ui/wallpapers/app/res/drawable-nodpi/logo_night.jpg ]] || "$ui/wallpapers/make_wallpapers.py"
    [[ -e $ui/bootanimation/out/bootanimation.zip ]] || python3 "$ui/bootanimation/generate_bootanim.py"
}

stage_system() {
    # The kernel only loads modules signed with this key, which nobody needs after this build: the ISO's stage deletes it.
    [[ -e $MODULE_KEY/modules.pem ]] || "$HERE/kernel_names.py" "$MODULE_KEY"
    # Empty when the makers of the release made no fixes for it yet.
    mkdir -p "$WORK/fixes"
    MKFS_EROFS=$WORK/erofs-utils/mkfs/mkfs.erofs BARQ_SMALI=$WORK/smali BARQ_AVBTOOL=$WORK/avbtool.py \
        "$HERE/remaster.py" "$WORK/release/system.img" "$WORK/system.img" \
        --work "$WORK/remaster" --tree "$TREE" --apps "$WORK/apps" --arm "$WORK/digitalis-prebuilts" --programs "$WORK/programs" \
        --packages "$WORK/fixes" --licenses "$WORK/licenses" --keys "$MODULE_KEY" --certificate "$KEYS/pc-secureboot.der" \
        --stamp "$STAMP"
    sum_of "$MODULE_KEY/modules.pem" >"$WORK/system.key"
}

stage_kernel() {
    [[ -e $MODULE_KEY/modules.der ]] || die "the key of the system's modules is gone: run the stages system and kernel"
    in_container "$CONTAINER" python3 "$HERE/kernel_screen.py" --keys "$MODULE_KEY" "$WORK/release/kernel" "$WORK/kernel"
    sum_of "$MODULE_KEY/modules.pem" >"$WORK/kernel.key"
}

stage_iso() {
    # A kernel of another run would refuse every module of this system.
    cmp -s "$WORK/system.key" "$WORK/kernel.key" || die "the system and the kernel are not of one run: run the stages system and kernel again"
    mkdir -p "$WORK/dist"
    # build_iso.py signs the kernel again, and wants it where a kernel build leaves it.
    # shellcheck disable=SC2016 # expanded in the container
    in_container -e PC_SECUREBOOT_KEYS=/keys -e PC_SHIM_DIR="$TREE/out/secureboot/shim" -e PC_MICROCODE_DIR="$TREE/out/microcode" \
        "$CONTAINER" sh -ec '
            kernel=/tmp/k/arch/x86/boot/bzImage
            mkdir -p "${kernel%/*}"
            cp "$2/kernel" "$kernel"
            sbattach --remove "$kernel"
            python3 "$1/iso/build_iso.py" "$3" --kernel "$kernel" --system "$2/system.img"' sh "$DEVICE" "$WORK" "$OUT"
    rm -rf "$WORK/start"
    mkdir "$WORK/start"
    in_container "$CONTAINER" xorriso -osirrox on -indev "$OUT" -rm /barq/system.img -- -extract / "$WORK/start" -rollback_end
    "$HERE/leftovers.py" --start "$WORK/start"
    rm -rf "$MODULE_KEY"
    (cd "$WORK/dist" && sha256sum "${OUT##*/}" | tee "${OUT##*/}.sha256")
    # A file of a GitHub release has to be smaller than 2 GiB.
    (($(stat -c %s "$OUT") < 2147483648)) || echo "build.sh: $OUT is too large for a GitHub release" >&2
}

# After the stage iso, out of what that made. $WORK/before may have the changelogs of the version before.
stage_update() {
    DUMP_EROFS=$WORK/erofs-utils/dump/dump.erofs "$HERE/update_package.py" "$WORK/dist/BarqOS-$NAME-update.tar" \
        --system "$WORK/system.img" --start "$WORK/start/barq" --key "$KEYS/pc-secureboot.key" \
        --url "$RELEASE_FILES/BarqOS-$NAME-update.tar" --notes "$ROOT/docs/release-notes.md" --before "$WORK/before"
}

((EUID == 0)) || die "run it as root: it mounts images"
[[ $(uname -m) == x86_64 ]] || die "the release's own compiler runs here, so this needs an x86_64 computer"
for stage in "${STAGES[@]}"; do
    say "$stage"
    "stage_$stage"
done
