#!/bin/bash
# Build BarqOS-1.0-x86_64.iso on a cloud VM: Ubuntu 24.04 LTS or newer on x86_64, 64 GB of RAM, 500 GB of NVMe.
#
#   scripts/build_barq_iso_vm.sh              everything, in order
#   scripts/build_barq_iso_vm.sh STAGE...     some stages again:
#     host     packages and compressed swap (asks for sudo)
#     sync     the sources of the base system and of Barq OS, and the patches
#     tools    the Fedora build container, Mesa's shader compilers, Rust
#     prepare  keys, firmware, kernel, browser, X11 bundle, ARM bridge, boot animation
#     system   system.img
#     iso      the ISO, and the update package with its list
#
# Settings, from the environment:
#   BARQ_WORK            the work folder (~/barq): tree/, keys/, home/, dist/
#   BARQ_ARM_BRIDGE      digitalis (default), none or local: barq_device_pc_x86_64/bridge/README.md
#   BARQ_BOOTANIMATION   a finished bootanimation.zip to pack instead of drawing ours
#   BARQ_JOBS            parallel jobs of the Android build (default: its own choice)
#
# ~/barq/keys signs the boot loader, the kernel and the updates. Back it up: computers installed with one key take no
# update signed with another. Nothing here uploads anything.
set -euo pipefail
SELF=$(readlink -f "${BASH_SOURCE[0]}")
ROOT=$(cd "$(dirname "$SELF")/.." && pwd)
WORK=${BARQ_WORK:-$HOME/barq}
TREE=$WORK/tree DIST=$WORK/dist
IMAGE=localhost/barq-builder
STAGES=(host sync tools prepare system iso)
ISO=BarqOS-1.0-x86_64.iso
PRODUCT=lineage_barq_x86_64-cp2a-userdebug
MIN_FREE_GB=400 MIN_MEMORY_GB=60 ZRAM_GB=48

say() { printf '\n== %s\n' "$*"; }
die() { echo "build_barq_iso_vm: $*" >&2; exit 1; }
gib() { awk -v key="$1" '$1 == key":" { print int($2 / 1048576) }' /proc/meminfo; }

# ---- on the VM ------------------------------------------------------------------------------------------

check_vm() {
    [[ $(uname -m) == x86_64 ]] || die "Android builds on x86_64 only"
    ((EUID != 0)) || die "run it as a normal user; only the host stage uses sudo"
    mkdir -p "$WORK"
    local free
    free=$(($(df --output=avail -k "$WORK" | tail -1) / 1048576))
    # A synced tree already holds most of what it needs.
    [[ -d $TREE/.repo ]] || ((free >= MIN_FREE_GB)) || die "$WORK has $free GB free; the sources and the build need $MIN_FREE_GB"
}

check_memory() {
    local ram swap
    ram=$(gib MemTotal) swap=$(gib SwapTotal)
    ((ram + swap >= MIN_MEMORY_GB)) || die "$ram GB of RAM and $swap GB of swap; Android 17 needs $MIN_MEMORY_GB together"
}

stage_host() {
    say "Packages"
    sudo apt-get update -q
    sudo apt-get install -y -q podman uidmap slirp4netns fuse-overlayfs python3 rsync curl zstd
    if grep -q '^/dev/zram' /proc/swaps; then return; fi
    say "$ZRAM_GB GB of compressed swap (zstd)"
    # Cloud kernels keep zram in a package of its own.
    sudo modprobe zram 2>/dev/null || { sudo apt-get install -y -q "linux-modules-extra-$(uname -r)" && sudo modprobe zram; }
    local device
    device=$(sudo zramctl --find --algorithm zstd --size "${ZRAM_GB}G")
    sudo mkswap -q "$device"
    sudo swapon --priority 100 "$device"
    # Compressed memory is far faster than a disk: use it early, one page at a time.
    sudo sysctl -q vm.swappiness=180 vm.page-cluster=0
}

# Runs one stage of this script in the Fedora container, as this user, with the same paths as outside.
inside() {
    mkdir -p "$WORK/home" "$TREE" "$DIST"
    local extra=()
    if [[ -n ${BARQ_BOOTANIMATION:-} ]]; then
        extra=(-v "$(readlink -f "$BARQ_BOOTANIMATION"):/bootanimation.zip:ro" -e BARQ_BOOTANIMATION=/bootanimation.zip)
    fi
    podman run --rm --init --network=host --userns=keep-id --pids-limit=-1 --ulimit nofile=1048576:1048576 \
        --security-opt label=disable --security-opt seccomp=unconfined --security-opt apparmor=unconfined \
        -v "$WORK:$WORK" -v "$ROOT:$ROOT:ro" -w "$TREE" "${extra[@]}" \
        -e HOME="$WORK/home" -e USER=barq -e BARQ_WORK="$WORK" -e BARQ_JOBS="${BARQ_JOBS:-}" \
        -e BARQ_ARM_BRIDGE="${BARQ_ARM_BRIDGE:-digitalis}" "$IMAGE" "$SELF" --inside "$1"
}

build_image() {
    podman image exists "$IMAGE" || { say "Fedora build container"; podman build -t "$IMAGE" "$ROOT/scripts/builder"; }
}

stage_sync() { build_image; inside sync; }

stage_tools() { build_image; inside tools; }

stage_prepare() {
    inside prepare
    say "X11 bundle for Linux apps"
    # It starts a container of its own, so it runs out here. The build does not fail without it: apps would.
    [[ -d $TREE/out/pc-x11 ]] || "$TREE/packages/apps/PcWayland/x11/build_bundle.sh"
}

stage_system() { check_memory; inside system; }

stage_iso() { inside iso; }

# ---- in the container -----------------------------------------------------------------------------------

pin_of() { sed -n "s/.*name=\"$1\" revision=\"\([0-9a-f]\{40\}\)\".*/\1/p" "$ROOT/barq_manifest/barq_pins.xml"; }

write_manifests() {
    local folder=.repo/local_manifests device
    device=$(pin_of android_device_pc_x86_64)
    [[ -n $device ]] || die "barq_pins.xml has no android_device_pc_x86_64"
    mkdir -p "$folder"
    curl -sSfL -o "$folder/10-base.xml" \
        "https://raw.githubusercontent.com/mateusseiboth/android_device_pc_x86_64/$device/local_manifest.xml"
    cp "$ROOT/barq_manifest/barq_local_manifest.xml" "$folder/20-barq.xml"
    cp "$ROOT/barq_manifest/barq_pins.xml" "$folder/30-barq-pins.xml"
    # The Barq OS projects beside this script are the ones to build: no need to publish a change to try it.
    if [[ -d $ROOT/barq_device_pc_x86_64 ]]; then rm "$folder/20-barq.xml"; fi
}

copy_ours() {
    [[ -d $ROOT/barq_device_pc_x86_64 ]] || return 0
    mkdir -p device/barq/barq_x86_64 vendor/barq/ui
    rsync -a --delete --exclude=.git --exclude=/keys "$ROOT/barq_device_pc_x86_64/" device/barq/barq_x86_64/
    rsync -a --delete --exclude=.git --exclude=/bootanimation/out --exclude=/wallpapers/app/res/drawable-nodpi \
        "$ROOT/barq_vendor_pc_ui/" vendor/barq/ui/
}

# Arabic in Google Sans: one more family in the system's list of fonts, wherever this version keeps it.
name_arabic_font() {
    local list
    list=$(find vendor external frameworks -name fonts_customization.xml -not -path '*/tests/*' -print -quit)
    [[ -n $list ]] || die "no fonts_customization.xml in the tree"
    if grep -q und-Arab "$list"; then return; fi
    python3 - "$list" vendor/barq/ui/fonts/arabic_family.xml <<'PY'
import sys
from pathlib import Path

file, family = map(Path, sys.argv[1:])
end = '</fonts-modification>'
file.write_text(file.read_text().replace(end, family.read_text() + end))
PY
    git -C "$(dirname "$list")" commit -qam "Arabic in Google Sans"
}

inside_sync() {
    git config --global user.name >/dev/null || git config --global user.name "Barq OS build"
    git config --global user.email >/dev/null || git config --global user.email "build@localhost"
    git config --global color.ui false
    git lfs install --skip-repo >/dev/null
    say "Sources (about 250 GB the first time)"
    [[ -d .repo/manifests ]] || repo init -u https://github.com/LineageOS/android.git -b lineage-24.0 --git-lfs
    write_manifests
    # build_kernel.sh leaves its patches in the kernel's folder, and repo does not touch a changed one.
    if [[ -d kernel/pc/.git ]]; then git -C kernel/pc reset -q --hard && git -C kernel/pc clean -fdq; fi
    repo sync -c --no-tags --fail-fast -j"$(nproc)"
    copy_ours
    say "Patches"
    device/pc/pc_x86_64/patches/apply.sh
    device/barq/barq_x86_64/apply_barq_patches.sh
    name_arabic_font
}

inside_tools() {
    export PATH=$HOME/.cargo/bin:$PATH
    if [[ ! -x $HOME/.cargo/bin/cbindgen ]]; then
        say "Rust"
        rustup-init -y -q --profile minimal --target x86_64-linux-android --target i686-linux-android
        cargo install --locked bindgen-cli cbindgen
    fi
    local out=prebuilts/mesa-build-deps
    if [[ ! -x $out/mesa_clc ]]; then
        say "Mesa's shader compilers"
        rm -rf "${WORK:?}/mesa-host"
        PATH=/usr/lib64/llvm22/bin:$PATH meson setup "$WORK/mesa-host" external/mesa3d --buildtype=release \
            -Dmesa-clc=enabled -Dinstall-mesa-clc=true -Dllvm=enabled -Dplatforms= -Dgallium-drivers= -Dvulkan-drivers= \
            -Dglx=disabled -Degl=disabled -Dgbm=disabled -Dopengl=false
        ninja -C "$WORK/mesa-host" src/compiler/clc/mesa_clc src/compiler/spirv/vtn_bindgen2
        mkdir -p "$out"
        cp "$WORK/mesa-host/src/compiler/spirv/vtn_bindgen2" "$WORK/mesa-host/src/compiler/clc/mesa_clc" "$out/"
    fi
}

make_keys() {
    [[ -s $PC_SECUREBOOT_KEYS/pc-secureboot.key ]] ||
        PC_SECUREBOOT_NAME="Barq OS Secure Boot key" device/pc/pc_x86_64/secureboot/make_keys.sh
    if [[ ! -s $PC_CHROMIUM_CERT.pk8 ]]; then
        (umask 077
         openssl req -new -x509 -newkey rsa:4096 -sha256 -nodes -days 10000 -subj "/CN=Barq OS browser/" \
             -keyout "$PC_CHROMIUM_CERT.pem" -out "$PC_CHROMIUM_CERT.x509.pem" 2>/dev/null
         openssl pkcs8 -topk8 -outform DER -nocrypt -in "$PC_CHROMIUM_CERT.pem" -out "$PC_CHROMIUM_CERT.pk8"
         rm "$PC_CHROMIUM_CERT.pem")
    fi
}

make_bootanimation() {
    local ui=vendor/barq/ui/bootanimation
    if [[ -n ${BARQ_BOOTANIMATION:-} ]]; then
        python3 $ui/generate_bootanim.py --from-zip "$BARQ_BOOTANIMATION" --out $ui/out/bootanimation.zip
    elif [[ ! -s $ui/out/bootanimation.zip ]]; then
        python3 $ui/generate_bootanim.py
    fi
}

make_wallpapers() {
    local ui=vendor/barq/ui/wallpapers
    [[ -s $ui/app/res/drawable-nodpi/logo_night.jpg ]] || python3 $ui/make_wallpapers.py
}

inside_prepare() {
    local pc=device/pc/pc_x86_64
    say "Keys"
    make_keys
    # The system carries it: whose updates it takes.
    install -D -m 644 "$PC_SECUREBOOT_KEYS/pc-secureboot.der" device/barq/barq_x86_64/keys/pc-update-key.der
    say "Firmware, microcode, shim"
    $pc/kernel/stage_firmware.sh
    $pc/kernel/fetch_microcode.sh
    [[ -s out/secureboot/shim/shimx64.efi ]] || $pc/secureboot/fetch_shim.sh
    say "Kernel"
    KBUILD_BUILD_USER=barq KBUILD_BUILD_HOST=barqos $pc/kernel/build_kernel.sh
    say "Browser, screen reader, ARM bridge, boot animation, wallpapers"
    $pc/browser/fetch_chromium.sh
    $pc/a11y/fetch_a11y.sh
    device/barq/barq_x86_64/bridge/setup_bridge.sh
    make_bootanimation
    make_wallpapers
}

# Android builds without these and leaves the feature out, so their absence has to stop the build here.
check_inputs() {
    local file missing=()
    for file in out/kernel-pc/arch/x86/boot/bzImage out/microcode/GenuineIntel.bin out/pc-x11 out/secureboot/shim/shimx64.efi \
        prebuilts/mesa-build-deps/mesa_clc vendor/barq/ui/bootanimation/out/bootanimation.zip \
        vendor/barq/ui/wallpapers/app/res/drawable-nodpi/logo_night.jpg device/barq/barq_x86_64/keys/pc-update-key.der \
        vendor/pc/firmware vendor/pc-a11y-local vendor/pc-chromium-local/Android.bp; do
        [[ -e $file ]] || missing+=("$file")
    done
    ((${#missing[@]} == 0)) || die "missing: ${missing[*]}. Run the tools and prepare stages first."
    device/barq/barq_x86_64/apply_barq_patches.sh --check >/dev/null || die "patches are missing. Run the sync stage first."
}

inside_system() {
    check_inputs
    say "Android"
    export PATH=$HOME/.cargo/bin:$PATH
    # Soong's analysis is what fills the memory; Go's collector keeps it in bounds on smaller machines.
    if (($(gib MemTotal) < 90)); then export GOGC=50 GOMEMLIMIT=$(($(gib MemTotal) * 5 / 8))GiB; fi
    local stamp
    stamp=$(date +%Y%m%d-%H%M)
    # The release stamp without its dash: System updates finds the running version by it.
    export BUILD_NUMBER=${stamp/-/}
    # Android's shell functions are not written for strict mode, so what matters is checked by hand.
    set +eu +o pipefail
    # shellcheck disable=SC1091
    source build/envsetup.sh
    lunch "$PRODUCT" || die "lunch failed"
    m ${BARQ_JOBS:+-j"$BARQ_JOBS"} systemimage || die "the build failed; its log is $TREE/out/error.log"
    set -eu -o pipefail
    echo "$stamp" > "$WORK/stamp"
}

inside_iso() {
    local stamp image=out/target/product/pc_x86_64/system.img
    [[ -s $WORK/stamp && -s $image ]] || die "no system.img. Run the system stage first."
    stamp=$(<"$WORK/stamp")
    say "ISO"
    python3 device/pc/pc_x86_64/iso/build_iso.py --system $image "$DIST/$ISO"
    say "Update package"
    python3 device/pc/pc_x86_64/iso/make_update.py update "$DIST/BarqOS-update-$stamp.tar" --system $image --flavor microg \
        --bootloader --version "$stamp"
    # docs/release.md says where these files go.
    python3 "$ROOT/scripts/image/update_package.py" "$DIST/BarqOS-update-$stamp.tar" --notes "$ROOT/docs/release-notes.md" \
        --url "https://github.com/ZiadAliGamal/barq-os/releases/download/v1.0-$stamp/BarqOS-update-$stamp.tar"
    # Every commit this build was made from: it can be made again later.
    repo manifest -r -o "$DIST/BarqOS-$stamp-sources.xml"
    (cd "$DIST" && sha256sum "$ISO" "BarqOS-update-$stamp.tar" > SHA256SUMS && ls -lh "$ISO" "BarqOS-update-$stamp.tar")
}

# ---- which stages ---------------------------------------------------------------------------------------

export PC_SECUREBOOT_KEYS=$WORK/keys PC_CHROMIUM_CERT=$WORK/keys/chromium
if [[ ${1:-} == --inside ]]; then
    cd "$TREE"
    "inside_$2"
    exit
fi
for stage in "$@"; do
    [[ " ${STAGES[*]} " == *" $stage "* ]] || { sed -n '2,/^set /{/^set /d;s/^# \{0,1\}//;p}' "$SELF"; exit 2; }
done
check_vm
for stage in "${@:-${STAGES[@]}}"; do "stage_$stage"; done
say "Done"
if [[ -s $DIST/$ISO ]]; then echo "$DIST/$ISO"; fi
