# راهنمای اجرای نسخه یکپارچه Peyv-Nevis

## ساختار
- `app/`: بک‌اند FastAPI
- `my-app/`: فرانت‌اند React (Create React App)

## ۱) نصب و اجرای بک‌اند
در ریشه پروژه، یک محیط مجازی بسازید و فعال کنید؛ سپس:
```bash
pip install -r requirements.txt
```
فایل `.env.example` را به `.env` کپی کنید و `SECRET_KEY` را با یک مقدار تصادفی حداقل ۳۲ کاراکتری جایگزین کنید. مطمئن شوید FFmpeg و ffprobe در PATH هستند و Ollama با مدل `qwen2.5:3b` اجرا می‌شود.

اجرا:
```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```
سلامت سرویس: `http://127.0.0.1:8001/health`  
مستندات: `http://127.0.0.1:8001/docs`

## ۲) نصب و اجرای فرانت‌اند
در ترمینال دوم:
```bash
cd my-app
npm install --legacy-peer-deps
```
در صورت نیاز فایل `my-app/.env` بسازید:
```env
REACT_APP_API_URL=http://127.0.0.1:8001
REACT_APP_MAX_FILE_SIZE_MB=500
```
سپس:
```bash
npm start
```
فرانت‌اند در `http://localhost:3000` اجرا می‌شود.

## هماهنگی API
مسیرهای سازگار با فرانت‌اند بدون پیشوند `/api` فراهم شده‌اند:
- `POST /auth/register` و `POST /auth/login` (JSON)
- `POST /process` (multipart: file و language)
- `GET /history`
- `GET /history/{id}`
- `PATCH /history/{id}` با بدنه `{ "transcript": "..." }`
- `DELETE /history/{id}`
- `POST /fact-check`

مسیرهای اصلی `/api/...` نیز حفظ شده‌اند.

## محدودیت‌ها و زبان‌ها
- حداکثر حجم پیش‌فرض: ۵۰۰ مگابایت
- حداکثر مدت صوت: ۹۰۰ ثانیه (۱۵ دقیقه)
- درخواست فرانت‌اند برای پردازش تا ۳۰ دقیقه منتظر می‌ماند.
- فایل آپلود و WAV میانی پس از پردازش، حتی در صورت خطا، پاک می‌شوند؛ فایل‌های رهاشده قدیمی نیز پاک‌سازی می‌شوند.
- برای حالت خودکار و کردی، Whisper به فارسی یا ترکی اجبار نمی‌شود؛ زبان‌های fa و en در صورت انتخاب صریح force می‌شوند.
- ثبت‌نام و ورود هر دو توکن JWT برمی‌گردانند. نام نمایشی در حال حاضر از ورودی فرانت‌اند (ثبت‌نام) و بخش قبل از @ ایمیل (ورود مجدد) ساخته می‌شود؛ مدل کاربر فیلد نام مستقل ندارد.

## ارزیابی WER
فایل مرجع و خروجی Whisper را به صورت UTF-8 آماده کنید:
```bash
python tests/wer.py reference.txt hypothesis.txt
```
تست‌های واحد:
```bash
python -m unittest discover -s tests -v
```

## نکته اعتبارسنجی
تست‌های WER و کامپایل نحوی فایل‌های Python در بسته اجرا شده‌اند. اجرای کامل سرویس، تست اتصال واقعی Ollama/Whisper و ساخت production فرانت‌اند نیازمند نصب وابستگی‌ها، مدل‌ها و FFmpeg در محیط مقصد است و در این بسته به‌عنوان تست موفق ادعا نشده است.
