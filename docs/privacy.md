# Privacy

[بالعربية](#الخصوصية)

Barq OS collects nothing about you or how you use it. There is no account, no server of ours, no statistics and no error reports that
are sent. Logs stay on the computer; when you save them in **Diagnostics**, they go into a file that you choose, and nowhere else.

## What the computer contacts by itself

| What for | When | Where |
| --- | --- | --- |
| Is there internet, or a sign-in page? | When it joins a network | `connectivitycheck.gstatic.com`, `www.google.com`: the check that every Android has |
| The time | After the start, and now and then | `time.android.com` |
| Where you are | Only if you turn on the **online location service** in the setup or in microG's settings, and an app asks: it sends the Wi-Fi networks around | `api.positon.xyz` |
| The list of apps | When F-Droid looks for updates | `f-droid.org` and its mirrors |
| Firmware that may not be handed on | Once, only with certain chips (some Broadcom Wi-Fi and Bluetooth, some touchscreens, the camera of some MacBooks) | Public collections on `github.com`; `updates.cdn-apple.com` |
| Is there a new version of Barq OS? | Every 3 hours on an installed computer, and when you open **System updates** | The list in our [releases](https://github.com/ZiadAliGamal/barq-os/releases/latest) on `github.com`. Nothing that tells the computer or you apart goes along with it, and nothing is downloaded before you press **Download** |
| Ubuntu and its Google Chrome, the browser of the system | Once, by itself, on an installed computer whose connection does not cost by volume. Never again if you remove it | `images.linuxcontainers.org`, `archive.ubuntu.com`, `security.ubuntu.com`, `dl.google.com` |
| Google Chrome's picture for the desktop | Once, when there is a connection | `www.gstatic.com` or `www.google.com` |
| The browser's own data | While Google Chrome is used | Google, by [its rules](https://policies.google.com/privacy) |
| Google Play | Only when you turn it on in the App center | `dl.google.com` for the download. From then on Google's services talk to Google as on every phone that has them, and [Google's rules](https://policies.google.com/privacy) apply to that |
| ARM translator | Only when you turn it on in the App center | `dl.google.com`, `codeload.github.com` |
| Ubuntu programs | When you install or update such a program | `images.linuxcontainers.org`, `archive.ubuntu.com`, `security.ubuntu.com` |
| Windows programs | Only when you turn them on, or install a part of them in Settings | `dl.winehq.org`, `download.microsoft.com`, `download.visualstudio.microsoft.com`, `github.com`, `raw.githubusercontent.com`, `www.nuget.org`, `files.pythonhosted.org`, and Ubuntu's addresses |

Mac programs, when you turn them on, come from `objectstorage.eu-frankfurt-1.oraclecloud.com`, where their makers keep them, and Ubuntu's
addresses.

microG is in the system so that apps find what they expect of Google's services. Its registration with Google and its push messages are
off until you switch them on in its settings. Google's own services take its place when you turn on Google Play, and it comes back when you
remove that.

## Barq Connect

The phone and the computer talk to each other directly, on your own network, encrypted, after you have paired them. Nothing goes over the
internet. Control of the computer from the phone is off until you switch it on.

## What others do

Websites, and apps that you install, have their own rules. **Settings > Security & privacy** shows what each app may use.

---

<div dir="rtl">

# الخصوصية

لا يجمع Barq OS أي بيانات عنك أو عن استخدامك. لا يوجد حساب، ولا خادم لنا، ولا إحصائيات، ولا تقارير أعطال تُرسَل. تبقى السجلات على
الكمبيوتر، وعندما تحفظها من تطبيق **التشخيص** توضع في ملف تختار مكانه أنت ولا تذهب إلى أي مكان آخر.

## ما يتصل به الكمبيوتر من تلقاء نفسه

| السبب | متى | العنوان |
| --- | --- | --- |
| هل يوجد إنترنت أو صفحة تسجيل دخول؟ | عند الاتصال بشبكة | <span dir="ltr">`connectivitycheck.gstatic.com`</span> و<span dir="ltr">`www.google.com`</span>، وهو الفحص الموجود في كل أندرويد |
| الوقت | بعد التشغيل ومن حين لآخر | <span dir="ltr">`time.android.com`</span> |
| موقعك | فقط إذا فعّلت **خدمة الموقع عبر الإنترنت** أثناء الإعداد أو من إعدادات microG وطلب تطبيق موقعك: تُرسَل إليها شبكات Wi-Fi المحيطة | <span dir="ltr">`api.positon.xyz`</span> |
| قائمة التطبيقات | عندما يبحث F-Droid عن تحديثات | <span dir="ltr">`f-droid.org`</span> والمرايا التابعة له |
| برامج تشغيل ثابتة لا يُسمح بتوزيعها | مرة واحدة، ومع شرائح معينة فقط (بعض شرائح Broadcom للواي فاي والبلوتوث، وبعض شاشات اللمس، وكاميرا بعض أجهزة MacBook) | مجموعات عامة على <span dir="ltr">`github.com`</span>، و<span dir="ltr">`updates.cdn-apple.com`</span> |
| هل يوجد إصدار جديد من برق؟ | كل 3 ساعات على الكمبيوتر المثبَّت عليه، وعندما تفتح **تحديثات النظام** | القائمة الموجودة في [إصداراتنا](https://github.com/ZiadAliGamal/barq-os/releases/latest) على <span dir="ltr">`github.com`</span>. لا يُرسَل معها أي معرّف لك أو للكمبيوتر، ولا يُنزَّل شيء قبل أن تضغط **تنزيل** |
| Ubuntu ومعه Google Chrome، متصفح النظام | مرة واحدة من تلقاء نفسه، على كمبيوتر مثبَّت عليه النظام وباتصال غير محدود. ولا يتكرر إذا أزلته | <span dir="ltr">`images.linuxcontainers.org`</span> و<span dir="ltr">`archive.ubuntu.com`</span> و<span dir="ltr">`security.ubuntu.com`</span> و<span dir="ltr">`dl.google.com`</span> |
| صورة Google Chrome لسطح المكتب | مرة واحدة، عند وجود اتصال | <span dir="ltr">`www.gstatic.com`</span> أو <span dir="ltr">`www.google.com`</span> |
| بيانات المتصفح نفسه | أثناء استخدام Google Chrome | Google، وفق [قواعدها](https://policies.google.com/privacy) |
| Google Play | فقط عندما تفعّله من مركز التطبيقات | <span dir="ltr">`dl.google.com`</span> للتنزيل. بعد ذلك تتصل خدمات Google بخوادم Google كما في أي هاتف يحتويها، وتنطبق عليها [قواعد Google](https://policies.google.com/privacy) |
| مترجم ARM | فقط عندما تفعّله من مركز التطبيقات | <span dir="ltr">`dl.google.com`</span> و<span dir="ltr">`codeload.github.com`</span> |
| برامج Ubuntu | عند تثبيت أحد هذه البرامج أو تحديثه | <span dir="ltr">`images.linuxcontainers.org`</span> و<span dir="ltr">`archive.ubuntu.com`</span> و<span dir="ltr">`security.ubuntu.com`</span> |
| برامج Windows | فقط عندما تفعّلها أو تثبّت جزءًا منها من الإعدادات | <span dir="ltr">`dl.winehq.org`</span> و<span dir="ltr">`download.microsoft.com`</span> و<span dir="ltr">`download.visualstudio.microsoft.com`</span> و<span dir="ltr">`github.com`</span> و<span dir="ltr">`raw.githubusercontent.com`</span> و<span dir="ltr">`www.nuget.org`</span> و<span dir="ltr">`files.pythonhosted.org`</span> وعناوين Ubuntu |

عندما تفعّل برامج Mac تُنزَّل من <span dir="ltr">`objectstorage.eu-frankfurt-1.oraclecloud.com`</span> حيث يضعها صانعوها، ومن عناوين Ubuntu.

يوجد microG في النظام لتجد التطبيقات ما تتوقعه من خدمات Google. تسجيله لدى Google ورسائله الفورية متوقفة حتى تفعّلها من إعداداته. عندما
تفعّل Google Play تحل خدمات Google نفسها محله، ويعود هو عندما تزيلها.

## Barq Connect

يتحدث الهاتف والكمبيوتر معًا مباشرة على شبكتك أنت، باتصال مشفّر، بعد أن تقرنهما. لا يمر أي شيء عبر الإنترنت، والتحكم في الكمبيوتر من
الهاتف متوقف حتى تفعّله.

## ما يفعله غيرنا

لمواقع الويب وللتطبيقات التي تثبّتها قواعدها الخاصة. تعرض **الإعدادات > الأمان والخصوصية** ما يستطيع كل تطبيق استخدامه.

</div>
