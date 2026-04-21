# Local Passport + Iraqi Visa Extractor v2

نسخة محدثة تتضمن:
- OCR متعدد المحاولات
- تحسين صور متعدد
- استخراج الجواز
- استخراج التأشيرة العراقية الحديثة
- Auto Correction AI
- واجهة رسومية محلية Tkinter

## التثبيت
```bash
pip install -r requirements.txt
```

ثم ثبّت Tesseract OCR على جهازك، وتأكد أن اللغات المطلوبة متوفرة:
- eng
- ara
- rus
- fra
- spa
- chi_sim

## التشغيل من الواجهة
```bash
python gui.py
```

## التشغيل من سطر الأوامر
```bash
python main.py --image path/to/file.jpg --hint passport
python main.py --image path/to/file.jpg --hint iraqi_visa_new
python main.py --image path/to/file.jpg --save-json result.json
```
