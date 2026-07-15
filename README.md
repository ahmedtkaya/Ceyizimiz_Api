# Çeyizimiz API

Çeyizimiz Flutter uygulamasının FastAPI backend'i. Evlenecek çiftlerin çeyiz listesini birlikte yönetmesini sağlar: ortak ürün listesi, favoriler, alışveriş takibi, bütçe istatistikleri ve davet koduyla partner eşleştirme.

## Teknolojiler

- FastAPI + Python 3.11+, SQLAlchemy 2.0 (async), Alembic
- PostgreSQL (Supabase) — geliştirmede SQLite de kullanılabilir
- JWT (access + refresh), bcrypt
- pytest + httpx

## Kurulum

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # sonra .env'i düzenleyin
```

### Supabase bağlantısı

`.env` içindeki `DATABASE_URL` değerini Supabase'den alın:
**Dashboard → Project Settings → Database → Connection string**

```
DATABASE_URL=postgresql+asyncpg://postgres:[YOUR-PASSWORD]@db.[YOUR-PROJECT-REF].supabase.co:5432/postgres
```

- URL'in başı `postgresql+asyncpg://` olmalı (Supabase `postgresql://` verir, `+asyncpg` ekleyin).
- **Direct bağlantı (port 5432)** önerilir; Alembic migration'ları için şarttır.
- **Transaction pooler (port 6543)** kullanırsanız uygulama pgbouncer uyumu için
  `statement_cache_size=0` ayarını otomatik yapar (URL'de `pooler.supabase.com` algılanır).
- `JWT_SECRET` için üretimde rastgele bir değer kullanın: `openssl rand -hex 32`

Supabase olmadan lokalde denemek için:

```
DATABASE_URL=sqlite+aiosqlite:///./ceyizimiz.db
```

### Veritabanı şeması ve demo verisi

```bash
alembic upgrade head      # tabloları oluşturur
python -m scripts.seed    # Elif & Mert çifti + 16 örnek ürün (idempotent)
```

Seed sonrası giriş bilgileri: `elif@example.com` / `sifre123` ve `mert@example.com` / `sifre123`

### Çalıştırma

```bash
uvicorn app.main:app --reload
```

Swagger arayüzü: http://127.0.0.1:8000/docs

## API Özeti

Tüm endpoint'ler `/api/v1` altındadır; auth dışındakiler `Authorization: Bearer <access_token>` ister.

| Alan | Endpoint'ler |
|---|---|
| Auth | `POST /auth/register` (opsiyonel `invite_code` ile çifte katılım), `POST /auth/login`, `POST /auth/refresh`, `GET /auth/me` |
| Çift | `GET /couple`, `PATCH /couple` (bütçe, düğün tarihi), `POST /couple/invite`, `POST /couple/join` |
| Kullanıcı | `PATCH /users/me` (ad, bildirim tercihi), `DELETE /users/me` (hesap silme — [sil.md](sil.md)) |
| Ürünler | `GET/POST /products`, `GET/PATCH/DELETE /products/{id}` — filtreler: `category`, `is_favorite`, `is_done`, `limit`, `offset` |
| İstatistik | `GET /stats/summary` (bütçe ve ana sayfa ekranlarının tüm türev değerleri) |
| Kategoriler | `GET /categories` (sabit 6 kategori) |

Davet akışı: kayıt olan kullanıcı için otomatik bir çift oluşur → `GET /couple` veya `POST /couple/invite` ile davet kodu alınır → partner bu kodla `register` ya da `POST /couple/join` üzerinden aynı çifte bağlanır (bir çift en fazla 2 kişi).

## Test

```bash
pytest
```

Testler in-memory SQLite kullanır; Supabase bağlantısı gerekmez.
# Ceyizimiz_Api
