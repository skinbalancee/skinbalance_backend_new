# ERD SkinBalance

```mermaid
erDiagram
    USERS ||--o{ SCANS : "melakukan"
    USERS ||--o{ REMINDERS : "punya"
    USERS ||--o{ SLEEP_LOGS : "mencatat"
    USERS ||--o{ DIET_LOGS : "mencatat"
    USERS ||--o{ WATER_LOGS : "mencatat"
    INGREDIENTS ||--o{ INGREDIENT_TARGETS : "relevan untuk"
    INGREDIENTS |o--o{ PRODUCTS : "bahan aktif"

    USERS {
        uuid id PK
        varchar name
        varchar email UK
        varchar password_hash
        int age "10-90, boleh kosong"
        varchar gender "Perempuan / Laki-laki"
    }
    SCANS {
        uuid id PK
        uuid user_id FK
        varchar skin_type "Berminyak/Kering/Normal/Sensitif"
        text_array problems "mis. Berjerawat, Pori besar"
        int age
        varchar image_file "nama file, boleh kosong"
        varchar analyzer "mock / ml"
        timestamp created_at
    }
    PRODUCTS {
        uuid id PK
        varchar brand
        varchar name UK
        varchar type "serum, toner, sunscreen, ..."
        varchar skin_type "kunci model, huruf kecil"
        varchar concern "kunci model, huruf kecil"
        varchar active_ingredient
        varchar size
        int release_year
        text shopee_url
        text image_url
        uuid ingredient_id FK "boleh kosong"
    }
    INGREDIENTS {
        uuid id PK
        varchar name UK
        text benefit
        text note
        int sort_order
    }
    INGREDIENT_TARGETS {
        uuid id PK
        uuid ingredient_id FK
        varchar kind "problem / skin_type"
        varchar target
        int rank "kecil = prioritas"
    }
    REMINDERS {
        uuid id PK
        uuid user_id FK
        varchar key "pagi/malam/rutin/scan"
        varchar title
        bool weekly
        int hour
        int minute
        int_array days "1=Senin ... 7=Minggu"
        bool enabled
    }
    SLEEP_LOGS {
        uuid id PK
        uuid user_id FK
        date date "unik per user"
        numeric hours
        varchar quality "Kurang/Cukup/Baik"
    }
    DIET_LOGS {
        uuid id PK
        uuid user_id FK
        date date
        varchar meal_time
        varchar note
    }
    WATER_LOGS {
        uuid id PK
        uuid user_id FK
        date date "unik per user"
        int glasses "0-12"
    }
```

## Catatan relasi

- Semua data pribadi (`scans`, `reminders`, `sleep_logs`, `diet_logs`, `water_logs`) terhapus otomatis bila user dihapus (`ON DELETE CASCADE`).
- `products.ingredient_id` terisi untuk 67 dari 69 produk. Dua bahan di katalog (*botanical oils*, *green tea extract*) tidak ada di daftar bahan aktif aplikasi, jadi kolomnya kosong (`ON DELETE SET NULL`).
- `ingredient_targets` menyimpan aturan "bahan X relevan untuk masalah/jenis kulit Y" beserta urutan prioritasnya. Satu bahan bisa relevan untuk banyak masalah, jadi relasinya banyak-ke-banyak lewat tabel ini.
- `products.skin_type` dan `products.concern` memakai **kunci model** (huruf kecil, mis. `jerawat`), sedangkan `scans.skin_type` dan `scans.problems` memakai **label tampilan** (mis. `Berjerawat`). Konversinya ada di `src/knowledge/skin-labels.ts`.
