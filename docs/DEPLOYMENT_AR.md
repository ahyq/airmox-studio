# دليل النشر بالعربية

## إعداد الخادم

1. جهّز Linux VM أو جهازاً مخصصاً مع Python 3.11+.
2. ثبّت PyTorch المناسب للـ CPU أو GPU. تحقق من CUDA عبر `python -c "import torch; print(torch.cuda.is_available())"`.
3. ثبّت المشروع والمتطلبات.
4. أنشئ `.env` يحتوي على secret key عشوائي قوي ومسارات التخزين.
5. شغّل Uvicorn محلياً خلف reverse proxy.

## نموذج Nginx مبسط

```nginx
server {
    listen 443 ssl http2;
    server_name studio.example.com;

    # Configure certificates with your TLS automation tool.
    client_max_body_size 55m;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto https;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 180s;
    }
}
```

## متغيرات البيئة

راجع `.env.example`. عند HTTPS اضبط `AIRM0X_COOKIE_SECURE=1`. لا تستخدم secret key الافتراضي. اجعل مجلدات البيانات والأوزان قابلة للكتابة لمستخدم الخدمة فقط.

## تشغيل خدمة systemd

أنشئ مستخدم نظام مخصصاً، virtualenv، وملف خدمة يشغّل Uvicorn على `127.0.0.1:8000`. لا تشغّل الخدمة بصلاحيات root. أضف `Restart=on-failure` وقيوداً للذاكرة والمعالج بما يناسب الجهاز.

## تنبيه تعدد العمال

لا تشغّل عدة Uvicorn workers في هذا الإصدار. مدير التدريب الحالي داخل ذاكرة عملية واحدة ويستخدم SQLite. تشغيل أكثر من worker سيقسم قائمة المهام ولا يوفر تنسيقاً موزعاً. عند التوسع انقل التدريب إلى Queue وWorkers منفصلة وقاعدة Postgres.
