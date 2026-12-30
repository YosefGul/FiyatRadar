const tabs = (title) =>
  `<div class="row title"><h1>${title}</h1><div class="tabs">${[
    ["panel", "layout-dashboard", "Genel bakış"],
    ["sql", "database", "SQL ve raporlar"],
    ["yonetim", "table-2", "Veri yönetimi"],
  ]
    .map(
      ([path, i, t]) =>
        `<a class="${route() === "/" + path ? "selected" : ""}" href="#/${path}">${ic(i)}${t}</a>`,
    )
    .join("")}</div></div>`;
const palette = [
  "#ff683e",
  "#206f61",
  "#ffb545",
  "#5474a0",
  "#a99bd8",
  "#85c2ab",
  "#b47745",
];
function table(cols, rows, actions = false) {
  return rows.length
    ? `<div class="scroll"><table><thead><tr>${cols.map((c) => `<th>${esc(c)}</th>`).join("")}${actions ? "<th>İşlem</th>" : ""}</tr></thead><tbody>${rows.map((r, i) => `<tr>${r.map((value) => `<td>${esc(value)}</td>`).join("")}${actions ? `<td><div class="flex"><button title="Düzenle" onclick="edit(${i})">${ic("pencil")}</button><button title="Sil" onclick="removeRow(${i})">${ic("trash-2")}</button></div></td>` : ""}</tr>`).join("")}</tbody></table></div>`
    : empty(
        "Kayıt bulunamadı",
        "Arama ve filtreleri değiştirebilirsin.",
        false,
      );
}
async function dashboard(ticket) {
  const d = await api("dashboard");
  if (seq !== ticket) return;
  const k = d[19][0],
    metrics = [
      ["package", "Model", k.models],
      ["layers", "Seçenek", k.variants],
      ["tags", "Aktif teklif", k.offers],
      ["store", "Platform", k.platforms],
      ["history", "Ölçüm", k.measurements],
      ["bell", "Aktif alarm", k.alarms],
      ["alarm-check", "Hedefte", k.hits],
      ["trending-down", "Fiyatı düşen", k.falling],
    ];
  const cards = [
    ["Piyasa ortalaması", "Günlük minimumların ortalaması · TL"],
    ["Kategori dağılımı", "Seçenek sayısı"],
    ["En uygun platformlar", "En ucuz teklif sayısı"],
    ["Fiyat dağılımı", "Fiyat dilimlerine göre seçenekler · TL"],
    ["Satıcı karşılaştırması", "Puan ve aktif teklif sayısı"],
    ["En çok takip edilenler", "SKU başına favori sayısı"],
  ];
  main.innerHTML =
    tabs("Yönetim paneli") +
    `<div class="metrics">${metrics.map(([i, name, n]) => `<div>${ic(i)}<small>${name}</small><strong>${fmt(n)}</strong></div>`).join("")}</div>
<div class="plots">${cards.map(([name, note], i) => `<section class="box"><h3>${name}</h3><small>${note}</small><div class="chartwrap"><canvas id="plot${i}" aria-label="${name}"></canvas></div></section>`).join("")}</div>
<div class="row sectiontitle"><h2>Son 30 günün düşüşleri</h2>${btn("Yazdır", "file-text", "window.print()")}</div>${table(
      ["SKU", "Ürün", "Seçenek", "İlk", "Son", "Düşüş"],
      d[2].map((x) => [
        x.sku,
        x.name,
        x.label,
        money(x.first_price),
        money(x.last_price),
        "%" + fmt(x.discount),
      ]),
    )}`;
  plot(
    "plot0",
    "line",
    d[27].map((x) => dt(x.day).split(" ").slice(0, 2).join(" ")),
    d[27].map((x) => x.mean),
    "TL",
  );
  plot(
    "plot1",
    "doughnut",
    d[20].map((x) => x.name),
    d[20].map((x) => x.amount),
    "Seçenek",
    {
      plugins: {
        legend: {
          position: "right",
          labels: { usePointStyle: true, boxWidth: 8, padding: 15 },
        },
      },
      cutout: "68%",
    },
    palette,
  );
  plot(
    "plot2",
    "bar",
    d[10].map((x) => x.name),
    d[10].map((x) => x.wins),
    "En ucuz teklif",
    {
      indexAxis: "y",
      scales: {
        x: { beginAtZero: true, ticks: { precision: 0 } },
        y: { grid: { display: false } },
      },
    },
    "#206f61",
  );
  plot(
    "plot3",
    "bar",
    d[22].map((x) => x.band.split(" · ")[1]),
    d[22].map((x) => x.amount),
    "Seçenek",
    {},
    "#fcab56",
  );
  plot(
    "plot4",
    "scatter",
    [],
    d[23].map((x) => ({ x: +x.rating, y: x.amount, name: x.seller })),
    "Satıcı",
    {
      elements: { point: { radius: 7 } },
      interaction: { mode: "nearest", intersect: true },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (t) => t.raw.name + " · " + t.raw.x + " / " + t.raw.y,
          },
        },
      },
      scales: {
        x: { title: { display: true, text: "Satıcı puanı" } },
        y: { title: { display: true, text: "Aktif teklif" } },
      },
    },
    palette,
  );
  plot(
    "plot5",
    "polarArea",
    d[6].slice(0, 6).map((x) => x.sku),
    d[6].slice(0, 6).map((x) => x.followers),
    "Favori",
    {
      scales: { r: { ticks: { display: false } } },
      plugins: {
        legend: {
          position: "right",
          labels: { usePointStyle: true, boxWidth: 8 },
        },
      },
    },
    palette,
  );
}
let book, activeQuery, results;
const pnames = {
  variant_id: "Seçenek no",
  sku: "Ürün SKU",
  category: "Kategori",
  brand: "Marka",
  keyword: "Arama",
  lo: "Minimum TL",
  hi: "Maksimum TL",
  start: "Başlangıç",
  end: "Bitiş",
  min_count: "En az adet",
};
async function sqlPanel(ticket) {
  book = await api("queries");
  if (seq !== ticket) return;
  main.innerHTML =
    tabs("SQL ve raporlar") +
    `<section class="lab"><aside class="box"><div class="flex">${ic("search")}<input aria-label="Sorgu ara" placeholder="${book.queries.length} sorguda ara" oninput="queryList(this.value)"></div><div id="qlist"></div></aside><section id="work"></section></section>`;
  selectQuery(1);
}
function queryList(q = "") {
  $("#qlist").innerHTML =
    book.queries
      .filter((a) => norm(a.title + a.tech + a.id).includes(norm(q)))
      .map(
        (a) =>
          `<button class="${a.id === activeQuery.id ? "current" : ""}" onclick="selectQuery(${a.id})"><b>${String(a.id).padStart(2, "0")}</b>${esc(a.title)}</button>`,
      )
      .join("") || "<p>Sonuç yok.</p>";
}
function selectQuery(n) {
  const q = (activeQuery = book.queries[n - 1]);
  queryList($(".lab aside input").value);
  $("#work").innerHTML =
    `<section class="box"><span class="eyebrow">Sorgu ${String(n).padStart(2, "0")} / ${book.queries.length}</span><h2>${esc(q.title)}</h2><p>${esc(q.purpose)}</p><b class="tech">${esc(q.tech)}</b><pre><code>${esc(q.sql)}</code></pre><form id="params" onsubmit="event.preventDefault();runQuery()">${q.params.map((k) => input(k, pnames[k], ["start", "end"].includes(k) ? "date" : typeof book.defaults[k] === "number" ? "number" : "text", book.defaults[k], book.defaults[k] === "" ? "" : 'required step="any"')).join("")}<button class="cta">${ic("play")}Çalıştır</button></form></section><section id="out"></section>`;
}
async function runQuery() {
  const q = activeQuery;
  $("#out").innerHTML = "<p>Hesaplanıyor…</p>";
  try {
    const data = await api("query/" + q.id, formdata($("#params")));
    if (activeQuery !== q || !$("#out")) return;
    results = data;
    $("#out").innerHTML =
      `<div class="row sectiontitle"><h2>${data.rows.length} kayıt</h2><div class="flex">${btn("CSV", "download", "exportData()")}${btn("Yazdır", "file-text", "print()")}</div></div>${table(
        data.columns,
        data.rows.map((r) => data.columns.map((k) => fmt(r[k]))),
      )}`;
  } catch (e) {
    $("#out").textContent = e.message;
  }
}
function exportData() {
  const { columns, rows } = results;
  const cell = (v) => {
    let t = String(v ?? "");
    if (typeof v === "string" && /^[\s]*[=+@-]/.test(t)) t = "'" + t;
    return '"' + t.replaceAll('"', '""') + '"';
  };
  const csv = [columns, ...rows.map((r) => columns.map((k) => r[k]))]
    .map((r) => r.map(cell).join(";"))
    .join("\r\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob(["\ufeff" + csv], { type: "text/csv;charset=utf-8" }),
  );
  a.download = "Radar-" + activeQuery.id + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 500);
}
let meta,
  resource = "products",
  page = 1,
  rows = [],
  job = 0;
async function management(ticket) {
  if (me.user?.role !== "admin") {
    main.innerHTML =
      tabs("Veri yönetimi") +
      empty(
        "Yönetici girişi gerekli",
        btn("Yönetici girişi", "lock-keyhole", "signin()", "cta"),
        false,
      );
    return;
  }
  meta = await api("manage");
  if (ticket !== seq) return;
  main.innerHTML =
    tabs("Veri yönetimi") +
    `<section class="mgr"><div class="row toolbar"><select id="resource" aria-label="Tablo seç" onchange="resource=this.value;page=1;management(seq)">${options(Object.entries(meta.names), resource)}</select>
<form class="flex" onsubmit="event.preventDefault();page=1;loadRows()"><input id="lookup" type="search" placeholder="Tabloda ara" aria-label="Tabloda ara" onsearch="page=1;loadRows()"><button aria-label="Ara">${ic("search")}</button></form>
<div class="flex">${btn("CSV aktar", "upload", "importForm()")}${resource === "import_logs" ? "" : btn("Yeni kayıt", "plus", "edit()", "cta")}</div></div><div id="records"></div></section>`;
  await loadRows();
}
function cell(k, v) {
  if (meta.refs[k])
    return meta.options[meta.refs[k]].find((x) => x.id === v)?.name || v;
  if (typeof v === "boolean") return v ? "Evet" : "Hayır";
  if (k.endsWith("_at")) return dt(v, true);
  return fmt(v);
}
async function loadRows() {
  let n = ++job;
  const data = await api(
    "manage/" +
      resource +
      "?page=" +
      page +
      "&q=" +
      encodeURIComponent($("#lookup").value),
  );
  if (job !== n || !$("#records")) return;
  if (page > 1 && !data.rows.length) {
    page--;
    return loadRows();
  }
  rows = data.rows;
  const keys = [
    "id",
    ...meta.fields[resource],
    ...(resource === "users" ? ["display_name", "role"] : []),
  ];
  $("#records").innerHTML =
    table(
      keys.map((k) => meta.labels[k] || { id: "No", role: "Rol" }[k]),
      rows.map((r) => keys.map((k) => cell(k, r[k]))),
      resource !== "import_logs",
    ) +
    `<div class="row pager"><p>${fmt(data.total)} kayıt</p><div class="flex"><button aria-label="Önceki sayfa" class="round" onclick="page--;loadRows()" ${page <= 1 ? "disabled" : ""}>${ic("chevron-left")}</button>${page} / ${Math.ceil(data.total / 15) || 1}<button class="round" aria-label="Sonraki sayfa" onclick="page++;loadRows()" ${page * 15 >= data.total ? "disabled" : ""}>${ic("chevron-right")}</button></div></div>`;
}
function field(k, r) {
  let v =
    r[k] ??
    { rating: 5, icon: "tags", stock: 1, shipping: 0, active: true }[k] ??
    "";
  const l = meta.labels[k],
    target = meta.refs[k];
  let opts = target
    ? meta.options[target].map((x) => [x.id, x.name])
    : k === "photo"
      ? [["", "Kategori simgesi"], ...meta.photos.map((x) => [x, x])]
      : k === "active"
        ? [
            [true, "Evet"],
            [false, "Hayır"],
          ]
        : null;
  if (opts)
    return `<label>${l}<select name="${k}" ${target ? "required" : ""}>${options(opts, v)}</select></label>`;
  if (k === "observed_at") {
    if (v)
      v = new Date(new Date(v).getTime() + 3 * 3600000)
        .toISOString()
        .slice(0, 23);
    return input(
      k,
      "Ölçüm · İstanbul (boş ise şimdi)",
      "datetime-local",
      v,
      'step="any"',
    );
  }
  let type =
    { search_url: "url", email: "email", password: "password" }[k] ||
    (["rating", "price", "target", "shipping", "stock"].includes(k)
      ? "number"
      : "text");
  let attr =
    k === "description" || (k === "password" && r.id) ? "" : "required";
  if (type === "number")
    attr += ` min="${["price", "target"].includes(k) ? 0.01 : 0}" step="${k === "stock" ? 1 : 0.01}" ${k === "rating" ? 'max="5"' : ""}`;
  return input(k, l, type, v, attr);
}
function edit(i) {
  const r = rows[i] || {};
  if (r.role === "admin") return profile();
  let keys = [
    ...meta.fields[resource],
    ...(resource === "users" ? ["display_name", "password"] : []),
  ];
  pop(
    meta.names[resource] + (r.id ? " · Düzenle" : " · Yeni kayıt"),
    `<form onsubmit="event.preventDefault();saveRow(this,${r.id || 0})">${keys.map((k) => field(k, r)).join("")}<button class="cta">Kaydet</button></form>`,
  );
}
async function saveRow(f, id) {
  const data = formdata(f);
  if (id) data.id = id;
  if (data.active) data.active = data.active === "true";
  await api("manage/" + resource, data, id ? "PUT" : "POST");
  modal.close();
  page = 1;
  await management(seq);
  toast("Kayıt kaydedildi.");
}
function removeRow(i) {
  const r = rows[i];
  pop(
    "Kaydı sil",
    `<p>${esc(meta.names[resource])} tablosundaki #${r.id} numaralı kayıt kalıcı olarak silinecek. ${resource === "users" ? "Bu üyeye ait profil, favori, oturum ve alarmlar da silinir." : ""}</p><div class="flex actions">${btn("Vazgeç", "x", "modal.close()")}${btn("Sil", "trash-2", "confirmRemove(" + r.id + ")", "cta")}</div>`,
  );
}
async function confirmRemove(id) {
  await api("manage/" + resource, { id }, "DELETE");
  modal.close();
  await management(seq);
  toast("Kayıt silindi.");
}
function importForm() {
  pop(
    "Fiyat verisi aktar",
    `<form onsubmit="event.preventDefault();uploadFile(this)"><p>Her satır bir fiyat ölçümü ekler. İlan numarası ve ölçüm zamanı aynı olan tekrarlar atlanır. ISO 8601 biçiminde tarih kullan.</p><a class="outline" href="/api/template">${ic("download")}Örnek CSV indir</a><label>CSV dosyası<input name="file" type="file" required accept=".csv"></label><button class="cta">Aktar</button></form>`,
  );
}
async function uploadFile(f) {
  const file = f.elements.file.files[0];
  if (file.size > 900000) return error("Dosya boyutu en fazla 900 KB olmalı.");
  const d = await api("import", { name: file.name, text: await file.text() });
  resource = "import_logs";
  page = 1;
  await management(seq);
  pop(
    "Aktarım tamamlandı",
    `<p>${d.accepted} kayıt eklendi. ${d.rejected} kayıt atlandı.</p><p>${d.errors.map(esc).join("<br>")}</p>`,
  );
}
