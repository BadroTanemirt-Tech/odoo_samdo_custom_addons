# دليل تطبيق الترحيل الآمن - خطوة بخطوة

## المتطلبات الأساسية:
- ✅ Windows 11 + VSCode
- ✅ Odoo 18 Community
- ✅ PostgreSQL مع قاعدة البيانات: `odoo_samdo_db_test`
- ✅ النسخة الاحتياطية جاهزة

## الخطوة 1: تطبيق التحديثات على الكود

### 1.1 تحديث ملف customer_need_line.py
```bash
# في VSCode، افتح الملف:
C:\Users\Badro\Desktop\Development\odoo_samdo_db\odoo-18.0\custom_addons\custom_contact_type\models\customer_need_line.py
```

**أضف هذا الكود في بداية الكلاس:**
```python
# حقل مؤقت للاحتفاظ بالبيانات القديمة أثناء الترحيل
old_spare_name_id = fields.Many2one('spare.part.master.name', string='Old Spare Name (Migration)', readonly=True)

@api.model
def _migrate_spare_names_to_v2(self):
    """
    دالة لترحيل البيانات من approved names إلى approved names v2
    """
    _logger.info("بدء ترحيل أسماء قطع الغيار من V1 إلى V2...")
    
    # البحث عن جميع السجلات التي لها spare_name_id قديم
    old_records = self.search([('old_spare_name_id', '!=', False), ('spare_name_id', '=', False)])
    
    migrated_count = 0
    failed_count = 0
    
    for record in old_records:
        try:
            old_name = record.old_spare_name_id.name
            
            # البحث عن الاسم في V2 أو إنشاؤه
            v2_name = self.env['spare.part.master.name.v2'].search([('name', '=', old_name)], limit=1)
            if not v2_name:
                v2_name = self.env['spare.part.master.name.v2'].create({'name': old_name})
                _logger.info(f"تم إنشاء اسم جديد في V2: {old_name}")
            
            # تحديث السجل
            record.spare_name_id = v2_name.id
            migrated_count += 1
            
        except Exception as e:
            _logger.error(f"فشل في ترحيل السجل {record.id}: {str(e)}")
            failed_count += 1
    
    _logger.info(f"انتهى الترحيل. تم ترحيل {migrated_count} سجل، فشل {failed_count} سجل")
    return {'migrated': migrated_count, 'failed': failed_count}
```

### 1.2 تحديث تعريف الحقل spare_name_id
**غير هذا السطر:**
```python
# من:
spare_name_id = fields.Many2one('spare.part.master.name', string='Spare Name')

# إلى:
spare_name_id = fields.Many2one('spare.part.master.name.v2', string='Spare Name')
```

## الخطوة 2: إيقاف Odoo وتطبيق التحديثات

### 2.1 إيقاف الخادم
```bash
# في Command Prompt أو PowerShell
# اذهب إلى مجلد Odoo
cd "C:\Users\Badro\Desktop\Development\odoo_samdo_db\odoo-18.0"

# أوقف الخادم إذا كان يعمل (Ctrl+C)
```

### 2.2 تشغيل التحديث
```bash
# تشغيل Odoo مع تحديث الوحدة
python odoo-bin -c odoo.conf -u custom_contact_type -d odoo_samdo_db_test --stop-after-init
```

## الخطوة 3: حفظ البيانات القديمة

### 3.1 تشغيل Odoo Shell
```bash
python odoo-bin shell -c odoo.conf -d odoo_samdo_db_test
```

### 3.2 تنفيذ سكريبت الحفظ
```python
# في Odoo Shell
# حفظ البيانات القديمة
env.cr.execute("""
    UPDATE customer_need_line 
    SET old_spare_name_id = spare_name_id 
    WHERE spare_name_id IS NOT NULL 
    AND old_spare_name_id IS NULL
""")
env.cr.commit()

# التحقق من عدد السجلات المحفوظة
env.cr.execute("SELECT COUNT(*) FROM customer_need_line WHERE old_spare_name_id IS NOT NULL")
count = env.cr.fetchone()[0]
print(f"تم حفظ {count} سجل من البيانات القديمة")

# اخرج من Shell
exit()
```

## الخطوة 4: تشغيل الترحيل

### 4.1 تشغيل Odoo Shell مرة أخرى
```bash
python odoo-bin shell -c odoo.conf -d odoo_samdo_db_test
```

### 4.2 تنفيذ الترحيل
```python
# تشغيل دالة الترحيل
result = env['customer.need.line']._migrate_spare_names_to_v2()
print(f"تم ترحيل {result['migrated']} سجل بنجاح")
print(f"فشل في ترحيل {result['failed']} سجل")

# التحقق من النتائج
migrated_records = env['customer.need.line'].search([('spare_name_id', '!=', False)])
print(f"إجمالي السجلات المرحلة: {len(migrated_records)}")

# اخرج من Shell
exit()
```

## الخطوة 5: التحقق والاختبار

### 5.1 تشغيل Odoo عادي
```bash
python odoo-bin -c odoo.conf
```

### 5.2 اختبار النظام
1. افتح المتصفح: `http://localhost:8069`
2. سجل دخول إلى قاعدة البيانات `odoo_samdo_db_test`
3. اذهب إلى CRM → Opportunities
4. افتح أي فرصة بها Customer Needs
5. تحقق من أن البيانات موجودة في حقل Spare Name

## الخطوة 6: التنظيف (اختياري - بعد التأكد)

### 6.1 بعد أسبوع من التأكد من استقرار النظام
```python
# في Odoo Shell
# حذف الحقل المؤقت (اختياري)
env.cr.execute("ALTER TABLE customer_need_line DROP COLUMN IF EXISTS old_spare_name_id")
env.cr.commit()
```

## في حالة وجود مشاكل - الاسترجاع:

### الاسترجاع السريع:
```python
# في Odoo Shell
env.cr.execute("""
    UPDATE customer_need_line 
    SET spare_name_id = old_spare_name_id 
    WHERE old_spare_name_id IS NOT NULL
""")
env.cr.commit()
print("تم استرجاع البيانات القديمة")
```

### الاسترجاع الكامل:
```bash
# استرجاع من النسخة الاحتياطية
pg_restore -h localhost -U odoo18 -d odoo_samdo_db_test your_backup_file.sql
```

## ملاحظات مهمة:

1. **احتفظ بالنسخة الاحتياطية** لمدة أسبوع على الأقل
2. **اختبر جيداً** قبل حذف البيانات المؤقتة
3. **يمكن تكرار عملية الترحيل** دون مشاكل
4. **راقب الـ logs** للتأكد من عدم وجود أخطاء

هل تريد البدء بتطبيق هذه الخطوات؟