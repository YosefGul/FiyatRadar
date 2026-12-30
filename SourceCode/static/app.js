const $ = (s) => document.querySelector(s),
  modal = $("#modal"),
  main = $("main");
const ic = (n) =>
  `<svg class="icon" aria-hidden="true"><use href="/static/icons.svg#i-${esc(n)}"/></svg>`;
const esc = (t) =>
  String(t ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
const money = (n) =>
  n == null
    ? "Stokta yok"
    : Number(n).toLocaleString("tr-TR", { maximumFractionDigits: 2 }) + " TL";
const fmt = (n) =>
  typeof n === "number"
    ? n.toLocaleString("tr-TR", { maximumFractionDigits: 3 })
    : String(n ?? "—");
const dt = (d, time = false) =>
  new Date(d).toLocaleString("tr-TR", {
    dateStyle: "medium",
    timeStyle: time ? "short" : undefined,
    timeZone: "Europe/Istanbul",
  });
const norm = (t) =>
  t
    .toLocaleLowerCase("tr")
    .replaceAll("ı", "i")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
const btn = (title, icon, action, cls = "outline") =>
  `<button class="${cls}" onclick="${action}">${ic(icon)}${title}</button>`;
let products = [],
  categories = [],
  slides = [],
  slide = 0,
  me = {},
  day,
  details,
  selected,
  period = 30,
  seq = 0,
  timer,
  order = "low";
let charts = [];
const get = (id) => products.find((p) => p.id === +id);
const fav = (id) => me.favorites?.includes(id);
const alarmFor = (id) => me.alerts?.find((a) => a.variant_id === id);
const route = () => location.hash.slice(1) || "/";
const choose = (id) => go("/urun/" + id);
function go(path) {
  if (modal.open) modal.close();
  if (path === route()) render();
  else location.hash = path;
}
function toast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(timer);
  timer = setTimeout(() => el.classList.remove("show"), 2800);
}
function error(msg) {
  if (modal.open) {
    $("#err").textContent = msg;
    $("#err").scrollIntoView({ block: "nearest" });
  } else toast(msg);
}
async function api(url, data, method = "POST") {
  const res = await fetch(
    "/api/" + url,
    data === undefined
      ? {}
      : {
          method,
          headers: { "Content-Type": "application/json", "X-Radar": "1" },
          body: JSON.stringify(data),
        },
  );
  if (!res.ok) {
    let d = await res.json().catch(() => ({}));
    throw Error(
      typeof d.detail === "string"
        ? d.detail
        : "İşlem tamamlanamadı. Alanları kontrol et.",
    );
  }
  return res.json();
}
window.addEventListener("unhandledrejection", (e) =>
  error(e.reason?.message || "Bağlantı kurulamadı."),
);
function pop(title, html) {
  modal.innerHTML =
    `<div class="row"><h2>${esc(title)}</h2><button class="round" aria-label="Kapat" onclick="modal.close()">${ic("x")}</button></div><div id="err" role="alert"></div>` +
    html;
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
}
function empty(title, sub = "", link = true) {
  return `<div class="blank">${ic("shopping-bag")}<h3>${title}</h3><p>${sub}</p>${link ? btn("Ürünleri keşfet", "arrow-right", "go('/katalog')", "cta") : ""}</div>`;
}
const art = (p, s) =>
  `<span class="art ${esc(p.photo)}" style="--s:${s}px">${p.photo ? `<img src="/static/photos/${esc(p.photo)}.png" alt="${esc(p.name)}" draggable="false" onerror="this.remove()">` : ""}${ic(p.icon)}</span>`;
const crumb = (name, extra = "") =>
  `<div class="crumb flex"><a href="#/">Keşif</a>${ic("chevron-right")}${extra}${esc(name)}</div>`;
const matches = (p, q) =>
  norm([p.sku, p.name, p.category, p.label, p.brand].join(" ")).includes(
    norm(q.trim()),
  );
function find(q) {
  const data = products.filter((p) => matches(p, q));
  $("#results").innerHTML =
    data
      .slice(0, 6)
      .map(
        (p) =>
          `<button onclick="choose(${p.id})">${art(p, 44)}<span>${esc(p.name)}<small>${esc(p.label)}</small></span><b>${money(p.price)}</b></button>`,
      )
      .join("") +
    (data.length
      ? `<button class="more" onclick="go('/katalog?q='+encodeURIComponent($('.search input').value))">Tüm sonuçlar (${data.length}) ${ic("arrow-right")}</button>`
      : "<p>Sonuç bulunamadı.</p>");
}
document.addEventListener("click", (e) => {
  if (!e.target.closest(".search") && $("#results"))
    $("#results").innerHTML = "";
  if (e.target === modal) {
    const a = modal.getBoundingClientRect();
    if (
      e.clientX < a.left ||
      e.clientX > a.right ||
      e.clientY < a.top ||
      e.clientY > a.bottom
    )
      modal.close();
  }
});
document.addEventListener("keydown", (e) => {
  if (modal.open) return;
  if (e.key === "Escape") {
    $("#results").innerHTML = "";
    $(".search input").blur();
  }
  if (
    e.key === "/" &&
    !["TEXTAREA", "INPUT", "SELECT"].includes(document.activeElement.tagName)
  ) {
    e.preventDefault();
    $(".search input").focus();
  }
});
function header() {
  const u = me.user,
    hits = me.alerts?.filter((a) => a.price != null).length;
  $("header").innerHTML =
    `<div class="wrap row">${brand}${search}<div class="flex nav">
${btn("<span>Favorilerim</span>", "heart", "go('/favoriler')", "")}
${btn("<span>Alarmlarım</span>" + (hits ? "<i>" + hits + "</i>" : ""), "bell", "go('/alarmlar')", "")}
<button class="avatar" aria-label="Hesap menüsü" onclick="account()">${
      u
        ? esc(
            u.display_name
              .split(" ")
              .slice(0, 2)
              .map((x) => x[0])
              .join("")
              .toLocaleUpperCase("tr"),
          )
        : ic("user-round")
    }</button></div></div>`;
  $(".nav button:first-child").setAttribute("aria-label", "Favorilerim");
  $(".nav button:nth-child(2)").setAttribute("aria-label", "Alarmlarım");
  $("footer").innerHTML =
    `<div class="row"><span>FiyatRadar · Eğitim amaçlı örnek fiyatlar</span><div class="flex"><a href="#/panel">${ic("layout-dashboard")} Yönetim paneli</a><a href="#/sql">SQL sorguları</a></div></div>`;
}
function account() {
  const u = me.user;
  pop(
    u ? u.display_name : "Hesabım",
    `<div class="menu">${u ? `<p>${esc(u.email)}</p>${btn("Profil ayarları", "settings", "profile()")}` : btn("Giriş yap", "user-round", "signin()", "cta") + btn("Kayıt ol", "plus", "signin(true)")}${btn("Yönetim paneli", "layout-dashboard", "go('/panel')")}${btn("SQL ve raporlar", "database", "go('/sql')")}${btn("Veri yönetimi", "table-2", "go('/yonetim')")}${u ? btn("Çıkış yap", "log-out", "logout()") : ""}</div>`,
  );
}
const input = (key, title, type = "text", value = "", attr = "required") =>
  `<label>${title}<input name="${key}" type="${type}" value="${esc(value)}" ${attr}></label>`;
const formdata = (f) => Object.fromEntries(new FormData(f));
function signin(reg = false) {
  pop(
    reg ? "Hesap oluştur" : "Giriş yap",
    `<form onsubmit="event.preventDefault();submitAuth(this,${reg})">${reg ? input("name", "Görünen ad") : ""}${input("email", "E-posta", "email")}${input("password", "Şifre", "password", "", 'minlength="8" required placeholder="En az 8 karakter"')}<button class="cta">${reg ? "Kaydı tamamla" : "Giriş yap"}</button><button type="button" onclick="signin(${!reg})">${reg ? "Hesabın var mı? Giriş yap" : "Hesabın yok mu? Kayıt ol"}</button></form>`,
  );
}
async function submitAuth(f, reg) {
  await api("auth/" + (reg ? "register" : "login"), formdata(f));
  modal.close();
  await render();
  toast("Hoş geldin, " + me.user.display_name);
}
async function logout() {
  await api("auth/logout", {});
  modal.close();
  go("/");
}
function profile() {
  pop(
    "Profil ayarları",
    `<form onsubmit="event.preventDefault();saveProfile(this)">${input("name", "Görünen ad", "text", me.user.display_name)}<p>Şifreni değiştirmeyeceksen aşağıdaki alanları boş bırak.</p>${input("old_password", "Mevcut şifre", "password", "", "")}${input("new_password", "Yeni şifre", "password", "", 'minlength="8"')}<button class="cta">Kaydet</button></form>`,
  );
}
async function saveProfile(f) {
  await api("profile", formdata(f), "PUT");
  modal.close();
  await render();
  toast("Profil güncellendi.");
}
const favBtn = (p) =>
  `<button aria-label="Favorilere ekle veya çıkar" aria-pressed="${fav(p.id)}" class="round fav f${p.id} ${fav(p.id) ? "activefav" : ""}" onclick="like(${p.id})">${ic("heart")}</button>`;
async function like(id) {
  if (!me.user) return signin();
  const on = !fav(id);
  await api("track/favorites/" + id, { on });
  me = await api("me");
  document.querySelectorAll(".f" + id).forEach((el) => {
    el.classList.toggle("activefav", fav(id));
    el.setAttribute("aria-pressed", fav(id));
  });
  if (route() === "/favoriler") saved(false);
  toast(on ? "Favorilere eklendi." : "Favorilerden çıkarıldı.");
}
function alarm(id) {
  if (!me.user) return signin();
  const p = get(id),
    a = alarmFor(id);
  pop(
    "Fiyat alarmı",
    `<form onsubmit="event.preventDefault();updateAlarm(${id},this.elements.target.value)">
<div class="flex">${art(p, 90)}<div><h3>${esc(p.name)}</h3><p>${esc(p.label)} · ${money(p.price)}</p></div></div>${input("target", "Hedef fiyat (TL)", "number", a?.target ?? Math.round((p.price || 1000) * 0.9), 'step="0.01" min="0.01" required')}<small>Kargo dahil fiyat hedefine ulaştığında Alarmlarım sayfasında görebilirsin.</small><button class="cta">Kaydet</button>${a ? `<button type="button" onclick="updateAlarm(${id},null)">Alarmı kaldır</button>` : ""}</form>`,
  );
}
async function updateAlarm(id, target) {
  await api("track/alerts/" + id, { target });
  modal.close();
  await render();
  toast(target ? "Alarm kaydedildi." : "Alarm kaldırıldı.");
}
function card(p, tracking = false) {
  const a = alarmFor(p.id);
  return `<article><div class="surface"><button aria-label="${esc(p.name)}" onclick="choose(${p.id})">${art(p, 174)}</button>${p.drop > 0 ? `<span class="discount">${ic("arrow-down")}%${fmt(p.drop)}</span>` : ""}${favBtn(p)}</div>
<button class="caption" onclick="choose(${p.id})"><span>${esc(p.brand)} · ${esc(p.label)}</span><h3>${esc(p.name)}</h3><div class="flex"><b>${money(p.price)}</b>${p.drop > 0 ? `<del>${money(p.previous)}</del>` : ""}</div></button>
${tracking ? `<div class="tracking ${a.price ? "hit" : ""}"><small>${a.price ? "Hedefe ulaştı" : "Takipte"} · ${money(a.target)}</small>${btn("Düzenle", "bell", "alarm(" + p.id + ")")}</div>` : ""}</article>`;
}
const grid = (data, a = false) =>
  data.length
    ? `<div class="cards">${data.map((p) => card(p, a)).join("")}</div>`
    : empty("Eşleşen ürün yok", "Filtreleri değiştirmeyi dene.", false);
function home() {
  const links = categories
    .map((c) => `<a href="#/katalog?c=${c.id}">${ic(c.icon)}${esc(c.name)}</a>`)
    .join("");
  const falling = products.filter((p) => p.drop > 0),
    top = falling.filter((p) => p.id !== slides[0]?.id).slice(0, 10);
  main.innerHTML = `<nav class="row"><a class="chosen" href="#/katalog">${ic("layout-grid")}Tüm kategoriler</a>${links}</nav><section id="hero"></section>
<div class="row sectiontitle"><h2>Fiyatı düşenler</h2><a href="#/katalog?down=1">Tümünü gör ${ic("arrow-right")}</a></div>${grid(top.length ? top : falling)}
<div class="row sectiontitle"><h2>Tüm seçenekler</h2><a href="#/katalog">Filtrele ${ic("sliders-horizontal")}</a></div>${grid(products.filter((p) => !top.includes(p)))}`;
  hero();
}
function saved(isAlarm) {
  const title = isAlarm ? "Alarmlarım" : "Favorilerim";
  const data = products.filter((p) => (isAlarm ? alarmFor(p.id) : fav(p.id)));
  main.innerHTML =
    crumb(title) +
    `<div class="row title"><h1>${title}</h1><span>${data.length} ürün</span></div>` +
    (!me.user
      ? empty(
          "Hesabına giriş yap",
          btn("Giriş yap", "user-round", "signin()", "cta"),
          false,
        )
      : data.length
        ? grid(data, isAlarm)
        : empty(
            "Listen henüz boş",
            isAlarm
              ? "Ürün sayfasından bir hedef fiyat belirle."
              : "Kaydetmek istediğin üründe kalbe dokun.",
          ));
}
const options = (items, current) =>
  items
    .map(
      ([v, l]) =>
        `<option value="${esc(v)}" ${v == current ? "selected" : ""}>${esc(l)}</option>`,
    )
    .join("");
function catalog(params) {
  const c = params.get("c"),
    q = params.get("q") || "",
    down = params.has("down");
  main.innerHTML =
    crumb("Katalog") +
    `<div class="row title"><h1>${down ? "Fiyatı düşenler" : esc(categories.find((a) => a.id == c)?.name || "Tüm ürünler")}</h1><span id="count"></span></div>
<form id="filters" class="filters" oninput="filterProducts()" onsubmit="event.preventDefault()">
${input("q", "Arama", "search", q, 'placeholder="Ürün veya SKU"')}
<label>Kategori<select name="c">${options([["", "Tümü"], ...categories.map((x) => [x.id, x.name])], c)}</select></label>
<label>Marka<select name="b">${options([["", "Tümü"], ...[...new Set(products.map((p) => p.brand))].map((b) => [b, b])])}</select></label>
${input("min", "En az (TL)", "number", "", 'min="0" placeholder="0"')}${input("max", "En çok (TL)", "number", "", 'min="0" placeholder="Sınırsız"')}
<label>Sıralama<select name="sort">${options(
      [
        ["new", "Önerilen"],
        ["low", "En ucuz"],
        ["high", "En pahalı"],
        ["drop", "En çok düşen"],
      ],
      down ? "drop" : "new",
    )}</select></label>
<button type="button" onclick="go('/katalog')">Temizle</button></form><section id="items"></section>`;
  filterProducts();
}
function filterProducts() {
  const f = formdata($("#filters")),
    data = products.filter(
      (p) =>
        matches(p, f.q) &&
        (!f.c || f.c == p.category_id) &&
        (!f.b || f.b == p.brand) &&
        (!f.min || p.price >= Number(f.min)) &&
        (!f.max || (p.price != null && p.price <= Number(f.max))) &&
        (!route().includes("down=1") || p.drop > 0),
    );
  data.sort((a, b) =>
    f.sort === "low"
      ? (a.price ?? Infinity) - (b.price ?? Infinity)
      : f.sort === "high"
        ? b.price - a.price
        : f.sort === "drop"
          ? b.drop - a.drop
          : 0,
  );
  $("#items").innerHTML = grid(data);
  $("#count").textContent = data.length + " sonuç";
}

function plot(id, type, labels, data, label, extra = {}, color = "#f76036") {
  const context = document.getElementById(id);
  if (!context) return;
  const options = {
    animation: false,
    maintainAspectRatio: false,
    responsive: true,
    interaction: { mode: "index", intersect: false },
    plugins: { legend: { display: false } },
    ...extra,
  };
  if (!options.scales && type !== "doughnut")
    options.scales = {
      x: {
        grid: { display: false },
        ticks: { maxTicksLimit: 6, maxRotation: 0 },
      },
      y: {
        beginAtZero: type === "bar",
        grid: { color: "#eeeeee" },
        ticks: { maxTicksLimit: 5 },
      },
    };
  charts.push(
    new Chart(context, {
      type,
      data: {
        labels,
        datasets: [
          {
            label,
            data,
            fill: type === "line",
            borderColor: type === "line" ? color : "transparent",
            borderWidth: type === "line" ? 2.5 : 0,
            tension: 0.18,
            pointRadius: type === "scatter" ? 7 : data.length === 1 ? 4 : 0,
            pointHoverRadius: 5,
            borderRadius: 6,
            backgroundColor: type === "line" ? color + "16" : color,
          },
        ],
      },
      options,
    }),
  );
}
function detail() {
  const p = selected,
    variants = products.filter((v) => v.product_id === p.product_id);
  const attrs = p.description.split("•").filter((x) => x.trim());
  main.innerHTML =
    crumb(
      p.name,
      `<a href="#/katalog?c=${p.category_id}">${esc(p.category)}</a>${ic("chevron-right")}`,
    ) +
    `<section class="product"><div class="studio">${art(p, 330)}${favBtn(p)}<small>${esc(p.sku)}</small></div>
<div class="info"><div class="eyebrow">${esc(p.brand)} &nbsp; / &nbsp; ${esc(p.category)}</div><h1>${esc(p.name)}</h1>
<div class="chips">${variants.map((v) => `<button class="${v.id === p.id ? "picked" : ""}" onclick="choose(${v.id})">${esc(v.label)}</button>`).join("")}</div>
<div class="spec">${attrs.map((x) => `<span>${ic("check")}${esc(x)}</span>`).join("")}</div>
<div class="purchase"><div><small>En düşük fiyat · Kargo dahil</small><div class="price">${money(p.price)}</div></div>${btn(alarmFor(p.id) ? "Alarmı düzenle" : "Fiyat alarmı kur", "bell", "alarm(" + p.id + ")", "cta")}</div>
<div class="row spread"><span>${p.offers} teklif</span><a href="#price">${ic("chart-no-axes-combined")}Fiyat geçmişi</a></div>
</div></section>
<div class="split"><section class="offers"></section><section class="box" id="history"></section></div>
<div class="row sectiontitle"><h2>Benzer seçenekler</h2><a href="#/katalog?c=${p.category_id}">Kategoriyi aç ${ic("arrow-right")}</a></div>${grid(products.filter((x) => x.category === p.category && x.id !== p.id).slice(0, 5))}`;
  $(".spread a").onclick = (e) => {
    e.preventDefault();
    $("#history").scrollIntoView({ behavior: "smooth" });
  };
  offerList();
  historyChart();
}
function offerList() {
  const p = selected,
    offers = [...details.offers].sort((a, b) =>
      order === "low"
        ? a.total - b.total
        : order === "high"
          ? b.total - a.total
          : b.rating - a.rating,
    );
  $(".offers").innerHTML =
    `<div class="row"><h2>Mağaza fiyatları</h2><label class="sort"><select aria-label="Teklifleri sırala" onchange="order=this.value;offerList()">${options(
      [
        ["low", "En düşük fiyat"],
        ["high", "En yüksek fiyat"],
        ["score", "Satıcı puanı"],
      ],
      order,
    )}</select>${ic("chevron-down")}</label></div><div class="offerlist">${offers.map((o) => `<div class="offer ${o.total == p.price ? "best" : ""}"><div class="merchant"><i style="background:${["#262e3c", "#ff6600", "#f38325", "#e21230", "#6736af"][o.platform_id - 1] || "#333"}">${esc(o.platform.slice(0, 1))}</i><b>${esc(o.platform)}<small>${esc(o.seller)} · ${o.rating}/5</small></b></div><span class="ship">${ic("truck")}${+o.shipping ? money(o.shipping) : "Ücretsiz"}</span><strong>${money(o.total)}<small>${dt(o.observed_at)}</small></strong><a class="go" title="Mağazada ara" aria-label="${esc(o.platform)} üzerinde ara" href="${esc(o.search_url + encodeURIComponent(p.name + " " + p.label))}" target="_blank" rel="noopener noreferrer">${ic("arrow-up-right")}</a></div>`).join("") || empty("Stokta teklif yok", "Fiyat alarmı kurabilirsin.", false)}</div><small class="muted">Örnek fiyatlar kargo dahildir. Bağlantılar mağazanın arama sayfasını açar.</small>`;
}
function historyChart() {
  const d = details.daily.filter(
    (v) => Date.parse(day) - Date.parse(v.day) < period * 86400000,
  );
  const values = d.map((x) => +x.low);
  charts.forEach((c) => c.destroy());
  charts = [];
  $("#history").innerHTML =
    `<div class="row"><h2>Fiyat geçmişi</h2><div class="period">${[7, 30, 90, 365].map((n) => `<button class="${period === n ? "sel" : ""}" onclick="period=${n};historyChart()">${n === 365 ? "1Y" : n + "G"}</button>`).join("")}</div></div>
${d.length ? `<div class="chartwrap"><canvas id="historyPlot"></canvas></div><div class="row bounds"><span>En düşük<b>${money(Math.min(...values))}</b></span><span>Ortalama<b>${money(values.reduce((a, b) => a + b, 0) / values.length)}</b></span><span>En yüksek<b>${money(Math.max(...values))}</b></span></div><small class="muted">${d.length} günlük ölçüm · Günün en düşük toplamı</small>` : empty("Bu dönemde ölçüm yok", "", false)}`;
  plot(
    "historyPlot",
    "line",
    d.map((v) => dt(v.day).split(" ").slice(0, 2).join(" ")),
    values,
    "TL",
  );
}
async function render() {
  const ticket = ++seq,
    path = route(),
    [base, query] = path.split("?");
  if (modal.open) modal.close();
  charts.forEach((c) => c.destroy());
  charts = [];
  window.scrollTo(0, 0);
  try {
    const [catalogData, accountData] = await Promise.all([
      api("catalog"),
      api("me"),
    ]);
    if (ticket !== seq) return;
    me = accountData;
    day = catalogData.today;
    categories = catalogData.categories;
    products = catalogData.products.map((p) => ({
      ...p,
      price: p.price == null ? null : +p.price,
      drop: +p.drop_pct,
      trend: catalogData.daily
        .filter((d) => d.variant_id === p.id)
        .map((d) => +d.low),
    }));
    const deals = products.filter((p) => p.drop > 0 && p.trend.length > 1);
    slides = [
      ...new Set(
        [get(1), get(4), get(3), ...deals].filter((p) => deals.includes(p)),
      ),
    ].slice(0, 3);
    slide = 0;
    header();
    document.title =
      "FiyatRadar · " +
      ({
        "/": "Keşif",
        "/sql": "SQL ve raporlar",
        "/panel": "Yönetim paneli",
        "/yonetim": "Veri yönetimi",
        "/favoriler": "Favorilerim",
        "/alarmlar": "Alarmlarım",
        "/katalog": "Katalog",
      }[base] || "Ürün");
    if (base === "/") home();
    else if (base === "/katalog") catalog(new URLSearchParams(query));
    else if (base.startsWith("/urun/")) {
      selected = get(base.split("/")[2]);
      if (!selected) return go("/katalog");
      const data = await api("product/" + selected.id);
      if (ticket !== seq) return;
      details = data;
      period = 30;
      order = "low";
      document.title = selected.name + " · FiyatRadar";
      detail();
    } else if (["/favoriler", "/alarmlar"].includes(base))
      saved(base === "/alarmlar");
    else if (base === "/panel") await dashboard(ticket);
    else if (base === "/sql") await sqlPanel(ticket);
    else if (base === "/yonetim") await management(ticket);
    else go("/");
  } catch (e) {
    main.innerHTML = empty(
      "Sayfa yüklenemedi",
      esc(e.message) + btn("Tekrar dene", "refresh-cw", "render()"),
      false,
    );
    console.error(e);
  }
}
window.addEventListener("hashchange", render);
window.addEventListener("DOMContentLoaded", () => {
  Chart.defaults.font.family = "f0, sans-serif";
  Chart.defaults.color = "#777";
  Chart.defaults.locale = "tr-TR";
  render();
});
