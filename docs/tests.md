# What was tested

In a virtual computer (UEFI and an emulated processor), on the image that the release is made like. A first person has the system on a real
computer; what was wrong there is mended in this version.

| What | Result |
|---|---|
| Start from the medium, installation on an empty disk, first setup in Arabic, restarts | Works |
| Start menu with UEFI, with Secure Boot and with BIOS | Works; the signed chain passes its checks |
| A computer without 3D graphics | The desktop works, slowly |
| Languages, switched while the system runs | The whole layout turns with Arabic, the icons of the desktop too, and back with English and Turkish. Icons can be dragged from both sides |
| Number style | Asked when Arabic was chosen. Every number on the screen followed, the clock, the lists and the calendar's icon too, both ways |
| Dark theme | An Ubuntu program changed while it was open. Windows programs did so in the same Ubuntu outside of the system, with another color too; the Mac version of qBittorrent opened dark, TextEdit only in part |
| Barq Connect between the phone app and the PC | Pairing, touchpad, keyboard, files and text work. The app begins in English and asks about the computer's language |
| Video | Not confirmed. With OpenGL, the graphics card of this virtual computer (QEMU's virtio) cannot show video pictures, and the screen turns black. Without it, Gallery opened the file and its length, but the computer was too slow for a picture |
| Google Play from the App center or the first setup | Installs and opens up to Google's sign-in, and can be removed again. The sign-in itself was not tried |
| A large game for Android | SuperTuxKart opens up to its menu; no race was driven |
| PUBG MOBILE 4.7.0, made only for ARM | With the **ARM translator** of the App center it opens, plays its films and gets to "Checking for updates". This computer's way to the internet is restricted, and the game needs its servers, so nothing is known about what comes after that, its cheat protection included. Without the translator it stays at "Starting PUBG MOBILE..." |
| Speed of the systems | Measures Android and ARM in the system. Its programs for Ubuntu, Windows and Mac ran in the same Ubuntu outside of it |
| ARM translator | Installs from the App center in one go, runs small programs for 64-bit and 32-bit ARM, and can be removed again |
| Apps made only for 64-bit ARM | A queens game, TIC-80 and a Quran app run |
| Ubuntu programs | Geany, with Arabic from right to left |
| Windows programs | Notepad++, WinRAR in Arabic and OpenTTD: their own installers, then the programs, from Files and the start menu |
| Mac programs | Transmission from its `.dmg`, and TextEdit |
| Notifications in Arabic, with one bar and with two | New ones come from the left, the panels open on the side of their button, and the chip of what is playing has its own place |
| Fingerprints, with a reader that a program plays | Set up under Settings, unlocking, a wrong finger, five wrong ones, deleting, and a reader that is pulled out. No real reader was tried |
| The start of the ISO | GitHub starts every new ISO in a virtual computer, with UEFI and with BIOS, before it is published. The desktop has to come to rest there and stay up, and the start menu and the settings have to open |
| Startup apps | A Ubuntu and a Windows program open after a restart, in a window and in the background |

## More programs

These ran outside Barq OS, in the same Ubuntu with the same parts that run them in it:

- **Ubuntu**: Shotcut, Blender and SuperTuxKart, and Shotcut as an AppImage.
- **Windows**: Google Chrome from its own installer, 7-Zip, KeePass, VLC, Firefox, Telegram, Shotcut, Blender, OBS Studio and SuperTuxKart.
- **Mac**: Google Chrome from its `.dmg`, MacDown, VLC, Shotcut, qBittorrent, OpenTTD (without its letters) and SuperTuxKart. Blender renders and exports, but its window does not
  open. Firefox starts without its window.

## Numbers

Each program in its own version for the system, one after the other on two cores of a server without a graphics card. Less time is better,
more pictures are better.

| What | Ubuntu | Windows | Mac |
|---|---|---|---|
| Shotcut 26.11: exporting 18 seconds of 1080p with effects | 44 s | 51 s | 43 s |
| Blender 4.5: exporting 8 seconds of 1080p from its video editor | 35 s | 35 s | 30 s |
| Blender 4.5: one picture with glass and light, on the processor | 18 s | 17 s | 16 s |
| SuperTuxKart 1.5: a race of four, pictures per second | 91 | 91; with DirectX 9: 98 | 92 |
