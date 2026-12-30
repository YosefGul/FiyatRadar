"""ER diagram with fixed lanes for the 14 tables. Column names come from the DDL."""

from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
schema = (root / "SourceCode/sql/01-schema.sql").read_text()
tables = {}
for name, body in re.findall(r"CREATE TABLE (\w+) \((.*?)\n\);", schema, re.S):
    cols = []
    for row in body.strip().splitlines():
        row = row.strip().rstrip(",")
        if row.startswith("UNIQUE"):
            continue
        key, typ, *_ = row.split()
        fk = re.search(r"REFERENCES (\w+)", row)
        mark = "PK" if "PRIMARY KEY" in row else ""
        if fk:
            mark += ("/" if mark else "") + "FK"
        if "UNIQUE" in row:
            mark += "UQ"
        cols.append(
            (
                key,
                typ,
                mark,
                fk[1] if fk else "",
                "NOT NULL" in row or "PRIMARY KEY" in row,
            )
        )
    tables[name] = cols
layout = {
    "categories": (22, 110),
    "brands": (22, 315),
    "products": (351, 184),
    "variants": (680, 184),
    "listings": (1009, 184),
    "price_history": (1338, 184),
    "import_logs": (1338, 590),
    "sellers": (1009, 543),
    "platforms": (1009, 862),
    "users": (351, 655),
    "favorites": (680, 520),
    "alerts": (680, 845),
    "profiles": (22, 543),
    "sessions": (22, 862),
}


def diagram():
    nodes = []
    lines = []

    def text(x, y, value, size=16, color="#252525", weight=500):
        return f'<text x="{x}" y="{y}" font-weight="{weight}" font-size="{size}" fill="{color}">{value}</text>'

    for index, (name, (x, y)) in enumerate(layout.items()):
        color = (
            "#c94120"
            if name in ["products", "variants", "price_history", "listings"]
            else "#196956"
            if name in ["sessions", "profiles", "users", "favorites", "alerts"]
            else "#30353f"
        )
        fields = tables[name]
        nodes.extend(
            [
                f'<rect x="{x}" y="{y}" width="258" height="{57 + 28 * len(fields)}" fill="white" stroke="#cdd2d6" rx="12"/>',
                f'<rect x="{x}" y="{y}" width="258" height="42" fill="{color}" rx="10"/>',
                text(x + 15, y + 27, name, 20, "white", 700),
            ]
        )
        for j, (key, typ, mark, fk, required) in enumerate(fields):
            nodes.append(text(x + 16, y + 69 + j * 28, key, 16))
            nodes.append(text(x + 192, y + 69 + j * 28, mark, 13, color, 700))

    def link(points, end="N", start="1"):
        path = " ".join(f"{x},{y}" for x, y in points)
        lines.append(
            f'<polyline points="{path}" stroke="#66737b" fill="none" stroke-width="2.2"/>'
        )
        for (x, y), (x1, y1), label in [
            (points[0], points[1], start),
            (points[-1], points[-2], end),
        ]:
            dx = 7 if x1 > x else -14 if x1 < x else 7
            dy = -7 if y1 == y else 20 if y1 > y else -8
            lines.append(text(x + dx, y + dy, label, 15, "#435967", 700))
            lines.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#566b78"/>')

    link([(280, 175), (311, 175), (311, 304), (351, 304)])
    link([(280, 379), (332, 379), (332, 275), (351, 275)])
    link([(609, 250), (680, 250)])
    link([(938, 276), (1009, 276)])
    link([(1267, 275), (1338, 275)])
    link([(1470, 590), (1470, 437)], start="0..1")
    link([(1132, 862), (1132, 712)])
    link([(1132, 543), (1132, 353)])
    link([(351, 720), (313, 720), (313, 609), (280, 609)], end="1")
    link([(351, 781), (313, 781), (313, 953), (280, 953)])
    link([(609, 719), (632, 719), (632, 611), (680, 611)])
    link([(609, 780), (632, 780), (632, 936), (680, 936)])
    link([(756, 381), (756, 520)])
    link([(872, 381), (872, 464), (969, 464), (969, 964), (938, 964)])
    assert len(lines) == 14 * 5
    return (
        '<svg viewBox="0 0 1620 1100" xmlns="http://www.w3.org/2000/svg" font-family="Arial,sans-serif">'
        + text(22, 43, "FiyatRadar   /   Varlık ve ilişki diyagramı", 31, "#222", 750)
        + text(
            22,
            79,
            "14 tablo   •   PK  Birincil anahtar      FK  Yabancı anahtar      UQ  Tekil alan      N  Çok      0..1  İsteğe bağlı tek bağlantı",
            17,
        )
        + "".join(lines + nodes)
        + text(1025, 1072, "PostgreSQL 16    /    Şema 1.0", 16)
        + "</svg>"
    )


if __name__ == "__main__":
    (root / "Docs/ER.svg").write_text(diagram())
