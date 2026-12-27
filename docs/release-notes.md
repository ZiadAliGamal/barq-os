<div dir="rtl">

**برق 1.0 ألفا**: أندرويد 17 كنظام كمبيوتر كامل لأجهزة Intel وAMD ‏64 بت، بالعربي والإنجليزي بالجودة نفسها.

**الطريقة:** نزّل ملف `BarqOS-….iso`، واكتبه على فلاشة 4 جيجابايت أو أكثر بـ Rufus (اختار DD Image mode) أو balenaEtcher، وشغّل
الجهاز منها. [الدليل الكامل بالعربي](https://github.com/ZiadAliGamal/barq-os/blob/main/docs/install.ar.md).

**جرّبه من الفلاشة الأول؛** كده مش بيتكتب أي حاجة على هارد الجهاز. دي نسخة تجريبية اتجربت على جهاز كمبيوتر افتراضي وعلى أول
جهاز حقيقي. قبل التثبيت خد نسخة احتياطية من ملفاتك.

**التطبيقات:** تطبيقات أندرويد، وكمان المعمولة لمعالجات ARM ‏64 بت. ومن **مركز التطبيقات** بتفعّل Google Play وبرامج Ubuntu وبرامج
Windows بضغطة لكل واحد، والجهاز بينزّلها من أصحابها. وبرامج Mac موجودة كتجربة: كتير منها بيشتغل، بس مش كلها.

**اللي اتصلح في النسخة دي:**

- **PUBG Mobile** بتفتح: فعّل **مترجم ARM** من مركز التطبيقات. وبيشغّل كمان التطبيقات القديمة المعمولة لـ ARM ‏32 بت.
- **Google Chrome** بيتثبت من ملفه الأصلي ويشتغل، نسخة Windows ونسخة Mac.
- برامج Mac أكتر بتفتح، ولو برنامج قفل على طول بيظهر لك إشعار بكده بدل ما تستنى.
- الإشعارات الجديدة بتظهر على الشمال مع العربي، وإشعار الفيديو أو الصوت الشغال له مكانه في الشريط من غير ما يغطي على حاجة.
- **Barq Connect** بقى في قائمة ابدأ.
- إصلاحات كتير جديدة في أساس النظام: الصوت والكاميرا وBluetooth وشاشات اللمس والطباعة والملفات.

**المميزات:**

- كل كلمات النظام مترجمة للغاته الـ 80 (الكردية السورانية جزء منها بس). وأيقونات سطح المكتب بتبدأ من اليمين مع العربي ومن الشمال مع الإنجليزي.
- **شكل الأرقام**: بعد ما تختار اللغة بتختار 123 أو ١٢٣، والاختيار بيظهر في كل الأماكن. بتغيّره من **الإعدادات ← النظام ← شكل الأرقام**. بعض
  التطبيقات ممكن ما تدعمش ده، زي الألعاب وصفحات الويب.
- **الوضع الداكن واللون** بيوصلوا لبرامج Windows وUbuntu وهي مفتوحة، ولبرامج Mac لما تفتحها.
- صفحة **سرعة الأنظمة**: نفس الاختبار على أندرويد وARM وUbuntu وWindows وMac على جهازك، ومعاه إيه اللي شغال في كل نظام.
- صفحة **الخطوط**: لكل نظام خطوطه، وتقدر تضيف خطوط Microsoft الحقيقية أو خطوط Windows اللي على جهازك أو خطوطك إنت.
- ملفات AppImage بتتثبّت بضغطتين.
- برامج Windows اللي بتطلب تشتغل مع الجهاز، زي Steam وDiscord، بقت في صفحة **تطبيقات بدء التشغيل** ولكل واحد مفتاح.
- تطبيق **Barq Connect** للموبايل فيه كل اللغات كمان، وبيعرض عليك التغيير للغة الكمبيوتر.
- برامج أكبر بتشتغل: OBS Studio لويندوز، وShotcut وqBittorrent وSuperTuxKart لماك.

**اللي مش موجود فيها:** Widevine (يعني Netflix مش هيشتغل من التطبيق). ومش كل برامج
Windows بتشتغل؛ اللي بتثبّت تعريفات، ومعظم الألعاب اللي فيها نظام منع غش، والإصدارات الحديثة من Office وAdobe مش بتشتغل.

النظام [مش بيجمع أي بيانات عنك](https://github.com/ZiadAliGamal/barq-os/blob/main/docs/privacy.md).

تطبيق الموبايل: [Barq Connect](https://github.com/ZiadAliGamal/barq_connect_android/releases/latest)

</div>

---

**Barq OS 1.0 alpha**: Android 17 as a complete desktop system for 64-bit Intel and AMD PCs, equally good in Arabic and English.

Write `BarqOS-….iso` to a USB stick of 4 GB or more with Rufus (DD Image mode) or balenaEtcher, and start the computer from it.
[The whole guide](https://github.com/ZiadAliGamal/barq-os/blob/main/docs/install.md).

**Try it from the stick first:** that writes nothing to the computer's disk. This alpha was tried in a virtual computer and on a
first real one. Back up your files before you install it.

**Apps:** Android's, also those made only for 64-bit ARM processors. The **App center** turns on Google Play, Ubuntu programs and Windows
programs with one press each; the computer downloads them from their makers. Mac programs are there as an experiment: many run, but not all.

**Mended in this version:**

- **PUBG Mobile** opens: turn on **ARM translator** in the App center. It also runs old apps made for 32-bit ARM.
- **Google Chrome** installs from its own file and works, both the one for Windows and the one for Mac.
- More Mac programs open, and one that closes at once says so in a notification.
- New notifications come from the left in languages from right to left, and the chip of a playing video or sound has its own place in the bar.
- **Barq Connect** is in the start menu.
- Many corrections in the base of the system: sound, cameras, Bluetooth, touch screens, printing and files.

**Features:**

- Every text of the system is translated into its 80 languages (Central Kurdish only in part). The icons of the desktop begin at the right in Arabic and at the left in
  English.
- **Number style**: after the language you choose 123 or the numerals of that language, and every number on the screen follows. Change it under
  **Settings > System > Number style**. Some apps, such as games and web pages, may not follow it.
- **The dark theme and the color** reach Windows and Ubuntu programs while they are open, and Mac programs when they open.
- **Speed of the systems**: the same test for Android, ARM, Ubuntu, Windows and Mac on your computer, with what works in each.
- **Fonts**: each system has its own, and you can add Microsoft's real ones, those of a Windows on the same computer, or yours.
- AppImages install with a double click.
- Windows programs that want to start with the computer, such as Steam and Discord, are on the page **Startup apps** with a switch.
- **Barq Connect** for the phone has all languages too, and offers to change to the computer's.
- Larger programs run: OBS Studio for Windows; Shotcut, qBittorrent and SuperTuxKart for Mac.

**Not in it:** Widevine (so no Netflix app). Not every Windows program runs: those with
drivers, most games with a guard against cheating, and current versions of Office and Adobe's do not.

The phone app: [Barq Connect](https://github.com/ZiadAliGamal/barq_connect_android/releases/latest).
The system [collects nothing about you](https://github.com/ZiadAliGamal/barq-os/blob/main/docs/privacy.md).
[Licenses and source code](https://github.com/ZiadAliGamal/barq-os/blob/main/docs/licenses.md) of what is in the ISO.
