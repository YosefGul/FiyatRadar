"""Allowlist for management forms. Fields not listed here are never editable."""

names = dict(
    categories="Kategoriler",
    brands="Markalar",
    products="Ürünler",
    variants="Seçenekler",
    platforms="Platformlar",
    sellers="Satıcılar",
    listings="İlanlar",
    price_history="Fiyat geçmişi",
    users="Üyeler",
    favorites="Favoriler",
    alerts="Alarmlar",
    import_logs="Aktarım günlüğü",
)
fields = dict(
    categories="name icon",
    brands="name",
    products="brand_id category_id name description",
    variants="product_id sku label photo",
    platforms="name search_url",
    sellers="platform_id name rating",
    listings="variant_id seller_id active",
    price_history="listing_id price shipping stock observed_at",
    users="email",
    favorites="user_id variant_id",
    alerts="user_id variant_id target active",
    import_logs="source created_at accepted rejected",
)
fields = {k: v.split() for k, v in fields.items()}
refs = dict(
    brand_id="brands",
    category_id="categories",
    product_id="products",
    platform_id="platforms",
    seller_id="sellers",
    variant_id="variants",
    listing_id="listings",
    user_id="users",
)
labels = dict(
    name="Ad",
    icon="Simge",
    brand_id="Marka",
    category_id="Kategori",
    description="Özellikler",
    product_id="Ürün",
    sku="SKU",
    label="Renk / Kapasite",
    photo="Görsel kodu",
    search_url="Arama adresi",
    platform_id="Platform",
    rating="Puan",
    variant_id="Seçenek",
    seller_id="Satıcı",
    active="Etkin",
    listing_id="İlan",
    price="Fiyat (TL)",
    shipping="Kargo (TL)",
    stock="Stok",
    observed_at="Ölçüm zamanı",
    email="E-posta",
    user_id="Üye",
    target="Hedef (TL)",
    source="Kaynak",
    created_at="Tarih",
    accepted="Alınan",
    rejected="Atlanan",
    display_name="Görünen ad",
    password="Şifre",
)


def op(t, method):
    cols = fields[t]
    if method == "POST":
        return f"INSERT INTO {t} ({', '.join(cols)}) VALUES ({', '.join('%(' + k + ')s' for k in cols)}) RETURNING id"
    if method == "PUT":
        return (
            f"UPDATE {t} SET "
            + ", ".join(k + "=%(" + k + ")s" for k in cols)
            + " WHERE id=%(id)s RETURNING id"
        )
    return f"DELETE FROM {t} WHERE id=%(id)s RETURNING id"
