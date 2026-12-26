<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/generated/barq_logo_horizontal_dark.png">
    <img src="assets/branding/barq_logo_horizontal.png" alt="Barq OS" width="420">
  </picture>
</p>

# Barq OS (برق)

Android 17 as a desktop system for Intel and AMD PCs, with an interface that works the same in Arabic and English.

<div dir="rtl">

**برق** نظام أندرويد 17 كامل لأجهزة الكمبيوتر (Intel وAMD)، بواجهة سطح مكتب تعمل بالعربية والإنجليزية بالجودة نفسها. كل ما في
هذا المستودع مفتوح المصدر.

</div>

## Download

**[Download the ISO](https://github.com/ZiadAliGamal/barq-os/releases/latest)** and follow the
[installation guide](docs/install.md). Try it from a USB stick first: that writes nothing to the computer's disk.

<div dir="rtl">

**[حمّل ملف الـ ISO](https://github.com/ZiadAliGamal/barq-os/releases/latest)** واتبع [دليل التثبيت بالعربي](docs/install.ar.md).
جرّبه من فلاشة الأول؛ كده مش هيتكتب أي حاجة على هارد الجهاز.

</div>

The phone app is in the releases of [Barq Connect](https://github.com/ZiadAliGamal/barq_connect_android/releases/latest).

**Status: 1.0-alpha.** It starts and works in a virtual computer. Nobody has tried it on a real one yet:
[what was tested](#what-was-tested), [what is missing](#limits-of-this-version).

## How it fits together

```mermaid
flowchart TB
    subgraph PC["Barq OS on the PC, all x86_64"]
        UI["Look and Arabic: overlays, wallpapers, icons<br/>barq_vendor_pc_ui"]
        PR["Product and patches<br/>barq_device_pc_x86_64"]
        AP["Desktop and apps<br/>taskbar, Settings, Files, installer, updates, terminal"]
        FW["Android 17 framework, made for desktop use"]
        HW["Mesa, drm_hwcomposer, audio, Wi-Fi, power HALs"]
        KE["Linux 7.2, Android options"]
        UI --> AP
        PR --> AP
        AP --> FW --> HW --> KE
    end
    PH["Barq Connect on the phone<br/>barq_connect_android"] <-->|"local network, encrypted"| AP
    UP["Update list<br/>barq_updates"] -->|"signed packages"| AP
```

| Folder | Its own repository | What it is |
|---|---|---|
| `barq_manifest/` | no | What `repo` fetches: our projects, and the exact commits of the base they were made for |
| `docs/` | no | Installation guide in Arabic and English, privacy, licenses |
| `scripts/image/` | no | Makes the ISO out of the base's finished release, in about an hour |
| `scripts/` | no | The build from source for a large VM, logo export, names in all languages, Arabic audit |
| `assets/branding/` | no | The two logos everything else is drawn from |
| `barq_device_pc_x86_64/` | yes | The product, patches, GRUB theme, ARM bridge choice |
| `barq_vendor_pc_ui/` | yes | Colors, icons, wallpapers, names and Arabic of the whole system as overlays; boot animation |
| `barq_connect_android/` | yes | Phone app: touchpad, keyboard, files, clipboard, media for the PC. Gradle app |
| `barq_updates/` | yes | The list that System updates reads on every Barq OS computer |

Barq OS is put together from free software by many people. [Licenses and sources](docs/licenses.md) names every part and where it
comes from.

## What Barq OS adds

- **Its own look**: blue and cyan everywhere, icons, wallpapers, boot animation, start menu of the computer, crash screen.
- **Arabic and English as equals**: every app translated, the layout turns with the language while the system runs, and Meta+Space or
  left Alt+Shift switch between the two.
- **Barq Connect**: the phone as touchpad and keyboard of the PC, files and text both ways, all inside the local network.
- **The App center**: Google Play, Ubuntu, Windows and Mac programs, one press each. The computer downloads what they need from its
  makers when you turn them on, and what you install appears in the start menu like everything else:
  - Google Play with Google's own services. It stays when the system is updated.
  - Ubuntu 26.04 with its packages and `.deb` files.
  - `.exe` and `.msi` files open with a double click. Windows programs have the colors and shapes of Barq OS, light and dark with the
    system, and **Settings > Windows programs** has everything one can set for them.
  - Mac programs, as an experiment: `.dmg`, `.pkg` and `.zip` files. A limited number of them runs so far.
- **Startup apps**, a page of Settings: any app, for Android, Ubuntu, Windows or Mac, opens when the computer starts, in a window or in the
  background. Below them are the apps that start by themselves, each with a switch.
- **ARM apps**: apps that were only made for phones with 64-bit ARM processors run too, through an open translator in the system.
- **Its own updates**, signed with its own key.
- **Nothing about you leaves the computer.** The code that counted and sent statistics is taken out of the system, not only switched off:
  [privacy](docs/privacy.md).
- **Ready from the first second**: the first setup, Files, the installer, the task manager and the text editor are compiled completely,
  where Android compiles while one waits.
- **Fixes**, among them:
  - Wallpaper colors, and the desktop itself, stay after a restart instead of going back to the defaults.
  - Files no longer stops at sign-in when a network folder connects by itself.
  - Files can be copied to partitions and memory cards that were formatted on Linux.
  - The Bluetooth page finds headphones and keyboards on older Intel chips.
  - The buttons of a light window stay visible in the dark theme.
  - An app does not lose the network for good because the system looked at it in the middle of an update.
  - A tap on a downloaded app in Downloads opens the installer.
  - GTK 4 programs of the Linux part show their window.
  - Linux and Windows programs show their windows in a virtual machine too, with their own icon in the taskbar and a title bar in the
    system's colors.
  - Older Broadcom Wi-Fi cards work without Broadcom's closed driver.

## Hardware

What the parts below are known to do on real PCs, from reports of other systems that use them.

| Part | Works | Limits |
|---|---|---|
| Processor | 64-bit Intel and AMD with SSE4.2 and POPCNT | No Core 2 Duo and older |
| Intel graphics | OpenGL from Sandy Bridge on, Vulkan on newer generations, hardware video | Few reports for the oldest ones |
| AMD graphics | OpenGL, and Vulkan through RADV on GCN and newer | Pre-GCN cards have OpenGL only |
| NVIDIA graphics | Open drivers: OpenGL, and Vulkan from GTX 16 and RTX 20 on | No NVIDIA driver, no CUDA |
| Virtual machines | QEMU/KVM with virtio-gpu and OpenGL. VMware and VirtualBox with 3D acceleration on | Slow without 3D acceleration |
| Firmware | UEFI with Secure Boot (one key to confirm on the first start), and BIOS | |
| Wi-Fi, Bluetooth | Chips that Linux 7.2 and linux-firmware know: Intel, Realtek, MediaTek, Qualcomm, Broadcom | Broadcom's BCM4352, BCM4360 and BCM43142 (Macs mostly) have no open driver |
| Sound, cameras | HDA, SOF and USB sound. USB, IPU3 and IPU6 cameras | Differs between laptops |
| Suspend | Most laptops | Some wake up only in part |
| Fingerprint readers | | Not supported |

## Build the ISO

There are two ways. Both sign the boot loader, the kernel and every update with your own key, which they make on the first run.
**Back that key up:** computers installed with one key take no update signed with another.

**Out of the base's finished release**, as the ISO in the releases is made. On Ubuntu 24.04 with 8 GB of RAM and 30 GB of disk:

```sh
sudo -E scripts/image/build.sh
```

It downloads the release, takes out what may not be handed on (see [below](#what-stays-out)), puts in our overlays, wallpapers,
icons and fixes, signs and compiles what changed with the system's own compiler, and packs it all into a new ISO. Before that it
looks through the whole system, and stops when any screen, address or file still leads to the base's makers.

**From source**, on an Ubuntu 24.04 VM with 64 GB of RAM and a 500 GB NVMe disk. Nobody has run this to the end yet:

```sh
scripts/build_barq_iso_vm.sh
```

The result is `~/barq/dist/BarqOS-1.0-x86_64.iso` and the update package for computers that already run Barq OS. The script
sets up compressed swap, builds inside a Fedora container, and can repeat single stages (`scripts/build_barq_iso_vm.sh
--help`). When the other projects lie beside the script it builds those copies, otherwise the ones on GitHub.

[Publishing a release](docs/release.md) takes one press of a button on GitHub.

## Arabic and English

- Every app of the system is in Arabic: about 3,900 texts, as overlays in `barq_vendor_pc_ui/overlay`, one for each app.
- The layout follows the language, both ways, while the system runs.
- `scripts/audit_i18n.py <project>...` finds texts without Arabic, placeholders that would crash, layouts that say left where
  start would follow the language, and arrows that do not turn around. `--strict` makes it a CI check.

## What was tested

In a virtual computer only (QEMU with UEFI and an emulated processor), on the image that the release is made like. Nothing was tried on a
real computer yet.

| What | Result |
|---|---|
| Start from the medium, installation on an empty disk, first setup in Arabic, restarts | Works |
| Start menu with UEFI, with Secure Boot and with BIOS | Works; the signed chain passes its checks |
| Arabic and English, switched while the system runs | The layout turns with them |
| Barq Connect between the phone app and the PC | Pairing, touchpad, keyboard, files and text work |
| Google Play from the App center or the first setup | Installs and opens up to Google's sign-in, and can be removed again. The sign-in itself was not tried |
| Apps made only for 64-bit ARM | A queens game, TIC-80 and a Quran app run |
| Ubuntu programs | Geany, with Arabic from right to left |
| Windows programs | Notepad++, WinRAR in Arabic and OpenTTD: their own installers, then the programs, from Files and the start menu. Outside Barq OS, in the same Ubuntu, also 7-Zip, KeePass, VLC, Firefox and Telegram |
| Mac programs | Transmission from its `.dmg`, and TextEdit. Outside Barq OS, in the same Ubuntu, also VLC. MacDown did not open |
| Startup apps | A Ubuntu and a Windows program open after a restart, in a window and in the background |

## Limits of this version

- **Very old apps, made only for 32-bit ARM processors, do not run.** Apps for 64-bit ARM do, slower than those with an x86 version.
- Google Play is not on the ISO; the App center gets it from Google. Google has not certified this system, so one registers the
  computer's number on Google's page before the first sign-in. The App center leads there. Some banking apps may still refuse.
- No Widevine, so no Netflix in its app.
- Most larger Mac programs do not run yet, nor do those that need Apple's services. The layer for them is not macOS and has nothing of
  Apple's closed software. macOS itself is not offered: its license allows it on Apple's own computers only.
- Windows programs that bring drivers do not run, and neither do most programs that look for cheating in games and some large ones, such as
  current versions of Microsoft Office and Adobe's.
- Wi-Fi cards that only Broadcom's closed driver runs (see the table above) stay off: use a cable, a USB adapter or a phone's
  USB tethering.
- The system's apps are signed with Android's public test keys. Do not use this alpha for anything secret.
- SELinux runs permissive.

## What stays out

No Google apps, no closed ARM translators, no Widevine, no closed drivers, no firmware dumps, and no images in Git. The ISO has
only what may be handed on: [licenses and sources](docs/licenses.md).

An ISO that you build from source with `BARQ_ARM_BRIDGE=local` holds closed files and must not be shared.

Android is a trademark of Google LLC. Barq OS is an independent project.

## License

Apache-2.0, except `barq_connect_android` (GPL-3.0-or-later) and the patches, which follow the license of the project they
change. The logos are Barq OS' own.
