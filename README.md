**Uygulama s?r?m?: v1.1.0**

# Beefull | Fatura ve Komisyon Analizi

Fatura toplamından Bee referans formülleriyle PTF, YEKDEM, dağıtım, vergiler ve tedarikçi komisyonunu ayrıştıran Streamlit uygulaması. Başlangıç verileri `data/` altındaki JSON dosyalarındadır. Kaynak tarifesi 04.04.2026, YEKDEM kararı 02.07.2026 tarihli 14718 sayılı karardır; kaynaklar yeni veriyle güncellenmelidir.

## Yerel kurulum

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```

EPİAŞ bilgileri `.streamlit/secrets.toml.example` örneğine göre yerel `.streamlit/secrets.toml` dosyasına veya `EPIAS_USERNAME` ve `EPIAS_PASSWORD` ortam değişkenlerine konur. Secrets dosyasını Git'e eklemeyin. Bilgi yoksa özel PTF ve YEKDEM değerleri kullanılabilir. 16.12.2026 tarihinde canlı TGT, Ekim 2026 saatlik PTF ve 2026 gerçekleşen YEKDEM sorguları doğrulandı; servisler ve yetkiler zamanla değişebilir. Gerçek YEKDEM için birincil uç nokta kullanılır; doğrulanmış yedek uç nokta tanımlanmamıştır.

## Test

```powershell
python -m compileall -q app.py config core services exports ui tests
python -m pytest -v
```

Yerel `Gerekli/` klasöründeki Office dosyaları varsa EPDK dosyalarıyla karşılaştırma testleri de çalışır. Bu dosyalar depoda paylaşılmadığı için GitHub ortamında bu iki test atlanır. `python scripts/kaynak_veri.py` yerel kaynaklardan başlangıç verilerini yeniden üretir; yönetici düzenlemelerinin üzerine yazacağı için yalnızca bilinçli olarak çalıştırın.

## GitHub ve Streamlit Community Cloud

Uygulama klasöründe Git kurulumu sonrası gözden geçirerek:

```powershell
git init
git add .
git status
git commit -m "Beefull analiz uygulaması"
git branch -M main
git remote add origin <DEPO_ADRESI>
git push -u origin main
```

Streamlit Community Cloud'da GitHub deposunu ve `app.py` giriş dosyasını seçin. Uygulama ayarlarındaki Secrets bölümünde aşağıdaki bilgileri sağlayın:

```toml
[epias]
username = "KULLANICI_ADI"
password = "SIFRE"
```

Cloud dosya sistemi kalıcı kabul edilmez. Yönetim ekranlarından JSON indirip depodaki aynı dosyaları güncelleyin. İsteğe bağlı `[github]` bölümünde `token`, `repo` (`sahip/depo`) ve `branch` tanımlanırsa yönetim kayıtları Contents API üzerinden otomatik commit edilir.

**Yayın güvenliği:** Bu sürümde yönetim ekranları herkese açıktır. Her ziyaretçi ortak veri dosyalarını değiştirebilir; GitHub tokenı tanımlanırsa bu değişiklikleri depoya da gönderebilir. Bu nedenle herkese açık üretim yayını öncesi yönetim yetkilendirmesi ve veri bütünlüğü denetimi gereklidir; bu sürüm varsayılanlarıyla GitHub yazma tokenı tanımlamayın.

## Mimari

- `DESIGN.md`: Beefull tasarım sistemi ve dil ilkeleri.
- Ekranlar: Fatura Analizi (tekil ve toplu), Tarife ve Vergi Oranları ve YEKDEM Yönetimi.
- `core/`: saf hesaplama ve toplu işlem.
- `services/`: ağırlıklar, JSON saklama, EPİAŞ, EPDK ayrıştırıcıları ve isteğe bağlı GitHub API.
- `exports/`: canlı formüllü Excel ve Unicode PDF.
- `ui/`: analiz, tarife, YEKDEM ve ödeme ekranları.
- `data/`: gömülü kaynak verileri; `Gerekli/` ve APEF klasörü Git dışıdır.

## CRM arayüzü ve rapor

Aydınlık/karanlık tema oturum boyunca üst bardan değiştirilebilir. Fatura tutarı ve tüketim Türkçe sayı biçimiyle girilir. Hedef komisyon simülatörü ve şelale grafiği varsayılan olarak kapalıdır; özellik bayrakları `config/settings.py` içindedir. Toplu analizde Excel taslağını doldurun, dosyayı yükleyin ve YEKDEM kaynağını seçin. Aynı dönem için PTF yalnızca bir kez sorgulanır.

Tekil Excel raporu yönetici özeti, grafikler, ağırlık ve kaynaklar ile saatlik PTF detayını içerir; toplu raporda portföy, faturalar, piyasa kaynakları ve varsa hatalı satırlar bulunur. Excel formüllerinin sonuçları dosya hesaplama destekli bir uygulamada açıldığında güncellenir. PTF özel değerle girildiğinde saatlik piyasa kayıtları yerine özel değer kullanıldığı açıkça belirtilir. Tasarım ilkeleri `DESIGN.md` dosyasındadır.
