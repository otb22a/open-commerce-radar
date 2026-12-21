# Open Commerce Radar

An early-stage, offline, open-source toolkit for inventory reconciliation and commerce-data validation. Version 0.1.0 focuses on CSV stock reconciliation. It does not fetch product data, verify external sources, or connect to marketplaces.

## Quick start

Requires Python 3.10 or newer; no third-party dependencies.

```sh
python radar.py examples/expected.csv examples/counted.csv
python radar.py examples/expected.csv examples/counted.csv --output report.json
python -m unittest discover -s tests -v
```

Inputs must be UTF-8 CSV (with optional BOM) with unique headers including `sku,quantity`. SKU values are case-sensitive strings, normalized to NFC and trimmed; leading zeroes are preserved. Quantities are nonnegative whole numbers up to 1 trillion. Duplicate and invalid SKUs are excluded from reconciliation and reported for manual review. Missing stock values are never treated as zero. Differences are counted minus expected. The report is JSON; output files are never overwritten. Exit codes: 0 = matched, 1 = discrepancies or validation issues, 2 = input/output error. Sample data is fictional.

## العربية

أداة مفتوحة المصدر لمطابقة جرد المخزون والتحقق من جودة بيانات التجارة. تعمل محليًا دون إرسال البيانات عبر الإنترنت. النسخة الأولى تقارن ملفي CSV للرصيد المتوقع والجرد الفعلي، وتكشف المعرفات المكررة والكميات غير الصالحة والنواقص والاختلافات.

استخدم الحقلين `sku,quantity` في الملفين. لا تُعامل الكمية المفقودة باعتبارها صفرًا. القيمة السالبة في حقل الفرق تعني عجزًا، والموجبة تعني زيادة. أوامر التشغيل والاختبار موضحة أعلاه. البيانات التجريبية خيالية.

للمساهمة: افتح Issue لوصف المشكلة أو اقترح Pull Request مع اختبار مناسب. لا ترفق بيانات عملاء حقيقية أو مفاتيح أو بيانات حسابات.

## Scope and roadmap

- Current: local CSV validation, reconciliation, JSON reporting and automated tests.
- Future: browser UI, Arabic/English UI, CSV export and additional catalog validation.
- Not included: scraped data, platform accounts, affiliate credentials, or verified market analytics.

MIT license (see repository LICENSE).
