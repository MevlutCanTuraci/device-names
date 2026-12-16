# Cihaz adları

Model kodundan marka ve cihaz adını bulmak için iki JSON dosyası.

| Dosya | Örnek kod | Sonuç |
|---|---|---|
| `apple_devices.json` | `iPhone17,2` | Apple, iPhone 16 Pro Max |
| `android_devices.json` | `SM-S9480` | Samsung, Galaxy S26 Ultra |

## Yapı

İki dosya da aynı yapıdadır. Anahtar model kodu, değer her zaman bir dizidir:

```json
{ "SM-S9480": [{ "brand": "Samsung", "name": "Galaxy S26 Ultra" }] }
```

## Arama

Önce Apple'da, yoksa Android'de ara. İki dosyada ortak kod yoktur.

```js
function findDevice(code) {
  const key = code.trim();
  const matches = apple[key] ?? android[key] ?? [];
  if (matches.length === 0) return { brand: null, name: key };

  const unique = (field) => [...new Set(matches.map((m) => m[field]))];
  const brands = unique("brand");
  return {
    brand: brands.length === 1 ? brands[0] : null, // birden fazla marka: kesin değil
    name: brands.length === 1 ? unique("name").join(" / ") : key,
  };
}
```

- Kodu büyük/küçük harfe çevirme. Bazı farklı cihazlar yalnızca harf büyüklüğüyle ayrışır.
- Android'de `Build.MODEL`, iOS'ta `utsname.machine` değerini gönder.
- Ham model kodunu da sakla. Yeni bir cihaz listeye girince adı sonradan bulunur.

## Erişim

Dosyayı her aramada indirme. Backend'de bellekte tut ya da uygulamada sakla ve haftada bir yenile.

```
https://cdn.jsdelivr.net/gh/MevlutCanTuraci/device-names@main/apple_devices.json
https://cdn.jsdelivr.net/gh/MevlutCanTuraci/device-names@main/android_devices.json
```

jsDelivr yalnızca herkese açık repolarda çalışır.

## Güncelleme

GitHub Action her gün listeleri yeniden üretir ve değişiklik varsa commit eder. Elle çalıştırmak için:

```bash
python3 scripts/update_devices.py
```

Kayıt sayısı %5'ten fazla düşerse ya da yukarıdaki iki örnek bulunamazsa script dosyayı yazmaz ve hata verir.

## Kaynaklar

- Android: [Google Play destekli cihaz listesi](https://storage.googleapis.com/play_public/supported_devices.csv). Google'ın ad vermediği cihazlarda ad olarak model kodu kullanılır.
- Apple: [AppleDB](https://github.com/littlebyteorg/appledb) ve [apple-device-identifiers](https://github.com/kyle-seongwoo-jun/apple-device-identifiers). Lisansları `THIRD_PARTY_LICENSES.md` dosyasındadır.
