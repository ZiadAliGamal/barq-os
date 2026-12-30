<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/logo-dark.png">
    <img src="docs/pictures/logo-light.png" alt="Barq OS" width="300">
  </picture>
</p>

<h3 align="center">One desktop for Android, Windows, Ubuntu and Mac programs</h3>

<p align="center">
  <a href="https://github.com/ZiadAliGamal/barq-os/releases/latest"><b>Download</b></a> ·
  <a href="docs/install.md">Install</a> ·
  <a href="#what-it-does">What it does</a> ·
  <a href="#limits-of-this-version">Limits</a> ·
  <a href="README.ar.md"><b>العربية</b></a>
</p>

![The desktop of Barq OS](docs/pictures/desktop-en.jpg)

**Barq OS (برق) turns an Intel or AMD computer into a full Android 17 desktop**: windows, a taskbar, a start menu, files, printers and
settings, as on any desktop system. What you install for other systems opens beside your Android apps, in the same kind of window, and is
in the same start menu.

> **Status: 1.0-alpha.** It works in a virtual computer, and on the first real one that it was tried on. Try it from a USB stick first: that writes
> nothing to your disk.

## What it does

### Programs from every side

- **Android apps** run as they are, also those made only for phones with 64-bit ARM processors. For large games, such as PUBG Mobile, and for
  old 32-bit apps, the App center adds a second **ARM translator**.
- **Google Play**, with Google's own services, is one press away and stays when the system is updated.
- **Windows programs**: a double click on an `.exe` or `.msi` installs it, and it has the colors and shapes of the system, light and dark.
  **Settings > Windows programs** has their version of Windows, language, text size, drives, sound, games and more.
- **The browser** is Google Chrome for Linux, which the computer gets from Google by itself after the installation. It plays protected films;
  when a browser for Windows or Mac is asked for one, a notification opens the page here.
- **Ubuntu programs**: from Ubuntu's own store, as `.deb` files, and as AppImages.
- **One Files app for all of them**: the files of Windows, Ubuntu and Mac each have a place in its side bar, beside Android's.
- **Mac programs**, as an experiment: `.dmg`, `.pkg` and `.zip` files. Many run, Google Chrome, video editors and games among them, but not all.

The **App center** turns each of them on with one press. The computer gets what it needs from its makers, and one bar says how much of that
is really done.

### 80 languages, from both sides

- Everything is translated, down to the last button. Arabic is written by hand.
- With Arabic and other languages from right to left the whole system turns around while it runs: windows, menus, the taskbar and the icons
  of the desktop. With English it turns back.
- Languages with numerals of their own ask which ones you want: 123 or ١٢٣. The choice reaches every number on the screen, also in apps
  that only know the other kind, and you can change it at any time.
- Meta+Space or left Alt+Shift switch the keyboard, in programs of all systems.

<p>
  <img src="docs/pictures/start-menu-ar.jpg" alt="The start menu in Arabic" width="49%">
  <img src="docs/pictures/app-center-en.jpg" alt="The App center" width="49%">
</p>

### One look for all of them

Turn on the dark theme, or choose another color, and the programs of the other systems follow. Windows and Ubuntu programs change while
they are open; Mac programs change when you open them the next time, as far as each of them knows a dark look.

![Windows programs before and after the dark theme](docs/pictures/windows-dark.jpg)

### Speed that you can see

**Speed of the systems**, a page of Settings, runs the same test program as an Android, ARM, Ubuntu, Windows and Mac program on your own
computer. It shows how fast each is beside the others, and what works in them: sound, files, OpenGL, Vulkan and DirectX.

![Speed of the systems](docs/pictures/speed-en.jpg)

### Made for daily use

- **Fonts of each system**: Windows, Ubuntu and Mac programs find the fonts they expect. You can add Microsoft's own, those of a Windows on
  the same computer, or yours, for all of them at once.
- **Startup apps**: choose what opens with the computer, in a window or in the background. Windows programs that want to start by themselves
  are there too, each with a switch.
- **Barq Connect**: your phone is the computer's touchpad, keyboard and remote control, and sends files and text both ways, inside your
  own network. It speaks the same languages, and offers to change to the computer's.
- **Updates with one press**: the computer tells you when a new version is there, and your apps and files stay. If the new version does not
  start, the one before comes back by itself. [How](docs/install.md#7-updates).
- **Nothing about you leaves the computer.** The code that sent statistics is taken out, not only switched off: [privacy](docs/privacy.md).

## Large programs in numbers

The same work with the same program, in its version for each system. It was measured in the part of Barq OS that runs these programs, on
two cores of a server without a graphics card:

| What | Ubuntu | Windows | Mac |
|---|---|---|---|
| Video editor: exporting 18 seconds of 1080p with effects | 44 s | 51 s | 43 s |
| 3D program: exporting 8 seconds of 1080p from its video editor | 35 s | 35 s | 30 s |
| 3D program: one picture with glass and light | 18 s | 17 s | 16 s |
| Racing game in 3D: pictures per second | 91 | 91, with DirectX 98 | 92 |

Less time is better, more pictures are better. The 3D program for Mac did its work without its window, which does not open yet. [Which programs
these were, and what else was tried](docs/tests.md).

## Get it

1. **[Download the ISO](https://github.com/ZiadAliGamal/barq-os/releases/latest)** and write it to a USB stick of 4 GB or more.
2. Start the computer from the stick and try it. Everything stays in memory.
3. **Install Barq OS** on the desktop puts it into a folder beside your Windows, into free space, or on a whole disk.

The [installation guide](docs/install.md) has every step, Secure Boot included. The phone app is in the
[releases of Barq Connect](https://github.com/ZiadAliGamal/barq_connect_android/releases/latest).

## Will it run on my computer?

What the drivers inside can do. It has been tried on few real computers so far, so please
[tell us](https://github.com/ZiadAliGamal/barq-os/issues) how yours does.

| Part | Works | Limits |
|---|---|---|
| Processor | 64-bit Intel and AMD, about every PC from 2011 on | No Core 2 Duo and older |
| Memory | 4 GB, better 8 GB | |
| Intel graphics | OpenGL from the second Core generation on, Vulkan on newer ones, hardware video | |
| AMD graphics | OpenGL, and Vulkan on GCN and newer | Older cards have OpenGL only |
| NVIDIA graphics | OpenGL, and Vulkan from GTX 16 and RTX 20 on | Open drivers only, no CUDA |
| Start | UEFI with Secure Boot (one key to confirm once), and BIOS | |
| Wi-Fi, Bluetooth | Most chips of Intel, Realtek, MediaTek, Qualcomm and Broadcom | Broadcom's BCM4352, BCM4360 and BCM43142 have no open driver |
| Sound, cameras | Built-in and USB | Differs between laptops |
| Sleep | Most laptops | Some wake up only in part |
| Fingerprint readers | About 260 on USB, most of Goodix, Synaptics, ELAN, FocalTech, EgisTec, FPC and Realtek: set up under Settings > Security & privacy > Device unlock | New in this version, and not tried on a real one yet. Not those of ThinkPads of 2016 to 2018, HP's EliteBook G5 and G6, and Dell's Latitude, which have no open driver |
| Virtual machines | With 3D acceleration | Slow without it |

## Limits of this version

- **It is an alpha.** Its apps are signed with public test keys and SELinux only warns: do not use it for anything secret.
- Apps made only for ARM processors run slower than others. A game may also refuse a computer because of its guard against cheating.
- Google has not certified this system: before the first sign-in one registers the computer's number on Google's page, which the App center
  opens. Some banking apps may still refuse.
- Netflix and the like do not play in their apps; their pages are for the browser.
- Windows programs that bring drivers do not run, nor do most that look for cheating in games, and current versions of some large ones.
- Mac programs that only draw with Metal, or that need Apple's services, do not run yet.
- The translations other than Arabic are partly made by a machine, and in Asturian, Friulian, Scottish Gaelic and Welsh much of Android itself
  is still in English, in Central Kurdish much of what Barq OS adds. If something is wrong in your language, [correct it](https://github.com/ZiadAliGamal/barq_vendor_pc_ui#translations).

## For developers

| Repository | What it is |
|---|---|
| [barq-os](https://github.com/ZiadAliGamal/barq-os) | This one: the build, the documentation, the releases |
| [barq_device_pc_x86_64](https://github.com/ZiadAliGamal/barq_device_pc_x86_64) | The system for PCs and its start menu |
| [barq_vendor_pc_ui](https://github.com/ZiadAliGamal/barq_vendor_pc_ui) | Look, languages, wallpapers, and the App center |
| [barq_connect_android](https://github.com/ZiadAliGamal/barq_connect_android) | The phone app |
| [barq_updates](https://github.com/ZiadAliGamal/barq_updates) | The list of updates for the first versions; later ones read it in the releases here |

- [Build the ISO yourself](docs/build.md): one command, about an hour.
- [Publish a release](docs/release.md): one button on GitHub.

## License

Apache-2.0; Barq Connect is GPL-3.0-or-later. The logos are Barq OS' own. [The licenses of everything in the system](docs/licenses.md).

Android is a trademark of Google LLC. Barq OS is an independent project.
