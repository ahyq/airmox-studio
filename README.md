# أستديو أيرموكس — Airmox Studio

منصة ويب ذاتية الاستضافة لإدارة نماذج اللغة وتجارب تدريبها وربطها بالتطبيقات: باك-إند FastAPI، قاعدة بيانات SQLite، حلقة تدريب PyTorch حقيقية، وواجهة عربية RTL.

**الدليل الكامل بالعربية: [README_AR.md](README_AR.md)**

## تشغيل سريع

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # لتثبيت PyTorch المناسب لجهازك راجع pytorch.org
cp .env.example .env                     # ثم ضع قيمة عشوائية طويلة في AIRM0X_SECRET_KEY
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

أو عبر Docker: `docker compose up --build` ثم افتح `http://localhost:8000`.

- المتطلبات: Python 3.11+ و PyTorch 2.4+.
- الترخيص: MIT — راجع [LICENSE](LICENSE).

## التوثيق

| الملف | المحتوى |
| --- | --- |
| [README_AR.md](README_AR.md) | الدليل الكامل: المزايا، التشغيل، سير العمل، حدود النشر |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | معمارية المشروع وتدفق البيانات |
| [docs/API_REFERENCE.md](docs/API_REFERENCE.md) | مرجع REST API ومفاتيح الوصول |
| [docs/TRAINING_GUIDE_AR.md](docs/TRAINING_GUIDE_AR.md) | دليل التدريب وbyte tokens |
| [docs/DEPLOYMENT_AR.md](docs/DEPLOYMENT_AR.md) | النشر الذاتي والإعداد للإنتاج |
| [docs/FAQ_AR.md](docs/FAQ_AR.md) | أسئلة شائعة |
| [docs/PRODUCTION_ROADMAP.md](docs/PRODUCTION_ROADMAP.md) | ما ينقص للوصول إلى نسخة إنتاجية |

## ما هي هذه النسخة بصدق

نسخة تأسيسية قابلة للتشغيل والتعديل، وليست منصة تجارية موزعة. محرك التدريب يدعم عائلة GPT decoder-only صغيرة/متوسطة بـ tokenizer من نوع UTF-8 byte-level، ولا يدّعي تدريب نماذج BPE أو إنجاز تريليون token على جهاز شخصي.

## Airmox Studio (English)

Self-hosted web platform for managing language models and training runs. FastAPI backend, SQLite, a real PyTorch training loop (next-byte prediction, AdamW, checkpoint/resume), per-model API keys hashed with SHA-256, and an Arabic RTL interface. Community edition, MIT licensed. See [README_AR.md](README_AR.md) for the full documentation and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the design.
