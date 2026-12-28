# Building the ISO

There are two ways. Both sign the boot loader, the kernel and every update with your own key, which they make on the first run.
**Back that key up:** computers installed with one key take no update signed with another.

## The quick way

On Ubuntu 24.04 with 8 GB of RAM and 35 GB of disk, in about an hour:

```sh
sudo -E scripts/image/build.sh
```

It downloads the parts of the system that Barq OS does not change, puts in our overlays, wallpapers, icons, languages, programs and fixes,
signs and compiles what changed with the system's own compiler, and packs it all into a new ISO. Before that it looks through the whole
system, and stops when a screen, an address or a file does not belong there. This is how the ISO in the releases is made.

Beside the ISO in `work/dist` lie the update for computers that already run Barq OS (`BarqOS-….-update.tar`) and the list that tells them about it.

`scripts/image/build.sh --help` lists its stages, which can be repeated one by one.

## From source

On an Ubuntu 24.04 VM with 64 GB of RAM and a 500 GB NVMe disk. Nobody has run this to the end yet:

```sh
scripts/build_barq_iso_vm.sh
```

The result is `~/barq/dist/BarqOS-1.0-x86_64.iso`, the update for computers that already run Barq OS, and its list. The script sets up
compressed swap, builds inside a container, and can repeat single stages (`--help`). When the other repositories lie beside the script it
builds those copies, otherwise the ones on GitHub.

An ISO that you build with `BARQ_ARM_BRIDGE=local` holds closed files and must not be shared.

## Languages

`scripts/audit_i18n.py <project>...` finds texts without Arabic, placeholders that would crash in any language, layouts that say left where
start would follow the language, and arrows that do not turn around. `--strict` makes it a check for CI.

## What stays out

No Google apps, no closed ARM translators, no Widevine, no closed drivers, no firmware dumps, and no images in Git. The ISO has only what may
be handed on: [licenses](licenses.md).
