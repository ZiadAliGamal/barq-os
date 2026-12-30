#!/usr/bin/env python3
"""Make Barq OS' system image out of the base's finished one: nothing of Android is compiled again.

  sudo scripts/image/remaster.py SYSTEM.img OUT.img --work DIR --tree TREE --apps DIR --arm DIR
                                 --programs DIR --licenses DIR --keys DIR --certificate FILE.der
                                 [--packages DIR] [--stamp YYYYMMDDHHMM] [--keep]

SYSTEM.img is the image of the base's release, ext4 or EROFS. It is mounted with a layer on top, changed, and packed again:

  * the fixes that were made since the release go in: packages with files compiled for it, newer start scripts, and programs
    built from the newest sources;
  * what may not be handed on is taken out: Intel's Houdini, Google's libndk_translation and Widevine; so is Broadcom's closed
    wl driver, whose license makes who hands it on answer for it;
  * Digitalis goes in, an open translator, so that apps made only for 64-bit ARM run;
  * firmware that this kernel never asks for goes too, and system modules are stored unpacked, so nothing has to be unpacked
    into the computer's memory or disk on the first start;
  * Barq OS' overlays go in (looks, icons, Arabic, names), its wallpapers, start screen, Arabic font and first-start settings;
  * the fixes that need code are made in the compiled apps (dexpatch.py; the same changes are source patches in
    barq_device_pc_x86_64/patches), which are signed again and compiled with the image's own dex2oat;
  * the link with the phone becomes the computer's side of Barq Connect, with the remote control.

The image is signed with AOSP's public test keys, so the changed apps are signed with them too. build.sh fetches them into
scripts/image/keys. Needs root, Linux on x86_64, erofs-utils 1.8 or newer with
zstd (MKFS_EROFS picks another mkfs.erofs), a JDK and ANDROID_HOME with build-tools 36 or newer.
"""
import argparse
import gzip
import hashlib
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apexpatch  # noqa: E402
import digits  # noqa: E402
import leftovers  # noqa: E402
import overlays  # noqa: E402
from axml import Document  # noqa: E402
from dexpatch import Dex, PatchError  # noqa: E402
from kernel_names import Signer  # noqa: E402
from smalipatch import Smali, additions  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PROFILES = Path(__file__).resolve().parent / 'profiles'
UI = ROOT / 'barq_vendor_pc_ui'
SERVICES, SERVER_CODE = 'system/framework/services.jar', Path('system/framework/oat/x86_64')
SYSTEM_FILE = 'u:object_r:system_file:s0'
LABEL = 'security.selinux'

# ---- what goes out ---------------------------------------------------------------------------------------

NOT_OURS_TO_SHARE = (
    # Intel Houdini (32-bit ARM) and Google's libndk_translation (64-bit ARM), with what starts them. arm_apps() brings an open one, and
    # the App center fetches these for whoever wants them.
    'system/bin/houdini', 'system/bin/ndk_translation_*', 'system/etc/init/berberis_arm_or_arm64.rc', 'system/etc/berberis',
    'system/etc/binfmt_misc', 'system/system_ext/etc/init/pc-arm-cpuinfo.rc', 'system/system_ext/bin/pc-arm-cpuinfo.sh',
    'system/lib/libberberis_exec_region.so', 'system/lib/libhoudini.so',
    'system/lib/libndk_translation.so', 'system/lib64/libberberis_exec_region.so', 'system/lib64/libndk_translation.so',
    'system/lib64/libproxy_arm64_to_x86_64_*.so', 'system/lib/arm', 'system/lib64/arm64', 'system/bin/arm64', 'system/etc/ld.config.arm*.txt',
    # Google's DRM.
    'system/vendor/apex/com.google.android.widevine.apex',
)
# The browser: ours (barq_vendor_pc_ui/apps/BarqBrowser) opens Google Chrome of the Ubuntu part. The pages inside of apps have their own.
OTHER_BROWSER = 'system/product/app/PcChromium'
BROWSER = 'system/product/app/BarqBrowser/BarqBrowser.apk'
LEFT_OUT_MODULES = {
    'wl',           # Broadcom's closed driver for some older Wi-Fi cards (Macs mostly): its license binds whoever hands it on
    'kheaders',     # the kernel's headers, for people who write programs for this kernel on it
}
# The kernel's tests of itself, 178 modules. Nobody runs them on a computer that is in use.
TESTS = re.compile(r'(?:^|[-_])(?:kunit|tests?)(?:[-_.]|$)|^raid6test$|^snd-pcmtest$|^ring_buffer_benchmark$')
# Nothing with these names may be left.
FORBIDDEN = re.compile(r'houdini|ndk_translation|libproxy_arm64|widevine|playready', re.I)

# Firmware of chips that no PC has (routers, phones' and servers' own networks), and the processor microcode that the
# start already loads from initrd.img.
NOT_FOR_PCS = (
    'mediatek/mt7996', 'ath10k/WCN3990', 'ath10k/QCA4019', 'ath11k/WCN6750', 'ath11k/IPQ*', 'ath12k/IPQ*', 'dpaa2', 'intel-ucode',
)

LICENSES = 'system/product/etc/barq/licenses'

ARM_PROPERTIES = 'system/etc/barq/arm.prop'
PROPERTIES = {
    # Settings > About > Legal > Barq OS
    'ro.lineagelegal.url': 'https://github.com/ZiadAliGamal/barq-os/blob/main/docs/licenses.md',
    # The translator for apps made only for 64-bit ARM; there is none for 32-bit ones.
    'ro.dalvik.vm.native.bridge': 'libberberis_arm64.so',
    'ro.dalvik.vm.isa.arm64': 'x86_64',
    'ro.enable.native.bridge.exec': '1',
    'ro.enable.native.bridge.exec64': None,
    'ro.dalvik.vm.isa.arm': None,
    'ro.berberis.version': None,
    # Play Protect certification: release-keys instead of the base's test-keys, so that Google Play Services does not mark the
    # device as uncertified on its own. The user still needs to register once (the first-start helper shows how).
    'ro.build.tags': 'release-keys',
}

# A certified device's build properties for the Google Play Services check-in. microG sends what it reads from the system
# properties to Google's servers, which compare them against known certified builds. The computer's own fingerprint stays
# in ro.system.build.fingerprint for updates and in ro.barq.build.fingerprint for the About screen.
#
# microG's CheckinClient sends Build.FINGERPRINT, Build.BRAND, Build.MODEL, Build.DEVICE, Build.PRODUCT and others.
# If the fingerprint says "komodo" but the model says "pc_x86_64", Google rejects the device: all fields must match.
# A Pixel 9 Pro XL (komodo), Android 17, August 2026 build. Update it here if Google bans the fingerprint.
GMS_CERTIFIED_FINGERPRINT = 'google/komodo/komodo:17/CP2A.260805.005/15828068:user/release-keys'

# Properties file imported into system/build.prop: holds the certified device's properties that microG reads at check-in.
GMS_CERTIFICATION = 'system/etc/barq/gms_certification.prop'
GMS_CERTIFIED_PROPS = {
    # Build identity — must match a real certified Pixel build.
    'ro.build.fingerprint': GMS_CERTIFIED_FINGERPRINT,
    'ro.build.description': 'komodo-user 17 CP2A.260805.005 15828068 release-keys',
    'ro.build.display.id': 'CP2A.260805.005',
    'ro.build.id': 'CP2A.260805.005',
    'ro.build.type': 'user',
    'ro.build.version.incremental': '15828068',
    'ro.build.version.security_patch': '2026-08-05',
    # Device identity — microG sends these in the check-in request; Google rejects mismatches.
    'ro.product.brand': 'google',
    'ro.product.device': 'komodo',
    'ro.product.manufacturer': 'Google',
    'ro.product.model': 'Pixel 9 Pro XL',
    'ro.product.name': 'komodo',
}

# ---- what is newer than the release -----------------------------------------------------------------------

# Start scripts and settings of the device's sources, with our changes.
VENDOR_FILES = {
    'fstab.pc': 'system/vendor/etc/fstab.pc', 'init.pc.rc': 'system/vendor/etc/init/hw/init.pc.rc', 'ueventd.rc': 'system/vendor/etc/ueventd.rc',
    **{name: f'system/vendor/bin/{name}' for name in ('pc-b43-firmware.sh', 'pc-ish-firmware.sh', 'pc-drivers.sh')},
}
# Programs built from the patched sources.
PROGRAMS = {
    'pc-installd': 'system/system_ext/bin/pc-installd', 'pc-prepare': 'system/system_ext/bin/pc-prepare',
    'pc-disksd': 'system/system_ext/bin/pc-disksd', 'pc-containerd': 'system/system_ext/bin/pc-containerd',
    # The test program behind "Speed of the systems" (apps/BarqApps/speed), for this processor and for ARM.
    'barq-speed': 'system/system_ext/bin/barq-speed', 'barq-speed-arm64': 'system/system_ext/bin/barq-speed-arm64',
}
VENDOR_FILE = 'u:object_r:vendor_file:s0'
VENDOR_CONFIG = 'u:object_r:vendor_configs_file:s0'
# The service for fingerprint readers (barq_device_pc_x86_64/fingerprint), which the release does not have, and what tells the system of it.
FINGERPRINT = {
    'fingerprint-barq.rc': 'system/vendor/etc/init/fingerprint-barq.rc',
    'fingerprint-barq.xml': 'system/vendor/etc/vintf/manifest/fingerprint-barq.xml',
    'android.hardware.fingerprint.xml': 'system/vendor/etc/permissions/sku_fingerprint/android.hardware.fingerprint.xml',
}
FINGERPRINT_SERVICE = 'android.hardware.biometrics.fingerprint-service.barq'

# ---- code ------------------------------------------------------------------------------------------------

PLACEMENT = 'Landroidx/compose/ui/layout/Placeable$PlacementScope;->'
PLACED = 'Landroidx/compose/ui/layout/Placeable$PlacementScope;Landroidx/compose/ui/layout/Placeable;II'


def popups_under_their_button(dex):
    """frameworks/base 0001: the bar's popups open under their button in right-to-left languages too."""
    dex.swap_static_call(
        'Lcom/android/systemui/statusbar/quickactions/ui/compose/QuickActionsOverlayKt$$ExternalSyntheticLambda10;'
        '->invoke(Ljava/lang/Object;)Ljava/lang/Object;',
        f'{PLACEMENT}placeRelative$default({PLACED}FILjava/lang/Object;)V', f'{PLACEMENT}place$default({PLACED})V', 4)


def desktop_colors(dex):
    """frameworks/base 0003: slate and sky on the desktop's bar and panels, where upstream has lavender and orange."""
    dex.change_numbers('Lcom/android/systemui/desktop/PcBarColors;-><clinit>()V', {
        0xfffbfafd: 0xfff8fafc, 0xffe3e0ea: 0xffdde6f1, 0xffeeebf4: 0xffedf3fa, 0xffe5e1ee: 0xffdfe8f3, 0xff625e6c: 0xff55647a,
        0xff1c1a23: 0xff0f172a, 0xff2d2a36: 0xff25324a, 0xff2a2733: 0xff1e293b, 0xff34303f: 0xff2c3a52, 0xfff2f0f7: 0xfff1f5f9,
        0xffaaa5b6: 0xff9fb0c6, 0xfff59e42: 0xff38bdf8, 0xff1c1a22: 0xff0f172a})


def setup_choices(dex):
    """packages/apps/SetupWizard 0001 and 0002: diagnostic data is shared only when the person turns it on, and the system
    keeps its own colors when the setup ends."""
    dex.change_const4('Lorg/lineageos/setupwizard/pc/backend/PrivacyBackend;->isMetricsOn()Z', 1, 0,
                      'Landroid/os/Bundle;->getBoolean(Ljava/lang/String;Z)Z')
    dex.always_jump('Lorg/lineageos/setupwizard/util/SetupWizardUtils;->completeProvisioning(Landroid/content/Context;Z)V',
                    'Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;)I')
    dex.change_numbers('Lorg/lineageos/setupwizard/pc/backend/AppearanceBackend;-><clinit>()V', {0xff7b1fa2: 0xffc62828})


def file_colors(dex):
    """packages/apps/PcFiles 0001: audio files in teal instead of purple."""
    dex.change_numbers('Lorg/lineageos/pcfiles/ui/FileIconsKt;-><clinit>()V', {0xff6a1b9a: 0xff00838f, 0xffce93d8: 0xff80deea})


def code_colors(dex):
    """packages/apps/PcTextEditor 0001: blue and teal instead of purple in colored code."""
    dex.change_numbers('Lorg/lineageos/pctexteditor/ui/SyntaxStylesKt;-><clinit>()V', {
        0xff8e24aa: 0xff0b57d0, 0xff6a1b9a: 0xff00838f, 0xffce93d8: 0xff7cc4ff, 0xffe1bee7: 0xff80deea})


def tester_colors(dex):
    """packages/apps/PcDiagnostics 0001: cyan instead of purple."""
    dex.change_numbers('Lorg/lineageos/pcdiagnostics/ui/InputTestersKt;-><clinit>()V', {0xff9348d6: 0xff00a3b4})


def one_color_family(arguments):
    """frameworks/libs/systemui 0001: the usual color styles derive purple from a blue; the CMF style keeps to the blue."""
    tonal_spot, vibrant, cmf = 1, 2, 10
    return lambda dex: dex.share_case(f'Lcom/android/systemui/monet/ColorScheme;-><init>({arguments})V', {tonal_spot: cmf, vibrant: cmf})


# Where the phone panel's QR code led, and where it leads. The question mark only fills up the length, which the code counts on.
PHONE_APP = ('https://play.google.com/store/apps/details?id=br.com.capivapp.connect',
             'https://github.com/ZiadAliGamal/barq_connect_android/releases/latest?')


def own_phone_app(dex):
    """frameworks/base 0002"""
    dex.change_string(*PHONE_APP)


def nearby_devices(dex):
    """packages/apps/Settings 0001: the pairing page searched for low-energy devices without a pause, which left older Intel
    chips no time for all others (headphones, keyboards, phones): it found none of them."""
    low_latency, balanced = 2, 1
    dex.change_const4('Lcom/android/settings/bluetooth/DeviceListPreferenceFragment;->startLeScanning()V', low_latency, balanced,
                      'Landroid/bluetooth/le/ScanSettings$Builder;->setScanMode(I)Landroid/bluetooth/le/ScanSettings$Builder;')


def in_turn(*changes):
    def change(dex):
        for one in changes:
            one(dex)
    return change


# app -> (compiler filter, {dex file: change}). verify, the base's for most: Android compiles while the app is used. speed: all of it
# is compiled already, for what one opens first and most; it is smooth from the first second, also from a USB stick that keeps nothing.
# speed-profile: the same for the part of a large app that its pages use (profiles/, record_profile.py).
CODE = {
    'system/system_ext/priv-app/SystemUI/SystemUI.apk': ('speed', {
        'classes.dex': in_turn(own_phone_app, desktop_colors), 'classes2.dex': in_turn(popups_under_their_button, one_color_family('Ljava/util/List;ZID')),
        'classes3.dex': own_phone_app}),
    'system/system_ext/priv-app/Launcher3QuickStep/Launcher3QuickStep.apk': ('speed', {}),
    'system/system_ext/priv-app/Settings/Settings.apk': ('speed-profile', {'classes2.dex': nearby_devices}),
    # What it shows of a color before one picks it.
    'system/system_ext/priv-app/ThemePicker/ThemePicker.apk': ('verify', {'classes3.dex': one_color_family(
        'Ljava/util/List;ZIDLcom/google/ux/material/libmonet/dynamiccolor/ColorSpec$SpecVersion;'
        'Lcom/google/ux/material/libmonet/dynamiccolor/DynamicScheme$Platform;')}),
    'system/system_ext/priv-app/LineageSetupWizard/LineageSetupWizard.apk': ('speed', {'classes.dex': setup_choices}),
    'system/system_ext/priv-app/PcInstaller/PcInstaller.apk': ('speed', {}),
    'system/system_ext/priv-app/PcFiles/PcFiles.apk': ('speed', {'classes.dex': file_colors}),
    'system/system_ext/priv-app/PcDiagnostics/PcDiagnostics.apk': ('verify', {'classes.dex': tester_colors}),
    # All of its own code, but not the libraries in it: every window of a Linux or Windows program goes through it.
    'system/system_ext/priv-app/PcWayland/PcWayland.apk': ('speed-profile', {}),
    'system/system_ext/priv-app/PcLogin/PcLogin.apk': ('verify', {}),
    'system/system_ext/priv-app/PcPrint/PcPrint.apk': ('verify', {}),
    'system/system_ext/priv-app/LineageParts/LineageParts.apk': ('verify', {}),
    'system/system_ext/priv-app/LineageSettingsProvider/LineageSettingsProvider.apk': ('verify', {}),
    'system/system_ext/priv-app/PcTaskManager/PcTaskManager.apk': ('speed', {}),
    'system/product/priv-app/SettingsIntelligence/SettingsIntelligence.apk': ('verify', {}),
    'system/product/app/PcTextEditor/PcTextEditor.apk': ('speed', {'classes.dex': code_colors}),
}

# The computer's side of the link with the phone, and the switch for it in the settings: made from an app with another name.
OLD_LINK, LINK = 'org.lineageos.capivaconnect', 'org.barqos.connect.pc'
OWN_APP = 'system/product/app/BarqApps/BarqApps.apk'
OWN_SWITCH = (None, 'capiva_connect_enabled', 'barq_connect_enabled')
OLD_LINK_FILES, LINK_FILE = 'system/system_ext/app/CapivaConnect', 'system/system_ext/app/BarqConnect/BarqConnect.apk'
LINK_PERMISSIONS = 'system/system_ext/etc/default-permissions/default-permissions-{}.xml'
STATISTICS, PEOPLE = 'org.lineageos.lineageparts.lineagestats', 'org.lineageos.lineageparts.contributors'


def parts_manifest(manifest):
    """packages/apps/LineageParts 0001 and 0003: no statistics about the use of the system, and no page about the people of the
    base."""
    manifest.remove('receiver', 'name', f'{STATISTICS}.ReportingServiceManager')
    for service in ('ReportingService', 'StatsUploadJobService'):
        manifest.remove('service', 'name', f'{STATISTICS}.{service}')
    manifest.remove('activity-alias', 'name', f'{PEOPLE}.ContributorsCloudFragment')


def parts_catalog(catalog):
    for part in ('lineagestats', 'contributors'):
        catalog.remove('part', 'key', part)


def readable_start(page):
    """While the desktop starts: white on the darkened wallpaper, not the color for text on a light surface."""
    on_surface, white = 0x7f0603a8, 0x0106000b
    page.numbers('TextView', textColor=(on_surface, white))
    page.numbers('ProgressBar', colorControlActivated=(on_surface, white))


# app -> {compiled XML file: change}
XML = {
    'LineageParts': {
        'AndroidManifest.xml': parts_manifest,
        'res/xml/parts_catalog.xml': parts_catalog,
        'res/xml/trust_preferences.xml': lambda page: page.remove('lineageos.preference.LineagePartsPreference', 'key', 'lineagestats'),
    },
    # packages/apps/SetupWizard 0006
    'LineageSetupWizard': {'AndroidManifest.xml': Document.right_to_left},
    # frameworks/base 0010
    'SystemUI': {'AndroidManifest.xml': lambda manifest: manifest.reword(OLD_LINK, LINK)},
    # packages/apps/Settings 0007
    'Settings': {'res/layout/fallback_home_finishing_boot.xml': readable_start},
    # packages/apps/PcPrint 0002
    'PcPrint': {'res/xml/printservice.xml': lambda service: service.reword('LineageOS', 'Barq OS')},
}
# app -> {file: ((old, new), ...)}: files with plain text.
LINES_INSIDE = {
    # packages/apps/SetupWizard 0009
    'LineageSetupWizard': {
        **{f'res/raw/{name}.xml': (('LineageOS for PCs:', 'Barq OS:'),) for name in ('wizard_script', 'wizard_script_user')},
        'res/raw/pc_wizard_script.xml': (('LineageOS for PCs:', 'Barq OS:'), ('The LineageOS pages', 'The pages of the base')),
        'res/raw/pc_wizard_script_user.xml': (
            ('LineageOS for PCs:', 'Barq OS:'), ('    lineage_wizard_script_user.xml, the LineageOS pages the PC setup replaced.\n',
                                                 '    the pages that the PC setup replaced.\n')),
    },
}
# app -> folders of classes that go, with what they did, and files. Nothing else in the app may know them.
GONE = {'LineageParts': (STATISTICS.replace('.', '/'), PEOPLE.replace('.', '/'))}
GONE_FILES = {'LineageParts': re.compile(r'assets/contributors\.db$')}


def may_install(manifest):
    """packages/providers/DownloadProvider 0001: it opens a downloaded app with the installer, which turns away whoever does
    not ask for this."""
    manifest.add_permissions('android.permission.REQUEST_INSTALL_PACKAGES')


# Apps where only the manifest changes. Without the mark for right-to-left languages, their pages stay left to right in Arabic.
MANIFESTS = {
    **dict.fromkeys((
        'system/product/app/Etar/Etar.apk', 'system/product/app/PhotoTable/PhotoTable.apk', 'system/app/CertInstaller/CertInstaller.apk',
        'system/app/KeyChain/KeyChain.apk', 'system/system_ext/app/Profiles/Profiles.apk', 'system/priv-app/VpnDialogs/VpnDialogs.apk',
        'system/priv-app/BackupRestoreConfirmation/BackupRestoreConfirmation.apk', 'system/priv-app/DeviceAsWebcam/DeviceAsWebcam.apk',
        'system/priv-app/Shell/Shell.apk'), Document.right_to_left),
    'system/priv-app/DownloadProviderUi/DownloadProviderUi.apk': may_install,
}


def month_above_days(page):
    """packages/apps/Etar 0002: in a wide window the name of the month lay over the first of the days, or in Arabic the last."""
    home_time, date_bar = 0x7f090169, 0x7f0900e1
    page.numbers('LinearLayout', layout_below=(home_time, date_bar))
    page.numbers('TextView', id=(date_bar, date_bar), layout_width=(-2, -1), gravity=(0x10, 0x11))      # as wide as the window, centered


# Pages of the same apps: app -> {file: change}
PAGES = {'Etar': {'res/layout-land/all_in_one.xml': month_above_days}}

# Changes that need room: app -> {dex file: ((method, lines, lines in their place), ...)}. What they call is in hooks/. Without a
# method: a text, wherever the code has it.
SHELL, LAUNCHER = 'Lcom/android/wm/shell', 'Lcom/android/launcher3'
CONTROLLER = f'{SHELL}/desktopmode/desktopfirst/DesktopDisplayModeController;'
TASKS = f'{SHELL}/desktopmode/DesktopTasksController;'
REQUESTS = f'{SHELL}/desktopmode/desktoptaskshandlers/DesktopTasksTransitionHandler;'
WAYLAND = 'Lorg/lineageos/pcwayland'
HEADER = f'{SHELL}/windowdecor/viewholder/AppHeaderViewHolder'
CARDS = 'Lcom/android/systemui/desktop/DesktopHeadsUpCardsWindow;'
ENTRY = 'Lcom/android/systemui/statusbar/notification/collection/NotificationEntry;'
STACK = 'Lcom/android/systemui/statusbar/notification/stack/ui/viewmodel'
LANGUAGES = 'Lorg/lineageos/setupwizard/pc/backend/LanguageBackend;'
LOCALES = 'Lcom/android/settings/localepicker/SystemLocalePickerFragment$SearchFilter;'
BAR, BAR_DRAG = f'{LAUNCHER}/taskbar/TaskbarView;', f'{LAUNCHER}/taskbar/TaskbarView$1;'
START_KEY = 'Lcom/android/quickstep/AllAppsActionManager;'
ORDER, INFO = 'Lorg/barqos/launcher/TaskbarOrder;', f'{LAUNCHER}/model/data/ItemInfo;'
CELLS = f'{LAUNCHER}/CellLayout;'
RESIZE, EDGE = f'{LAUNCHER}/widget/resize/ResizeManager;', f'{LAUNCHER}/widget/resize/Edge;'
# In v0, whether a page of the launcher (p0) runs from right to left. Its folders do, but count with the opposite themselves.
IS_MIRRORED = f"""iget v0, p0, {CELLS}->mContainerType:I
             if-nez v0, :as_it_is
             iget-object v0, p0, {CELLS}->mShortcutsAndWidgets:{LAUNCHER}/ShortcutAndWidgetContainer;
             invoke-virtual {{v0}}, {LAUNCHER}/ShortcutAndWidgetContainer;->invertLayoutHorizontally()Z
             move-result v0"""
INSTALLER = 'Lorg/lineageos/pcinstaller'
UPDATES = 'https://raw.githubusercontent.com/mateusseiboth/lineage-pc-updates/main/'
OUR_UPDATES = 'https://github.com/ZiadAliGamal/barq-os/releases/latest/download/'
PRINT = 'Lorg/lineageos/pcprint'
TASKS_UI = 'Lorg/lineageos/pctaskmanager/ui'
TASKS_CORE = 'Lorg/lineageos/pctaskmanager/core'
NAMES = 'Lorg/barqos/tasks/Names;'
APP_INFO = 'Landroid/content/pm/ApplicationInfo;'
APPS_STATE = 'Lcom/android/settingslib/applications/ApplicationsState;'
APP_LIST = 'Lcom/android/settingslib/spaprivileged/model/app/AppListRepositoryImplHelper$Companion;'
DNS = 'Lcom/android/settings/network/PrivateDnsModeDialogPreference;'
TABS = 'Lcom/android/settings/dashboard/profileselector/ProfileSelectFragment'
INDEX = 'Lcom/android/settings/intelligence/search/indexing/PreIndexDataCollector;'
SETUP = 'Lorg/lineageos/setupwizard/pc'
PARTS_LOGO = 'Lorg/lineageos/lineageparts/logo/PlatLogoActivity;'
POLICY = 'Lcom/android/server/net/NetworkPolicyManagerService'
SHORTCUTS = 'Lcom/android/server/input/InputGestureManager;'
KEYS = 'Lcom/android/server/input/KeyGestureController;'
USAGE = 'Lcom/android/server/usage'
LOGIN = 'Lorg/lineageos/pclogin/ui'
GLASS = 'Lorg/barqos/login/Glass;'
STATE = 'Landroidx/compose/runtime/State'
COMPOSER = 'Landroidx/compose/runtime/GapComposer;'
GUEST_CARD = (f'{LOGIN}/AccountCardsKt;->OutlinedCard(Lorg/lineageos/pclogin/core/Availability;ZLandroidx/compose/ui/graphics/vector/ImageVector;'
              f'Ljava/lang/String;Ljava/lang/String;ZLkotlin/jvm/functions/Function0;Landroidx/compose/ui/Modifier;{COMPOSER}I)V')
USER_CARD = (f'{LOGIN}/AccountCardsKt;->UserCard(Lorg/lineageos/pclogin/core/LoginUser;ZZLorg/lineageos/pclogin/UserAvatars;'
             f'Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;Landroidx/compose/ui/Modifier;{COMPOSER}I)V')
TOOLBAR = (f'{LOGIN}/ToolbarKt;->LoginToolbar(Lorg/lineageos/pclogin/KeyboardState;{LOGIN}/ToolbarPlaces;'
           f'Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;{COMPOSER}I)V')
A_GESTURE = f'{SHORTCUTS}->createKeyGesture(IIIZ)Landroid/hardware/input/InputGestureData;'


def shown(register, how):
    return f'invoke-static {{{register}}}, {NAMES}->{how}(Ljava/lang/String;)Ljava/lang/String;\nmove-result-object {register}'


LONGER = {
    'services': {
        'classes2.dex': (
            # frameworks/base 0007: no ban from the networks that stays after an update.
            (f'{POLICY}$7;->onReceive(Landroid/content/Context;Landroid/content/Intent;)V',
             f"""if-nez v1, :cond_52
             invoke-virtual {{p0, p2}}, {POLICY}$7;->isSystemApp(I)Z
             move-result v1
             if-nez v1, :cond_52
             const-string v1, "NetworkPolicy"
             new-instance v2, Ljava/lang/StringBuilder;
             invoke-direct {{v2, p1}}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V
             invoke-virtual {{v2, p2}}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;
             const-string p1, ", no INTERNET"
             invoke-virtual {{v2, p1}}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
             invoke-virtual {{v2}}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
             move-result-object p1
             invoke-static {{v1, p1}}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I
             iget-object p1, p0, {POLICY}$7;->this$0:{POLICY};
             const/high16 v1, 0x40000
             invoke-virtual {{p1, p2, v1}}, {POLICY};->addUidPolicy(II)V
             goto :goto_52""",
             f"""invoke-virtual {{p0, p2}}, {POLICY}$7;->isSystemApp(I)Z
             move-result v2
             if-nez v2, :cond_52
             iget-object p1, p0, {POLICY}$7;->this$0:{POLICY};
             invoke-static {{p1, p2, v1}}, Lorg/barqos/server/Networks;->check({POLICY};IZ)V
             goto :goto_52"""),
            (f'{POLICY};->setUidPolicyUncheckedUL(IIIZ)V',
             '.registers 11\nconst/4 v0, 0x0',
             """.registers 11
             invoke-static {p3}, Lorg/barqos/server/Networks;->tidy(I)I
             move-result p3
             const/4 v0, 0x0"""),
            # frameworks/base 0014: a processor's number in the name of a file stays in the digits that files have.
            ('Lcom/android/server/power/stats/BatteryStatsImpl;->initPowerProfile()V',
             'invoke-direct {v6, v3, v4}, Lcom/android/internal/os/KernelCpuSpeedReader;-><init>(II)V',
             'invoke-direct {v6, v3, v4}, Lcom/android/internal/os/KernelCpuSpeedReader;-><init>(II)V\n'
             'invoke-static {v6}, Lorg/barqos/server/Digits;->inPathOf(Ljava/lang/Object;)V'),
            # frameworks/base 0008: Meta+Space and left Alt+Shift change the language of the keyboard.
            (f'{SHORTCUTS}->initSystemShortcuts()V',
             f'const/4 v5, 0x5\nconst/4 v6, 0x1\ninvoke-static {{v3, v4, v5, v6}}, {A_GESTURE}\nmove-result-object v7',
             f'const/16 v5, 0x17\nconst/4 v6, 0x1\ninvoke-static {{v3, v4, v5, v6}}, {A_GESTURE}\nmove-result-object v7\nconst/4 v5, 0x5'),
            (f'{KEYS}->interceptKeyBeforeDispatching(Landroid/os/IBinder;Landroid/view/KeyEvent;I)J',
             '.registers 10',
             f""".registers 10
             invoke-virtual {{p2}}, Landroid/view/KeyEvent;->getDisplayId()I
             move-result v0
             invoke-static {{p0, p1, p2, v0}}, Lorg/barqos/server/LanguageKeys;->see({KEYS}Landroid/os/IBinder;Landroid/view/KeyEvent;I)V"""),
            # frameworks/base 0019: F11 goes to a program first, whether its window is large or not.
            (f'{KEYS}->isOfferedToAppFirst(Landroid/os/IBinder;Landroid/view/KeyEvent;)Z',
             f'invoke-virtual {{p0, p1}}, {KEYS}->isFocusedWindowFreeform(Landroid/os/IBinder;)Z',
             f"""invoke-static {{p1}}, Lorg/barqos/server/FullScreen;->isOfProgram(Landroid/os/IBinder;)Z
             move-result v0
             if-eqz v0, :barq_app
             return v0
             :barq_app
             invoke-virtual {{p0, p1}}, {KEYS}->isFocusedWindowFreeform(Landroid/os/IBinder;)Z"""),
        ),
        'classes3.dex': (
            # frameworks/base 0018: a window that draws its own title bar goes over the edge of the screen like all others.
            ('Lcom/android/server/wm/AppTaskImpl;->validateTaskMoveRequest(ILandroid/graphics/Rect;Lcom/android/server/wm/Task;IILjava/lang/String;)I',
             'invoke-virtual {p1, p2}, Landroid/graphics/Rect;->contains(Landroid/graphics/Rect;)Z',
             'invoke-static {p1, p2, v1}, Lorg/barqos/server/Windows;->fits(Landroid/graphics/Rect;Landroid/graphics/Rect;I)Z'),
            # frameworks/base 0009: a damaged file with times of apps goes, instead of stopping the start.
            (f'{USAGE}/UsageStatsDatabase;->readLocked(Landroid/util/AtomicFile;{USAGE}/IntervalStats;Z)V',
             f"""invoke-static {{p1, p2, v0, p0, p3}}, {USAGE}/UsageStatsDatabase;->readLocked(Landroid/util/AtomicFile;{USAGE}/IntervalStats;I{USAGE}/PackagesTokenData;Z)Z
             return-void""",
             f""":try_start_read
             invoke-static {{p1, p2, v0, p0, p3}}, {USAGE}/UsageStatsDatabase;->readLocked(Landroid/util/AtomicFile;{USAGE}/IntervalStats;I{USAGE}/PackagesTokenData;Z)Z
             :try_end_read
             .catch Ljava/lang/OutOfMemoryError; {{:try_start_read .. :try_end_read}} :catch_read
             return-void
             :catch_read
             move-exception v0
             const-string v1, "UsageStatsDatabase"
             const-string p0, "Deleting a file that cannot be read"
             invoke-static {{v1, p0, v0}}, Landroid/util/Slog;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I
             invoke-virtual {{p1}}, Landroid/util/AtomicFile;->delete()V
             return-void"""),
        ),
    },
    # packages/apps/LineageParts 0002: our own page behind the version.
    'LineageParts': {
        'classes.dex': (
            # 0004: no heading without anything under it, which is what a computer without a modem has left there.
            ('Lorg/lineageos/lineageparts/trust/TrustPreferences;->onCreate(Landroid/os/Bundle;)V',
             ':cond_295\nreturn-void',
             """:cond_295
             move-object/from16 v1, p0
             iget-object v0, v1, Lorg/lineageos/lineageparts/trust/TrustPreferences;->mToolsCategory:Landroidx/preference/PreferenceCategory;
             invoke-virtual {v0}, Landroidx/preference/PreferenceGroup;->getPreferenceCount()I
             move-result v2
             if-nez v2, :has_tools
             invoke-virtual {v0, v2}, Landroidx/preference/Preference;->setVisible(Z)V
             :has_tools
             return-void"""),
            ('Lorg/lineageos/lineageparts/BootReceiver;->onReceive(Landroid/content/Context;Landroid/content/Intent;)V',
             f"""invoke-static {{p1}}, L{PEOPLE.replace('.', '/')}/ContributorsCloudFragment;->extractContributorsCloudDatabase(Landroid/content/Context;)V
             sget p0, Lorg/lineageos/lineageparts/accessories/AccessoryTileService;->$r8$clinit:I""",
             'sget p0, Lorg/lineageos/lineageparts/accessories/AccessoryTileService;->$r8$clinit:I'),
            (f'{PARTS_LOGO}->onCreate(Landroid/os/Bundle;)V',
             'invoke-super {p0, p1}, Landroid/app/Activity;->onCreate(Landroid/os/Bundle;)V',
             """invoke-super {p0, p1}, Landroid/app/Activity;->onCreate(Landroid/os/Bundle;)V
             invoke-static {p0}, Lorg/barqos/parts/Logo;->show(Landroid/app/Activity;)V
             return-void"""),
            (f'{PARTS_LOGO}->onStart()V',
             'invoke-super {p0}, Landroid/app/Activity;->onStart()V',
             'invoke-super {p0}, Landroid/app/Activity;->onStart()V\nreturn-void'),
        ),
    },
    # packages/apps/PcTaskManager 0001: the system's own apps and processes by the system's name.
    'PcTaskManager': {
        'classes.dex': (
            # 0002: the columns of the details left no room for the names on a small screen.
            *((f'{TASKS_UI}/DetailsPageKt;->DetailsPage(Lorg/lineageos/pctaskmanager/TaskManagerUi;'
               'Lorg/lineageos/pctaskmanager/TaskManagerViewModel;Landroidx/compose/runtime/GapComposer;I)V', old, new) for old, new in (
                   ('const/high16 v2, 0x42b40000    # 90.0f', 'const/high16 v2, 0x42700000'),
                   ('const/high16 v18, 0x42dc0000    # 110.0f', 'const/high16 v18, 0x42a80000'),
                   ('const/high16 v21, 0x42c80000    # 100.0f', 'const/high16 v21, 0x42900000'))),
            (f'{TASKS_UI}/Cell;-><init>(Ljava/lang/String;Ljava/lang/String;Landroidx/compose/runtime/internal/ComposableLambdaImpl;'
             'Landroidx/compose/runtime/internal/ComposableLambdaImpl;I)V',
             f'iput-object p1, p0, {TASKS_UI}/Cell;->text:Ljava/lang/String;\niput-object p2, p0, {TASKS_UI}/Cell;->detail:Ljava/lang/String;',
             f"""{shown('p1', 'shown')}
             {shown('p2', 'maker')}
             iput-object p1, p0, {TASKS_UI}/Cell;->text:Ljava/lang/String;
             iput-object p2, p0, {TASKS_UI}/Cell;->detail:Ljava/lang/String;"""),
            (f'{TASKS_UI}/ProcessTableKt;->TableRowContent(Ljava/lang/String;Ljava/lang/String;{TASKS_CORE}/TableRow;JLandroid/graphics/Bitmap;'
             'Lkotlin/jvm/functions/Function0;Landroidx/compose/runtime/GapComposer;II)V',
             'move-object/from16 v0, p0\nmove-object/from16 v1, p1',
             f"""move-object/from16 v0, p0
             move-object/from16 v1, p1
             {shown('v0', 'shown')}
             {shown('v1', 'maker')}"""),
            (f'{TASKS_UI}/AppDetailPageKt;->DetailHeader({TASKS_CORE}/AppEntry;Lorg/lineageos/pctaskmanager/TaskManagerViewModel;'
             'Landroidx/compose/runtime/GapComposer;I)V',
             f'iget-object v5, p0, {TASKS_CORE}/AppEntry;->packageName:Ljava/lang/String;',
             f"iget-object v5, p0, {TASKS_CORE}/AppEntry;->packageName:Ljava/lang/String;\n{shown('v5', 'maker')}"),
            (f'{TASKS_CORE}/Wakelock;-><init>({TASKS_CORE}/WakelockSource;Ljava/lang/String;IJ)V',
             f'iput-object p2, p0, {TASKS_CORE}/Wakelock;->name:Ljava/lang/String;',
             f"{shown('p2', 'shown')}\niput-object p2, p0, {TASKS_CORE}/Wakelock;->name:Ljava/lang/String;"),
        ),
    },
    # packages/apps/SettingsIntelligence 0001: one app without an answer does not empty the index of the search.
    'SettingsIntelligence': {
        'classes.dex': (
            (f'{INDEX}->collectIndexableData(Ljava/util/List;Z)Lcom/android/settings/intelligence/search/indexing/PreIndexData;',
             f"""if-eqz p2, :cond_29
             invoke-direct {{p0, v0, v1}}, {INDEX}->addIndexablesFromRemoteProvider(Ljava/lang/String;Ljava/lang/String;)V
             :cond_29
             invoke-static {{}}, Ljava/lang/System;->currentTimeMillis()J
             invoke-direct {{p0, v0, v1}}, {INDEX}->addNonIndexablesKeysFromRemoteProvider(Ljava/lang/String;Ljava/lang/String;)V
             goto :goto_b""",
             f""":try_start_app
             if-eqz p2, :cond_29
             invoke-direct {{p0, v0, v1}}, {INDEX}->addIndexablesFromRemoteProvider(Ljava/lang/String;Ljava/lang/String;)V
             :cond_29
             invoke-static {{}}, Ljava/lang/System;->currentTimeMillis()J
             invoke-direct {{p0, v0, v1}}, {INDEX}->addNonIndexablesKeysFromRemoteProvider(Ljava/lang/String;Ljava/lang/String;)V
             :try_end_app
             .catch Ljava/lang/RuntimeException; {{:try_start_app .. :try_end_app}} :catch_app
             goto :goto_b
             :catch_app
             move-exception v0
             const-string v1, "IndexableDataCollector"
             invoke-static {{v1, v0}}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/Throwable;)I
             goto :goto_b"""),
        ),
    },
    # packages/apps/PcPrint 0001, PcDiagnostics 0002 and 0003: the system's name for printers and on saved logs, and our own
    # page as the test of names.
    'PcPrint': {
        'classes.dex': (
            *((f'{PRINT}/PrintServices${part};->invoke()Ljava/lang/Object;', 'const-string p0, "LineageOS"', 'const-string p0, "Barq OS"')
              for part in ('connections$1', 'drivers$2')),
            (f'{PRINT}/core/http/HttpWire;->write({PRINT}/core/http/HttpRequest;Ljava/lang/String;ZLjava/io/OutputStream;)V',
             r'const-string v3, "User-Agent: LineageOS-PcPrint/1.0\r\n"', r'const-string v3, "User-Agent: BarqOS-PcPrint/1.0\r\n"'),
        ),
    },
    'PcDiagnostics': {
        'classes.dex': (
            ('Lorg/lineageos/pcdiagnostics/DiagnosticsViewModel$suites$5;->invoke()Ljava/lang/Object;',
             'const-string v5, "lineageos.org"', 'const-string v5, "github.com"'),
            ('Lorg/lineageos/pcdiagnostics/ui/LogsPageKt$$ExternalSyntheticLambda3;->invoke()Ljava/lang/Object;',
             'const-string v2, "lineage-pc-logs-"', 'const-string v2, "barq-os-logs-"'),
            (f'Lorg/lineageos/pcdiagnostics/LogSaveService;->save()Ljava/lang/String;',
             'const-string v1, "lineage-pc-logs-"', 'const-string v1, "barq-os-logs-"'),
            # 0004: and what the Windows, Ubuntu and Mac programs left.
            ('Lorg/lineageos/pcdiagnostics/LogsBenchKt;->writeLogZip(Lorg/lineageos/pcdiagnostics/LogsReader;Ljava/io/OutputStream;Z'
             'Lkotlin/jvm/functions/Function1;)V',
             'new-instance v3, Ljava/util/zip/ZipOutputStream;',
             'invoke-static {v2}, Lorg/barqos/diagnostics/Programs;->with(Ljava/util/List;)Ljava/util/List;\nmove-result-object v2\n'
             'new-instance v3, Ljava/util/zip/ZipOutputStream;'),
        ),
    },
    # packages/apps/PcInstaller 0003: the folder of an install, and the partition that is made for it.
    'PcInstaller': {
        'classes.dex': (
            (f'{INSTALLER}/InstallerViewModel;-><init>(Landroid/app/Application;)V',
             'const-string v10, "lineage"', 'const-string v10, "barq"'),
            (f'{INSTALLER}/core/DiskPreparation;->createSystemIn(Ljava/lang/String;{INSTALLER}/core/FreeGap;'
             f'{INSTALLER}/core/InstallError;Lkotlin/jvm/functions/Function1;){INSTALLER}/core/DaemonResult;',
             'const-string v7, "lineage"', 'const-string v7, "BarqOS"'),
            # 0004: Google apps are offered when the USB stick has them; our list of updates does not.
            (f'{INSTALLER}/ui/FormsScreenKt$$ExternalSyntheticLambda0;->invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)'
             'Ljava/lang/Object;',
             'const v0, -0x5ee15701',
             f"""invoke-virtual {{v1}}, {INSTALLER}/core/FlowState;->hasGoogleAppsOnStick()Z
             move-result v0
             if-eqz v0, :cond_102
             const v0, -0x5ee15701"""),
            # 0005: the texts on a chosen tile, gray on strong blue, on a light one.
            (f'{INSTALLER}/ui/ComponentsKt;->ActionTile(Landroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function0;ZZ'
             'Landroidx/compose/runtime/internal/ComposableLambdaImpl;Landroidx/compose/runtime/GapComposer;II)V',
             'iget-wide v6, v3, Landroidx/compose/material3/ColorScheme;->primaryContainer:J',
             'iget-wide v6, v3, Landroidx/compose/material3/ColorScheme;->secondaryContainer:J'),
            # 0006: installd calls the start menu's entries barq-<id>, and their kind the same.
            (f'{INSTALLER}/core/InstallerClient$$ExternalSyntheticLambda4;->invoke(Ljava/lang/Object;)Ljava/lang/Object;',
             'const-string v15, "lineage"', 'const-string v15, "barq"'),
            (f'{INSTALLER}/OnlineUpdates;->openConnection(Ljava/lang/String;)Ljava/net/HttpURLConnection;',
             'const-string v1, "LineageOS-PC-Updates"', 'const-string v1, "BarqOS-Updates"'),
            # 0008: the tour of the USB stick, with our name in its picture of the start menu, and our page for what goes wrong.
            (f'{INSTALLER}/tour/TourArtKt$$ExternalSyntheticLambda0;->invoke(Ljava/lang/Object;)Ljava/lang/Object;',
             'const-string v4, "LineageOS"', 'const-string v4, "Barq OS"'),
            (f'{INSTALLER}/tour/TourArtKt$$ExternalSyntheticLambda0;->invoke(Ljava/lang/Object;)Ljava/lang/Object;',
             'const-string v4, "lineage"', 'const-string v4, "barq"'),
            # Its dark colors in slate, as the system's.
            *((f'{INSTALLER}/tour/TourArtKt$$ExternalSyntheticLambda0;->invoke(Ljava/lang/Object;)Ljava/lang/Object;',
               f'const-wide {register}, 0xff{old}L', f'const-wide {register}, 0xff{new}L') for register, old, new in (
                   ('v0', '3a3644', '1e293b'), ('v6', '3a3644', '1e293b'), ('v1', '6f6a7a', '64748b'), ('v0', '3d3550', '334155'),
                   ('v0', 'e8defd', 'e0f2fe'), ('v0', '9d96aa', '94a3b8'))),
            (f'{INSTALLER}/tour/TourArtKt$INKS$1;->invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;',
             'const-wide p0, 0xff23202bL', 'const-wide p0, 0xff0f172aL'),
            (None, 'https://github.com/mateusseiboth/android_device_pc_x86_64/issues', 'https://github.com/ZiadAliGamal/barq-os/issues'),
            # 0002: System updates reads the list that comes with the newest release (update_package.py), and what is new in
            # Arabic on a system in Arabic.
            (None, f'{UPDATES}updates.json', f'{OUR_UPDATES}updates.json'),
            (f'{INSTALLER}/InstallerViewModel$loadChangelog$1;->invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;',
             f'const-string v0, "{UPDATES}README.md"',
             f"""invoke-static {{}}, Ljava/util/Locale;->getDefault()Ljava/util/Locale;
             move-result-object v0
             invoke-virtual {{v0}}, Ljava/util/Locale;->getLanguage()Ljava/lang/String;
             move-result-object v0
             const-string v4, "ar"
             invoke-virtual {{v4, v0}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
             move-result v4
             const-string v0, "{OUR_UPDATES}changelog.md"
             if-eqz v4, :barq_other
             const-string v0, "{OUR_UPDATES}changelog.ar.md"
             :barq_other"""),
            # 0010: a broken connection does not end the download of an update.
            (f'{INSTALLER}/PackageDownload;->run(){INSTALLER}/core/DaemonResult;',
             f'invoke-virtual {{p0}}, {INSTALLER}/PackageDownload;->fetch()V',
             f'invoke-static {{p0}}, Lorg/barqos/installer/Patience;->fetch({INSTALLER}/PackageDownload;)V'),
            # 0012: only what changed since the running version, when the list has that.
            (f'{INSTALLER}/OnlineUpdates;->parseCatalog(Ljava/util/Map;){INSTALLER}/core/Catalog;',
             """const-string v2, "system"
             invoke-interface {v0, v2}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;
             move-result-object v0""",
             """const-string v2, "system"
             invoke-interface {v0, v2}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;
             move-result-object v0
             invoke-static {v0}, Lorg/barqos/installer/Changes;->choose(Ljava/lang/Object;)Ljava/lang/Object;
             move-result-object v0"""),
            (f'{INSTALLER}/InstallerViewModel;->on({INSTALLER}/core/FlowEvent;)V', '.registers 5',
             f""".registers 5
             invoke-static {{p1}}, Lorg/barqos/installer/Changes;->on({INSTALLER}/core/FlowEvent;)V"""),
            # 0011: there is one edition, so no word about it, neither with the installed version nor with the new one.
            (f'{INSTALLER}/ui/CommonKt;->installedSystem({INSTALLER}/core/FlowState;Landroidx/compose/runtime/GapComposer;)Ljava/lang/String;',
             'filled-new-array {v6, v3}, [Ljava/lang/String;', 'filled-new-array {v6}, [Ljava/lang/String;'),
            (f'{INSTALLER}/ui/UpdateScreensKt$$ExternalSyntheticLambda16;->invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)'
             'Ljava/lang/Object;',
             'filled-new-array {v2, v1, v3, p2}, [Lkotlin/Pair;', 'filled-new-array {v2, v1, p2}, [Lkotlin/Pair;'),
        ),
    },
    'PcFiles': {
        'classes.dex': (
            # 0003: programs for Windows, Linux and Mac open in the App center.
            ('Lorg/lineageos/pcfiles/core/FileTypes;->mimeFor(Ljava/lang/String;)Ljava/lang/String;',
             'invoke-interface {v0, p0}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;',
             'invoke-static {v0, p0}, Lorg/barqos/files/Types;->of(Ljava/util/Map;Ljava/lang/String;)Ljava/lang/String;'),
            # 0004: and without a question about the app.
            ('Lorg/lineageos/pcfiles/FileLauncher;->open(Landroid/app/Activity;Lorg/lineageos/pcfiles/core/FileEntry;Landroid/content/ComponentName;'
             'Ljava/lang/String;)Z',
             'invoke-virtual {p0, p1}, Landroid/app/Activity;->startActivity(Landroid/content/Intent;)V',
             'invoke-static {p0, p1}, Lorg/barqos/files/Types;->direct(Landroid/content/Context;Landroid/content/Intent;)V\n'
             'invoke-virtual {p0, p1}, Landroid/app/Activity;->startActivity(Landroid/content/Intent;)V'),
            # 0006: programs for Windows show their own picture.
            ('Lorg/lineageos/pcfiles/Thumbnails;->load(Lorg/lineageos/pcfiles/core/FileEntry;ILkotlin/coroutines/Continuation;)Ljava/lang/Object;',
             'invoke-interface {v0, v1}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;',
             'iget-object v2, p1, Lorg/lineageos/pcfiles/core/FileEntry;->path:Ljava/lang/String;\n'
             'invoke-static {v0, v1, v2}, Lorg/barqos/files/Previews;->maker(Ljava/util/Map;Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;'),
            # 0007: the files of Windows, Ubuntu and Mac among the devices.
            ('Lorg/lineageos/pcfiles/shares/ShareManager;-><init>(Landroid/app/Application;Lkotlin/jvm/functions/Function0;)V',
             'invoke-virtual {v0, v3, v4}, Landroid/content/Context;->getSharedPreferences(Ljava/lang/String;I)Landroid/content/SharedPreferences;',
             'invoke-static {v0, v3, v4}, Lorg/barqos/files/Systems;->shares(Landroid/content/Context;Ljava/lang/String;I)Landroid/content/SharedPreferences;'),
            ('Lorg/lineageos/pcfiles/shares/ShareManager;->connect(Lorg/lineageos/pcfiles/core/ShareConnection;)Lorg/lineageos/pcfiles/core/ShareResult;',
             'invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;',
             'invoke-static {p0, p1}, Lorg/barqos/files/Systems;->ready(Lorg/lineageos/pcfiles/shares/ShareManager;Lorg/lineageos/pcfiles/core/ShareConnection;)'
             'Lorg/lineageos/pcfiles/core/ShareConnection;\nmove-result-object p1'),
            ('Lorg/lineageos/pcfiles/ui/SidebarKt;->Sidebar(Lorg/lineageos/pcfiles/FilesViewModel;ILandroidx/compose/runtime/GapComposer;I)V',
             'iget-object v14, v14, Lorg/lineageos/pcfiles/core/Place;->kind:Lorg/lineageos/pcfiles/core/PlaceKind;\n'
             'invoke-interface {v8, v14}, Ljava/util/Set;->contains(Ljava/lang/Object;)Z',
             'invoke-static {v8, v13}, Lorg/barqos/files/Systems;->isIn(Ljava/util/Set;Ljava/lang/Object;)Z'),
            # 0008: what does not fit is not begun, and an old file goes only when the new one is whole.
            ('Lorg/lineageos/pcfiles/core/TransferEngine;->run(Lorg/lineageos/pcfiles/core/TransferRequest;)Lorg/lineageos/pcfiles/core/TransferResult;',
             'iget-object v0, p1, Lorg/lineageos/pcfiles/core/TransferRequest;->sources:Ljava/util/List;',
             """invoke-static {p1}, Lorg/barqos/files/Space;->refuse(Lorg/lineageos/pcfiles/core/TransferRequest;)Lorg/lineageos/pcfiles/core/TransferResult;
             move-result-object v0
             if-eqz v0, :it_fits
             return-object v0
             :it_fits
             iget-object v0, p1, Lorg/lineageos/pcfiles/core/TransferRequest;->sources:Ljava/util/List;"""),
            ('Lorg/lineageos/pcfiles/core/TransferEngine;->placeUnguarded(Lorg/lineageos/pcfiles/core/TransferKind;Ljava/io/File;Ljava/io/File;Z)'
             'Ljava/lang/String;',
             'invoke-interface {v3}, Ljava/io/Closeable;->close()V',
             'invoke-static {v3, p2}, Lorg/barqos/files/Space;->finish(Ljava/io/Closeable;Ljava/io/File;)V'),
            ('Lorg/lineageos/pcfiles/core/TransferError;-><init>(Ljava/lang/String;Lorg/lineageos/pcfiles/core/TransferFailure;Ljava/lang/String;)V',
             'return-void',
             'invoke-static {p1, p3}, Lorg/barqos/files/Space;->onError(Ljava/lang/String;Ljava/lang/String;)V\nreturn-void'),
            ('Lorg/lineageos/pcfiles/core/ZipArchives;->extract(Ljava/io/File;Ljava/io/File;Lorg/lineageos/pcfiles/core/CancelToken;'
             'Lorg/lineageos/pcfiles/FileOperations$$ExternalSyntheticLambda10;)Ljava/io/File;',
             'move-object/from16 v0, p1',
             'invoke-static/range {p0 .. p1}, Lorg/barqos/files/Space;->beforeUnpacking(Ljava/io/File;Ljava/io/File;)V\nmove-object/from16 v0, p1'),
            ('Lorg/lineageos/pcfiles/FileOperations$$ExternalSyntheticLambda8;->invoke(Ljava/lang/Object;)Ljava/lang/Object;',
             'invoke-static {v12, v10}, Lkotlin/io/ByteStreamsKt;->copyTo$default(Ljava/io/InputStream;Ljava/io/OutputStream;)V',
             'invoke-static {v12, v10}, Lorg/barqos/files/Space;->copy(Ljava/io/InputStream;Ljava/io/OutputStream;)J'),
            # 0005: "Open with" says which programs are for Windows and for Mac.
            ('Lorg/lineageos/pcfiles/FileLauncher$$ExternalSyntheticLambda1;->invoke(Ljava/lang/Object;)Ljava/lang/Object;',
             'invoke-virtual {p0, v5, p1}, Landroid/content/Context;->getString(I[Ljava/lang/Object;)Ljava/lang/String;\nmove-result-object p0',
             'invoke-virtual {p0, v5, p1}, Landroid/content/Context;->getString(I[Ljava/lang/Object;)Ljava/lang/String;\nmove-result-object p0\n'
             'invoke-static {p0, v0, v1}, Lorg/barqos/files/Types;->named(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;\n'
             'move-result-object p0'),
        ),
    },
    'PcLogin': {
        'classes.dex': (
            # packages/apps/PcLogin 0001: the glass of the cards fades with the cards, and the toolbar's with the toolbar.
            (f'{LOGIN}/LoginContentKt$$ExternalSyntheticLambda7;->invoke(Ljava/lang/Object;)Ljava/lang/Object;',
             f'invoke-interface {{v2}}, {STATE};->getValue()Ljava/lang/Object;',
             f'invoke-static {{v2}}, {GLASS}->cards({STATE};)V\ninvoke-interface {{v2}}, {STATE};->getValue()Ljava/lang/Object;'),
            (f'{LOGIN}/LoginContentKt$$ExternalSyntheticLambda11;->invoke(Ljava/lang/Object;)Ljava/lang/Object;',
             f'check-cast p0, {STATE};',
             f'check-cast p0, {STATE};\ninvoke-static {{p0}}, {GLASS}->toolbar({STATE};)V'),
            # Its opacity is the fourth of the arguments; an 8 in the last says that there is none.
            (GUEST_CARD, 'const/16 v21, 0x8', 'const/16 v21, 0x0'),
            (GUEST_CARD, 'const/16 v18, 0x0\nmove-object/from16 v19, p8',
             f'sget-object v18, {GLASS}->CARDS:{GLASS}\nmove-object/from16 v19, p8'),
            (USER_CARD, 'const/16 v22, 0xc', 'const/16 v22, 0x4'),
            (USER_CARD, 'const/16 v19, 0x0\nmove-object/from16 v20, p7',
             f'sget-object v19, {GLASS}->CARDS:{GLASS}\nmove-object/from16 v20, p7'),
            (TOOLBAR, 'const/16 v9, 0xc\nconst/high16 v4, 0x42000000    # 32.0f\nconst/4 v6, 0x0',
             f'const/16 v9, 0x4\nconst/high16 v4, 0x42000000    # 32.0f\nsget-object v6, {GLASS}->TOOLBAR:{GLASS}'),
        ),
    },
    'PcWayland': {
        'classes.dex': (
            # packages/apps/PcWayland 0001: GTK 4 programs draw with OpenGL. With Vulkan, their default, they start on some
            # graphics chips and never show a window.
            ('Lorg/lineageos/pcwayland/core/Launch;->environment()Ljava/util/Map;',
             'return-object p0',
             """const-string v0, "GSK_RENDERER"
             const-string v1, "gl"
             invoke-interface {p0, v0, v1}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
             invoke-static {p0}, Lorg/barqos/wayland/Look;->add(Ljava/util/Map;)V
             return-object p0"""),
            # packages/apps/PcWayland 0006: the look of the system for Windows and Mac programs as well.
            ('Lorg/lineageos/pcwayland/SettingsSync;->onConfigurationChanged()V', '.registers 1', '.registers 2'),
            ('Lorg/lineageos/pcwayland/SettingsSync;->onConfigurationChanged()V',
             'invoke-direct {p0}, Lorg/lineageos/pcwayland/SettingsSync;->post()V',
             'invoke-direct {p0}, Lorg/lineageos/pcwayland/SettingsSync;->post()V\n'
             'iget-object v0, p0, Lorg/lineageos/pcwayland/SettingsSync;->context:Landroid/content/Context;\n'
             'invoke-static {v0}, Lorg/barqos/wayland/Look;->changed(Landroid/content/Context;)V'),
            # packages/apps/PcWayland 0004: an installer for Windows has a picture in its title bar and in the taskbar.
            ('Lorg/lineageos/pcwayland/WindowActivity;->updateTaskDescription()V',
             'invoke-virtual {v2, v0}, Lorg/lineageos/pcwayland/AppCatalog;->bitmapForAppId(Ljava/lang/String;)Landroid/graphics/Bitmap;\n'
             'move-result-object v0',
             'invoke-virtual {v2, v0}, Lorg/lineageos/pcwayland/AppCatalog;->bitmapForAppId(Ljava/lang/String;)Landroid/graphics/Bitmap;\n'
             'move-result-object v2\n'
             'invoke-static {p0, v2, v0}, Lorg/barqos/wayland/Pictures;->of(Landroid/content/Context;Landroid/graphics/Bitmap;Ljava/lang/String;)'
             'Landroid/graphics/Bitmap;\nmove-result-object v0'),
            # packages/apps/PcWayland 0005: the title bar is light or dark as those of all other apps are, also after a change.
            ('Lorg/lineageos/pcwayland/WindowActivity;->updateTaskDescription()V',
             'invoke-direct {v2, v1, v0}, Landroid/app/ActivityManager$TaskDescription;-><init>(Ljava/lang/String;Landroid/graphics/Bitmap;)V',
             'invoke-direct {v2, v1, v0}, Landroid/app/ActivityManager$TaskDescription;-><init>(Ljava/lang/String;Landroid/graphics/Bitmap;)V\n'
             'invoke-static {p0, v2}, Lorg/barqos/wayland/TitleBar;->follow(Landroid/content/Context;Landroid/app/ActivityManager$TaskDescription;)V'),
            ('Lorg/lineageos/pcwayland/WindowActivity;->onConfigurationChanged(Landroid/content/res/Configuration;)V',
             'invoke-direct {p0}, Lorg/lineageos/pcwayland/WindowActivity;->sendStates()V',
             'invoke-direct {p0}, Lorg/lineageos/pcwayland/WindowActivity;->sendStates()V\n'
             'invoke-static {p0, p1}, Lorg/barqos/wayland/TitleBar;->needs(Landroid/content/Context;Landroid/content/res/Configuration;)Z\n'
             'move-result p1\nif-eqz p1, :barq_same\n'
             'invoke-virtual {p0}, Lorg/lineageos/pcwayland/WindowActivity;->updateTaskDescription()V\n:barq_same'),
            # packages/apps/PcWayland 0007: a window that draws its own title bar moves like all others.
            (f'{WAYLAND}/WaylandView;->startDrag(I{WAYLAND}/TaskBounds;Lkotlin/jvm/functions/Function1;)V',
             f'iput-object v1, p0, {WAYLAND}/WaylandView;->drag:{WAYLAND}/TaskDrag;',
             f"""iput-object v1, p0, {WAYLAND}/WaylandView;->drag:{WAYLAND}/TaskDrag;
             invoke-static {{p0}}, Lorg/barqos/wayland/Drag;->of(Landroid/view/View;)V
             invoke-static/range {{v1 .. v7}}, Lorg/barqos/wayland/Drag;->begin({WAYLAND}/TaskDrag;{WAYLAND}/TaskBounds;IFFFLkotlin/jvm/functions/Function1;)V"""),
            (f'{WAYLAND}/WaylandView;->onDrag({WAYLAND}/TaskDrag;Landroid/view/MotionEvent;)Z',
             'const/4 v0, 0x1',
             f"""const/4 v0, 0x1
             invoke-static {{p1, p2}}, Lorg/barqos/wayland/Drag;->onEvent({WAYLAND}/TaskDrag;Landroid/view/MotionEvent;)Z
             move-result v1
             if-nez v1, :barq_moved"""),
            (f'{WAYLAND}/WaylandView;->onDrag({WAYLAND}/TaskDrag;Landroid/view/MotionEvent;)Z',
             'invoke-interface {p1, v1, v2}, Lkotlin/jvm/functions/Function2;->invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;',
             'invoke-interface {p1, v1, v2}, Lkotlin/jvm/functions/Function2;->invoke(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;\n'
             ':barq_moved'),
            # A maximized window is not one of several for Android: the button in its own title bar did not bring it back.
            (f'{WAYLAND}/TaskBounds;->isMaximized()Z', 'if-eqz v0, :cond_18', 'nop'),
            # packages/apps/PcWayland 0008: a program that asks for the focus and has it changes nothing.
            (f'{WAYLAND}/WindowActivity;->moveTaskToFront()V',
             '.registers 5',
             """.registers 5
             invoke-static {p0}, Lorg/barqos/wayland/Front;->has(Landroid/app/Activity;)Z
             move-result v0
             if-eqz v0, :barq_behind
             return-void
             :barq_behind"""),
            # packages/apps/PcWayland 0009: the whole way of the mouse, and a button that is held belongs to its window.
            (f'{WAYLAND}/WaylandView;->onCapturedPointerEvent(Landroid/view/MotionEvent;)Z',
             'const/16 v0, 0x1b',
             f"""iget v0, p0, {WAYLAND}/WaylandView;->window:I
             invoke-static {{v0, p1}}, Lorg/barqos/wayland/Pointer;->captured(ILandroid/view/MotionEvent;)V
             const/16 v0, 0x1b"""),
            (f'{WAYLAND}/WaylandView;->onMove(Landroid/view/MotionEvent;)V',
             f'iget v0, p0, {WAYLAND}/WaylandView;->window:I',
             f"""iget v0, p0, {WAYLAND}/WaylandView;->window:I
             invoke-static {{p0, v0, p1}}, Lorg/barqos/wayland/Pointer;->moved(Landroid/view/View;ILandroid/view/MotionEvent;)Landroid/view/MotionEvent;
             move-result-object p1"""),
            (f'{WAYLAND}/WaylandView;->onTouchEvent(Landroid/view/MotionEvent;)Z',
             f'invoke-direct {{p0, p1}}, {WAYLAND}/WaylandView;->onButtons(Landroid/view/MotionEvent;)V',
             f"""invoke-direct {{p0, p1}}, {WAYLAND}/WaylandView;->onButtons(Landroid/view/MotionEvent;)V
             invoke-static {{p0, p1}}, Lorg/barqos/wayland/Pointer;->isGone(Landroid/view/View;Landroid/view/MotionEvent;)Z
             move-result v0
             if-eqz v0, :barq_here
             invoke-direct {{p0}}, {WAYLAND}/WaylandView;->onLeave()V
             :barq_here"""),
            # packages/apps/PcWayland 0010: the side buttons of a mouse, and the key for a menu.
            (f'{WAYLAND}/WindowActivity;->onCreate(Landroid/os/Bundle;)V',
             f'iput-object p1, p0, {WAYLAND}/WindowActivity;->view:{WAYLAND}/WaylandView;',
             f"""iput-object p1, p0, {WAYLAND}/WindowActivity;->view:{WAYLAND}/WaylandView;
             invoke-static {{p0}}, Lorg/barqos/wayland/Keys;->listen({WAYLAND}/WindowActivity;)V"""),
            (f'{WAYLAND}/WindowActivity;->sendKey(Landroid/view/KeyEvent;Z)Z',
             'invoke-virtual {p1}, Landroid/view/KeyEvent;->isSystem()Z',
             f"""invoke-static {{p0, p1}}, Lorg/barqos/wayland/Keys;->isOfMouse({WAYLAND}/WindowActivity;Landroid/view/KeyEvent;)Z
             move-result v0
             if-eqz v0, :barq_key
             const/4 v0, 0x1
             return v0
             :barq_key
             invoke-static {{p1}}, Lorg/barqos/wayland/Keys;->isForSystem(Landroid/view/KeyEvent;)Z"""),
            # packages/apps/PcWayland 0020: the language changes while a program is in front. Ctrl+Space is for the programs.
            (f'{WAYLAND}/WindowActivity;->sendKey(Landroid/view/KeyEvent;Z)Z',
             f'iget p0, p0, {WAYLAND}/WindowActivity;->window:I',
             f"""iget v2, p0, {WAYLAND}/WindowActivity;->window:I
             invoke-static {{p0, v2, p1, p2}}, Lorg/barqos/wayland/Typing;->before({WAYLAND}/WindowActivity;ILandroid/view/KeyEvent;Z)V
             iget p0, p0, {WAYLAND}/WindowActivity;->window:I"""),
            (f'{WAYLAND}/WindowActivity;->isLanguageSwitch(Landroid/view/KeyEvent;)Z', 'const/16 v0, 0x3e', 'const/16 v0, -0x1'),
            (f'{WAYLAND}/KeyboardLayouts;->sendKeymap()V',
             f"""invoke-direct {{p0}}, {WAYLAND}/KeyboardLayouts;->physicalKeyboard()Landroid/view/InputDevice;
             move-result-object v0""",
             f"""invoke-direct {{p0}}, {WAYLAND}/KeyboardLayouts;->physicalKeyboard()Landroid/view/InputDevice;
             move-result-object v0
             invoke-static {{v0}}, Lorg/barqos/wayland/Typing;->keyboard(Landroid/view/InputDevice;)Landroid/view/InputDevice;
             move-result-object v0"""),
            # packages/apps/PcWayland 0011: a title that changes all the time.
            (f'{WAYLAND}/WindowHub;->onWindowChanged(ILjava/lang/String;Ljava/lang/String;)V',
             f'invoke-virtual {{v0, p2}}, {WAYLAND}/WindowHub$Record;->setTitle(Ljava/lang/String;)V',
             f"""invoke-static {{v0, p2, p3}}, Lorg/barqos/wayland/Titles;->isSame({WAYLAND}/WindowHub$Record;Ljava/lang/String;Ljava/lang/String;)Z
             move-result v1
             if-eqz v1, :barq_new
             return-void
             :barq_new
             invoke-virtual {{v0, p2}}, {WAYLAND}/WindowHub$Record;->setTitle(Ljava/lang/String;)V"""),
            (f'{WAYLAND}/WindowHub;->onWindowChanged(ILjava/lang/String;Ljava/lang/String;)V',
             f'invoke-virtual {{p0}}, {WAYLAND}/WindowActivity;->updateTaskDescription()V',
             f'invoke-static {{p0}}, Lorg/barqos/wayland/Titles;->changed({WAYLAND}/WindowActivity;)V'),
            (f'{WAYLAND}/AppCatalog;->entries()Ljava/util/List;',
             f'sget-object v0, {WAYLAND}/core/CatalogJson;->INSTANCE:{WAYLAND}/core/CatalogJson;',
             f"""invoke-direct {{p0}}, {WAYLAND}/AppCatalog;->getListFile()Ljava/io/File;
             move-result-object v0
             invoke-static {{v0}}, Lorg/barqos/wayland/Catalog;->read(Ljava/io/File;)Ljava/util/List;
             move-result-object v0
             if-eqz v0, :barq_unread
             return-object v0
             :barq_unread
             sget-object v0, {WAYLAND}/core/CatalogJson;->INSTANCE:{WAYLAND}/core/CatalogJson;"""),
            # packages/apps/PcWayland 0014: a menu that reaches over the edge of its window has one of its own.
            (f'{WAYLAND}/WindowHub;->onWindowMapped(ILjava/lang/String;Ljava/lang/String;IIIZ)V',
             '.registers 21',
             f""".registers 21
             invoke-static/range {{p0 .. p6}}, Lorg/barqos/wayland/Overlays;->mapped({WAYLAND}/WindowHub;ILjava/lang/String;Ljava/lang/String;III)Z
             move-result v0
             if-eqz v0, :barq_window
             return-void
             :barq_window"""),
            (f'{WAYLAND}/WindowHub;->onWindowUnmapped(I)V',
             '.registers 3',
             """.registers 3
             invoke-static {p1}, Lorg/barqos/wayland/Overlays;->unmapped(I)Z
             move-result v0
             if-eqz v0, :barq_window
             return-void
             :barq_window"""),
            (f'{WAYLAND}/WindowHub;->onWindowSized(IIIII)V',
             '.registers 6',
             """.registers 7
             invoke-static {p1, p2, p3}, Lorg/barqos/wayland/Overlays;->sized(III)Z
             move-result v0
             if-eqz v0, :barq_window
             return-void
             :barq_window"""),
            (f'{WAYLAND}/WindowHub;->onCursor(I[IIIIIIII)V',
             '.registers 10',
             """.registers 11
             invoke-static/range {p1 .. p9}, Lorg/barqos/wayland/Overlays;->cursor(I[IIIIIIII)Z
             move-result v0
             if-eqz v0, :barq_window
             return-void
             :barq_window"""),
            # 0014 and packages/apps/PcWayland 0015: "not responding" is said only of a program that does not respond.
            (f'{WAYLAND}/WindowHub;->onWindowChanged(ILjava/lang/String;Ljava/lang/String;)V',
             'invoke-static {p2, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V',
             """invoke-static {p2, v0}, Lkotlin/jvm/internal/Intrinsics;->checkNotNullParameter(Ljava/lang/Object;Ljava/lang/String;)V
             invoke-static {p1, p3}, Lorg/barqos/wayland/Overlays;->changed(ILjava/lang/String;)Z
             move-result v0
             if-nez v0, :barq_done
             invoke-static {p1, p3}, Lorg/barqos/wayland/Answers;->is(ILjava/lang/String;)Z
             move-result v0
             if-eqz v0, :barq_window
             :barq_done
             return-void
             :barq_window"""),
            (f'{WAYLAND}/WindowHub;->requestClose(I)V',
             f'invoke-static {{p1}}, {WAYLAND}/NativeCompositor;->nativeClose(I)V',
             f'invoke-static {{p1}}, Lorg/barqos/wayland/Answers;->asked(I)V\ninvoke-static {{p1}}, {WAYLAND}/NativeCompositor;->nativeClose(I)V'),
            (f'{WAYLAND}/WindowHub;->onCloseUnanswered(I{WAYLAND}/WindowHub$Record;)V',
             '.registers 5',
             f""".registers 5
             invoke-static {{p1, p2}}, Lorg/barqos/wayland/Answers;->came(I{WAYLAND}/WindowHub$Record;)Z
             move-result v0
             if-eqz v0, :barq_silent
             return-void
             :barq_silent"""),
            # packages/apps/PcWayland 0016: a window that its program makes larger stays on the screen.
            (f'{WAYLAND}/TaskFit;->fit()V',
             f"""invoke-virtual {{v0, v1, v2, v3, v4}}, {WAYLAND}/core/WindowPlacement;->resizedBy({WAYLAND}/core/Bounds;II{WAYLAND}/core/Bounds;){WAYLAND}/core/Bounds;
             move-result-object v6""",
             f"""invoke-virtual {{v0, v1, v2, v3, v4}}, {WAYLAND}/core/WindowPlacement;->resizedBy({WAYLAND}/core/Bounds;II{WAYLAND}/core/Bounds;){WAYLAND}/core/Bounds;
             move-result-object v6
             iget-object v0, p0, {WAYLAND}/TaskFit;->task:{WAYLAND}/TaskBounds;
             invoke-static {{v0, v1, v6}}, Lorg/barqos/wayland/Room;->of({WAYLAND}/TaskBounds;{WAYLAND}/core/Bounds;{WAYLAND}/core/Bounds;){WAYLAND}/core/Bounds;
             move-result-object v6"""),
            # packages/apps/PcWayland 0017: a file on a USB drive opens where it is.
            (f'{WAYLAND}/core/OpenWith;->containerPathOf(Ljava/lang/String;Ljava/util/List;Ljava/lang/String;)Ljava/lang/String;',
             f'invoke-direct {{p0, p1}}, {WAYLAND}/core/OpenWith;->normalizedParts(Ljava/lang/String;)Ljava/util/List;',
             f"""invoke-static {{p1}}, Lorg/barqos/wayland/Sticks;->inside(Ljava/lang/String;)Ljava/lang/String;
             move-result-object v0
             if-eqz v0, :barq_storage
             return-object v0
             :barq_storage
             invoke-direct {{p0, p1}}, {WAYLAND}/core/OpenWith;->normalizedParts(Ljava/lang/String;)Ljava/util/List;"""),
            # packages/apps/PcWayland 0018: a program that starts in full screen gets it.
            (f'{WAYLAND}/WindowActivity$setFullscreen$1;->onError(Ljava/lang/Throwable;)V',
             f"""iget-boolean p1, p0, {WAYLAND}/WindowActivity$setFullscreen$1;->$isOn:Z
             if-eqz p1, :cond_16""",
             f"""move-object v0, p1
             iget-boolean p1, p0, {WAYLAND}/WindowActivity$setFullscreen$1;->$isOn:Z
             if-eqz p1, :cond_16
             iget-object p1, p0, {WAYLAND}/WindowActivity$setFullscreen$1;->this$0:{WAYLAND}/WindowActivity;
             invoke-static {{p1, p0, v0}}, Lorg/barqos/wayland/Full;->again({WAYLAND}/WindowActivity;Landroid/os/OutcomeReceiver;Ljava/lang/Throwable;)Z
             move-result p1
             if-eqz p1, :barq_over
             return-void
             :barq_over"""),
            (f'{WAYLAND}/WindowActivity;->setFullscreen(Z)V',
             f'iput-boolean p1, p0, {WAYLAND}/WindowActivity;->isFullscreenRequested:Z',
             f"""invoke-static {{p0}}, Lorg/barqos/wayland/Full;->done(Landroid/app/Activity;)V
             iput-boolean p1, p0, {WAYLAND}/WindowActivity;->isFullscreenRequested:Z"""),
            # packages/apps/PcWayland 0021: choosing a file in a program. The bridge turned the programs of Ubuntu away where the system does not
            # show whose a process is; its number is one of this user's containers by then, and only Ubuntu has the bridge's programs.
            (f'{WAYLAND}/PeerContainers;->containerOf(II)Ljava/lang/String;',
             'const/4 p0, 0x0\nreturn-object p0', 'const-string p0, "ubuntu"\nreturn-object p0'),
            # packages/apps/PcWayland 0019: a sign-in in the browser for Linux goes back to the app that asked for it.
            (f'{WAYLAND}/OpenRequests;->dispatch(Ljava/lang/String;)V',
             'const/16 p0, 0xc8',
             """invoke-static {p1}, Lorg/barqos/wayland/Links;->open(Ljava/lang/String;)Z
             move-result p0
             if-eqz p0, :barq_refused
             return-void
             :barq_refused
             const/16 p0, 0xc8"""),
            # packages/apps/PcWayland 0012: a screen that has not changed.
            (f'{WAYLAND}/DisplaySync;->pushAll()V',
             f'invoke-static/range {{v10 .. v18}}, {WAYLAND}/NativeCompositor;->nativeSetDisplay(IIIFIIIII)V',
             'invoke-static/range {v10 .. v18}, Lorg/barqos/wayland/Displays;->set(IIIFIIIII)V'),
            (f'{WAYLAND}/DisplaySync;->pushAll()V',
             f'invoke-static {{v3}}, {WAYLAND}/NativeCompositor;->nativeRemoveDisplay(I)V',
             'invoke-static {v3}, Lorg/barqos/wayland/Displays;->remove(I)V'),
            # packages/apps/PcWayland 0013: the process of all windows stays when the memory gets short, and sound comes first.
            (f'{WAYLAND}/CompositorService;->onCreate()V',
             f'invoke-direct {{p0}}, {WAYLAND}/CompositorService;->tryStart()V',
             f'invoke-static {{}}, Lorg/barqos/wayland/Keep;->important()V\ninvoke-direct {{p0}}, {WAYLAND}/CompositorService;->tryStart()V'),
            (f'{WAYLAND}/AudioOut;->run()V', '.registers 7', '.registers 7\ninvoke-static {}, Lorg/barqos/wayland/Keep;->sound()V'),
            (f'{WAYLAND}/MicIn;->run()V', '.registers 5', '.registers 5\ninvoke-static {}, Lorg/barqos/wayland/Keep;->sound()V'),
        ),
    },
    'SystemUI': {
        'classes.dex': (
            # frameworks/base 0008: Meta+Space in the list of shortcuts, as what it does.
            ('Lcom/android/systemui/keyboard/shortcut/data/source/SystemShortcutsSource;->shortcutGroups(ILkotlin/coroutines/Continuation;)'
             'Ljava/lang/Object;',
             'const v6, 0x7f13053c', 'const v6, 0x7f1305c4'),
            # frameworks/base 0010: the link with the phone under its own name.
            (None, OLD_LINK, LINK), (None, f'{OLD_LINK}.hub.PhoneHubService', f'{LINK}.hub.PhoneHubService'), OWN_SWITCH,
            (None, 'Unable to load Lineage power menu actions', 'Unable to load the actions of the power menu'),
            # frameworks/base 0015: the cards of new notifications at the end of the bar, which is the left in Arabic.
            (f'{CARDS}->showCard({ENTRY})V',
             'iput v15, v14, Landroid/view/WindowManager$LayoutParams;->gravity:I',
             'invoke-static {v15}, Lorg/barqos/systemui/Sides;->of(I)I\nmove-result v15\n'
             'iput v15, v14, Landroid/view/WindowManager$LayoutParams;->gravity:I'),
            (f'{CARDS}->showCard({ENTRY})V',
             'invoke-virtual {v10, v1}, Landroid/widget/FrameLayout;->setTranslationX(F)V',
             'invoke-static {v1}, Lorg/barqos/systemui/Sides;->slide(F)F\nmove-result v1\n'
             'invoke-virtual {v10, v1}, Landroid/widget/FrameLayout;->setTranslationX(F)V'),
            (f'{CARDS}->hideCard(Ljava/lang/String;)V',
             'invoke-virtual {v2, v1}, Landroid/view/ViewPropertyAnimator;->translationX(F)Landroid/view/ViewPropertyAnimator;',
             'invoke-static {v1}, Lorg/barqos/systemui/Sides;->slide(F)F\nmove-result v1\n'
             'invoke-virtual {v2, v1}, Landroid/view/ViewPropertyAnimator;->translationX(F)Landroid/view/ViewPropertyAnimator;'),
        ),
        'classes2.dex': (
            # frameworks/base 0020: a recording of the screen begins although the usual folder is gone.
            ('Lcom/android/systemui/screenrecord/ScreenMediaRecorder;->save(Landroid/net/Uri;)Lcom/android/systemui/screenrecord/ScreenMediaRecorder$SavedRecording;',
             'iget-object v4, p0, Lcom/android/systemui/screenrecord/ScreenMediaRecorder;->mContext:Landroid/content/Context;\ninvoke-virtual {v4}, Landroid/content/Context;->getCacheDir()Ljava/io/File;',
             'iget-object v4, p0, Lcom/android/systemui/screenrecord/ScreenMediaRecorder;->mContext:Landroid/content/Context;\ninvoke-static {v4}, Lorg/barqos/systemui/Recordings;->folder(Landroid/content/Context;)Ljava/io/File;'),
            ('Lcom/android/systemui/screenrecord/ScreenMediaRecorder;->start()V',
             'iget-object v4, v0, Lcom/android/systemui/screenrecord/ScreenMediaRecorder;->mContext:Landroid/content/Context;\ninvoke-virtual {v4}, Landroid/content/Context;->getCacheDir()Ljava/io/File;',
             'iget-object v4, v0, Lcom/android/systemui/screenrecord/ScreenMediaRecorder;->mContext:Landroid/content/Context;\ninvoke-static {v4}, Lorg/barqos/systemui/Recordings;->folder(Landroid/content/Context;)Ljava/io/File;'),
            ('Lcom/android/systemui/screenrecord/ScreenMediaRecorder;->start()V',
             'iget-object v5, v0, Lcom/android/systemui/screenrecord/ScreenMediaRecorder;->mContext:Landroid/content/Context;\ninvoke-virtual {v5}, Landroid/content/Context;->getCacheDir()Ljava/io/File;',
             'iget-object v5, v0, Lcom/android/systemui/screenrecord/ScreenMediaRecorder;->mContext:Landroid/content/Context;\ninvoke-static {v5}, Lorg/barqos/systemui/Recordings;->folder(Landroid/content/Context;)Ljava/io/File;'),
            # frameworks/base 0016: the list of notifications opens in its panel. Its place, counted from the left of the screen, was
            # taken for one from the right in Arabic: the list was on the other side of the screen until the panel had opened.
            (f'{STACK}/SharedNotificationContainerViewModel$configurationBasedDimensions$4;->invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;',
             f'sget-object p0, {STACK}/SharedNotificationContainerViewModel$HorizontalPosition$EdgeToEdge;->INSTANCE:'
             f'{STACK}/SharedNotificationContainerViewModel$HorizontalPosition$EdgeToEdge;',
             f"""invoke-static {{v2, v3}}, Lorg/barqos/systemui/Sides;->start(II)I
             move-result p1
             invoke-static {{v2, v3}}, Lorg/barqos/systemui/Sides;->end(II)I
             move-result v3
             move v2, p1
             sget-object p0, {STACK}/SharedNotificationContainerViewModel$HorizontalPosition$EdgeToEdge;->INSTANCE:"""
             f'{STACK}/SharedNotificationContainerViewModel$HorizontalPosition$EdgeToEdge;'),
            # frameworks/base 0013: the date in the bar is made again from time to time: a change of the language can come before the
            # texts have changed, and it stayed in the old one.
            ('Lcom/android/systemui/statusbar/policy/VariableDateViewController$intentReceiver$1;->onReceive('
             'Landroid/content/Context;Landroid/content/Intent;)V', 'if-nez v0, :cond_14', 'goto :cond_14'),
            # frameworks/base 0011: the tool for screenshots stays out of its own screenshots.
            ('Lcom/android/systemui/screencapture/record/largescreen/ui/viewmodel/PreCaptureViewModel;->hideUi()V',
             '.registers 3', '.registers 3\ninvoke-static {}, Lorg/barqos/systemui/Captures;->leaveOut()V'),
        ),
        'classes3.dex': (
            (None, *(f'Internal error: failed to encode \\"{address}\\"' for address in PHONE_APP)),
            # frameworks/base 0012: the taskbar keeps the open programs on a slow computer.
            (f'{SHELL}/common/ExternalInterfaceBinder;->executeRemoteCallWithTaskPermission({SHELL}/common/RemoteCallable;Ljava/lang/String;'
             'Ljava/util/function/Consumer;Z)V',
             f'invoke-interface {{p1, p3}}, {SHELL}/common/ShellExecutor;->executeBlocking(Ljava/lang/Runnable;)V',
             'invoke-static {p1, p3}, Lorg/barqos/systemui/Calls;->run(Ljava/util/concurrent/Executor;Ljava/lang/Runnable;)V'),
            # The desktop stays the desktop when someone signs in.
            (f'{CONTROLLER[:-1]}$1;->run()V',
             f"""invoke-virtual {{v0, v1}}, {SHELL}/sysui/ShellController;->addUserChangeListener({SHELL}/sysui/UserChangeListener;)V
             return-void""",
             f"""invoke-virtual {{v0, v1}}, {SHELL}/sysui/ShellController;->addUserChangeListener({SHELL}/sysui/UserChangeListener;)V
             invoke-static {{p0}}, Lorg/barqos/systemui/DisplayModeKeeper;->watch({CONTROLLER})V
             return-void"""),
            # frameworks/base 0017: a window that says itself where it wants to be is there at once.
            (f'{REQUESTS}->handleRequest(Landroid/os/IBinder;Landroid/window/TransitionRequestInfo;)Landroid/window/WindowContainerTransaction;',
             'invoke-virtual {v0}, Landroid/window/TransitionRequestInfo$RequestedLocation;->getDisplayId()I',
             'invoke-static/range {p1 .. p2}, Lorg/barqos/systemui/Slide;->expect(Landroid/os/IBinder;Landroid/window/TransitionRequestInfo;)V\n'
             'invoke-virtual {v0}, Landroid/window/TransitionRequestInfo$RequestedLocation;->getDisplayId()I'),
            (f'{TASKS}->handleFreeformTaskPlacement(Landroid/app/ActivityManager$RunningTaskInfo;Landroid/os/IBinder;ILjava/lang/Integer;'
             f'Landroid/graphics/Rect;I{SHELL}/desktopmode/DesktopModeEventLogger$Companion$EnterReason;Z)Landroid/window/WindowContainerTransaction;',
             'const-string v0, "handleFreeformTaskPlacement decided placement bounds to be %s"',
             """invoke-static {v14, v7}, Lorg/barqos/systemui/Slide;->place(Landroid/graphics/Rect;Landroid/app/ActivityManager$RunningTaskInfo;)Landroid/graphics/Rect;
             move-result-object v14
             const-string v0, "handleFreeformTaskPlacement decided placement bounds to be %s"
             """),
            (f'{REQUESTS}->startAnimation(Landroid/os/IBinder;Landroid/window/TransitionInfo;Landroid/view/SurfaceControl$Transaction;'
             f'Landroid/view/SurfaceControl$Transaction;{SHELL}/transition/Transitions$TransitionFinishCallback;)Z',
             'const/4 p0, 0x0',
             f"""invoke-static/range {{p1 .. p5}}, Lorg/barqos/systemui/Slide;->play(Landroid/os/IBinder;Landroid/window/TransitionInfo;Landroid/view/SurfaceControl$Transaction;Landroid/view/SurfaceControl$Transaction;{SHELL}/transition/Transitions$TransitionFinishCallback;)Z
             move-result p0"""),
            # A window whose app starts again on the next screen keeps its place.
            (f'{TASKS[:-1]}$$ExternalSyntheticLambda8;->invoke(Ljava/lang/Object;)Ljava/lang/Object;',
             """invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J
             move-result-wide v5""",
             f"""invoke-static {{}}, Landroid/os/SystemClock;->uptimeMillis()J
             move-result-wide v5
             invoke-static {{p0, p1}}, Lorg/barqos/systemui/Displays;->onRequest({TASKS}Landroid/app/ActivityManager$RunningTaskInfo;)V"""),
            # frameworks/base 0004: the buttons of a window in the color its app asks for.
            (f'{HEADER};->bindData({HEADER}$HeaderData;)V',
             'move-object/from16 v0, p0',
             f"""invoke-static/range {{p0 .. p0}}, Lorg/barqos/systemui/Colors;->keep({HEADER};)V
             move-object/from16 v0, p0"""),
        ),
    },
    'Settings': {
        'classes2.dex': (
            # packages/apps/Settings 0002: a search that fails gives no list, and must not take the page along.
            (f'{LOCALES}->publishResults(Ljava/lang/CharSequence;Landroid/widget/Filter$FilterResults;)V',
             '.registers 4',
             """.registers 4
             iget-object v0, p2, Landroid/widget/Filter$FilterResults;->values:Ljava/lang/Object;
             if-nez v0, :found
             return-void
             :found"""),
            OWN_SWITCH,       # packages/apps/Settings 0006
            # packages/apps/Settings 0003: the name of one's own DNS provider stays when Cloudflare's takes its place.
            (f'{DNS}->onBindDialogView(Landroid/view/View;)V',
             """invoke-static {v0}, Landroid/net/ConnectivitySettingsManager;->getPrivateDnsHostname(Landroid/content/Context;)Ljava/lang/String;
             move-result-object v2""",
             """invoke-static {v0}, Lorg/barqos/settings/Dns;->own(Landroid/content/Context;)Ljava/lang/String;
             move-result-object v2"""),
            (f'{DNS}->doSaveButton()V',
             'const/4 v3, 0x4\nif-ne v1, v3, :cond_71',
             """const/4 v3, 0x4
             if-ne v1, v3, :cond_71
             invoke-static {v0}, Lorg/barqos/settings/Dns;->keep(Landroid/content/Context;)V"""),
            # packages/apps/Settings 0004: a battery's numbers below 1 mAh are no capacity.
            ('Lcom/android/settings/deviceinfo/batteryinfo/BatteryMaximumCapacityPreferenceController;->getSummary()Ljava/lang/CharSequence;',
             'if-lez v1, :cond_33\nif-lez v0, :cond_33\ndiv-int/lit16 v1, v1, 0x3e8\ndiv-int/lit16 v0, v0, 0x3e8',
             'div-int/lit16 v1, v1, 0x3e8\ndiv-int/lit16 v0, v0, 0x3e8\nif-lez v1, :cond_33\nif-lez v0, :cond_33'),
            # packages/apps/Settings 0005: a profile's number is not the place of its tab.
            *((f'{TABS};->getTabId(Landroid/app/Activity;Landroid/os/Bundle;)I', old, new) for old, new in (
                ('.registers 7', '.registers 8\nmove-object v4, p0'),
                ('if-eqz p2, :cond_2f\nreturn v1', 'if-eqz p2, :cond_2f\nmove v0, v1\ngoto :place'),
                ('if-eqz p0, :cond_40\nreturn v0', 'if-eqz p0, :cond_40\ngoto :place'),
                ('if-eqz p2, :cond_53\nreturn v1', 'if-eqz p2, :cond_53\nmove v0, v1\ngoto :place'),
                ('if-eqz p0, :cond_64\nreturn v0', f"""if-eqz p0, :cond_64
                 :place
                 iget-object p0, v4, {TABS};->mViewPager:Landroidx/viewpager2/widget/ViewPager2;
                 invoke-virtual {{p0}}, Landroidx/viewpager2/widget/ViewPager2;->getAdapter()Landroidx/recyclerview/widget/RecyclerView$Adapter;
                 move-result-object p0
                 check-cast p0, {TABS}$ViewPagerAdapter;
                 invoke-static {{p0, v0}}, {TABS}$ViewPagerAdapter;->-$$Nest$mgetPositionForProfileTab({TABS}$ViewPagerAdapter;I)I
                 move-result p0
                 return p0"""))),
        ),
        'classes3.dex': (
            # frameworks/base 0005: overlays, which only change how others look, are not in the lists of apps.
            (f'{APP_LIST}->isInAppList({APP_INFO}ZLjava/util/Set;[Ljava/lang/String;)Z',
             'const/4 p0, 0x0\nif-nez p2, :cond_a',
             f"""invoke-virtual {{p1}}, {APP_INFO}->isResourceOverlay()Z
             move-result p0
             if-eqz p0, :no_overlay
             const/4 p0, 0x0
             return p0
             :no_overlay
             const/4 p0, 0x0
             if-nez p2, :cond_a"""),
            (f'{APPS_STATE}->doResumeIfNeededLocked()V',
             f'check-cast v3, {APP_INFO}\niget-boolean v5, v3, {APP_INFO}->enabled:Z',
             f"""check-cast v3, {APP_INFO}
             invoke-virtual {{v3}}, {APP_INFO}->isResourceOverlay()Z
             move-result v5
             if-nez v5, :overlay
             iget-boolean v5, v3, {APP_INFO}->enabled:Z"""),
            (f'{APPS_STATE}->doResumeIfNeededLocked()V',
             f'const/4 v6, 0x3\nif-eq v5, v6, :cond_da',
             f'const/4 v6, 0x3\nif-eq v5, v6, :cond_da\n:overlay'),
        ),
    },
    'Launcher3QuickStep': {
        'classes.dex': (
            OWN_SWITCH,
            # The installer's icon on the desktop of the USB stick; and packages/apps/Launcher3 0004: apps that start in the background.
            (f'{LAUNCHER}/Launcher;->finishBindingItems({LAUNCHER}/util/IntSet;)V',
             '.registers 3',
             f""".registers 3
             invoke-static {{p0}}, Lorg/barqos/launcher/DesktopIcons;->addInstaller({LAUNCHER}/Launcher;)V
             invoke-static {{p0}}, Lorg/barqos/launcher/DesktopIcons;->speakTheLanguage({LAUNCHER}/Launcher;)V
             invoke-static {{p0}}, Lorg/barqos/launcher/MinimizeReceiver;->listen(Landroid/content/Context;)V"""),
            # packages/apps/Launcher3 0005: in a language from right to left the icons of the desktop begin at the right, and go back
            # to the left with a language from left to right. The launcher knows that for its folders already; the desktop's pages
            # (container 0) now ask for it, and what turns their places into pixels and back follows.
            (f'{CELLS}-><init>(Landroid/content/Context;Landroid/util/AttributeSet;I)V',
             f'iput-object v6, p0, {CELLS}->mShortcutsAndWidgets:{LAUNCHER}/ShortcutAndWidgetContainer;',
             f"""iput-object v6, p0, {CELLS}->mShortcutsAndWidgets:{LAUNCHER}/ShortcutAndWidgetContainer;
             if-nez p2, :not_desktop
             const/4 p2, 0x1
             iput-boolean p2, v6, {LAUNCHER}/ShortcutAndWidgetContainer;->mInvertIfRtl:Z
             :not_desktop"""),
            (f'{CELLS}->cellToRect(IIIILandroid/graphics/Rect;)V',
             '.registers 11',
             f""".registers 11
             {IS_MIRRORED}
             if-eqz v0, :as_it_is
             iget v0, p0, {CELLS}->mCountX:I
             sub-int/2addr v0, p1
             sub-int p1, v0, p3
             :as_it_is"""),
            (f'{CELLS}->pointToCellExact(II[I)V',
             '.registers 8',
             f""".registers 8
             {IS_MIRRORED}
             if-eqz v0, :as_it_is
             invoke-virtual {{p0}}, Landroid/view/ViewGroup;->getWidth()I
             move-result v0
             sub-int p1, v0, p1
             :as_it_is"""),
        ),
        'classes2.dex': (
            # packages/apps/Launcher3 0008: the start key belongs to the taskbar that is there. While the computer starts, the system's
            # bar connects to the launcher several times. What was left of an earlier connection could take the key after the last one
            # had it, and then nothing opened. This is null as soon as a connection has ended.
            (f'{START_KEY}->updateSystemAction()V',
             f'iget-boolean v0, p0, {START_KEY}->isSetupUiVisible:Z',
             f"""iget-object v0, p0, {START_KEY}->onSettingsChangeSafeCloseable:{LAUNCHER}/util/SafeCloseable;
             if-eqz v0, :gone
             iget-boolean v0, p0, {START_KEY}->isSetupUiVisible:Z"""),
            (f'{START_KEY}->updateSystemAction()V',
             'if-ne v0, v1, :cond_27',
             'if-ne v0, v1, :cond_27\n:gone'),
            # frameworks/libs/systemui 0002: the day on the calendar's icon in the digits of the system.
            (f'{LAUNCHER}/icons/IconProvider;->loadCalendarDrawable(I{LAUNCHER}/icons/IconProvider$ThemeData;)Landroid/graphics/drawable/Drawable;',
             'invoke-virtual {v0, p0, p1, v1}, Landroid/content/res/Resources;->getDrawableForDensity(IILandroid/content/res/Resources$Theme;)'
             'Landroid/graphics/drawable/Drawable;\nmove-result-object p0',
             'invoke-virtual {v0, p0, p1, v1}, Landroid/content/res/Resources;->getDrawableForDensity(IILandroid/content/res/Resources$Theme;)'
             'Landroid/graphics/drawable/Drawable;\nmove-result-object p0\n'
             'invoke-static {p0}, Lorg/barqos/launcher/Day;->withDigits(Landroid/graphics/drawable/Drawable;)Landroid/graphics/drawable/Drawable;\n'
             'move-result-object p0'),
            OWN_SWITCH,
            (f'{LAUNCHER}/model/LoaderTask;->loadWorkspaceImpl(Ljava/util/List;Ljava/lang/String;{LAUNCHER}/model/LoaderMemoryLogger;'
             f'{LAUNCHER}/backuprestore/LauncherRestoreEventLogger;)V',
             'const-string v2, "loadWorkspace: Packages with active install/update sessions: "',
             'invoke-static {}, Lorg/barqos/launcher/Chrome;->takeOver()V\n'
             'const-string v2, "loadWorkspace: Packages with active install/update sessions: "'),
            # The first icons of a new desktop stay.
            (f'{LAUNCHER}/model/LoaderTask;->loadWorkspaceImpl(Ljava/util/List;Ljava/lang/String;{LAUNCHER}/model/LoaderMemoryLogger;'
             f'{LAUNCHER}/backuprestore/LauncherRestoreEventLogger;)V',
             f"""sget-object v7, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;
             invoke-virtual {{v0, v6, v7}}, {LAUNCHER}/LauncherPrefs;->put({LAUNCHER}/Item;Ljava/lang/Object;)V""",
             f"""sget-object v7, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;
             invoke-virtual {{v0, v6, v7}}, {LAUNCHER}/LauncherPrefs;->put({LAUNCHER}/Item;Ljava/lang/Object;)V
             invoke-static {{v0}}, Lorg/barqos/launcher/DesktopIcons;->keepFirst({LAUNCHER}/LauncherPrefs;)V"""),
            # packages/apps/Launcher3 0003: the icon of a Linux or Windows program has no second, small one on it.
            (f'{LAUNCHER}/icons/IconCache;->getShortcutIcon({LAUNCHER}/model/data/ItemInfoWithIcon;{LAUNCHER}/icons/CacheableShortcutInfo;'
             f'{LAUNCHER}/icons/cache/CacheLookupFlag;)V',
             f'invoke-virtual {{v0, p2, p3}}, {LAUNCHER}/icons/IconCache;->getShortcutInfoBadge(Landroid/content/pm/ShortcutInfo;'
             f'{LAUNCHER}/icons/cache/CacheLookupFlag;){LAUNCHER}/icons/BitmapInfo;',
             f"""invoke-virtual {{p2}}, Landroid/content/pm/ShortcutInfo;->getPackage()Ljava/lang/String;
             move-result-object v1
             const-string v3, "org.lineageos.pcwayland"
             invoke-virtual {{v3, v1}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
             move-result v1
             if-nez v1, :plain
             invoke-virtual {{v0, p2, p3}}, {LAUNCHER}/icons/IconCache;->getShortcutInfoBadge(Landroid/content/pm/ShortcutInfo;{LAUNCHER}/icons/cache/CacheLookupFlag;){LAUNCHER}/icons/BitmapInfo;"""),
            (f'{LAUNCHER}/icons/IconCache;->getShortcutIcon({LAUNCHER}/model/data/ItemInfoWithIcon;{LAUNCHER}/icons/CacheableShortcutInfo;'
             f'{LAUNCHER}/icons/cache/CacheLookupFlag;)V',
             f'iput-object p0, p1, {LAUNCHER}/model/data/ItemInfoWithIcon;->bitmap:{LAUNCHER}/icons/BitmapInfo;',
             f':plain\niput-object p0, p1, {LAUNCHER}/model/data/ItemInfoWithIcon;->bitmap:{LAUNCHER}/icons/BitmapInfo;'),
            # packages/apps/Launcher3 0010: what does not fit on the disk is not begun.
            (f'{LAUNCHER}/homescreenfiles/HomeScreenFilesMediaStoreProvider;->copyFileToHomeScreen(Ljava/io/File;Landroid/net/Uri;'
             f'{LAUNCHER}/homescreenfiles/HomeScreenFilesUpdate$Extras;Ljava/lang/String;)Z',
             '.registers 11',
             """.registers 11
             invoke-static {p1}, Lorg/barqos/launcher/Room;->isShort(Ljava/io/File;)Z
             move-result v0
             if-eqz v0, :fits
             const/4 v0, 0x0
             return v0
             :fits"""),
            # packages/apps/Launcher3 0009: Google Chrome of the Ubuntu part and the app that stands for it are one.
            (f'{LAUNCHER}/icons/IconProvider;->getIcon(Landroid/content/pm/PackageItemInfo;Landroid/content/pm/ApplicationInfo;I)'
             'Landroid/graphics/drawable/Drawable;',
             '.registers 7',
             f""".registers 7
             iget-object v0, p0, {LAUNCHER}/icons/IconProvider;->mContext:Landroid/content/Context;
             invoke-static {{v0, p1, p3}}, Lorg/barqos/launcher/Chrome;->icon(Landroid/content/Context;Landroid/content/pm/PackageItemInfo;I)Landroid/graphics/drawable/Drawable;
             move-result-object v0
             if-eqz v0, :not_chrome
             return-object v0
             :not_chrome"""),
            (f'{LAUNCHER}/model/LinuxApps;->reload(Landroid/content/Context;{LAUNCHER}/icons/IconCache;{LAUNCHER}/model/AllAppsList;Landroid/os/UserHandle;)V',
             'invoke-virtual {v4}, Landroid/content/pm/ShortcutInfo;->isEnabled()Z',
             'invoke-static {v4}, Lorg/barqos/launcher/Chrome;->isListed(Landroid/content/pm/ShortcutInfo;)Z'),
            (f'{LAUNCHER}/model/LinuxApps;->keyOf(Ljava/lang/String;)Ljava/lang/String;',
             'return-object p0',
             'invoke-static {p0}, Lorg/barqos/launcher/Chrome;->keyOf(Ljava/lang/String;)Ljava/lang/String;\nmove-result-object p0\nreturn-object p0'),
            # packages/apps/Launcher3 0002: a Linux or Windows program's window has its own icon in the taskbar from the first moment.
            ('Lcom/android/quickstep/TaskIconCache;->getBitmapInfo(Lcom/android/systemui/shared/recents/model/Task;)Lcom/android/launcher3/icons/BitmapInfo;',
             'invoke-direct {p0, v0, v3}, Lcom/android/quickstep/TaskIconCache;->getIcon(Landroid/app/ActivityManager$TaskDescription;I)'
             'Landroid/graphics/Bitmap;\nmove-result-object v3',
             """invoke-direct {p0, v0, v3}, Lcom/android/quickstep/TaskIconCache;->getIcon(Landroid/app/ActivityManager$TaskDescription;I)Landroid/graphics/Bitmap;
             move-result-object v3
             if-nez v3, :has_icon
             iget-object v4, p0, Lcom/android/quickstep/TaskIconCache;->context:Landroid/content/Context;
             invoke-static {v4, p1}, Lorg/barqos/launcher/WindowIcons;->of(Landroid/content/Context;Lcom/android/systemui/shared/recents/model/Task$TaskKey;)Landroid/graphics/Bitmap;
             move-result-object v3
             if-eqz v3, :has_icon
             # On white, as it is when the window tells its icon itself.
             new-instance v0, Landroid/app/ActivityManager$TaskDescription;
             invoke-direct {v0}, Landroid/app/ActivityManager$TaskDescription;-><init>()V
             :has_icon"""),
            # The left edge of a widget on a mirrored desktop is the end of its row, so pulling at it makes it longer there.
            (f'{RESIZE}->resizeWidgetIfNeeded({EDGE}{EDGE}IIZ)V',
             '.registers 35',
             f""".registers 35
             move-object/from16 v0, p0
             iget-object v0, v0, {RESIZE}->cellLayout:{CELLS}
             invoke-virtual {{v0}}, {CELLS}->getShortcutsAndWidgets(){LAUNCHER}/ShortcutAndWidgetContainer;
             move-result-object v0
             invoke-virtual {{v0}}, {LAUNCHER}/ShortcutAndWidgetContainer;->invertLayoutHorizontally()Z
             move-result v0
             if-eqz v0, :as_it_is
             move/from16 v0, p3
             neg-int v0, v0
             move/from16 p3, v0
             move-object/from16 v0, p1
             sget-object v1, {EDGE}->Left:{EDGE}
             sget-object v2, {EDGE}->Right:{EDGE}
             if-ne v0, v1, :not_left
             move-object/from16 p1, v2
             goto :as_it_is
             :not_left
             if-ne v0, v2, :as_it_is
             move-object/from16 p1, v1
             :as_it_is"""),
            (f'{RESIZE}->canExpandInDirection(II)Z',
             '.registers 10',
             f""".registers 10
             iget-object v0, p0, {RESIZE}->cellLayout:{CELLS}
             invoke-virtual {{v0}}, {CELLS}->getShortcutsAndWidgets(){LAUNCHER}/ShortcutAndWidgetContainer;
             move-result-object v0
             invoke-virtual {{v0}}, {LAUNCHER}/ShortcutAndWidgetContainer;->invertLayoutHorizontally()Z
             move-result v0
             if-eqz v0, :as_it_is
             neg-int p1, p1
             :as_it_is"""),
            # packages/apps/Launcher3 0006: the same order for the pinned apps of the taskbar, the first is beside the Start button.
            (f'{BAR}->updateItems([{INFO}Ljava/util/List;Ljava/util/List;Z)V',
             f'check-cast p1, [{INFO}',
             f"""check-cast p1, [{INFO}
             iget-boolean v0, p0, {BAR}->mIsRtl:Z
             invoke-static {{p1, v0}}, {ORDER}->ofViews([{INFO}Z)[{INFO}
             move-result-object p1"""),
            (f'{BAR}->updateHotseatItems([{INFO}Z)V',
             f'invoke-virtual {{v9, v5}}, {LAUNCHER}/taskbar/TaskbarOverflowView;->setItems(Ljava/util/List;)V',
             f"""iget-boolean v11, v0, {BAR}->mIsRtl:Z
             invoke-static {{v5, v11}}, {ORDER}->ofMenu(Ljava/util/List;Z)Ljava/util/List;
             move-result-object v5
             invoke-virtual {{v9, v5}}, {LAUNCHER}/taskbar/TaskbarOverflowView;->setItems(Ljava/util/List;)V"""),
            (f'{BAR}->rearrangeItemsForDrag()V',
             '.registers 6',
             f""".registers 6
             iget-boolean v0, p0, {BAR}->mIsRtl:Z
             if-eqz v0, :as_it_is
             return-void
             :as_it_is"""),
            (f'{BAR_DRAG}->calculateGhostViewIndex(I)I',
             f"""invoke-static {{v0}}, {BAR}->-$$Nest$fgetmIsRtl({BAR})Z
             move-result v0
             const/4 v1, -0x1""",
             f"""invoke-static {{v0}}, {BAR}->-$$Nest$fgetmIsRtl({BAR})Z
             move-result v0
             const/4 v1, -0x1
             if-eqz v0, :as_it_is
             move v0, v1
             goto :mirrored
             :as_it_is"""),
            (f'{BAR_DRAG}->calculateGhostViewIndex(I)I',
             'if-ne v0, v1, :cond_2b', ':mirrored\nif-ne v0, v1, :cond_2b'),
            (f'{BAR_DRAG}->calculateDropIndexInContainer(II)I',
             '.registers 8',
             f""".registers 8
             iget-object v0, p0, {BAR_DRAG}->this$0:{BAR}
             invoke-static {{v0}}, {BAR}->-$$Nest$fgetmIsRtl({BAR})Z
             move-result v1
             if-eqz v1, :as_it_is
             invoke-static {{v0, p1, p2}}, {ORDER}->childAt(Landroid/view/ViewGroup;II)I
             move-result v0
             return v0
             :as_it_is"""),
        ),
    },
    'LineageSetupWizard': {
        'classes.dex': (
            # packages/apps/SetupWizard 0005: the USB stick starts on the desktop, on a slow computer too.
            ('Lorg/lineageos/setupwizard/SetupWizardActivity;->onCreate(Landroid/os/Bundle;)V',
             'invoke-super {p0, p1}, Landroidx/fragment/app/FragmentActivity;->onCreate(Landroid/os/Bundle;)V',
             """invoke-super {p0, p1}, Landroidx/fragment/app/FragmentActivity;->onCreate(Landroid/os/Bundle;)V
             invoke-static {p0}, Lorg/barqos/setup/Live;->leave(Landroid/app/Activity;)Z
             move-result v0
             if-eqz v0, :installed
             return-void
             :installed"""),
            # packages/apps/SetupWizard 0003 and 0011: Arabic and English first, names in both languages; and Google's apps come
            # from the App center, not from our list of updates, which does not have them.
            (f'{LANGUAGES}->findLanguages(Landroid/content/Context;)Ljava/util/List;',
             'return-object v0',
             """invoke-static {v0}, Lorg/barqos/setup/Languages;->arrange(Ljava/util/List;)Ljava/util/List;
             move-result-object v0
             return-object v0"""),
            # The language is the chosen one with either kind of digits (ar-EG-u-nu-latn).
            (f'{LANGUAGES}->readCurrentTag()Ljava/lang/String;',
             'invoke-static {}, Ljava/util/Locale;->getDefault()Ljava/util/Locale;\nmove-result-object p0',
             'invoke-static {}, Ljava/util/Locale;->getDefault()Ljava/util/Locale;\nmove-result-object p0\n'
             'invoke-virtual {p0}, Ljava/util/Locale;->stripExtensions()Ljava/util/Locale;\nmove-result-object p0'),
            (f'{SETUP}/backend/GoogleAppsBackend;->installIntent()Landroid/content/Intent;',
             'const-string v0, "org.lineageos.pcinstaller"', 'const-string v0, "org.barqos.apps"'),
            # packages/apps/SetupWizard 0004: no switch for statistics, which would go to the makers of the base.
            ('Lorg/lineageos/setupwizard/pc/ui/InfoPagesKt;->$r8$lambda$3O2PkH4ycjhonnQpg8ibEXsr8zk('
             'Lorg/lineageos/setupwizard/pc/PcSetupViewModel;Landroidx/compose/runtime/Composer;I)Lkotlin/Unit;',
             'const v1, 0x7f1203ea', 'goto :without_statistics\nconst v1, 0x7f1203ea'),
            # packages/apps/SetupWizard 0010: no Wi-Fi networks for a location service before the person says so.
            (f'{SETUP}/PcSetupViewModel;-><init>(Landroid/app/Application;)V',
             'sget-object p1, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;', 'sget-object p1, Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;'),
            # packages/apps/SetupWizard 0007: the row above the chosen language can be seen.
            (f'{SETUP}/ui/SearchListKt$SearchList$2$1;->invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;',
             ':goto_43', ':goto_43\nadd-int/lit8 v5, v5, -0x1'),
            # packages/apps/SetupWizard 0008: the language brings the time zone of its country and the word for the owner.
            (f'{SETUP}/PcSetupViewModel;->chooseLanguage(Ljava/lang/String;)V', '.registers 2', '.registers 3'),
            (f'{SETUP}/PcSetupViewModel;->chooseLanguage(Ljava/lang/String;)V',
             f'invoke-direct {{p0, p1}}, {SETUP}/PcSetupViewModel;->setLanguageTag(Ljava/lang/String;)V',
             f"""invoke-direct {{p0, p1}}, {SETUP}/PcSetupViewModel;->setLanguageTag(Ljava/lang/String;)V
             iget-object v0, p0, {SETUP}/PcSetupViewModel;->context:Landroid/app/Application;
             invoke-static {{p0, v0, p1}}, Lorg/barqos/setup/Places;->follow({SETUP}/PcSetupViewModel;Landroid/content/Context;Ljava/lang/String;)V"""),
            (f'{SETUP}/backend/TimeBackend;->findZones(Landroid/content/Context;)Ljava/util/List;',
             'return-object p0',
             """invoke-static {p0}, Lorg/barqos/setup/Places;->nearFirst(Ljava/util/List;)Ljava/util/List;
             move-result-object p0
             return-object p0"""),
            ('Lorg/lineageos/setupwizard/pc/ui/InfoPagesKt;->$r8$lambda$3O2PkH4ycjhonnQpg8ibEXsr8zk('
             'Lorg/lineageos/setupwizard/pc/PcSetupViewModel;Landroidx/compose/runtime/Composer;I)Lkotlin/Unit;',
             'invoke-static {}, Landroidx/compose/runtime/ComposerKt;->isTraceInProgress()Z\nmove-result v0\nif-eqz v0, :cond_fa',
             """:without_statistics
             invoke-static {}, Landroidx/compose/runtime/ComposerKt;->isTraceInProgress()Z
             move-result v0
             if-eqz v0, :cond_fa"""),
        ),
    },
}

# Texts of programs that are not compiled here, for others that are not longer. {file: ((old, new), ...)}
# The first lines of every report about a crash, and the folder in which somebody built the graphics driver.
CRASH_REPORT = (b"LineageOS Version: '%s'", b"Barq OS version: '%s'"),
BUILDER = (b'/home/mateusseiboth/', b'/home/barq-os-build/'),
# Who made a program, for apps that ask. The last two are copied with their length, so they keep it.
MAKER = (b'LineageOS for PCs', b'Barq OS'),
TEXTS = {
    **dict.fromkeys(('system/bin/bootstrap/linker', 'system/bin/bootstrap/linker64', 'system/bin/pbtombstone'), CRASH_REPORT),
    **dict.fromkeys(('system/vendor/lib/hw/vulkan.nouveau.so', 'system/vendor/lib64/hw/vulkan.nouveau.so'), BUILDER),
    **dict.fromkeys(('system/vendor/lib/hw/vulkan.pc.so', 'system/vendor/lib64/hw/vulkan.pc.so', 'system/system_ext/pc-x11/bin/pc-notifications'), MAKER),
    'system/system_ext/lib64/libpcwayland_jni.so': ((b'LineageOS', b'Barq OS'),),
    'system/vendor/bin/hw/android.hardware.gnss-service.pc': ((b'LineageOS for PCs WWAN modem GNSS', b'Barq OS, GNSS in the mobile modem'),),
    'system/vendor/bin/hw/android.hardware.camera.provider-service.lineage': (
        (b'CameraProvider: Lineage service is starting.', b'CameraProvider: Barq OS service is starting.'),),
    'system/system_ext/bin/pc-bootlog': (
        (b'LineageOS for PCs :: booting', b'Barq OS :: booting          '),
        (b'LineageOS para PCs :: iniciando', b'Barq OS :: iniciando           '),
        # background, title, clock, rule, bar and its filled part, as in bootlog_render.cpp
        (bytes((11, 3, 27, 176, 148, 255, 245, 152, 54, 48, 23, 130, 28, 11, 81, 245, 152, 54)),
         bytes((15, 23, 42, 56, 189, 248, 34, 211, 238, 37, 99, 235, 30, 41, 59, 37, 99, 235))),
    ),
}


# Files with the base's name in their own, which nothing reads: a list of its source repositories, a script for phones, and a folder
# for the updates of its own app.
UNUSED = ('system/product/etc/build-manifest.xml', 'system/addon.d', 'system/system_ext/etc/init/init.lineage-updater.rc')
# The same in readable files. {file: ((old, new), ...)}
LINES = {
    'system/system_ext/etc/init/init.lineage-system_ext.rc': (('# LineageOS core functionality', '# For the whole system'),
                                                              ('service lineage-bugreport', 'service barq-bugreport')),
    'system/system_ext/etc/bash/bashrc': (('$(getprop ro.lineage.device)', 'barq'),),
    'system/system_ext/etc/sysconfig/initial-package-state-pcinstaller.xml': (('"Install LineageOS"', '"Install Barq OS"'),),
    'system/system_ext/overlay/config/config.xml': (("list android.overlay.lineage (Lineage's static overlay)", 'list the static overlay'),),
    **{f'system/product/etc/permissions/org.lineageos.{name}.xml': (('external lineage service init', "platform's services"),)
       for name in ('accessories', 'globalactions', 'health', 'livedisplay', 'profiles', 'trust')},
    'system/product/etc/sysconfig/preinstalled-packages-pc-login.xml': (('LineageOS setup wizard', 'The setup wizard'),),
    'system/product/etc/permissions/org.lineageos.android.xml': (('that this is LineageOS', 'which apps may ask for'),),
    'system/usr/idc/Vendor_3175_Product_a001.idc': (('# Found by the reporter of mateusseiboth/android_device_pc_x86_64#166.\n', ''),),
    'system/vendor/etc/hwdb/61-pc-keyboard.hwdb': (('# LineageOS for PCs: keyboard', '# Barq OS: keyboard'),),
    'system/product/etc/pc-device-profiles/mi_a1.properties': (('Build.PRODUCT=lineage_tissot', 'Build.PRODUCT=tissot'),),
    'system/product/etc/pc-device-profiles/galaxy_s25.properties': (
        ('# LineageOS has no official tree for this device, so there is no tree to read it from.\n', ''),),
    **{f'system/product/etc/pc-device-profiles/{name}.properties': (
        (': LineageOS device tree', ': a public device tree'),
        (f'#   https://github.com/LineageOS/android_device_google_{code} , branch lineage-23.2, file lineage_{code}.mk\n', ''))
       for name, code in (('pixel_9a', 'tegu'), ('pixel_tablet', 'tangorpro'))},
    'system/system_ext/pc-x11/bin/xdg-open': (('(LineageOS for PCs)', '(Barq OS)'),),
}
# What Linux apps get to know as the desktop they run on: in the program that shows them the system's dialogs, and in what tells it to
# others. The names have the same length. The one that starts them is compiled with ours (PROGRAMS).
DESKTOP = (b'CapivaOS', b'BarqDesk'), (b'capivaos', b'barqdesk')
LINUX = 'system/system_ext/pc-x11'
LINUX_FILES = {
    f'{LINUX}/bin/pc-portal': None,
    f'{LINUX}/share/dbus-1/services/org.freedesktop.impl.portal.desktop.{{}}.service': 'capivaos',
    f'{LINUX}/share/xdg-desktop-portal/portals/{{}}-portals.conf': 'capivaos', f'{LINUX}/share/xdg-desktop-portal/portals/{{}}.portal': 'capivaos',
}


# Files that nothing looks for by their names. Apps among them are compiled again (CODE): the result says where its app is.
EXTENSIONS, SETTINGS_FILES = 'system/system_ext', 'system/product/etc/sysconfig'
MOVED = {
    **{f'{EXTENSIONS}/priv-app/Lineage{app}/Lineage{app}.apk': f'{EXTENSIONS}/priv-app/Barq{app}/Barq{app}.apk'
       for app in ('Parts', 'SettingsProvider', 'SetupWizard')},
    **{f'{EXTENSIONS}/etc/permissions/Lineage{app}.xml': f'{EXTENSIONS}/etc/permissions/Barq{app}.xml'
       for app in ('Parts', 'SettingsProvider', 'SetupWizard')},
    **{f'{SETTINGS_FILES}/lineage-{name}.xml': f'{SETTINGS_FILES}/barq-{name}.xml' for name in ('component-overrides', 'sysconfig')},
    f'{EXTENSIONS}/etc/init/init.lineage-system_ext.rc': f'{EXTENSIONS}/etc/init/init.barq-system_ext.rc',
    f'{EXTENSIONS}/overlay/LineageFrameworksOverlay.apk': f'{EXTENSIONS}/overlay/BarqFrameworksOverlay.apk',
    'system/product/overlay/LineageBlackTheme/LineageBlackTheme.apk': 'system/product/overlay/BarqBlackTheme/BarqBlackTheme.apk',
    f'{LINUX}/share/applications/capivaos-android.desktop': f'{LINUX}/share/applications/barqdesk-android.desktop',
}


def run(*command, **options):
    done = subprocess.run([str(c) for c in command], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **options)
    if done.returncode:
        raise SystemExit(f'{" ".join(str(c) for c in command[:4])}...: exit {done.returncode}\n{done.stdout[-3000:]}')
    return done.stdout


def say(text):
    print(f'== {text}', flush=True)


class Image:
    """The mounted system with our layer on it. New files take the owner, mode and label of what they replace."""

    def __init__(self, source, work):
        self.work, self.source = work, source
        self.lower, self.upper, self.root = work / 'lower', work / 'upper', work / 'root'
        self.mounts = []

    def mount(self, *arguments):
        run('mount', *arguments)
        self.mounts.append(arguments[-1])

    def open(self):
        for folder in (self.lower, self.upper, self.root, self.work / 'ovl'):
            folder.mkdir(parents=True, exist_ok=True)
        self.mount('-o', 'loop,ro', self.source, self.lower)
        # The layer's own top folder stands for / in the result, so it needs what / has.
        shutil.copystat(self.lower, self.upper)
        os.setxattr(self.upper, LABEL, os.getxattr(self.lower, LABEL))
        self.mount('-t', 'overlay', 'overlay', '-o',
                   f'lowerdir={self.lower},upperdir={self.upper},workdir={self.work / "ovl"}', self.root)
        # The release is an ext4 file system.
        self.remove('lost+found')

    def close(self):
        while self.mounts:
            run('umount', self.mounts.pop())

    def path(self, name):
        return self.root / name

    def put(self, name, data, mode=None, label=None):
        """Write a file. data: bytes or the path of a file."""
        target = self.path(name)
        old = target.lstat() if target.exists() else None
        if label is None:
            label = os.getxattr(target, LABEL).rstrip(b'\0').decode() if old else SYSTEM_FILE
        for folder in reversed([p for p in target.parents if not p.exists()]):
            folder.mkdir(mode=0o755)
            os.setxattr(folder, LABEL, SYSTEM_FILE.encode() + b'\0')
        if old:
            target.unlink()
        if isinstance(data, bytes):
            target.write_bytes(data)
        else:
            shutil.copyfile(data, target)
        os.chown(target, old.st_uid if old else 0, old.st_gid if old else 0)
        os.chmod(target, mode if mode is not None else old.st_mode & 0o7777 if old else 0o644)
        os.setxattr(target, LABEL, label.encode() + b'\0')

    def remove(self, pattern):
        found = sorted(self.root.glob(pattern))
        for path in found:
            shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()
        return len(found)


def let_go(folder):
    """Unmount what an earlier run left under a folder."""
    points = [line.split()[1] for line in Path('/proc/mounts').read_text().splitlines()]
    for point in reversed([p for p in points if p.startswith(f'{folder}/')]):
        run('umount', point)


# ---- steps -----------------------------------------------------------------------------------------------

def packages(image, folder):
    """Fixes that the makers of the release compiled for it, each a tar with an image of the files it replaces. Whoever
    calls this has checked them (build.sh knows their checksums)."""
    say('Fixes made for this release')
    for archive in sorted(folder.glob('*.tar')):
        work = image.work / 'packages' / archive.stem
        files = work / 'files'
        files.mkdir(parents=True)
        with tarfile.open(archive) as tar:
            layer, = [m for m in tar.getmembers() if m.name.endswith('.img.zst')]
            tar.extract(layer, work, filter='data')
        run('zstd', '-dq', work / layer.name, '-o', work / 'layer.img')
        image.mount('-o', 'loop,ro', work / 'layer.img', files)
        count = 0
        for path in sorted(p for p in files.rglob('*') if p.is_file()):
            name = str(path.relative_to(files))
            if not image.path(name).is_file():
                raise SystemExit(f'{archive.name}: the image has no {name}')
            image.put(name, path)
            count += 1
        run('umount', image.mounts.pop())
        shutil.rmtree(work)
        print(f'   {archive.stem}: {count} files')


def newer(image, tree, built, certificate):
    say('Start scripts and programs that are newer than the release')
    for name, target in VENDOR_FILES.items():
        new = not image.path(target).exists()
        image.put(target, tree / 'device/pc/pc_x86_64/rootdir' / name, *(0o755, VENDOR_FILE) if new else ())
    for name, target in PROGRAMS.items():
        new = not image.path(target).exists()
        image.put(target, built / name, *(0o755, VENDOR_FILE if target.startswith('system/vendor/') else SYSTEM_FILE) if new else ())
    for name, target in FINGERPRINT.items():
        image.put(target, ROOT / 'barq_device_pc_x86_64/fingerprint/etc' / name, 0o644, VENDOR_CONFIG)
    for path in sorted((built / 'fingerprint-licenses').iterdir()):
        image.put(f'{LICENSES}/fingerprint/{path.name}', path)
    image.put(f'system/vendor/bin/hw/{FINGERPRINT_SERVICE}', built / FINGERPRINT_SERVICE, 0o755, 'u:object_r:hal_fingerprint_default_exec:s0')
    # The shape of numbers in every text (barq_vendor_pc_ui/digits).
    for folder in 'lib64', 'lib':
        library = image.path(f'system/{folder}/libminikin.so')
        label = os.getxattr(library, LABEL).rstrip(b'\0').decode()
        image.put(f'system/{folder}/{digits.LIBRARY.decode()}', built / f'libbarqdigits-{folder}.so', 0o644, label)
        image.put(f'system/{folder}/libminikin.so', digits.patch(library.read_bytes()))
    # packages/apps/PcInstaller 0009: whose updates this system takes.
    image.put('system/system_ext/etc/pc-update-key.der', certificate, 0o644, SYSTEM_FILE)


def take_out(image):
    say('Taking out what may not be handed on')
    for pattern in NOT_OURS_TO_SHARE:
        if not image.remove(pattern):
            print(f'   not there: {pattern}')
    left = [p.relative_to(image.root) for p in image.root.rglob('*') if FORBIDDEN.search(p.name)]
    if left:
        raise SystemExit(f'still there: {", ".join(map(str, left[:8]))}')
    for name in ('system/lib64', 'system/lib', 'system/bin'):
        for path in (image.root / name).iterdir():
            if path.is_symlink() and not path.exists() and FORBIDDEN.search(os.readlink(path)):
                path.unlink()


def modules(image):
    """Take kernel modules out, and out of the lists that load them."""
    folder = 'system/vendor/lib/modules'
    gone = LEFT_OUT_MODULES | {p.stem for p in image.path(folder).glob('*.ko') if TESTS.search(p.stem)}
    for line in image.path(f'{folder}/modules.dep').read_text().splitlines():
        module, *needs = (Path(x.rstrip(':')).stem for x in line.split())
        if module not in gone and gone.intersection(needs):
            raise SystemExit(f'{module}.ko needs {", ".join(gone.intersection(needs))}')
    for name in gone:
        if image.remove(f'{folder}/{name}.ko') != 1:
            raise SystemExit(f'{name}.ko: not there')
    image.remove('system/vendor/etc/licenses/broadcom-wl')
    names = '|'.join(sorted(gone))
    for index in ('dep', 'load', 'alias', 'softdep'):
        name = f'{folder}/modules.{index}'
        lines = image.path(name).read_text().splitlines(keepends=True)
        kept = [x for x in lines if not re.search(rf'/(?:{names})\.ko|(?:^|\s)(?:{names})(?:\.ko)?$', x.rstrip())]
        if kept != lines:
            image.put(name, ''.join(kept).encode())


def sign_modules(image, keys):
    """Our name in the kernel's modules, and the signature that the kernel of this build trusts (kernel_names.py)."""
    say('Kernel modules: names and signatures')
    signer = Signer(keys)
    paths = sorted(image.path('system/vendor/lib/modules').glob('*.ko'))
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        for path, data in zip(paths, pool.map(lambda p: signer.signed(p.read_bytes()), paths)):
            image.put(str(path.relative_to(image.root)), data)
    print(f'   {len(paths)} modules')


def arm_libraries(image):
    """The screen reader brings its libraries for four processors, of which this one takes its own."""
    say('Leaving out ARM copies of libraries')
    name = 'system/product/app/PcBackTalk/PcBackTalk.apk'
    work = image.work / 'arm'
    work.mkdir()
    before = image.path(name).stat().st_size
    replace_code(image.path(name), lambda _, data: data, work / 'new.apk', leave_out=re.compile(r'lib/arm'))
    sign(overlays.build_tools(), work / 'new.apk', work / 'signed.apk', 'testkey')
    image.put(name, work / 'signed.apk')
    print(f'   {Path(name).stem}: {(before - image.path(name).stat().st_size) >> 20} MiB of {before >> 20}')


def arm_apps(image, folder):
    """Digitalis, an open translator (Apache 2.0): apps made only for 64-bit ARM run like all others."""
    say('Apps made for ARM')
    sums = {name: digest for digest, name in (line.split(maxsplit=1) for line in (folder / 'SHA256SUMS').read_text().splitlines())}
    files = [p for p in sorted((folder / 'system').rglob('*')) if p.is_file()]
    for path in files:
        name = str(path.relative_to(folder))
        if hashlib.sha256(path.read_bytes()).hexdigest() != sums.get(name, sums.get(f'./{name}')):
            raise SystemExit(f'{path}: not what its makers published')
        label = SYSTEM_FILE
        if name.startswith('system/lib64/'):
            label = 'u:object_r:system_lib_file:s0'
        elif '/ld.config.' in name:
            label = 'u:object_r:system_linker_config_file:s0'
        image.put(name, path, 0o755 if name.startswith('system/bin/') else 0o644, label)
    for name in ('LICENSE', 'MANIFEST.txt', 'SOURCES.json'):
        image.put(f'{LICENSES}/digitalis/{name}', folder / name)
    print(f'   {len(files)} files')


def firmware(image):
    say('Leaving out firmware that is never used')
    folder = image.path('system/vendor/firmware')

    def size():
        return sum(p.stat().st_size for p in folder.rglob('*') if p.is_file() and not p.is_symlink())

    before = size()
    for pattern in NOT_FOR_PCS:
        image.remove(f'system/vendor/firmware/{pattern}')
    # nouveau asks for the newest GSP firmware first; the older one is there for older kernels.
    if b'570.144' in image.path('system/vendor/lib/modules/nouveau.ko').read_bytes():
        for old in folder.glob('nvidia/*/gsp/*-535.113.01.bin.xz'):
            if (old.parent / old.name.replace('535.113.01', '570.144')).exists():
                old.unlink()
    # iwlwifi asks for its newest version and goes down from there: that one and the next are enough.
    families = {}
    for path in folder.rglob('iwlwifi-*.ucode.xz'):
        if m := re.fullmatch(r'(iwlwifi-.*)-(\d+)\.ucode\.xz', path.name):
            families.setdefault((path.parent, m[1]), []).append((int(m[2]), path))
    for versions in families.values():
        for _, path in sorted(versions)[:-2]:
            path.unlink()
    broken = True
    while broken:       # links to what went, and links to those
        broken = [p for p in folder.rglob('*') if p.is_symlink() and not p.exists()
                  and (image.lower / p.relative_to(image.root)).exists()]
        for path in broken:
            path.unlink()
    print(f'   {(before - size()) >> 20} MiB of {before >> 20}')


def unpack_modules(image):
    """/system/apex: a .capex is an .apex in a zip, which the first start unpacks into /data."""
    say('Unpacking the system modules')
    for packed in sorted(image.path('system/apex').glob('*.capex')):
        with zipfile.ZipFile(packed) as z:
            data = z.read('original_apex')
        packed.unlink()
        image.put(f'system/apex/{packed.stem}.apex', data)


# Android's own virtual machine and its terminal: a system for phones without containers. Here Ubuntu runs without a machine of its own
# (the Terminal, the App center), and nothing else starts one. The module's libraries stay, since others count on them.
VIRTUAL_MACHINE = ('etc/fs/microdroid.img', 'etc/fs/microdroid_kernel', 'etc/microdroid_initrd_*.img', 'etc/u-boot.rom', 'bin/crosvm',
                   'bin/early_virtmgr', 'priv-app/VmTerminalApp@*')


def virtual_machine(image):
    say('Leaving out the unused virtual machine')
    name = 'system/apex/com.android.virt.apex'
    new, before = image.work / Path(name).name, image.path(name).stat().st_size
    apexpatch.leave_out(image.path(name), VIRTUAL_MACHINE, new, overlays.build_tools(), image.work / 'apex')
    image.put(name, new)
    print(f'   {(before - new.stat().st_size) >> 20} MB less')


def crash_reports(image):
    """The programs that write them are in a system module."""
    say('Our name in crash reports')
    name = 'system/apex/com.android.runtime.apex'
    new = image.work / Path(name).name
    apexpatch.change(image.path(name), CRASH_REPORT, new, overlays.build_tools(), image.work / 'apex')
    image.put(name, new)


def properties(image, stamp):
    say('Name, version and properties')
    old = re.search(r'^ro\.build\.version\.incremental=(\d+)$', image.path('system/build.prop').read_text(), re.M)[1]
    utc = str(int(datetime.strptime(stamp, '%Y%m%d%H%M').replace(tzinfo=timezone.utc).timestamp()))
    names = {'brand': 'Barq', 'manufacturer': 'BarqOS', 'model': 'Barq PC'}
    count = 0
    for path in sorted(image.root.glob('system/**/build.prop')):
        name = str(path.relative_to(image.root))
        lines, out = path.read_text().splitlines(), []
        for line in lines:
            key, equals, value = line.partition('=')
            if not equals or line.startswith('#'):
                out.append(line)
                continue
            if key in PROPERTIES:
                value = PROPERTIES[key]
                if value is None:
                    continue
            elif m := re.fullmatch(r'ro\.product\.(?:\w+\.)?(brand|manufacturer|model)', key):
                value = names[m[1]]
            elif key.endswith(('.cpu.abilist', '.cpu.abilist32', '.cpu.abilist64')):
                value = ','.join(a for a in value.split(',') if not a.startswith('armeabi'))
            elif key.endswith('build.date.utc'):
                value = utc
            elif key.endswith('build.date'):
                value = datetime.fromtimestamp(int(utc), timezone.utc).strftime('%a %b %d %H:%M:%S UTC %Y')
            elif key in ('ro.build.user', 'ro.build.host'):
                value = 'barq'
            elif key in ('ro.lineage.version', 'ro.lineage.display.version'):
                value = value.replace(old[:8], stamp[:8]).replace('UNOFFICIAL', 'BARQ')
            else:
                value = value.replace(old, stamp).replace('LineageOS/', 'Barq/').replace('lineage_pc_x86_64', 'barq_x86_64')
            # Play Protect: test-keys and userdebug in fingerprints make Google mark the device as uncertified.
            if 'fingerprint' in key or 'description' in key:
                value = value.replace('test-keys', 'release-keys').replace(':userdebug/', ':user/')
            out.append(f'{key}={value}')
        if name == 'system/build.prop':
            # The person's own fingerprint, before it is overwritten with the certified device's (the import below).
            # Settings > About uses ro.system.build.fingerprint, which is not overwritten.
            barq_fp = next((v for k, v in (l.split('=', 1) for l in out if '=' in l and not l.startswith('#'))
                            if k == 'ro.build.fingerprint'), None)
            if barq_fp:
                out.append(f'ro.barq.build.fingerprint={barq_fp}')
            # There when the person added the translators that Google and Intel made for ARM apps (Arm.kt of BarqApps).
            # The GMS certification import is last: it overrides ro.build.fingerprint with a certified device's.
            out += ['# Barq OS', f'import /{ARM_PROPERTIES}', f'import /{GMS_CERTIFICATION}']
        if name == 'system/product/etc/build.prop':
            version = (UI / 'VERSION').read_text().strip()
            out += ['# Barq OS', f'ro.barq.version={version}', f'ro.barq.build.date={stamp[:8]}']
        if name == 'system/system_ext/etc/build.prop':
            # The start screen instead of the running log; Settings > Taskbar > Boot log turns the log on.
            out += ['# Barq OS', 'persist.sys.pc.bootlog=0']
        if out != lines:
            image.put(name, ('\n'.join(out) + '\n').encode())
            count += 1
    print(f'   {count} files, {old} -> {stamp}')

    # The certified device's properties for the Google Play Services check-in. This file is imported by system/build.prop and
    # overrides build and product properties with a certified Pixel's, so that microG's GmsCore sends them to Google's servers
    # and the device passes the certification check. ro.system.build.fingerprint keeps the real Barq OS fingerprint for updates.
    gms_lines = ['# Barq OS: certified device properties for the Google Play Services check-in.',
                 '# Update these if Google bans the fingerprint. A Pixel 9 Pro XL (komodo), Android 17, August 2026.',
                 '#',
                 '# This file is imported last in system/build.prop, so it overrides the properties above.',
                 '# ro.system.build.fingerprint is not overridden and keeps the real Barq OS fingerprint for updates.',
                 '# ro.product properties override the top-level ones so that microG sends a consistent device identity.']
    gms_lines += [f'{key}={value}' for key, value in GMS_CERTIFIED_PROPS.items()]
    image.put(GMS_CERTIFICATION, ('\n'.join(gms_lines) + '\n').encode())
    print(f'   GMS certification: {GMS_CERTIFIED_FINGERPRINT}')

    # First-boot helper: finds the GSF ID after microG's first check-in and saves it, in case the certified fingerprint
    # above has been banned and the person needs to register at google.com/android/uncertified. Runs once.
    cert_dir = Path(__file__).resolve().parent / 'certification'
    image.put('system/etc/barq/barq-gms-register.sh', cert_dir / 'barq-gms-register.sh', 0o755)
    image.put('system/etc/init/barq-gms-register.rc', cert_dir / 'barq-gms-register.rc')


def looks(image):
    say('Overlays, wallpapers, start screen, font, first-start settings')
    tools, framework = overlays.build_tools(), image.path('system/framework/framework-res.apk')
    out = image.work / 'overlays'
    out.mkdir(exist_ok=True)
    folders = sorted(p.parent for p in (UI / 'overlay').rglob('AndroidManifest.xml'))
    for folder in folders:
        image.put(f'system/product/overlay/{folder.name}.apk', overlays.build(tools, framework, folder, out))
    print(f'   {len(folders)} overlays')
    # Our wallpapers in Wallpaper & style, in place of the photos: it shows those of the first app it finds.
    wallpapers = UI / 'wallpapers/app'
    if not any(wallpapers.glob('res/drawable-nodpi/*.jpg')):
        raise SystemExit('run barq_vendor_pc_ui/wallpapers/make_wallpapers.py first')
    for others in ('PcWallpapers', 'Backgrounds'):
        image.remove(f'system/product/app/{others}')
    image.put('system/product/app/BarqWallpapers/BarqWallpapers.apk', overlays.build(tools, framework, wallpapers, out, 'BarqWallpapers'))
    image.put('system/product/media/bootanimation.zip', UI / 'bootanimation/out/bootanimation.zip')
    image.put('system/product/etc/init/barq-defaults.rc', UI / 'defaults/barq-defaults.rc')
    image.put('system/product/bin/barq-defaults.sh', UI / 'defaults/barq-defaults.sh', 0o755)
    image.put('system/product/bin/barq-room.sh', UI / 'defaults/barq-room.sh', 0o755)
    image.put('system/product/fonts/GoogleSans-Regular.ttf', UI / 'fonts/GoogleSans-Regular.ttf')
    image.put(f'{LICENSES}/GoogleSans-OFL.txt', UI / 'fonts/OFL.txt')
    name = 'system/product/etc/fonts_customization.xml'
    text = image.path(name).read_text()
    family = (UI / 'fonts/arabic_family.xml').read_text()
    if 'und-Arab' in text or text.count('</fonts-modification>') != 1:
        raise SystemExit(f'{name}: not as expected')
    image.put(name, text.replace('</fonts-modification>', family + '</fonts-modification>').encode())


def licenses(image, folder):
    """Those of the firmware, which may be handed on only with them."""
    files = [p for p in sorted(folder.rglob('*')) if p.is_file()]
    if len(files) < 20:
        raise SystemExit(f'{folder}: only {len(files)} licenses')
    for path in files:
        image.put(f'{LICENSES}/{path.relative_to(folder)}', path)


def replace_code(apk, change, out, leave_out=None, added=None):
    """Copy an APK with its dex and XML files changed (change(name, data) gives the new data); everything else stays as it is,
    stored or compressed. added: a dex file more."""
    with zipfile.ZipFile(apk) as old, zipfile.ZipFile(out, 'w') as new:
        number = 0
        for item in old.infolist():
            if leave_out and leave_out.match(item.filename):
                continue
            data = old.read(item)
            if item.filename.endswith('.xml'):
                data = change(item.filename, data)
            elif m := re.fullmatch(r'classes(\d*)\.dex', item.filename):
                data, number = change(item.filename, data), max(number, int(m[1] or 1))
            if re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(SF|RSA|EC|DSA))', item.filename):
                continue
            info = zipfile.ZipInfo(item.filename, (2009, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = item.compress_type, item.external_attr
            new.writestr(info, data)
        if added:
            new.writestr(zipfile.ZipInfo(f'classes{number + 1}.dex', (2009, 1, 1, 0, 0, 0)), added)


class Compiler:
    """The image's own dex2oat, run in the image: the same result as the build's."""

    def __init__(self, image):
        self.image, self.root = image, image.work / 'compile/root'

    def __enter__(self):
        base = self.image.work / 'compile'
        for folder in (base / 'upper', base / 'ovl', base / 'apex', self.root):
            folder.mkdir(parents=True, exist_ok=True)
        self.image.mount('-t', 'overlay', 'overlay', '-o',
                         f'lowerdir={self.image.upper}:{self.image.lower},upperdir={base / "upper"},workdir={base / "ovl"}', self.root)
        self.image.mount('-t', 'tmpfs', 'tmpfs', self.root / 'apex')
        self.image.mount('--bind', '/dev', self.root / 'dev')
        self.image.mount('-t', 'proc', 'proc', self.root / 'proc')
        for module in sorted([*self.root.glob('system/apex/*.*apex'), *self.root.glob('system/system_ext/apex/*.*apex')]):
            name, payload = module.name.rpartition('.')[0], base / f'apex/{module.stem}.img'
            with zipfile.ZipFile(module) as z:
                inner = zipfile.ZipFile(z.open('original_apex')) if module.suffix == '.capex' else z
                payload.write_bytes(inner.read('apex_payload.img'))
            (self.root / 'apex' / name).mkdir()
            self.image.mount('-o', 'loop,ro', payload, self.root / 'apex' / name)
        libraries = ':'.join(f'/{p.relative_to(self.root)}' for p in sorted(self.root.glob('apex/*/lib64')))
        self.environment = [f'LD_LIBRARY_PATH=/apex/com.android.art/lib64:{libraries}:/system/lib64', 'ANDROID_ROOT=/system',
                            'ANDROID_DATA=/data', 'ANDROID_ART_ROOT=/apex/com.android.art',
                            'ANDROID_I18N_ROOT=/apex/com.android.i18n', 'ANDROID_TZDATA_ROOT=/apex/com.android.tzdata']
        self.classpath = self.notes(SERVER_CODE / 'services.odex')['bootclasspath']
        self.environment += [f'BOOTCLASSPATH={self.classpath}', f'DEX2OATBOOTCLASSPATH={self.classpath}']
        return self

    def notes(self, odex):
        """What the build's dex2oat left in an original odex about how it was made."""
        with open(self.image.lower / odex, 'rb') as f:
            head = f.read(1 << 16)
        notes = head[head.index(b'bootclasspath\0'):].split(b'\0')
        return {key.decode(): value.decode() for key, value in zip(notes[::2], notes[1::2])
                if key.decode('ascii', 'ignore') in ('bootclasspath', 'classpath', 'compiler-filter')}

    def __exit__(self, *_):
        while self.image.mounts[-1] != self.image.root:
            run('umount', self.image.mounts.pop())

    def tool(self, name, *arguments):
        """What a program of the image's own Java runtime says, run in the image."""
        command = ['chroot', self.root, '/system/bin/env', *self.environment, f'/apex/com.android.art/bin/{name}', *arguments]
        done = subprocess.run(command, text=True, capture_output=True)
        if done.returncode and name == 'dex2oat64':
            # Once more for the reason: it goes to Android's log, which nobody reads here.
            done = subprocess.run([*command, '--runtime-arg', '-Xuse-stderr-logger'], text=True, capture_output=True)
            done.stderr = '\n'.join(line for line in done.stderr.splitlines() if re.search(r' [EF] dex2oat64: ', line))
        if done.returncode:
            raise SystemExit(f'{name} {" ".join(arguments)[-400:]}: exit {done.returncode}\n{done.stderr[-3000:]}')
        return done.stdout

    def make(self, dex, odex, how, *more, like=None):
        """Compile a file whose place in the image is dex, and put the result into it. like: the original's result, if elsewhere."""
        (self.root / odex).parent.mkdir(parents=True, exist_ok=True)
        # The libraries that it asks for: with others than the system finds later, it would not use the result.
        context = re.sub(r'\*\d+', '', self.notes(like or odex)['classpath'])
        boot = '/system/framework/boot.art:/system/framework/boot-framework-adservices.art'
        self.tool('dex2oat64', '--runtime-arg', '-Xms64m', '--runtime-arg', '-Xmx1024m',
                  '--runtime-arg', f'-Xbootclasspath:{self.classpath}', '--runtime-arg', f'-Xbootclasspath-locations:{self.classpath}',
                  f'--boot-image={boot}',
                  f'--class-loader-context={context}', f'--dex-file={dex}', f'--dex-location={dex}',
                  f'--oat-file=/{odex}', '--instruction-set=x86_64', '--instruction-set-variant=x86_64',
                  '--instruction-set-features=default', '--no-generate-debug-info', '--generate-build-id', '--abort-on-hard-verifier-error',
                  '--force-determinism', '--no-inline-from=core-oj.jar', '--copy-dex-files=false', f'--compiler-filter={how}',
                  '--compilation-reason=prebuilt', *more)
        # Fails with a number when the system would not use what was made, and compile it once more at the start.
        self.tool('dexoptanalyzer', f'--dex-file={dex}', '--isa=x86_64', f'--compiler-filter={how}', f'--class-loader-context={context}',
                  f'--image={boot}')
        for suffix in ('.odex', '.vdex', *(['.art'] if any(x.startswith('--app-image-file') for x in more) else [])):
            made = odex.with_suffix(suffix)
            self.image.put(str(made), self.root / made)
            self.image.path(f'{made}.fsv_meta').unlink(missing_ok=True)

    def app(self, name, how, like):
        """An app that is already in the image, beside itself."""
        result, original = (Path(x).parent / 'oat/x86_64' / f'{Path(x).stem}.odex' for x in (name, like))
        more = []
        if how == 'speed-profile':
            # What its pages need, recorded by record_profile.py. The classes of its start are laid out in a file of their own.
            profile = '/data/local/tmp/app.prof'
            (self.root / 'data/local/tmp').mkdir(parents=True, exist_ok=True)
            (self.root / 'data/local/tmp/methods').write_bytes(gzip.decompress((PROFILES / f'{Path(name).stem}.txt.gz').read_bytes()))
            (self.root / profile[1:]).write_bytes(b'')
            self.tool('profman', '--create-profile-from=/data/local/tmp/methods', f'--apk=/{name}', f'--dex-location=/{name}',
                      f'--reference-profile-file={profile}', '--output-profile-type=app')
            more = [f'--profile-file={profile}', f'--app-image-file=/{result.with_suffix(".art")}', '--image-format=lz4',
                    '--resolve-startup-const-strings=true']
        self.make(f'/{name}', result, how, *more, like=original)

    def server(self, old):
        """The system server's classes, and all that is compiled against them: each knows the checksums of those before it.
        old: the jar before the change. Its profile, of what the start needs, names methods by the checksums too."""
        (self.root / 'data/local/tmp').mkdir(parents=True, exist_ok=True)
        shutil.copyfile(old, self.root / 'data/local/tmp/old.jar')
        methods = self.tool('profman', '--dump-classes-and-methods', f'--profile-file=/{SERVICES}.prof', '--apk=/data/local/tmp/old.jar',
                            f'--dex-location=/{SERVICES}')
        (self.root / 'data/local/tmp/methods').write_text(methods)
        self.tool('profman', '--create-profile-from=/data/local/tmp/methods', f'--apk=/{SERVICES}', f'--dex-location=/{SERVICES}',
                  '--reference-profile-file=/data/local/tmp/new.prof', '--output-profile-type=app')
        self.image.put(f'{SERVICES}.prof', self.root / 'data/local/tmp/new.prof')
        shutil.copyfile(self.root / 'data/local/tmp/new.prof', self.root / f'{SERVICES}.prof')
        count = 0
        for path in sorted((self.image.lower / SERVER_CODE).glob('*.odex')):
            odex, notes = SERVER_CODE / path.name, self.notes(SERVER_CODE / path.name)
            if odex.stem != 'services' and f'/{SERVICES}*' not in notes['classpath']:
                continue
            jar = f'/{SERVER_CODE.parents[1]}/{odex.stem}.jar'
            if odex.name.startswith('apex@'):
                jar = '/' + odex.name.removesuffix('@classes.odex').replace('@', '/')
            more = []
            if path.with_suffix('.art').exists():
                more += [f'--app-image-file=/{odex.with_suffix(".art")}', '--image-format=lz4', '--resolve-startup-const-strings=true']
            if (self.root / f'{jar[1:]}.prof').exists():
                more.append(f'--profile-file={jar}.prof')
            self.make(jar, odex, notes['compiler-filter'], *more)
            count += 1
        print(f'   services, and {count - 1} that know it')


def sign(tools, source, out, key):
    run(tools / 'zipalign', '-f', '-P', '16', '4', source, out)
    overlays.sign(tools, out, key)


class Changes:
    """All that changes inside one app: called with every file of its APK."""

    def __init__(self, app, folder, changes=()):
        self.app, self.folder = app, folder
        self.documents, self.dex, self.longer = dict(XML.get(app, {})), dict(changes), dict(LONGER.get(app, {}))
        self.lines = dict(LINES_INSIDE.get(app, {}))

    def __call__(self, file, data):
        if file in self.documents:
            document = Document(data)
            self.documents.pop(file)(document)
            return document.finish()
        if file in self.lines:
            for old, new in self.lines.pop(file):
                if old.encode() not in data:
                    raise PatchError(f'{file}: no {old!r}')
                data = data.replace(old.encode(), new.encode())
            return data
        if file in self.dex:
            dex = Dex(data)
            self.dex.pop(file)(dex)
            data = dex.finish()
        if file in self.longer:
            (self.folder / file).mkdir(parents=True)
            text = Smali(data, self.folder / file)
            for method, old, new in self.longer.pop(file):
                text.change(method, old, new) if method else text.reword(old, new)
            for classes in GONE.get(self.app, ()):
                text.remove(classes)
            data = text.finish()
        return data

    def make(self, old, new, tools, android_jar):
        """A copy with the changes and the additions (hooks/APP) in it."""
        try:
            replace_code(old, self, new, GONE_FILES.get(self.app), additions(self.app, tools, android_jar, self.folder / 'added'))
            if missing := [*self.documents, *self.dex, *self.longer, *self.lines]:
                raise PatchError(f'no {", ".join(missing)}')
        except PatchError as problem:
            raise SystemExit(f'{self.app}: {problem}\nThis release is not the one these changes were made for.')
        shutil.rmtree(self.folder, ignore_errors=True)


def code(image, apps, tree):
    say('Changes in code, signed and compiled again')
    tools, work = overlays.build_tools(), image.work / 'apps'
    work.mkdir(exist_ok=True)
    android_jar = max(Path(os.environ['ANDROID_HOME']).glob('platforms/android-3*/android.jar'))
    changed = {}
    for name, (how, changes) in CODE.items():
        app, new, signed = Path(name).stem, work / 'new.apk', work / Path(name).name
        Changes(app, work / f'{app}.parts', changes).make(image.path(name), new, tools, android_jar)
        sign(tools, new, signed, overlays.key_of(image.path(name)))
        if name in MOVED:
            changed[move(image, name, signed)] = how, name
        else:
            image.put(name, signed)
            changed[name] = how, name
    sign(tools, apps / 'BarqConnect.apk', work / 'BarqConnect.apk', 'platform')
    image.remove(OLD_LINK_FILES)
    image.put(LINK_FILE, work / 'BarqConnect.apk')
    image.remove(LINK_PERMISSIONS.format('capivaconnect'))
    image.put(LINK_PERMISSIONS.format('barqconnect'), tree / 'packages/apps/BarqConnect/etc/default-permissions-barqconnect.xml')
    changed[LINK_FILE] = 'speed', f'{OLD_LINK_FILES}/CapivaConnect.apk'
    # Windows and Linux apps: ours alone, compiled like the other.
    sign(tools, apps / 'BarqApps.apk', work / 'BarqApps.apk', 'platform')
    image.put(OWN_APP, work / 'BarqApps.apk')
    if image.remove(OTHER_BROWSER) != 1:
        raise SystemExit('the other browser is not where it was')
    sign(tools, apps / 'BarqBrowser.apk', work / 'BarqBrowser.apk', 'platform')
    image.put(BROWSER, work / 'BarqBrowser.apk')
    listens = 'initial-package-stopped-states-org.barqos.apps.xml'
    image.put(f'system/product/etc/sysconfig/{listens}', UI / 'apps/BarqApps' / listens)
    changed[OWN_APP] = changed[BROWSER] = 'speed', f'{OLD_LINK_FILES}/CapivaConnect.apk'
    for name in changed:
        # Made for the old file, and only read when fs-verity is turned on for it.
        for old in image.path(name).parent.rglob('*.fsv_meta'):
            old.unlink()
    # The system server: the same, but for the signature, which it has none of.
    Changes('services', work / 'services.parts').make(image.path(SERVICES), work / 'new.jar', tools, android_jar)
    run(tools / 'zipalign', '-f', '4', work / 'new.jar', work / 'services.jar')
    image.put(SERVICES, work / 'services.jar')
    for old in (f'{SERVICES}.fsv_meta', f'{SERVICES}.prof.fsv_meta'):
        image.path(old).unlink()
    with Compiler(image) as compiler:
        for name, (how, original) in changed.items():
            compiler.app(name, how, like=original)
            print(f'   {Path(name).stem} ({how})')
        compiler.server(image.lower / SERVICES)


def names(image, programs):
    """Ours in what is no app: files that people read, and the programs for Linux apps. leftovers.py finds what this misses."""
    say('Our name outside the apps')
    for name in UNUSED:
        if image.remove(name) != 1:
            raise SystemExit(f'{name}: not there')
    for name, words in LINES.items():
        text = image.path(name).read_text()
        for old, new in words:
            if old not in text:
                raise SystemExit(f'{name}: no {old!r}')
            text = text.replace(old, new)
        image.put(name, text.encode())
    for name, word in LINUX_FILES.items():
        old = name.format(word)
        data = image.path(old).read_bytes()
        if not any(a in data for a, _ in DESKTOP):
            raise SystemExit(f'{old}: another desktop')
        for a, b in DESKTOP:
            data = data.replace(a, b)
            word = word and word.replace(a.decode(), b.decode())
        image.put(name.format(word), data, stat.S_IMODE(image.path(old).stat().st_mode), os.getxattr(image.path(old), LABEL).rstrip(b'\0').decode())
        if name.format(word) != old:
            image.path(old).unlink()
    # packages/apps/PcWayland 0003: the program that starts the X server, which knows a virtual machine's card.
    image.put(f'{LINUX}/bin/Xwayland', (Path(__file__).resolve().parent / 'x-server.sh').read_bytes())
    # packages/apps/PcWayland 0014 to 0016: the bridge for X11 programs, with satellite.patch (bridge/README.md).
    image.put(f'{LINUX}/bin/xwayland-satellite', (programs / 'xwayland-satellite').read_bytes())
    others = [name for name in MOVED if name not in CODE]
    for name in others:
        move(image, name)
    # What Settings > Legal information lists.
    notice = 'system/etc/NOTICE.xml.gz'
    text = gzip.decompress(image.path(notice).read_bytes())
    if b'CapivaConnect' not in text:
        raise SystemExit(f'{notice}: no phone link')
    text = re.sub(rb'(?<=>)[^<]*(?=</file-name>)', lambda m: m[0].replace(b'CapivaConnect', b'BarqConnect').replace(b'capivaconnect', b'barqconnect'), text)
    image.put(notice, gzip.compress(text, 9, mtime=0))
    print(f'   {len(UNUSED)} files less, {len(LINES) + len(LINUX_FILES) + 2} changed, {len(others)} under another name')


def move(image, name, data=None):
    """A file to its new name, with the owner, mode and label it had; the folder of an app goes with what was made for the old place."""
    old, new = image.path(name), MOVED[name]
    image.put(new, data or old.read_bytes(), stat.S_IMODE(old.stat().st_mode), os.getxattr(old, LABEL).rstrip(b'\0').decode())
    if old.parent.name == old.stem:
        shutil.rmtree(old.parent)
    else:
        old.unlink()
        image.path(f'{name}.fsv_meta').unlink(missing_ok=True)
    return new


def manifests(image):
    """Their code stays compiled as it is: that goes by the code's checksums."""
    say('Changes in manifests, signed again')
    tools, work = overlays.build_tools(), image.work / 'manifests'
    work.mkdir()
    for name, change in MANIFESTS.items():
        path = image.path(name)
        files = {'AndroidManifest.xml': change, **PAGES.get(path.stem, {})}

        def changed(file, data):
            if file not in files:
                return data
            document = Document(data)
            files.pop(file)(document)
            return document.finish()

        key, signed = overlays.key_of(path), work / path.name
        replace_code(path, changed, work / 'new.apk')
        if files:
            raise SystemExit(f'{name}: no {", ".join(files)}')
        sign(tools, work / 'new.apk', signed, key)
        image.put(name, signed)
        for old in path.parent.rglob('*.fsv_meta'):
            old.unlink()
    print(f'   {len(MANIFESTS)} apps')


def start_screens(image, tree):
    say('Start log and the preparation screen')
    for name, texts in TEXTS.items():
        data = image.path(name).read_bytes()
        for old, new in texts:
            if old not in data or data.count(old) > 1 and texts is not BUILDER or len(new) > len(old):
                raise SystemExit(f'{name}: {data.count(old)} times {old!r}')
            data = data.replace(old, new.ljust(len(old), b'\0'))
        image.put(name, data)
    art = tree / 'device/pc/pc_x86_64/bootlog'
    image.put('system/system_ext/etc/pc-bootlog/logo.png', art / 'logo.png')
    for picture in sorted((art / 'prepare').glob('*.png')):
        image.put(f'system/system_ext/etc/pc-bootlog/prepare/{picture.name}', picture)


# Per file: the size of a compressed piece, and the algorithm as its place in OPTIONS. What is read all the time gets lz4,
# the fastest to unpack; what is large and read on demand gets zstd, and so do drivers of which a computer needs one; the rest, read
# once or never, lzma. The first line that fits counts.
OPTIONS = '-zlzma,level=6:lz4hc,12:zstd,level=9 -C131072 -Efragments,ztailpacking'
HINTS = r"""
65536 1 ^system/(framework|lib64|bin)/
65536 1 ^system/system_ext/priv-app/(SystemUI|Launcher3QuickStep)/
65536 2 ^system/vendor/lib64/(iHD_drv_video\.so|hw/vulkan\.)
65536 1 ^system/vendor/(lib64|bin)/
131072 0 ^system/product/(app/(webview|PcBackTalk)|priv-app/GmsCore)/
131072 2 ^system/vendor/lib/modules/
131072 2 ^system/(apex|fonts|lib|priv-app|app)/
131072 2 ^system/(product|system_ext)/(app|priv-app)/
"""


def labels(image):
    """A file without a label would be out of reach once SELinux enforces, and fills the log until then."""
    bare = [p for p in (image.root, *image.root.rglob('*')) if LABEL not in os.listxattr(p, follow_symlinks=False)]
    if bare:
        raise SystemExit(f'without a label: {", ".join(map(str, bare[:8]))}')


def pack(image, out):
    say('Packing')
    make = os.environ.get('MKFS_EROFS', 'mkfs.erofs')
    hints = image.work / 'hints'
    hints.write_text(HINTS.lstrip())
    options = os.environ.get('EROFS_OPTIONS', OPTIONS).split()
    out.unlink(missing_ok=True)
    print(run(make, *options, f'--workers={os.cpu_count()}', f'--compress-hints={hints}', out, image.root)[-400:])


def check(out):
    with open(out, 'rb') as f:
        f.seek(1024)
        if struct.unpack('<I', f.read(4))[0] != 0xE0F5E1E2:
            raise SystemExit('not an EROFS image')
    digest = hashlib.sha256()
    with open(out, 'rb') as f:
        while block := f.read(1 << 20):
            digest.update(block)
    print(f'{out}: {out.stat().st_size >> 20} MiB, sha256 {digest.hexdigest()}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('system', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--work', type=Path, required=True)
    ap.add_argument('--apps', type=Path, required=True, help='folder with BarqConnect.apk, BarqApps.apk and BarqBrowser.apk, unsigned')
    ap.add_argument('--arm', type=Path, required=True, help="the translator for ARM apps: the unpacked digitalis-prebuilts")
    ap.add_argument('--packages', type=Path, help='folder with fix packages for this release (.tar)')
    ap.add_argument('--programs', type=Path, required=True, help=f'folder with {", ".join(PROGRAMS)}, built from the patched sources')
    ap.add_argument('--tree', type=Path, required=True, help='the patched device/pc/pc_x86_64 is in it')
    ap.add_argument('--licenses', type=Path, required=True, help='folder with the licenses of the firmware')
    ap.add_argument('--keys', type=Path, required=True, help="this build's key for kernel modules (kernel_names.py)")
    ap.add_argument('--certificate', type=Path, required=True, help='of the Secure Boot key: updates signed with that are taken (.der)')
    ap.add_argument('--stamp', default=datetime.now(timezone.utc).strftime('%Y%m%d%H%M'))
    ap.add_argument('--keep', action='store_true', help='do not pack; leave everything mounted, to look around')
    a = ap.parse_args()
    if os.geteuid():
        raise SystemExit('run it as root')
    image = Image(a.system.resolve(), (a.work / 'image').resolve())
    let_go(image.work)
    shutil.rmtree(image.work, ignore_errors=True)
    image.work.mkdir(parents=True)
    image.open()
    try:
        if a.packages:
            packages(image, a.packages)
        newer(image, a.tree, a.programs, a.certificate)
        take_out(image)
        arm_apps(image, a.arm)
        modules(image)
        sign_modules(image, a.keys)
        firmware(image)
        arm_libraries(image)
        unpack_modules(image)
        virtual_machine(image)
        crash_reports(image)
        properties(image, a.stamp)
        looks(image)
        licenses(image, a.licenses)
        start_screens(image, a.tree)
        names(image, a.programs)
        manifests(image)
        code(image, a.apps, a.tree)
        labels(image)
        # A new release may have called something in an app another name: Android would leave our text for it out and say nothing.
        folders = [p.parent for p in (UI / 'overlay').rglob('AndroidManifest.xml')]
        if strays := overlays.strays(overlays.build_tools(), image.root, folders, image.work / 'overlays'):
            raise SystemExit('\n'.join(f'{name}: its app has no {", ".join(extra)}' for name, extra in strays.items()))
        say('Looking for what is left of the base')
        if leftovers.check(image.root) and not a.keep:
            raise SystemExit('not packed')
        if a.keep:
            print(f'{image.root} is mounted')
            return
        pack(image, a.out)
    finally:
        if not a.keep:
            image.close()
    check(a.out)


if __name__ == '__main__':
    main()
