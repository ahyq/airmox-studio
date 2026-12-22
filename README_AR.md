# أستديو أيرموكس — Airmox Studio

منصة ويب ذاتية الاستضافة لإدارة نماذج اللغة وتجارب تدريبها وربطها بالتطبيقات. المشروع يتضمن واجهة عربية RTL، حسابات مستخدمين، إدارة النماذج والبيانات، تدريب Transformer فعلي من أوزان عشوائية، حفظ checkpoints، ومفاتيح API مستقلة لكل نموذج.

> **الحالة بصدق:** هذه نسخة تأسيسية كبيرة وقابلة للتشغيل والتعديل، وليست بعد منصة موزعة تجارية تنافس خدمات تدريب LLM الضخمة. محرك التدريب الحالي يدعم عائلة GPT decoder-only صغيرة/متوسطة، ويستخدم tokenizer من نوع UTF-8 byte-level. لا يدّعي تدريب نماذج BPE أو نماذج عشوائية المعمارية أو إنجاز تريليون token على جهاز محدود.

## المزايا الموجودة فعلياً

- تسجيل حساب ودخول وخروج مع تخزين كلمات المرور باستخدام PBKDF2-HMAC-SHA256.
- عزل النماذج ومجموعات البيانات ومفاتيح API حسب المستخدم.
- إنشاء GPT من تهيئة عشوائية: d_model، الطبقات، رؤوس الانتباه، وطول السياق.
- رفع ملفات TXT وMD وCSV وJSONL وLOG بترميز UTF-8.
- حلقة تدريب PyTorch حقيقية: next-byte prediction، Cross Entropy، backpropagation، AdamW، gradient clipping.
- متابعة الخطوات والخسارة وعدد byte tokens من قاعدة البيانات.
- إيقاف آمن مع حفظ checkpoint يتضمن الأوزان وحالة optimizer.
- استكمال التدريب من آخر checkpoint متى كانت بنية النموذج نفسها.
- توليد نص من checkpoint عبر REST API متحقق من مفتاح API.
- إصدار مفتاح فريد لكل عملية تكامل؛ الخادم يحفظ SHA-256 hash فقط، ويظهر المفتاح الكامل مرة واحدة. عند إنشاء المفتاح يختار المستخدم Telegram أو موقع ويب أو تطبيق هاتف أو Python ويحصل على مثال ربط مناسب.
- مثال جاهز لربط Telegram عبر aiogram، وأمثلة لخادم ويب Python وNode.js. محادثات البوت تستدعي النموذج فقط ولا تحدّث الأوزان تلقائياً.
- Docker، اختبارات أولية، توثيق عربي، وصفحات مساعدة داخل الاستديو.

## المتطلبات

- Python 3.11 أو أحدث.
- PyTorch 2.4 أو أحدث، مع اختيار نسخة CPU أو CUDA المناسبة لجهازك من موقع PyTorch الرسمي.
- ذاكرة RAM ومساحة تخزين تناسب حجم النموذج والبيانات. ابدأ بإعداد صغير.

## التشغيل على Windows 10/11

افتح PowerShell داخل مجلد المشروع:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

ضع القيمة العشوائية الناتجة في `.env` مكان `AIRM0X_SECRET_KEY`، ثم شغّل:

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

افتح `http://127.0.0.1:8000` في المتصفح. للربط من شبكة خارجية، لا تفتح المنفذ مباشرة قبل إعداد HTTPS وreverse proxy وجدار ناري.

## التشغيل على Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
python -c 'import secrets; print(secrets.token_urlsafe(48))'
# ضع القيمة في AIRM0X_SECRET_KEY داخل .env
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

أو نفّذ `./run.sh` بعد تثبيت المتطلبات وإعداد `.env`.

## التشغيل باستخدام Docker

```bash
docker compose up --build
```

ثم افتح `http://localhost:8000`. تحفظ البيانات في مجلدات volume المحلية. غيّر `AIRM0X_SECRET_KEY` في `docker-compose.yml` قبل أي نشر حقيقي، ولا تستخدم القيمة الافتراضية.

## سير العمل داخل الموقع

1. أنشئ حساباً.
2. من **نماذجي** أنشئ نموذجاً. الإعدادات الافتراضية مقصودة لتكون صغيرة نسبياً.
3. من **مجموعات البيانات** ارفع ملفاً نصياً UTF-8 أكبر من 1,000 بايت.
4. من **استديو التدريب** اختر النموذج والبيانات وحدد هدفاً صغيراً للتجربة. وافق على تنبيه الموارد ثم ابدأ.
5. راقب byte tokens وsteps وloss. ينتج عن التدريب ملف `checkpoints/<user-id>/<model-id>/latest.pt`.
6. بعد ظهور checkpoint، اذهب إلى **مفاتيح API** وأصدر مفتاحاً للنموذج.
7. اختبر المفتاح من قسم التكامل أو بالأمر `python key.py verify`.

## وحدات التدريب: نقطة مهمة جداً

المحرك الحالي يستخدم `ByteTokenizer`: كل بايت من نص UTF-8 يمثل ID من 0 إلى 255. لذلك الرقم في لوحة التدريب هو **byte tokens** وليس BPE tokens. الحرف العربي عادةً يحتاج عدة بايتات؛ فلا تقارن عداد هذا المشروع بعداد tokenizer مثل GPT-2 أو Llama مباشرة.

النسخة الحالية تقرأ ملف dataset كاملاً إلى RAM عند بدء التدريب؛ لا تستخدم ملفات أكبر من ذاكرة الخادم المتاحة. الحد الافتراضي للرفع 50 MB ويمكن تغييره عبر `AIRM0X_MAX_UPLOAD_MB`، لكن تغيير حد الرفع وحده لا يضيف دعماً لبيانات أكبر من الذاكرة.

## هل ينفّذ تدريب 1 تريليون token؟

الموقع ينفّذ حلقة تدريب حقيقية، لكن إدخال `1,000,000,000,000` هدفاً لا يخلق قدرة حوسبة. الهدف سيستمر حتى يصل فعلياً إلى العدد أو يتوقف بسبب الموارد/الخطأ/الإيقاف. لا يمكن اعتبار تريليون byte tokens هدفاً عملياً على هاتف أو PC عادي أو جلسة Colab مجانية؛ يحتاج الأمر إلى بنية موزعة ووقت وميزانية حوسبة وتخزين كبيرة للغاية. ابدأ بتجارب صغيرة وقِس throughput الفعلي على جهازك.

## المفتاح وملف key.py

`key.py` هو عميل ربط يتحقق من المفتاح ويتصل بالـ API ويستخدمه من Python أو Telegram. **لا ينشئ هذا الملف مفتاحاً يقبله الخادم محلياً**؛ إصدار المفاتيح يجب أن يتم من لوحة الموقع حتى يستطيع الخادم تسجيل بصمتها وربطها بالمستخدم والنموذج. لو أنشأ كل مستخدم سلسلة عشوائية على جهازه فلن يعرف الخادم أنها صادرة منه، ولذلك سيرفضها.

إنشاء المفتاح:

- افتح **مفاتيح API** داخل الموقع.
- اختر اسماً مثل `Telegram Production` أو `Website Backend`.
- اختر النموذج ثم اضغط إصدار المفتاح.
- انسخ القيمة الظاهرة مرة واحدة واحفظها كمتغير بيئة باسم `AIRMOX_API_KEY`.

مثال تحقق:

```bash
export AIRMOX_API_KEY='airmx_live_REPLACE_ME'
export AIRM0X_BASE_URL='http://127.0.0.1:8000'
python key.py verify
```

مثال prompt:

```bash
python key.py chat "اكتب فقرة تعريفية قصيرة"
```

## ربط Telegram

ثبّت الحزمة الاختيارية:

```bash
pip install -e '.[telegram]'
```

ضع Telegram Bot Token الذي حصلت عليه من BotFather، ومفتاح Airmox الذي أنشأته من لوحة الموقع:

```bash
export TELEGRAM_BOT_TOKEN='YOUR_TELEGRAM_BOT_TOKEN'
export AIRMOX_API_KEY='airmx_live_YOUR_SERVER_KEY'
export AIRM0X_BASE_URL='http://127.0.0.1:8000'
python examples/telegram_bot.py
```

في Windows PowerShell استخدم `$env:TELEGRAM_BOT_TOKEN="..."` وهكذا. ملف المثال لا ينشئ بوتاً جديداً عبر Telegram؛ هو يربط بوتاً تملك token الخاص به بالنموذج.

## API

`GET /v1/keys/verify` — تحقق من المفتاح.

`GET /v1/models` — النموذج المرتبط بالمفتاح.

`POST /v1/chat/completions` — توليد نص. مثال:

```bash
curl http://127.0.0.1:8000/v1/chat/completions \
  -H "Authorization: Bearer $AIRMOX_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"prompt":"user: مرحباً\nassistant:","max_tokens":80}'
```

توثيق OpenAPI متاح في `/api-docs` عند تشغيل الخادم.

## بنية المشروع

```text
airmox-studio/
├── app/
│   ├── main.py                  # FastAPI application
│   ├── config.py                # environment configuration
│   ├── db.py                    # SQLite schema and sessions
│   ├── security.py              # password and API key security
│   ├── routes/                  # auth, workspace, inference APIs
│   ├── services/                # background training manager
│   ├── templates/               # Arabic RTL application UI
│   └── static/                  # CSS and JavaScript
├── training/
│   ├── model.py                 # GPT Transformer
│   ├── tokenizer.py             # UTF-8 byte tokenizer
│   ├── dataset.py               # corpus loader and batches
│   └── engine.py                # real PyTorch training loop
├── sdk/client.py                # Python API client
├── key.py                       # user-facing connection helper
├── examples/                    # Telegram, Python, Node and sample corpora
├── tests/                       # automated tests
├── docs/                        # architecture, deployment, security, FAQ, roadmap
├── data/                        # database and uploaded corpora
├── checkpoints/                 # model weights and optimizer state
└── docker-compose.yml
```

## حدود النشر العام

قبل فتح الموقع للعامة، نفّذ على الأقل: HTTPS وreverse proxy، تغيير secret key، إيقاف التسجيل المفتوح أو إضافة حماية من الإساءة، Postgres بدلاً من SQLite عند تعدد المستخدمين، queue/worker منفصل بدلاً من thread داخل web process، quotas وrate limiting، مراقبة GPU/CPU، نسخاً احتياطية، تخزيناً آمناً للبيانات، سياسة حذف واحتفاظ، ومراجعة أمنية. هذا الإصدار مقصود كقاعدة قوية قابلة للتطوير وليس ادعاءً بأنه مكتمل لمستوى SaaS ضخم.

## أدوات الإدارة

- `python scripts/check_environment.py` لفحص Python وPyTorch والذاكرة التخزينية المتاحة.
- `python scripts/estimate_training.py --tokens 1000000000000 --tokens-per-second 100 1000 10000` لحساب زمن رياضي بحسب throughput تقيسه بنفسك.
- `python scripts/backup.py` لنسخ قاعدة البيانات والبيانات والأوزان إلى أرشيف مضغوط. احفظ النسخ في مكان خاص وآمن.

## الاختبارات

```bash
pip install -e '.[dev,training]'
pytest -q
```

## الترخيص

MIT — راجع `LICENSE`.
