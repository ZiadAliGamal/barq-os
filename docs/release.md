<div dir="rtl">

# نشر نسخة جديدة

النسخة بتتبني وبتتنشر على GitHub بضغطة زر، من غير ما تحمّل أو ترفع أي حاجة من جهازك.

## مرة واحدة بس: مفتاح التوقيع

النظام والتحديثات بيتوقّعوا بمفتاح خاص بيك. **احتفظ بنسخة منه في مكان آمن وما تبعتوش لحد:** الأجهزة اللي عليها برق مش هتقبل غير
تحديثات موقّعة بيه.

1. افتح [أسرار المستودع](https://github.com/ZiadAliGamal/barq-os/settings/secrets/actions) واضغط **New repository secret**.
2. في Name اكتب `BARQ_SECUREBOOT_KEY`.
3. في Secret الصق محتوى ملف المفتاح `pc-secureboot.pem` كله، من أول `-----BEGIN PRIVATE KEY-----` لحد آخر سطر.
4. اضغط **Add secret**.

## كل مرة

1. افتح [Release the ISO](https://github.com/ZiadAliGamal/barq-os/actions/workflows/release.yml) واضغط **Run workflow** ثم **Run workflow**.
2. استنى حوالي ساعة. لو علامة العملية بقت خضرا، ملف الـ ISO هيكون في [الإصدارات](https://github.com/ZiadAliGamal/barq-os/releases/latest).

ومن اللحظة دي كل جهاز عليه برق بيشوف الإصدار الجديد في **تحديثات النظام** ويتحدّث بضغطة، من غير ISO ولا فلاشة. الجهاز اللي عليه واحد
من آخر 4 إصدارات بينزّل اللي اتغيّر بس.

اللي بيظهر للناس هناك لما يضغطوا **الجديد** هو القائمة اللي تحت **اللي اتصلح في النسخة دي** في [ملاحظات الإصدار](release-notes.md)، ونسختها الإنجليزي
تحت **Mended in this version**. غيّر الاتنين قبل ما تضغط لو في حاجة جديدة.

**ملف النظام الأساسي:** البناء بيبدأ من ملف حجمه 2.2 جيجا، وأصحابه بيمسحوه بعد يوم أو اتنين من أي إصدار جديد. عشان كده GitHub بيحتفظ بنسخة منه
لوحده من عملية [Keep the base](https://github.com/ZiadAliGamal/barq-os/actions/workflows/base.yml). لو العملية دي بقت حمرا، يبقى الملف راح والمشروع محتاج
ينتقل لإصدار أساسي أحدث.

</div>

# Publishing a release

GitHub builds the ISO and publishes it; nothing has to be downloaded or uploaded.

Once: add the secret `BARQ_SECUREBOOT_KEY` in the repository's [Actions secrets](https://github.com/ZiadAliGamal/barq-os/settings/secrets/actions),
with the whole text of `pc-secureboot.pem` (a private key and its certificate, made by
`device/pc/pc_x86_64/secureboot/make_keys.sh`). **Keep a copy in a safe place and give it to nobody:** computers that run Barq
OS only take updates signed with it.

Then, for every release: [Release the ISO](https://github.com/ZiadAliGamal/barq-os/actions/workflows/release.yml) > **Run workflow**.
It takes about an hour. From that moment every computer that runs Barq OS offers the new version under **System updates**.

What people read there under **What's new** is the list under **Mended in this version** in the [release notes](release-notes.md), and its Arabic
twin above it. Write both before the release.

## What is in a release

| File | For whom |
| --- | --- |
| `BarqOS-….-x86_64.iso`, and its checksum | New computers |
| `BarqOS-….-update.tar` | Installed computers; the system downloads it by itself |
| `BarqOS-….-update-from-VERSION.tar` | The same for computers that have VERSION, one of the last four: only what changed since then |
| `blocks.bin` | The next releases: a short sum of every 4 KB of this system, to find out what changed |
| `sources.txt` | Whoever wants to build exactly this release again: the commits that it is made of |
| `updates.json`, `changelog.md`, `changelog.ar.md` | The system reads these: what the newest version is, where it is, and what is new |

`scripts/image/update_package.py` makes all but the ISO. A computer puts the new system together from its own and the changes, beside the old
one, and takes it only when the checksum of the whole is right; if not, it downloads the whole update the next time. Installed computers follow the release that GitHub calls the latest one, so a version
that went wrong is taken back by deleting its release: the one before becomes the latest again. Computers that have it already keep it, and get
the next one.

The build begins with a file of 2.2 GB whose makers delete it a day or two after their next release. [Keep the base](https://github.com/ZiadAliGamal/barq-os/actions/workflows/base.yml)
keeps a copy in this repository's cache, by itself: as soon as `scripts/image/build.sh` names another release, and twice a week after that. When it turns
red the file is gone, and the project has to move to a newer release of the base.
