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

- **نقل ونسخ الملفات**: لو المساحة مش مكفّية، تطبيق الملفات بيقولك قبل ما يبدأ محتاج كام والمتاح كام، ومش بيكتب حاجة. وعند النقل مش بيمسح الأصل غير لما
  النسخة الجديدة تتكتب كلها على القرص. ونفس الفحص عند فك الضغط، ولملف أكبر من 4 جيجا على فلاشة FAT32.
- **تغيير لغة الكتابة بنفس الاختصار في كل الأنظمة**: ‏Alt+Shift (الشمال) أو Win+Space، في تطبيقات أندرويد وبرامج Windows وUbuntu وMac. وبرامج Windows
  ما بقتش تبطّل كتابة بعد التغيير لحد ما تصغّر النافذة. وCtrl+Space بقى للبرامج نفسها.
- **صور الفيديو الخضرا في تطبيق الملفات**: لو كارت الشاشة رجّع صورة فاضية (خضرا)، الصورة بتتعمل بطريقة تانية.
- **زرار F11 في المتصفح وبرامج Windows وUbuntu وMac**: بقى يوصل للبرنامج نفسه، فالمتصفح بيملا الشاشة كلها من غير شريط المهام، وF11 تاني بيرجّعه.
- **تسجيل الشاشة**: كان ممكن ما يبدأش لحد ما تعيد تشغيل الجهاز.
- **اختيار الملفات في المتصفح وبرامج Ubuntu**: زرار إرفاق ملف بقى يفتح نافذة الاختيار.
- **المتصفح بقى Google Chrome بتاع Ubuntu بدل Chromium.** بعد التثبيت أو التحديث الجهاز بينزّل Ubuntu وChrome لوحده (حوالي 500 ميجا، مرة واحدة، ومن نت
  مش محدود). أيقونته بتاخد مكان Chromium على سطح المكتب وشريط المهام، وباهتة لحد ما يجهز. ⚠️ **قبل التحديث:** Chromium بيتشال ومعاه المفضلة وكلمات السر اللي متسجّلة جواه. لو محتاجها
  صدّرها الأول من إعداداته إلى مجلد التنزيلات، وبعدها استوردها في Chrome.
- **إشعار الفيلم المحمي**: لو صفحة في متصفح Windows أو Mac طلبت فيلم محمي (DRM)، بيظهر إشعار، وزرار **فتح** بيفتح نفس الصفحة في Google Chrome بتاع النظام.
  ومتصفح Mac ما بقاش يعلّق عندها.
- **ملفات Windows وUbuntu وMac جوه تطبيق الملفات**: كل نظام متفعّل ليه مكان لوحده في الشريط الجانبي تحت **الأجهزة**، جنب ملفات أندرويد. تفتح وتنسخ وتعدّل
  وتمسح منها عادي، وباقي التطبيقات بتشوفها كمان. أول مرة بعد التشغيل ممكن تاخد ثواني لحد ما Ubuntu يفتح.
- **نوافذ برامج Windows**: التكبير وملء الشاشة والرجوع منه اتظبطوا، والقوائم بتظهر كاملة حتى لو أكبر من نافذتها، والزر X بيقفل، و«لا يستجيب»
  بتظهر للبرنامج اللي واقف فعلًا بس. والألعاب اللي بتبدأ بملء الشاشة أو بدقة أقل المفروض تاخد الشاشة كلها.
- **«فتح باستخدام» فيها برامج Windows وMac**، والملف اللي على فلاشة بيفتح من مكانه من غير نسخ. والفلاشة ليها حرف جوه برامج Windows.
- **ملفات exe بصورها** في تطبيق الملفات، ومن «فتح باستخدام» ← **الإضافة إلى قائمة ابدأ** بتضيف أي برنامج من غير تثبيت، حتى لو على فلاشة أو هارد تاني.
- **التحديث من جوه النظام**: لما ينزل إصدار جديد بيجيلك إشعار، وبتنزّله وتثبّته من **تحديثات النظام**. ولو النت قطع بيكمّل من مكانه.
- **التحديثات بعد كده أصغر بكتير**: من الإصدار الجاي جهازك هينزّل اللي اتغيّر بس، مش النظام كله. وبيتأكد إن النظام الجديد كله سليم قبل ما يستخدمه،
  والقديم بيفضل موجود لحد ما الجديد يشتغل.
- **برامج Windows بقت أخف بكتير**: Chrome كان بياخد 5 جيجا من الذاكرة أول ما يفتح، والنظام بيقفل باقي التطبيقات علشان يكفّيه. دلوقتي
  بياخد أقل من جيجا، وبيفتح أسرع. ده بيخص كل البرامج المبنية زيه، ومعاها أغلب البرامج الكبيرة.
- **الفيديو في Chrome وباقي متصفحات Windows** بيشتغل؛ كان المتصفح بيقفل كله مع أول فيديو. والشاشة مش بتطفي وإنت بتتفرج.
- **ملف السجلات** اللي **التشخيص** بيحفظه بقى فيه كمان اللي يخص برامج Windows وUbuntu وMac.
- **برامج وألعاب Windows أسرع**: البرامج بقت تستنى بعضها جوه النواة نفسها، أسرع حوالي 20 مرة من الأول. ده بيفرق مع أي برنامج بيعمل كذا
  حاجة في نفس الوقت، زي المتصفحات والألعاب.
- **متصفحات Mac والبرامج المبنية زيها** بقت ترسم بكارت الشاشة بدل المعالج، فالصورة والفيديو أنعم. وكمان الفيديو بيتكبّر على الشاشة كلها من غير ما
  المتصفح يقفل، والقوائم اللي جوه صفحات المواقع بتفتح، والشاشة مش بتطفي وإنت بتتفرج.
- **ألعاب Steam وEpic** بتظهر في قائمة ابدأ، وDiscord واللي زيه بأيقونته الصح في شريط المهام.
- **برنامج على فلاشة** بيتثبّت من مكانه، ومعاه الملفات اللي جنبه.
- **40 وظيفة ناقصة** كانت البرامج المشهورة بتطلبها من Windows اتضافت، علشان البرنامج ما يقفلش لما يحتاجها. وأي وظيفة تانية مش موجودة ما بقتش
  تقفل البرنامج: بيكمّل من غيرها.
- **برامج Windows بتظهر في قائمة ابدأ** كلها، حتى اللي متثبتة من قبل التحديث.
- **نوافذ Chrome واللي زيه بتتحرك** مع الماوس زي باقي النوافذ، حتى وهي مكبّرة أو بعرض الشاشة. اسحبها لفوق تتكبّر، ولجنب تاخد النص.
- لو برنامج Windows أو Mac أو Ubuntu سحب الذاكرة كلها بيتقفل هو لوحده، وباقي تطبيقاتك بتفضل مفتوحة.
- لوحة الإشعارات مع العربي بتفتح في مكانها على طول.
- **زرار Windows في الكيبورد** بيفتح قائمة ابدأ مع كل تشغيل للجهاز. كان في حوالي مرة من كل عشرة ما بيعملش حاجة لحد ما تعيد التشغيل.
- البرامج المعمولة بـ ‎.NET 5 لحد 10 بتشتغل من غير ما تثبّتلها حاجة. والمعمولة بـ ‎.NET Framework مش بتقول إنه ناقص، وبألوان النظام.
- **تطبيقات بدء التشغيل**: لو برنامجين من Windows بنفس الاسم، كل واحد بقى ليه مفتاحه.
- **العربي في برامج Windows**: الكتابة جوه الصور والتقارير والطباعة بقت متوصّلة وفي ترتيبها، بعد ما كانت حروف منفصلة ومعكوسة. والأزرار والعناوين
  من اليمين للشمال صح. والمفكرة بتفتح ملفات النص العربي وتحفظها زي باقي النظام.
- **ملف بيفتحه برنامج Windows**، زي صورة أو ملف Word أو دليل الاستخدام، بيفتح بتطبيق النظام بدل رسالة خطأ.
- **برامج Mac المبنية زي Chrome** كانت بتفتح من قائمة ابدأ بنافذة فاضية، ودلوقتي بتفتح عادي. والبرنامج اللي محتاج وظيفة مش موجودة بيكمّل من غيرها.
- **الماوس**: الزرارين اللي على جنب بيشتغلوا في برامج Windows وMac، والحركة أدق في الألعاب، وشريط التمرير بيفضل ماسك لو خرجت برّه النافذة.
- دراع اللعب بيتشاف حتى لو وصّلته والبرنامج مفتوح.
- بعد تحديث النظام، الجزء بتاع برامج Windows وMac بيتحدّث لوحده، ومن غير ما يقفل برامج Windows اللي فاتحها. وزرار **إيقاف** بيوقف التثبيت فعلًا.
- **برامج Mac**: تحديث البرنامج مش بيشيل القديم غير لما الجديد يبقى موجود كله. والملف الناقص، أو المعمول لمعالجات Apple، بتظهر له رسالة تقول المشكلة إيه.
- **الوضع الداكن** بيوصل لبرامج Windows وهي مفتوحة، على كل الأجهزة. وتطبيقات بدء التشغيل مش بتستنى تحديث برامج Windows وMac.
- **قارئ البصمة**: لو جهازك فيه قارئ من حوالي 260 نوع معروفين، هتلاقي **بصمة الإصبع** في **الإعدادات ← الأمان والخصوصية ← فتح قفل الجهاز**، وبتفتح بيها القفل وبتأكد بيها هويتك
  في التطبيقات. كلمة السر بتتطلب بعد كل تشغيل للجهاز، زي الموبايل. الميزة جديدة، ولسه ما اتجربتش على قارئ حقيقي.
- **ألعاب Windows كانت بتبقى أبطأ بعد تحديث النظام**: التحديث كان بيقفل تسريع كارت الشاشة ليها من غير ما يقول. اتصلح، وبيرجع لوحده مع التحديث ده.
- **لو تحديث برامج Windows أو Mac ما كملش**، من نقص مساحة أو قطع كهربا، اللي كان شغال بيفضل شغال. ولو ملف أساسي من بتوع Windows ضاع، بيرجع لوحده.
- **ملف فتحته من برنامج Windows بتطبيق تاني وعدّلت فيه**: التعديل بيرجع لمكان الملف الأصلي، وما بقاش يضيع. ولو البرنامج كمان
  عدّله في نفس الوقت، بيسألك تحتفظ بأنهي نسخة، والتانية بتتحفظ في مستنداتك.
- **إصدار أحدث من النظام الأساسي**: صوت لكل تطبيق لوحده، ونقل النافذة لسطح مكتب تاني من شريطها ومن شريط المهام، وإصلاحات للصوت والكاميرا والبلوتوث.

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

**اللي مش موجود فيها:** Widevine لتطبيقات أندرويد (يعني Netflix مش هيشتغل من التطبيق، افتح موقعه في المتصفح). ومش كل برامج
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

- **Moving and copying files**: when there is not enough room, Files says before it begins how much it needs and how much there is, and writes nothing. A
  move takes the old file away only when the new one is on the disk whole. The same check is there for unpacking, and for files over 4 GB on a FAT32 stick.
- **One shortcut for the language of the keyboard in all systems**: the left Alt+Shift, or Win+Space, in apps for Android and in programs for Windows,
  Ubuntu and Mac. Windows programs do not stop taking what you type after it any more, until their window was minimized. Ctrl+Space is for the programs.
- **Green pictures of films in Files**: when the graphics card gives back an empty (green) picture, it is made in another way.
- **F11 in the browser and in programs for Windows, Ubuntu and Mac** reaches the program: a browser fills the whole screen without the taskbar, and F11 again goes back.
- **Screen recording** could fail to begin until the next start of the computer.
- **Choosing a file in the browser and in programs for Ubuntu**: the button to attach a file opens the window for it.
- **The browser is now Google Chrome of the Ubuntu part, not Chromium.** After the installation or the update the computer gets Ubuntu and Chrome by itself
  (about 500 MB, once, over a connection that does not cost by volume). Its icon takes Chromium's place on the desktop and in the taskbar, and is pale until it is ready. ⚠️ **Before the update:** Chromium goes, and
  with it the bookmarks and passwords kept in it. Export those you need from its settings to Downloads first, and import them in Chrome.
- **A notice for protected films**: when a page in a browser for Windows or Mac wants one (DRM), a notification comes whose **Open** opens the same page in the
  system's Google Chrome. The browser for Mac does not hang at such pages any more.
- **The files of Windows, Ubuntu and Mac are in the Files app**: each system that is on has its own place under **Devices** in the side bar, beside Android's.
  Open, copy, change and delete there as anywhere, and other apps see them too. The first time after a start may take seconds, until Ubuntu runs.
- **Windows of Windows programs**: maximizing, full screen and the way back are mended, menus show whole even when they are larger than their window, X
  closes, and "not responding" is only said of a program that does not respond. Games that start in full screen or in a lower resolution should fill the screen.
- **"Open with" has the programs for Windows and Mac**, and a file on a USB drive opens where it is, without a copy. The drive has a letter in Windows programs.
- **Programs show their own picture** in Files, and **Open with > Add to the start menu** adds one that has no installer, also from a USB drive or another disk.
- **Updates from inside the system**: a notification tells you about a new version, and **System updates** downloads and installs it. A
  download goes on where it was when the connection breaks.
- **The updates after this one are far smaller**: from the next version on only what changed is downloaded, not the whole system. The computer
  checks all of the new system before it uses it, and keeps the old one until the new one runs.
- **Windows programs are far lighter**: Chrome took 5 GB of memory as soon as it opened, and the system closed other apps to make room. Now
  it takes less than one, and opens faster. This goes for all programs made like it, and in part for most large ones.
- **The logs** that **Diagnostics** saves have what the Windows, Ubuntu and Mac programs left as well.
- **Films in Chrome and other browsers for Windows** play; the whole browser ended with the first one. And the screen stays on while you watch.
- **Windows programs and games are faster**: they wait for each other inside the kernel now, some twenty times as fast as before. Every program
  that does several things at once gains from that, browsers and games above all.
- **Browsers for Mac, and programs made like them,** draw with the graphics chip in the place of the processor, so pages and films are smoother.
  A film goes to full screen without ending the browser, the lists on web pages open, and the screen stays on while you watch.
- **Games from Steam and Epic** show in the start menu, and Discord and others like it have their own picture in the taskbar.
- **A program on a USB drive** installs from its place, with the files beside it.
- **40 functions that well-known programs want from Windows** were missing and are there now. And one that is still missing
  does not end the program any more, which goes on without it.
- **Windows programs show in the start menu**, all of them, also those installed before this update.
- **Windows of Chrome and programs like it move** with the mouse like all others, also when they are maximized or as wide as the screen. Pull
  one to the top to maximize it, or to a side for half of the screen.
- A Windows, Mac or Ubuntu program that takes all of the memory is ended itself; the rest of your apps stay open.
- The list of notifications opens in its place at once in languages from right to left.
- **The Windows key** opens the start menu after every start of the computer. In about one of ten it did nothing until the next one.
- Programs made with .NET 5 to 10 run without installing anything for them. Those made with the .NET Framework do not say that it is missing,
  and have the system's colors.
- **Startup apps**: two Windows programs of the same name have a switch each.
- **Arabic in Windows programs**: text in pictures, reports and on paper is joined and in its order; it came as single letters, backwards.
  Buttons and labels run from right to left. Notepad opens and saves text files as the rest of the system does.
- **A file that a Windows program opens**, such as a picture, a Word file or a manual, opens with an app of the system. It was an error.
- **Programs for Mac that are made like Chrome** opened from the start menu with an empty window, and do as they should now. A program that wants
  a function which is not there goes on without it.
- **The mouse**: its side buttons work in Windows and Mac programs, games follow it more exactly, and a scroll bar stays in your hand outside of
  the window.
- A game controller is seen also when you plug it in while the program is open.
- After an update of the system, the part for Windows and Mac programs brings itself up to date, and leaves the Windows programs open that you
  work with. **Stop** ends a setup for good.
- **Programs for Mac**: a new version takes the place of the old one only when all of it is there. A file that is incomplete, or made for Apple's
  own processors, says so.
- **The dark theme** reaches Windows programs that are open on every computer. Apps that start with the computer do not wait for the update of
  Windows and Mac programs.
- **Fingerprint readers**: when the computer has one of about 260 that are known, **Fingerprint** is under **Settings > Security & privacy > Device unlock**. It opens the lock screen
  and tells apps that it is you. The password is asked for after every start, as on phones. This is new, and was not tried on a real reader yet.
- **Games for Windows were slower after an update of the system**: it turned their use of the graphics card off without a word. This update brings it back.
- **When an update of the Windows or Mac programs does not come to its end**, for want of room or of electricity, what worked goes on working. And a file that
  Windows itself needs comes back when it is lost.
- **A file that you opened from a Windows program and changed in an app** changes in its own place too. It was lost before. When the
  program changed it as well, you are asked which one to keep, and the other one goes into your documents.
- **A newer base system**: a volume for each app, windows that move to another desktop from their title bar and from the taskbar, and repairs for
  sound, cameras and Bluetooth.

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

**Not in it:** Widevine for Android apps (so no Netflix app; open its page in the browser). Not every Windows program runs: those with
drivers, most games with a guard against cheating, and current versions of Office and Adobe's do not.

The phone app: [Barq Connect](https://github.com/ZiadAliGamal/barq_connect_android/releases/latest).
The system [collects nothing about you](https://github.com/ZiadAliGamal/barq-os/blob/main/docs/privacy.md).
[Licenses and source code](https://github.com/ZiadAliGamal/barq-os/blob/main/docs/licenses.md) of what is in the ISO.
