# Hesap Silme — Flutter Entegrasyon Dokümanı

Backend tarafı tamamlandı ve testleri geçiyor. Bu doküman Flutter tarafında yapılacak işi tarif eder.

**Akış:** Ayarlar → "Hesabı Sil" butonu → açılan modalde kullanıcı inputa `delete` yazar → "Sil" butonu aktifleşir → tıklanınca hesap silinir → uygulama otomatik olarak çıkış yapıp login ekranına döner.

---

## Endpoint

| | |
|---|---|
| **Method** | `DELETE` |
| **Path** | `/api/v1/users/me` |
| **Auth** | `Authorization: Bearer <access_token>` (zorunlu) |
| **Body** | `{ "confirmation": "delete" }` |

### Başarılı yanıt

`204 No Content` — gövde boş döner. Hesap kalıcı olarak silinmiştir.

### Hata yanıtları

| Kod | Durum | `detail` |
|---|---|---|
| `400` | Onay metni hatalı | `"Onay metni hatalı. Silmek için 'delete' yazın."` |
| `401` | Token yok / geçersiz / süresi dolmuş | `"Kimlik doğrulaması gerekli"` vb. |
| `422` | `confirmation` alanı hiç gönderilmemiş | Pydantic hata yapısı |

Onay metni sunucuda `.strip().lower()` ile karşılaştırılır; yani `delete`, `DELETE`, ` Delete ` kabul edilir. `sil`, `delet`, `delete me` reddedilir.

---

## Backend ne yapıyor (bilgi amaçlı)

Silme davranışı kullanıcının partneri olup olmamasına göre değişir:

- **Partneri varsa:** Çift ve ortak liste **korunur**. Silinen kullanıcının eklediği ürünler partnere devredilir — partner listede hiçbir şey kaybetmez, sadece o ürünlerin "ekleyen" bilgisi artık partnerin adını gösterir.
- **Tek başınaysa:** Çift ve tüm ürünleri birlikte silinir.

Flutter tarafında bu ayrımı ele almana gerek yok; her iki durumda da yanıt `204`.

---

## Otomatik çıkış nasıl çalışıyor

**Ayrı bir logout endpointi çağırmana gerek yok.** JWT stateless olduğu için kullanıcı silindiği anda hem access hem refresh token'ı geçersizleşir — ikisi de `401` dönmeye başlar.

Flutter tarafında yapılması gereken: `204` alındıktan sonra local storage'daki token'ları temizle ve login ekranına yönlendir.

> ⚠️ **Dikkat:** `204` sonrası token'ları **hemen** temizle. Aksi halde arka planda tetiklenen herhangi bir istek `401` alır ve mevcut refresh interceptor'ın devreye girip refresh denemesi yapar; refresh de `401` döneceği için gereksiz bir hata döngüsü oluşur. Silme başarılı olduğu anda önce storage'ı temizle, sonra navigate et.

---

## Örnek istek (Dio)

Dio, `DELETE` isteğinde `data` parametresini destekler:

```dart
Future<void> deleteAccount() async {
  await dio.delete(
    '/api/v1/users/me',
    data: {'confirmation': 'delete'},
  );
}
```

`http` paketi kullanıyorsan `Request` üzerinden body göndermen gerekir:

```dart
final request = http.Request('DELETE', Uri.parse('$baseUrl/api/v1/users/me'))
  ..headers.addAll({
    'Authorization': 'Bearer $accessToken',
    'Content-Type': 'application/json',
  })
  ..body = jsonEncode({'confirmation': 'delete'});

final response = await request.send();
```

---

## Repository / Service katmanı

```dart
Future<void> deleteAccount() async {
  try {
    await dio.delete(
      '/api/v1/users/me',
      data: {'confirmation': 'delete'},
    );
    // 204 — silme basarili
    await authStorage.clear();   // once token'lari temizle
    // sonra login ekranina yonlendir
  } on DioException catch (e) {
    if (e.response?.statusCode == 400) {
      throw AccountDeleteException(e.response?.data['detail'] as String?);
    }
    rethrow;
  }
}
```

---

## Modal davranışı

- Input boşken **Sil** butonu **disabled** olmalı.
- Buton yalnızca `controller.text.trim().toLowerCase() == 'delete'` olduğunda aktifleşir.
- Sil'e basıldığında butonu loading state'e al ve tekrar tıklamayı engelle (çift istek gitmesin).
- İptal butonu modalı kapatır, hiçbir istek atılmaz.
- İşlem geri alınamaz olduğu için modal metninde bunu açıkça belirt.

Önerilen modal metni:

> **Hesabını silmek üzeresin**
>
> Bu işlem geri alınamaz. Hesabın kalıcı olarak silinecek ve uygulamadan çıkış yapılacak.
>
> Devam etmek için aşağıya **delete** yaz.

Partneri olan kullanıcılar için ek bir bilgi notu göstermek istersen: *"Eklediğin ürünler partnerinin listesinde kalmaya devam edecek."*

---

## Test kontrol listesi

- [ ] Input boşken Sil butonu pasif
- [ ] Yanlış metin (`sil`, `delet`) yazınca buton pasif kalıyor
- [ ] `delete` yazınca buton aktifleşiyor
- [ ] Sil'e basınca `204` dönüyor ve login ekranına yönleniyor
- [ ] Silme sonrası token'lar storage'dan temizlenmiş
- [ ] Silme sonrası geri tuşuyla uygulamaya dönülemiyor
- [ ] Silinen hesapla tekrar login denenince `401` alınıyor
- [ ] İnternet yokken anlamlı bir hata mesajı gösteriliyor

---

## Backend referansları

| Dosya | İçerik |
|---|---|
| `app/routers/users.py` | `DELETE /users/me` endpointi, onay kontrolü |
| `app/services/account.py` | Silme mantığı (ürün devri, boş çift temizliği) |
| `app/schemas/user.py` | `AccountDeleteIn`, `DELETE_CONFIRMATION_TEXT` |
| `tests/test_account.py` | 7 test — onay metni, token geçersizleşmesi, ürün devri |

Swagger üzerinden manuel denemek için: http://127.0.0.1:8000/docs → **users** → `DELETE /api/v1/users/me`
