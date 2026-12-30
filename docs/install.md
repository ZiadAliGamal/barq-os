# Installing Barq OS

[العربية](install.ar.md)

## Before you start

- A 64-bit Intel or AMD computer with SSE4.2 (about every PC from 2011 on) and at least 4 GB of RAM; 8 GB is better.
- A USB stick of 4 GB or more. **Everything on it is erased.**
- **This is an alpha.** Try it from the stick first, without installing, and back up your files before you install it on a disk.

## 1. Download

Get `BarqOS-….iso` from the [releases](https://github.com/ZiadAliGamal/barq-os/releases/latest). To check it, compare its
SHA-256 with the `.sha256` file beside it: `Get-FileHash` in PowerShell, `sha256sum` on Linux, `shasum -a 256` on a Mac.

## 2. Write it to the stick

- **[Rufus](https://rufus.ie) (Windows):** pick the stick and the file, press Start, and choose **DD Image mode** when it asks.
- **[balenaEtcher](https://etcher.balena.io)** (Windows, Mac, Linux): pick the file, then the stick, then Flash.
- **[Ventoy](https://www.ventoy.net):** copy the ISO to the stick like any file. Of the three, only this one lets the menu's
  "keep data on the USB stick" entry work.

## 3. Start from the stick

Restart, open the computer's boot menu (often F12, F9, F11 or Esc while the maker's logo shows) and pick the stick.

**A blue screen (MokManager)** means that Secure Boot is on. Each computer needs this once:

1. Press Enter, then any key within 10 seconds, and choose **Enroll key from disk**.
2. Choose **BARQ_OS** and the file **ENROLL_THIS_KEY_IN_MOKMANAGER.der**.
3. Choose **Continue**, **Yes** and **Reboot**.

Or turn Secure Boot off in the firmware's settings.

Pick **Barq OS** in the menu. The first start takes a few minutes. If the screen stays black, try the safe graphics entry of
the same menu.

Started like this, everything is kept in memory and gone when the computer turns off. Nothing is written to its disk.

## 4. Install

Open **Install Barq OS** on the desktop.

- It goes into a **folder** on a partition you already have (NTFS, ext4 and others). Windows and your files stay where they are.
  It can also use free space or a whole disk.
- **A whole disk is erased completely.** Check its name and size before you confirm.
- On a Windows partition: turn off Fast Startup in Windows and shut it down fully first.
- Afterwards a menu lets you choose Barq OS or Windows when the computer starts.

If the clocks of the two systems differ: **Settings > System > Date & time > Hardware clock in local time**.

## 5. Link your phone

Install [Barq Connect](https://github.com/ZiadAliGamal/barq_connect_android/releases/latest) on an Android phone and scan the
code that **Barq Connect** shows on the computer, with both on the same network. To control the computer from the phone, turn
that on in the app's settings on the computer; it is off at first, to be safe.

## 6. Google Play, and programs for Ubuntu, Windows and Mac

Open **App center** from the start menu and press **Turn on** beside what you want. The computer downloads it, and tells you when it is
ready.

- **Google Play** (about 200 MB) needs a restart. Google has not certified this system: before you sign in for the first time, register
  the number of your computer on Google's page, which the App center opens for you.
- **ARM translator** (about 55 MB) needs a restart. Many apps and games made only for ARM processors run without it. Turn it on when one does
  not open, such as PUBG Mobile, or is an old one for 32 bits.
- **Ubuntu programs** come by themselves after the installation, with **Google Chrome**, the browser of the system: about 500 MB, once, over a
  connection that does not cost by volume. Until then Chrome's icon on the desktop is pale, and says how far that is. Twelve popular ones have a button of their own, and a search finds the others. A double click on a
  `.deb` file installs it.
- **Windows programs** (about 750 MB more): a double click on an `.exe` or `.msi` file opens it. What it installs appears in the start
  menu. **Settings > Windows programs** has the version of Windows that they see, their language, text size, drives, games, sound,
  printers and more.

- **Mac programs** (about 330 MB more) are an experiment: open a `.dmg` or `.pkg`. Many run, Google Chrome among
  them, but not all. One that closes at once tells you so.

**Settings > Startup apps** has what opens when the computer starts.

The store that is there from the start is F-Droid, with free and open apps.

## 7. Updates

An installed computer looks for a new version every few hours and tells you when there is one. To look at once: **Settings > System >
System updates > Check for updates**.

1. Press **Download**. Only what changed comes, often a tenth of the system; all of it, about 2 GB, when your version is
   older than the last four. It goes on by itself where it stopped when the connection breaks. You can minimize the window
   meanwhile; closing it stops the download until you press the button again.
2. Press **Install update**. You can go on using the computer meanwhile.
3. Press **Restart**. This one start takes longer.

Your apps, files, accounts and settings stay, and so does what you turned on in the App center. The disk needs about 4.5 GB of free space
for it.

**If the new version does not start** twice in a row, the computer goes back to the one before by itself. Barq OS' start menu keeps that one as an
entry of its own.

**From a file:** download `BarqOS-….-update.tar` from the [releases](https://github.com/ZiadAliGamal/barq-os/releases/latest) and choose it
under **System updates**. The computer only takes updates that are signed with the key it was installed with.

## Not in this version

- **Netflix and the like** do not play in their apps (no Widevine). Open their pages in the system's browser, Google Chrome of the Ubuntu part.
  When a page in a browser for Windows or Mac wants a protected film, a notification opens it there.
- NVIDIA's own driver; the open one is there.
- Some fingerprint readers, such as those of ThinkPads of 2016 to 2018, HP's EliteBook G5 and G6, and Dell's Latitude: they have no open driver. When the
  computer has one that is known, **Fingerprint** is under **Settings > Security & privacy > Device unlock**.

## When something goes wrong

Open an [issue](https://github.com/ZiadAliGamal/barq-os/issues) with the computer's model. If the system starts, export the
logs with **Diagnostics** and attach them. If a "KERNEL PANIC" screen shows, take a photo of it.
