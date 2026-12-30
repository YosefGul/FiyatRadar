"""Cache public product images locally for the project preview. No image files in git."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
from csv import DictReader

root = Path(__file__).resolve().parents[1]
photos = root / "SourceCode/static/photos"
photos.mkdir(exist_ok=True)


def cache(item):
    dest = photos / (item["key"] + ".png")
    if dest.is_file():
        return
    url = (
        "https://store.storeimages.cdn-apple.com/4982/as-images.apple.com/is/"
        + item["source"]
        + "?wid=940&hei=940&fmt=png-alpha"
    )
    try:
        data = urlopen(url, timeout=12).read()
        if data.startswith(b"\x89PNG"):
            dest.write_bytes(data)
        else:
            print("Görsel alınamadı", item["key"])
    except OSError:
        print("Çevrimdışı simge kullanılacak", item["key"])


with ThreadPoolExecutor(6) as pool:
    list(pool.map(cache, DictReader((root / "Data/photos.csv").open())))
