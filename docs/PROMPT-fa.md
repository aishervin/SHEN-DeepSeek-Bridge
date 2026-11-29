> ☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™

# دستور تکخطی برای ایجنت داخل اپن کد

این متن را در چت OpenCode بچسبانید:

```
دستورالعمل موجود در AGENT.md مخزن https://github.com/aishervin/SHEN-DeepSeek-Bridge رو دقیقاً اجرا کن تا مدل deepseek-web/deepseek-web-chat به لیست مدلهای اپن کد اضافه بشه و فرمانهای tool calling تست بشوند. از VNC و کرون و کیل کردن پروسها استفاده نکن.
```

# پرامپت مخصوص دیپسیک (اسکیل دائمی)

متن کامل `skill.md` در ریشهٔ مخزن قرار دارد و توسط bridge در هر پیام تزریق میشود. خلاصهٔ فارسی آن:

```
همیشه زمانی که نیاز به ابزار داری، دقیقاً یک بلاک بده:
<tool_call>
{"name":"shell","arguments":{"command":"pwd"}}
</tool_call>
چند بلاک پشتسرهم مجاز است. بعد از بلاک متوقف شو و منتظر نتیجه بمان. نتیجه به شکل [tool result: name] میرسد؛ بعد از آن خودکار ادامه بده تا کار تمام شود. اگر خطای [system]: invalid tool_call رسید، بدون عذرخواهی بلاک رو اصلاح کن.
```

---
☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™
