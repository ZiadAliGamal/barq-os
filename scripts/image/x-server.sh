#!/bin/sh
# Starts the X server of Linux apps with the drivers that came with it; the apps keep those of their distribution.
# The 3D card of a virtual machine cannot share its pictures with the desktop, and no window of an X11 or Windows program would show:
# there the server draws in ordinary memory. packages/apps/PcWayland 0003.
ROOT=/run/pc-x11
export LIBGL_DRIVERS_PATH=$ROOT/lib/dri GBM_BACKENDS_PATH=$ROOT/lib/gbm __EGL_VENDOR_LIBRARY_DIRS=$ROOT/share/glvnd/egl_vendor.d
for card in /sys/class/drm/renderD*/device/driver; do break; done
case $(readlink "$card") in
*/virtio-pci | */virtio_gpu | */vmwgfx) set -- "$@" -shm ;;
esac
exec "$ROOT/bin/Xwayland.bin" "$@"
