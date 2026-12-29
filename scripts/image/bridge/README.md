# The bridge for X11 programs

Programs for Windows, and Linux programs that know no Wayland, draw for an X server. [xwayland-satellite](https://github.com/Supreeeme/xwayland-satellite)
(MPL-2.0) brings each of their windows to the desktop as a window of its own. The desktop sees nothing else of them, so what the bridge
does not pass on does not exist. `build.sh` builds version 0.8.3 with `satellite.patch`:

| What did not work | Now |
| --- | --- |
| The maximize button of a window with its own title bar: the program drew itself larger than its window, which stayed as it was. The minimize button did nothing | Both reach the desktop, and the program hears that its window is maximized, minimized or back (`_NET_WM_STATE`, `WM_STATE`, `WM_CHANGE_STATE`) |
| Programs took the whole screen for free: maximized windows and menus went under the taskbar | They know the part without the taskbar before they have a window (`_NET_WORKAREA`) |
| A window that was maximized when its program was closed came up small and changed its shape three times | It comes up maximized |
| A menu that reaches over the edge of its window was cut there | It gets a window of its own, named `org.barqos.popup/X,Y/CLASS`, which the desktop shows as a menu (`hooks/PcWayland`, `Overlays`) |
| A menu could be put on the window of another program, the one under the mouse | It belongs to the window that its program names |
| A question that lay behind its window was not found, and the window did not react | Whoever asks for the window, or closes it, gets the question. Windows programs do the same themselves (`mended/windows.patch`) |
| "Not responding" was said of every program that kept its window after a close | The program is asked whether it takes its messages (`_NET_WM_PING`); its answer is told with the name `org.barqos.answers/CLASS`, which the window has for a moment |

The two names are only used on the desktop of Barq OS, which the bridge knows by the protocol for its tray (`pc_tray_manager_v1`).

`build.sh` runs the tests of xwayland-satellite before it builds. The same patch is in
`barq_device_pc_x86_64/patches/packages/apps/PcWayland` for a build from source.
