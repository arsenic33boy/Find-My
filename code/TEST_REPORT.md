# گزارش آزمون Find My

از پوشه اصلی در PowerShell دستور زیر را اجرا کنید. این دستور نتیجه هر تست و تعداد موارد موفق و ناموفق را نشان می‌دهد.

```powershell
.\test.cmd
```

برای نصب روی سیستم جدید [راهنمای راه‌اندازی](../README.md) را ببینید. داده‌های آزمایش در حافظه یا فایل موقت قرار می‌گیرند. اجرای برنامه اصلی برای تست‌ها لازم نیست.

| مجموعه | تعداد | محدوده |
|---|---:|---|
| [واحد پایتون](../backend/tests/test_units.py) | ۲۶ | احراز هویت، خروج، نقش، اعتبارسنجی، ایجاد، جست‌وجو، جزئیات، مجوزها و مدیریت |
| [API](../backend/tests/test_api.py) و [سناریوهای تکمیلی](../backend/tests/test_features.py) | ۳۹ | نشست، CSRF، SQLite، پاسخ خطا، حفظ داده و حساب آزمایشی |
| [سناریوهای جامع](../backend/tests/test_workflows.py) | ۵ | گردش آگهی، ماندگاری، نقش‌ها و نشست‌ها، تاریخ و جست‌وجو |
| [هم‌زمانی](../backend/tests/test_concurrency.py) | ۲ | فقط یک پاسخ ۲۰۰ و یک پاسخ ۴۰۹ برای درخواست‌های رقیب هر نقش |
| [واحد جاوااسکریپت](userStoryTest/FunctionTest/listing.test.js) | ۱۴ | محدودیت فیلدها، دسته‌بندی، ارقام فارسی، سال کبیسه و روزهای هفته تقویم شمسی |
| [مرورگر](../backend/tests/browser.cjs) | ۱ | ورود، بازیابی نشست، ثبت هر دو نوع، انتخاب و ذخیره تاریخ شمسی، جست‌وجو، تماس، بازگشت، حذف و خروج در Chrome |

برای اجرای پنج سناریوی جدید از ریشه پروژه در PowerShell از دستور زیر استفاده کنید.

```powershell
.\backend\.venv\Scripts\python.exe -m pytest -m workflow -v
```

## پوشش نیازمندی‌ها

| شناسه SRS | نمونه تست‌ها |
|---|---|
| FR1–FR5 | `test_login_normalizes_email_and_returns_role`, `test_blank_credentials`, `test_csrf_session_login_and_logout` |
| FR6–FR10 | `test_create_ignores_forged_fields_and_appears_immediately`, `test_invalid_field`, `test_staff_cannot_create_listing` |
| FR11–FR16 | `test_search_and_visibility`, `test_empty_search_returns_active_only` |
| FR17–FR20 | `test_student_details_exposes_reporter_email_only`, `test_unavailable_details` |
| FR21–FR26 | `test_staff_search_return_delete_and_retention`, `test_simultaneous_returns_have_one_winner` |
| FR27–FR31 | `test_student_error_precedence`, `test_student_return_hidden_everywhere`, `test_student_can_return_own_listing_once` |
| FR32–FR35 | `test_authentication_before_csrf`, `test_student_cannot_access_staff_endpoints`, `browser.cjs` |

## اجرای جداگانه

```powershell
node --test code/userStoryTest/FunctionTest/listing.test.js
cd backend
.\.venv\Scripts\python -m pytest -v tests/test_units.py
.\.venv\Scripts\python -m pytest -v
.\.venv\Scripts\python check_browser.py
```

آزمون مرورگر به Chrome و نصب وابستگی‌ها با `npm ci` در پوشه backend نیاز دارد. در صورت نبود Playwright، دستور کلی از این بخش با پیام مشخص عبور می‌کند.
