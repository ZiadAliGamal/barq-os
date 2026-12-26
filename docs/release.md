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

</div>

# Publishing a release

GitHub builds the ISO and publishes it; nothing has to be downloaded or uploaded.

Once: add the secret `BARQ_SECUREBOOT_KEY` in the repository's [Actions secrets](https://github.com/ZiadAliGamal/barq-os/settings/secrets/actions),
with the whole text of `pc-secureboot.pem` (a private key and its certificate, made by
`device/pc/pc_x86_64/secureboot/make_keys.sh`). **Keep a copy in a safe place and give it to nobody:** computers that run Barq
OS only take updates signed with it.

Then, for every release: [Release the ISO](https://github.com/ZiadAliGamal/barq-os/actions/workflows/release.yml) > **Run workflow**.
It takes about an hour.
