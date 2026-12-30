const brand = `<button class="brand" onclick="go('/')"><svg viewBox="-4 -3 46 46" fill="none" aria-hidden="true"><g stroke="currentColor" stroke-width="5.6" stroke-linecap="round"><path d="M5 31A18 18 0 0 1 31 6M14 34A13 13 0 0 1 34 17"/><circle cx="27" cy="29" r="4.7" fill="currentColor" stroke="none"/></g></svg>FiyatRadar</button>`;
const search = `<div class="search">${ic("search")}<input type="search" aria-label="Ürün ara" placeholder="Ürün, marka veya kategori ara" oninput="find(this.value)" onfocus="find(this.value)" onkeydown="if(event.key==='Enter') $('#results button')?.click()"><kbd>/</kbd><div id="results"></div></div>`;
function sparkline(data, h = 146, w = 540, spark = false) {
  let a = Math.max(...data),
    b = Math.min(...data);
  let pts = data.map((v, i) => [
    (i * w) / (data.length - 1),
    8 + ((a - v) / (a - b || 1)) * (h - 17),
  ]);
  let d = "M" + pts.map((x) => x.join(",")).join(" L"),
    id = spark ? "sgrad" : "cgrad";
  return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-label="Fiyat geçmişi grafiği" role="img"><defs><linearGradient id="${id}" x2="0" y2="1"><stop stop-color="currentColor" stop-opacity=".24"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient></defs>${spark ? "" : [0, 1, 2, 3].map((i) => '<path d="M0 ' + ((i * (h - 12)) / 3 + 6) + "h" + w + '" stroke="var(--line)" stroke-dasharray="4 5"/>').join("")}<path d="${d} V${h} H0Z" fill="url(#${id})"/><path d="${d}" fill="none" stroke="currentColor" stroke-width="${spark ? 2 : 2.6}" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/><circle cx="${w}" cy="${h - 9}" r="${spark ? 3 : 4.5}" fill="currentColor"/>${spark ? "" : '<g id="guide" visibility="hidden"><path stroke="currentColor" d="M0 0v' + h + '" stroke-dasharray="3 3"/><circle r="5" fill="currentColor"/></g>'}</svg>`;
}
function hero() {
  const p = slides[slide];
  if (!p) {
    $("#hero").innerHTML = "";
    return;
  }
  $("#hero").innerHTML =
    `<div class="banner theme${slide}"><div class="rings">${Array.from({ length: 13 }, (_, i) => '<i style="inset:' + i * 2.9 + '%"></i>').join("")}</div><button class="heroart" aria-label="${esc(p.name)}" onclick="choose(${p.id})">${art(p, 450)}</button>
<div class="copy"><div class="deal">${ic("zap")} Günün fırsatı</div><h1>${esc(p.name)}</h1><div class="flex cost"><div class="price">${money(p.price)}</div><del>${money(p.previous)}</del><span class="off">%\u200a${p.drop}</span></div>
<button class="cta" onclick="choose(${p.id})">Fiyatları karşılaştır ${ic("arrow-right")}</button></div>
<div class="steps">${slides.map((id, i) => `<button class="${i === slide ? "on" : ""}" aria-label="Fırsat ${i + 1}" onclick="slide=${i};hero()"></button>`).join("")}</div>
<button class="spark" onclick="choose(${p.id})"><span>Son 30 gün</span><b>${ic("trending-down")} %${fmt(p.drop)}</b>${sparkline(p.trend, 46, 128, true)}</button>
<div class="flex arrows"><button class="round" aria-label="Önceki" onclick="slide=(slide+slides.length-1)%slides.length;hero()">${ic("chevron-left")}</button><button class="round" aria-label="Sonraki" onclick="slide=(slide+1)%slides.length;hero()">${ic("chevron-right")}</button></div></div>`;
}
