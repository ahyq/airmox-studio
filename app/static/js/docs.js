window.AIRMOX_DOCS = {
  start: {
    title: 'البداية السريعة',
    body: `
      <p>أستديو أيرموكس منصة ذاتية الاستضافة لإدارة بياناتك وتجارب تدريب نموذج GPT صغير من البداية. كل مستخدم يرى موارده ومفاتيحه فقط.</p>
      <h3>خطواتك الأولى</h3>
      <ul><li><b>أنشئ نموذجاً:</b> اختر عرض التمثيل وعدد الطبقات والرؤوس وطول السياق. تبدأ الأوزان عشوائياً.</li><li><b>ارفع بيانات نصية:</b> ابدأ بملف TXT واضح ومنظف، UTF-8، وحجمه أقل من الحد المحدد بالخادم.</li><li><b>ابدأ التدريب:</b> حدد هدفاً صغيراً أولاً، مثل 20,000 أو 50,000 byte tokens، لتتأكد من أن الإعداد يعمل.</li><li><b>أنشئ مفتاح API:</b> اربطه بالنموذج بعد توفر checkpoint أولي.</li></ul>
      <div class="docs-tip">ابدأ بتجربة صغيرة. نجاح تشغيل التدريب والتحقق من حفظ الأوزان أهم من إدخال رقم ضخم منذ البداية.</div>
      <h3>ما الذي يتم إنشاؤه؟</h3><p>قاعدة SQLite للحسابات والبيانات الوصفية، ملفات البيانات داخل data/users، وأوزان النموذج داخل checkpoints. احتفظ بنسخة احتياطية من المجلدين وقاعدة البيانات.</p>`
  },
  training: {
    title: 'كيف يعمل التدريب؟',
    body: `
      <p>يحتوي المشروع على Decoder-only Transformer بأسلوب GPT. تُنشأ الطبقات والـ embeddings بأوزان عشوائية ثم تُحدّث بواسطة AdamW باستخدام توقع الرمز التالي (next-token prediction).</p>
      <h3>خط أنابيب التدريب</h3><ul><li>قراءة مجموعة البيانات النصية وترميز UTF-8 إلى byte IDs بين 0 و255.</li><li>اقتطاع عينات عشوائية بطول block_size وتكوين input/target منزاح رمزاً واحداً.</li><li>حساب Cross Entropy، ثم backpropagation وتحديث الأوزان.</li><li>حفظ checkpoint ذرياً يتضمن model state وoptimizer state وعدّاد الرموز والخطوات والخسارة.</li></ul>
      <h3>ما المقصود بالـ tokens هنا؟</h3><p>هذه النسخة تستخدم ByteTokenizer: كل بايت UTF-8 هو وحدة تدريب واحدة. الحرف العربي غالباً يتكون من أكثر من بايت؛ لذلك 1,000,000 byte tokens ليست 1,000,000 BPE tokens. الأرقام في لوحة التدريب معنونة بهذا الوضوح.</p>
      <h3>الاستكمال</h3><p>عند إيقاف المهمة يتم حفظ checkpoint عند نقطة آمنة. إعادة تشغيل مهمة للنموذج نفسه تحمل آخر checkpoint إذا كانت بنية النموذج متطابقة. التدريب لا يستمر تلقائياً بعد إعادة تشغيل الخادم؛ شغّل مهمة جديدة للاستكمال.</p>`
  },
  keys: {
    title: 'إنشاء مفتاح API',
    body: `
      <p>من قسم مفاتيح API اضغط إنشاء مفتاح، اكتب اسماً وصفياً، ثم اختر النموذج. يولد الخادم قيمة عشوائية آمنة بصيغة <code>airmx_live_...</code> ويخزن SHA-256 hash فقط.</p>
      <h3>قواعد الأمان</h3><ul><li>المفتاح الكامل يظهر مرة واحدة لحظة الإنشاء. انسخه إلى مدير أسرار أو متغير بيئة.</li><li>كل مفتاح مرتبط بحساب ونموذج محدد. لا يستطيع استخدام نموذج يخص حساباً آخر.</li><li>عند إلغاء المفتاح، تفشل الطلبات التالية به فوراً.</li><li>لا تضع مفتاحاً سرياً داخل JavaScript في متصفح عام أو داخل تطبيق موبايل منشور؛ استخدم backend وسيطاً.</li></ul>
      <h3>اختبار المفتاح</h3><pre>curl http://localhost:8000/v1/keys/verify \\
  -H "Authorization: Bearer $AIRMOX_API_KEY"</pre>`
  },
  telegram: {
    title: 'ربط بوت Telegram',
    body: `
      <p>يوجد نوعان مختلفان من المفاتيح: Telegram Bot Token تنشئه عبر BotFather، ومفتاح Airmox الذي تصدره من صفحة مفاتيح API. يحتاج المثال إلى الاثنين.</p>
      <h3>الإعداد</h3><ol><li>أنشئ البوت من BotFather وخذ Telegram token.</li><li>أنشئ مفتاح Airmox واربطه بالنموذج.</li><li>ثبت الحزم الاختيارية: <code>pip install aiogram requests</code>.</li><li>شغّل المثال من مجلد المشروع بعد ضبط متغيرات البيئة.</li></ol>
      <pre>export TELEGRAM_BOT_TOKEN="123:telegram-token"
export AIRMOX_API_KEY="airmx_live_your-secret"
export AIRM0X_BASE_URL="http://127.0.0.1:8000"
python examples/telegram_bot.py</pre>
      <div class="docs-tip">لا ترسل مفاتيح Telegram أو Airmox في الدردشة أو داخل مستودع عام. إذا تسرب أي مفتاح، ألغِه وأنشئ بديلاً.</div>
      <p>يمكن نسخ المثال الجاهز من <code>examples/telegram_bot.py</code>. البوت يرسل نص المستخدم إلى endpoint ثم يعيد النص المولد. جودة الرد تعتمد على بيانات التدريب وحجم النموذج؛ النموذج الصغير العشوائي لن يصبح مساعداً متقدماً بمجرد ربطه.</p>`
  },
  website: {
    title: 'ربط موقع ويب',
    body: `
      <p>أفضل بنية هي Browser → Backend الخاص بك → Airmox Studio. احتفظ بمفتاح Airmox في الخادم ولا ترسله إلى المتصفح.</p>
      <h3>مثال Python backend</h3><pre>import os, requests

AIRM0X_URL = os.getenv("AIRM0X_BASE_URL", "http://127.0.0.1:8000")
API_KEY = os.environ["AIRMOX_API_KEY"]

def ask_model(text):
    response = requests.post(
        AIRM0X_URL + "/v1/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}"},
        json={"prompt": text, "max_tokens": 120},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]</pre>
      <p>استخدم HTTPS في الإنتاج، وضع مصادقة وحدود طلبات أمام endpoint الخاص بموقعك. لا تعرض عنوان إدارة الاستديو للعامة دون حماية مناسبة.</p>`
  },
  mobile: {
    title: 'ربط تطبيق هاتف',
    body: `
      <p>لا تضع مفتاح Airmox الدائم داخل APK أو IPA؛ يمكن استخراج الأسرار المضمنة في التطبيق. اجعل تطبيق الهاتف يطلب من خادمك أنت، وخادمك يتصل بـ Airmox.</p>
      <h3>البنية المقترحة</h3><pre>Android / iOS app
       │ user session token
       ▼
Your application backend
       │ AIRM0X_API_KEY (secret)
       ▼
Airmox Studio /v1/chat/completions</pre>
      <p>يمكن استخدام HTTPS، وتوثيق المستخدم النهائي، وتحديد عدد الطلبات لكل حساب، وتسجيل الأخطاء من الخادم الوسيط. استخدم Keychain أو Android Keystore لبيانات الجلسة قصيرة العمر.</p>`
  },
  limits: {
    title: 'الحدود والموارد',
    body: `
      <p>هذا إصدار تأسيسي حقيقي قابل للتشغيل والتوسعة، وليس منصة موزعة لتدريب نماذج ضخمة بحجم تجاري.</p>
      <h3>التريليون token</h3><p>الواجهة تقبل هدفاً كبيراً حتى تتمكن من تخطيط التجارب، لكنها لا توفر موارد الحوسبة. تدريب 1T byte tokens يتطلب وقتاً وذاكرة ومعالجة وتخزيناً هائلة؛ جهاز CPU شخصي أو جلسة Colab مجانية لن يكونا حلاً عملياً لهذا الحجم.</p>
      <h3>قيود الإصدار</h3><ul><li>مهمة تدريب واحدة في الوقت نفسه على عملية الخادم الواحدة.</li><li>مخزن بيانات SQLite مناسب للتطوير والمشاريع الصغيرة؛ استخدم PostgreSQL عند التوسع.</li><li>البيانات تُحمّل في RAM عند بدء التدريب؛ لا ترفع corpus أكبر من الذاكرة المتاحة.</li><li>المعمارية Byte-level GPT تعليمية وبسيطة، وليست بديلة لنماذج LLM الحديثة أو tokenizer BPE.</li><li>لا يوجد distributed training أو multi-node scheduling أو autoscaling.</li></ul>
      <div class="docs-tip">للنشر العام: استخدم HTTPS، reverse proxy، Postgres، تخزين كائنات للبيانات والأوزان، queue/worker منفصل، مراقبة موارد، نسخاً احتياطية، ومراجعة أمنية قبل فتح التسجيل.</div>`
  }
};
