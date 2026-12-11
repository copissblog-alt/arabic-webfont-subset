# خطوط الويب العربية دون إبطاء الموقع: من 902 كيلوبايت إلى 90

الخط العربي أثقل كثيراً من اللاتيني، لأنه يحمل لكل حرف أشكاله في أول الكلمة ووسطها وآخرها. فـ IBM Plex Sans Arabic حجمه 227 كيلوبايت لوزن واحد بصيغة TTF، ومواقع عربية كثيرة تحمّل أربعة أوزان. والنتيجة على الجوال: صفحة بيضاء بلا نص ثانيتين، ثم يظهر كل شيء دفعة واحدة.

`subset.py` يحوّل خطوطك إلى WOFF2 مقسَّم (عربي ولاتيني)، ويكتب CSS جاهزاً، ويتأكد أن ربط الحروف لم يتأثر.

الشرح الكامل والقياس: https://qeeid.com/arabic-web-fonts-woff2-subset-font-display-speed/

## القياس (Chromium، شبكة 1.6 ميجابت و150ms، وسيط 5 محاولات)

| | ملفات الخط | الحجم | ظهور النص (LCP) | اكتمال الخطوط |
|---|---|---|---|---|
| 4 أوزان TTF، الإعداد الافتراضي | 4 | 902 KB | 2012 ms | 4968 ms |
| 4 أوزان TTF مع `font-display: swap` | 4 | 902 KB | 208 ms | 4963 ms |
| وزنان WOFF2 مقسَّمان، swap وpreload | 2 | 90 KB | 300 ms | 794 ms |

## الاستعمال

```bash
pip install -r requirements.txt

python3 subset.py IBMPlexSansArabic-Regular.ttf:400 IBMPlexSansArabic-Bold.ttf:700 \
  --family "IBM Plex Sans Arabic" --out public/fonts --url /fonts/ --check
```

```
IBMPlexSansArabic-Regular.ttf                226,560  (original)
  ibm-plex-sans-arabic-ar-400.woff2           45,308
  ibm-plex-sans-arabic-latin-400.woff2        19,272
  joining check: identical
...
<link rel="preload" href="/fonts/ibm-plex-sans-arabic-ar-400.woff2" as="font" type="font/woff2" crossorigin>
```

ثم أضف `fonts/fonts.css` إلى صفحتك، وسطر الـ preload في `<head>`.

## ما يفعله

1. **WOFF2 بدل TTF:** الحروف نفسها مضغوطة بـ Brotli. وكل المتصفحات الحديثة تدعمه.
2. **ملفان لكل وزن:** عربي (مع الأرقام وعلامات الترقيم) ولاتيني. والصفحة العربية الخالصة لا تحمّل الملف اللاتيني أصلاً، فـ `unicode-range` في CSS تجعله خاصاً بالحروف اللاتينية.
3. **`--layout-features='*'`:** ربط الحروف وأشكالها المتصلة خصائص OpenType داخل الخط. لو حذفتها أداة التقسيم لظهرت الحروف منفصلة.
4. **`--check`:** يرسم جملة عربية فيها همزات وتشكيل وأرقام بالخط الأصلي وبالمقسَّم ويقارنهما بكسلاً ببكسل. والاختبار يتأكد أن الفحص يكشف تقسيماً بلا خصائص OpenType (أكثر من 1000 بكسل مختلف).
5. **CSS جاهز:** اسم عائلة واحد للملفات كلها، و`font-display: swap`، وخط بديل قريب المقاس (Tahoma) لتقليل إزاحة التخطيط.

## نصائح

- **وزنان يكفيان** لأغلب المواقع: عادي وعريض. والوزن الخفيف يُستبدل بلون أفتح.
- **preload للوزن العادي وحده:** فهو نص الصفحة كله. تحميل كل الأوزان مسبقاً يعيدك إلى المشكلة.
- **`crossorigin` في preload** مطلوب حتى لو كان الخط من موقعك، وإلا حمّله المتصفح مرتين.
- **لا تقسّم على أحرف الصفحة الحالية وحدها** (`--text`)، وإلا ظهر أول حرف جديد بخط آخر.
- **ذاكرة المتصفح:** ترويسة تخزين طويلة (سنة) مع اسم ملف يتغير حين يتغير الخط.
- **Google Fonts** تقسّم الخطوط العربية وتقدمها WOFF2 تلقائياً. فإن استعملتها، يبقى عليك عدد الأوزان و`&display=swap`.

## الاختبارات

```bash
python3 -m unittest discover -s tests -v
```

## الترخيص

الكود: MIT. خط IBM Plex Sans Arabic في `tests/fonts` للاختبار فقط: SIL Open Font License (`tests/fonts/OFL.txt`).
