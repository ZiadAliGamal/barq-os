<div dir="rtl">

**برق 1.0 ألفا**: أندرويد 17 كنظام كمبيوتر كامل لأجهزة Intel وAMD ‏64 بت، بالعربي والإنجليزي بالجودة نفسها.

**الطريقة:** نزّل ملف `BarqOS-….iso`، واكتبه على فلاشة 4 جيجابايت أو أكثر بـ Rufus (اختار DD Image mode) أو balenaEtcher، وشغّل
الجهاز منها. [الدليل الكامل بالعربي](https://github.com/ZiadAliGamal/barq-os/blob/main/docs/install.ar.md).

**جرّبه من الفلاشة الأول؛** كده مش بيتكتب أي حاجة على هارد الجهاز. دي نسخة تجريبية اتجربت على جهاز كمبيوتر افتراضي وعلى أول
جهاز حقيقي. قبل التثبيت خد نسخة احتياطية من ملفاتك.

**التطبيقات:** تطبيقات أندرويد، وكمان المعمولة لمعالجات ARM ‏64 بت. ومن **مركز التطبيقات** بتفعّل Google Play وبرامج Ubuntu وبرامج
Windows بضغطة لكل واحد، والجهاز بينزّلها من أصحابها. وبرامج Mac موجودة كتجربة: كتير منها بيشتغل، بس مش كلها.

**عندك برق على الجهاز؟** مش محتاج تنزّل حاجة من هنا: افتح **الإعدادات ← النظام ← تحديثات النظام** وحدّث بضغطة، وكل حاجتك بتفضل زي ما هي.

**اللي اتصلح في النسخة دي:**

- **التحديث من جوه النظام**: لما ينزل إصدار جديد بيجيلك إشعار، وبتنزّله وتثبّته من **تحديثات النظام**. ولو النت قطع بيكمّل من مكانه.
- **التحديثات بعد كده أصغر بكتير**: من الإصدار الجاي جهازك هينزّل اللي اتغيّر بس، مش النظام كله. وبيتأكد إن النظام الجديد كله سليم قبل ما يستخدمه،
  والقديم بيفضل موجود لحد ما الجديد يشتغل.
- **برامج Windows بقت أخف بكتير**: Chrome كان بياخد 5 جيجا من الذاكرة أول ما يفتح، والنظام بيقفل باقي التطبيقات علشان يكفّيه. دلوقتي
  بياخد أقل من جيجا، وبيفتح أسرع. ده بيخص كل البرامج المبنية زيه، ومعاها أغلب البرامج الكبيرة.
- **الفيديو في Chrome وباقي متصفحات Windows** بيشتغل؛ كان المتصفح بيقفل كله مع أول فيديو. والشاشة مش بتطفي وإنت بتتفرج.
- **برامج وألعاب Windows أسرع**: البرامج بقت تستنى بعضها جوه النواة نفسها، أسرع حوالي 20 مرة من الأول. ده بيفرق مع أي برنامج بيعمل كذا
  حاجة في نفس الوقت، زي المتصفحات والألعاب.
- **متصفحات Mac والبرامج المبنية زيها** بقت ترسم بكارت الشاشة بدل المعالج، فالصورة والفيديو أنعم. وكمان الفيديو بيتكبّر على الشاشة كلها من غير ما
  المتصفح يقفل، والقوائم اللي جوه صفحات المواقع بتفتح، والشاشة مش بتطفي وإنت بتتفرج.
- **ألعاب Steam وEpic** بتظهر في قائمة ابدأ، وDiscord واللي زيه بأيقونته الصح في شريط المهام.
- **برنامج على فلاشة** بيتثبّت من مكانه، ومعاه الملفات اللي جنبه.
- **40 وظيفة ناقصة** كانت البرامج المشهورة بتطلبها من Windows اتضافت، علشان البرنامج ما يقفلش لما يحتاجها.
- **برامج Windows بتظهر في قائمة ابدأ** كلها، حتى اللي متثبتة من قبل التحديث.
- **نوافذ Chrome واللي زيه بتتحرك** مع الماوس زي باقي النوافذ، حتى وهي مكبّرة أو بعرض الشاشة. اسحبها لفوق تتكبّر، ولجنب تاخد النص.
- لو برنامج Windows أو Mac أو Ubuntu سحب الذاكرة كلها بيتقفل هو لوحده، وباقي تطبيقاتك بتفضل مفتوحة.
- لوحة الإشعارات مع العربي بتفتح في مكانها على طول.
- البرامج المعمولة بـ ‎.NET 5 لحد 10 بتشتغل من غير ما تثبّتلها حاجة.
- بعد تحديث النظام، الجزء بتاع برامج Windows وMac بيتحدّث لوحده.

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

**Is Barq OS on your computer already?** You need nothing from here: open **Settings > System > System updates** and update with one press.
Everything of yours stays.

**Mended in this version:**

- **Updates from inside the system**: a notification tells you about a new version, and **System updates** downloads and installs it. A
  download goes on where it was when the connection breaks.
- **The updates after this one are far smaller**: from the next version on only what changed is downloaded, not the whole system. The computer
  checks all of the new system before it uses it, and keeps the old one until the new one runs.
- **Windows programs are far lighter**: Chrome took 5 GB of memory as soon as it opened, and the system closed other apps to make room. Now
  it takes less than one, and opens faster. This goes for all programs made like it, and in part for most large ones.
- **Films in Chrome and other browsers for Windows** play; the whole browser ended with the first one. And the screen stays on while you watch.
- **Windows programs and games are faster**: they wait for each other inside the kernel now, some twenty times as fast as before. Every program
  that does several things at once gains from that, browsers and games above all.
- **Browsers for Mac, and programs made like them,** draw with the graphics chip in the place of the processor, so pages and films are smoother.
  A film goes to full screen without ending the browser, the lists on web pages open, and the screen stays on while you watch.
- **Games from Steam and Epic** show in the start menu, and Discord and others like it have their own picture in the taskbar.
- **A program on a USB drive** installs from its place, with the files beside it.
- **40 functions that well-known programs want from Windows** were missing and are there now, so a program does not end when it needs one.
- **Windows programs show in the start menu**, all of them, also those installed before this update.
- **Windows of Chrome and programs like it move** with the mouse like all others, also when they are maximized or as wide as the screen. Pull
  one to the top to maximize it, or to a side for half of the screen.
- A Windows, Mac or Ubuntu program that takes all of the memory is ended itself; the rest of your apps stay open.
- The list of notifications opens in its place at once in languages from right to left.
- Programs made with .NET 5 to 10 run without installing anything for them.
- After an update of the system, the part for Windows and Mac programs brings itself up to date.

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
