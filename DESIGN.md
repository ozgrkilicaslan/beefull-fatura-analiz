# Beefull tasarım sistemi

Enerji maliyetlerini açık ve güvenilir gösteren, veri yoğun kurumsal arayüz. Görsel hiyerarşi, erişilebilirlik, açık dil ve sayısal karşılaştırma önceliklidir. Tasarım yaklaşımı [frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design), [Impeccable](https://github.com/pbakaus/impeccable) ve [awesome-design-md](https://github.com/VoltAgent/awesome-design-md) kaynaklarından esinlenir.

## Renk ve tipografi

- Marka: `#F5B700`; hover `#E0A600`; yumuşak yüzey `#FEF9E7`.
- Karbon: `#0F172A`, `#111827`; ikincil metin `#475569`.
- Arka plan `#F8FAFC`, yüzey `#FFFFFF`, sınır `#E2E8F0`.
- Avantaj `#059669` / `#ECFDF5`; uyarı `#D97706` / `#FFFBEB`; yüksek maliyet `#DC2626` / `#FEF2F2`.
- Inter, Plus Jakarta Sans veya yerel system-ui; sayılarda `tabular-nums`, Türkçe para ve yüzde biçimi.

## Bileşen ve dil ilkeleri

Kompakt gruplar, belirgin başlıklar, düşük kontrastlı sınırlar ve yeterli boşluk kullan. Kartlar mali değerleri, kaynak ve tarih bilgilerini açıkça ayırsın. Hata ve boş durumlar eylem öneren kısa Türkçe cümleler içersin. Grafikler negatif değerleri gizlemesin. Kişisel bilgileri ekrana veya rapora yalnızca kullanıcı isterse dahil et. Erişilebilir widget etiketleri, klavye erişimi ve mobil uyum korunur. Streamlit yerel konteynerleri kullanılır; iframe ile tasarım yapılmaz. Yönetim ekranlarının açık olması ve yedekleme sınırı yayın öncesinde değerlendirilir.
