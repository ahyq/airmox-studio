# دليل التدريب

## تجهيز البيانات

- ابدأ بنص UTF-8 واضح وخالٍ من الملفات الثنائية.
- استخدم محتوى تملك حق استخدامه.
- احذف الأسرار والبيانات الشخصية غير الضرورية.
- نظّف التكرارات والـ boilerplate إذا كان ذلك مناسباً.
- استخدم ملفاً أكبر من 1,000 byte؛ النموذج الصغير يستفيد من عينة اختبار يمكن فحصها.

## إعدادات البداية

ابدأ مثلاً بـ d_model=64 أو 128، طبقتين أو أربع، ورؤوس 2 أو 4، وcontext بطول 128 أو 256. ارفع batch size فقط إن سمحت الذاكرة. استخدم learning rate بين 1e-4 و3e-4 كبداية تجريبية، ثم قِس الخسارة وثبات التدريب.

## فهم loss

Training loss هي cross-entropy على byte ID التالي في batches التدريب. انخفاضها يعني تحسن التنبؤ على العينات التدريبية، لكنه لا يثبت جودة عامة أو صحة المعلومات. افصل بيانات validation في إصدار لاحق قبل ادعاء قياس التعميم.

## checkpoints

يتم حفظ `latest.pt` دورياً وبشكل ذري، إضافة إلى ملف JSON صغير للبيانات الوصفية. خزّن نسخة احتياطية من checkpoint إذا كان مهماً. لا تحمّل checkpoint من مصدر غير موثوق؛ ملفات PyTorch قد تشكل خطراً عند استخدام طرق تحميل غير آمنة. يستخدم المشروع `weights_only=True`.

## ما الذي ينقص لتدريب جاد؟

Tokenizer BPE/SentencePiece متدرّب على corpus، تقسيم train/validation، streaming data loader، packing، warmup وscheduler، mixed precision، gradient accumulation، تقييم benchmark، logging مثل TensorBoard/W&B، إدارة checkpoints متعددة، وdistributed training.
