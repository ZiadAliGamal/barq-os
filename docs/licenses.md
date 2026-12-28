# What is in the ISO, and where its source is

Barq OS is put together from free software by many people. Their licenses ask that whoever hands it on names them and says where
the source is, and this page does; it is the one place where the projects below have to be named. It describes the ISO that [`scripts/image/build.sh`](../scripts/image/build.sh) makes: the
base system's release of 27 December 2026 (20261227-2101), with our changes.

| Part | License | Source |
|---|---|---|
| The base: Android 17 (LineageOS 24.0) | Apache-2.0 and others; the system lists them in Settings > About > Legal information | [LineageOS](https://github.com/LineageOS/android/tree/lineage-24.0) |
| The base: desktop, installer and PC support (CapivaOS, also called LineageOS for PCs) | Apache-2.0 | [its projects](https://github.com/mateusseiboth), at the commits in [barq_pins.xml](../barq_manifest/barq_pins.xml) |
| Barq Connect, both sides | GPL-3.0-or-later | [phone](https://github.com/ZiadAliGamal/barq_connect_android); [computer](https://github.com/mateusseiboth/android_packages_apps_CapivaConnect) with [our patches](https://github.com/ZiadAliGamal/barq_device_pc_x86_64/tree/main/patches/packages/apps/BarqConnect) |
| Our changes | the license of each project | [patches](https://github.com/ZiadAliGamal/barq_device_pc_x86_64/tree/main/patches), [`scripts/image`](../scripts/image) |
| Linux 7.2.15 | GPL-2.0 | [kernel.org](https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.2.15.tar.xz) with [these patches and options](https://github.com/mateusseiboth/android_device_pc_x86_64/tree/ad1aa7d8e1dfc31a0482a20fd5129a15371ec5a9/kernel) and our 0008 for the crash screen |
| KernelSU | GPL-2.0 (kernel), GPL-3.0 (the rest) | [KernelSU](https://github.com/mateusseiboth/KernelSU) at the commit in barq_pins.xml |
| pc-init, the first program | Apache-2.0 | [initrd](https://github.com/mateusseiboth/android_device_pc_x86_64/tree/ad1aa7d8e1dfc31a0482a20fd5129a15371ec5a9/initrd) with our patches |
| GRUB 2.12 | GPL-3.0 | [Fedora 45's package](https://src.fedoraproject.org/rpms/grub2/tree/f45) |
| shim 16.1, signed by Microsoft | BSD-2-Clause | [Fedora 45's package](https://src.fedoraproject.org/rpms/shim) |
| Mesa, Xwayland and its libraries | MIT and others | [Mesa](https://gitlab.freedesktop.org/mesa/mesa), [Xwayland](https://gitlab.freedesktop.org/xorg/xserver) |
| iptsd, for Surface touch screens | GPL-2.0 | [iptsd](https://github.com/linux-surface/iptsd) at the commit in barq_pins.xml |
| Chromium and WebView | BSD-3-Clause and others; chrome://credits | [Chromium](https://chromium.googlesource.com/chromium/src) |
| microG | Apache-2.0 | [GmsCore](https://github.com/microg/GmsCore) |
| F-Droid | GPL-3.0 | [fdroidclient](https://gitlab.com/fdroid/fdroidclient) |
| BackTalk, the screen reader | Apache-2.0 | [BackTalk](https://github.com/trypsynth/backtalk) |
| eSpeak NG, its voice | GPL-3.0 | [espeak-ng](https://github.com/espeak-ng/espeak-ng) |
| FreeRDP, for Remote desktop | Apache-2.0 | [FreeRDP](https://github.com/FreeRDP/FreeRDP) at the commit in barq_pins.xml |
| Firmware for graphics, Wi-Fi, sound and processors | may be handed on as it is, each under its maker's terms | [linux-firmware](https://gitlab.com/kernel-firmware/linux-firmware), [Intel's microcode](https://github.com/intel/Intel-Linux-Processor-Microcode-Data-Files). The texts are in the system: `/product/etc/barq/licenses` |
| Digitalis, which runs apps made for ARM processors (built on Android's Berberis) | Apache-2.0 | [digitalis-prebuilts](https://github.com/DigitalisX64/digitalis-prebuilts): the release `android17-2026-11-23-5d66dd11`, whose `SOURCES.json` names the commit of every part |
| The service for fingerprint readers | Apache-2.0; the drivers in it, libfprint, LGPL-2.1-or-later, with GLib, JSON-GLib, libgusb and libusb under the same license, libffi and Pixman (MIT), PCRE2 (BSD-3-Clause) | [ours](https://github.com/ZiadAliGamal/barq_device_pc_x86_64/tree/main/fingerprint), whose `subprojects` name the source and the commit of each part; [`fingerprint.sh`](../scripts/image/fingerprint.sh) builds it again, also with a changed libfprint |
| App center (Barq Apps) | Apache-2.0 | [its folder](https://github.com/ZiadAliGamal/barq_vendor_pc_ui/tree/main/apps/BarqApps) |
| Twelve changed libraries of Wine 11.0 in the App center | LGPL-2.1-or-later | [Wine's source](https://dl.winehq.org/wine/source/11.0/wine-11.0.tar.xz) with [our changes and the way to build them](https://github.com/ZiadAliGamal/barq_vendor_pc_ui/tree/main/apps/BarqApps/mended) |
| XZ for Java, in the App center | 0BSD | [xz-java](https://github.com/tukaani-project/xz-java) |
| Jetpack Compose and Kotlin, in our apps | Apache-2.0 | [AndroidX](https://android.googlesource.com/platform/frameworks/support), [Kotlin](https://github.com/JetBrains/kotlin) |
| Four small libraries for Mac programs in the App center | Apache-2.0 | [ours](https://github.com/ZiadAliGamal/barq_vendor_pc_ui/tree/main/apps/BarqApps/mended/mac) |
| minih264, the video encoder in the test program for the speed of the systems | public domain (CC0) | [minih264](https://github.com/lieff/minih264), and [its copy](https://github.com/ZiadAliGamal/barq_vendor_pc_ui/tree/main/apps/BarqApps/speed) |
| Translations into 80 languages | Apache-2.0; those that people made for Android and ChromeOS under their licenses, Apache-2.0 and BSD-3-Clause | [the overlays](https://github.com/ZiadAliGamal/barq_vendor_pc_ui/tree/main/overlay) |
| Google Sans | SIL Open Font License | text in the system: `/product/etc/barq/licenses` |
| Material Symbols, the glyphs of the icons | Apache-2.0 | [material-design-icons](https://github.com/google/material-design-icons) |

The App center downloads more when somebody turns it on. This is not in the ISO, and comes from its makers under their terms: Google's
services and the Play Store; for apps made only for ARM processors, Google's libndk_translation and Intel's Houdini, with
[open corrections](https://github.com/mateusseiboth/android_device_pc_x86_64/tree/ad1aa7d8e1dfc31a0482a20fd5129a15371ec5a9/ndk-translation-fixes) of a few bytes; Ubuntu; for Windows programs [Wine](https://www.winehq.org), Wine Mono and Wine Gecko, Microsoft's libraries for
Visual C++ and DirectX, [DXVK](https://github.com/doitsujin/dxvk) and [vkd3d-proton](https://github.com/HansKristian-Work/vkd3d-proton) for
games, [Darling](https://github.com/darlinghq/darling) (GPL-3.0) for Mac programs, and the fonts [Selawik](https://github.com/microsoft/Selawik), [Fluent icons of Uno](https://github.com/unoplatform/uno.fonts), Ubuntu, Inter,
Carlito, Caladea and Noto. Microsoft's own fonts for the web only come when somebody asks for them on the page Fonts, in the
[packages that Microsoft made](https://corefonts.sourceforge.net) and under its license.

The texts that no person had translated were translated with models of [HPLT](https://huggingface.co/HPLT) and
[OPUS-MT](https://github.com/Helsinki-NLP/Opus-MT) (CC-BY-4.0), taught with the translations of Android and ChromeOS. The models are not in
the ISO. The programs of the App center for Windows and Mac are compiled with [Zig](https://ziglang.org), of which nothing is in the ISO
either.

If a link here is dead or something is missing, open an [issue](https://github.com/ZiadAliGamal/barq-os/issues) and we will give
you the source.

Names and trademarks belong to their owners. None of the projects above endorses Barq OS or answers for it.

## What was taken out

The base has parts that we may not hand on, or not without taking on duties for their makers. The ISO does not have them:

- Intel's Houdini and Google's libndk_translation, which run apps made only for ARM processors; Digitalis takes their place. A person can add
  them in the App center, and the computer then gets them by itself, from Google's servers and from GitHub: they are not in the ISO or in
  our repositories, and their makers' terms are between them and the person
- Google's Widevine
- Broadcom's closed `wl` driver, for some older Wi-Fi cards
