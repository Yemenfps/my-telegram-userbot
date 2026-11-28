# Nova Userbot

سورس تيليجرام (Telethon) مع نظام إضافات وبوت مساعد.

## التشغيل محلياً
1. `pip install -r requirements.txt`
2. احصل على API_ID/API_HASH من https://my.telegram.org
3. `python gen_session.py` لتوليد STRING_SESSION
4. انسخ `.env.example` إلى `.env` واملأه
5. `python main.py`
6. اكتب `+حالة` ثم `+الاوامر` في أي محادثة

## أوامر التسلية
+تقليد (بالرد أو @يوزر) ثم +استرجاع، ونرد، سهم، سلة، كرة، بولينج، حظ، عملة، اختر، كتابة، قلوب

## إضافة أمر جديد
أنشئ ملفاً في `plugins/` مثل:

    from core import cmd
    @cmd("اهلا", "يرحب بك", "أدوات")
    async def hello(e):
        await e.edit("أهلاً 👋")

## النشر
Docker: `docker build -t nova . && docker run --env-file .env nova`
