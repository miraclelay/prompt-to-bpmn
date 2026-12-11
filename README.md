
Gemini API kullanarak doğal dildeki iş süreci tariflerinden BPMN diyagramları üreten bir proje.

Kullanıcı, sürecin adımlarını, onay koşullarını ve olası sonuçlarını metin olarak tarif eder. Sistem bu tarifi görevler, karar noktaları ve bitiş olayları içeren bir BPMN modeline dönüştürür.

## Örnek · Satın alma talebi onayı

1. Satın alma talebi birim yöneticisinin onayına gider.
2. Yönetici onaylarsa talep tutarı kontrol edilir.
3. Tutar 50.000 TL’yi aşarsa finans onayı istenir. Tutar 50.000 TL veya altındaysa süreç yönetici onayıyla tamamlanır.
4. Yönetici veya finans ekibi talebi reddederse süreç ret ile sona erer.

### Üretilen BPMN diyagramı

![Yönetici onayı, tutar kontrolü ve finans onayı adımlarını gösteren satın alma talebi BPMN diyagramı](examples/purchase-request/diagram.png)

## Kullanılan teknolojiler

- **Gemini API** — Doğal dildeki süreç tarifinden model üretimi
- **BPMN** — İş sürecindeki görevlerin, kararların ve akışların modellenmesi

## Yol haritası

- [ ] Doğal dildeki gereksinimlerden low-code ERP ekranları üretmek
- [ ] Üretilen ekranları ilgili BPMN görevleriyle eşleştirmek
