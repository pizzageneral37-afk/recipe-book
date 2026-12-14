(function(){
"use strict";
var tg = window.Telegram && window.Telegram.WebApp;
var inTg = !!(tg && tg.initData !== undefined && tg.platform && tg.platform !== "unknown");
var state = { recipes: [], cat: "הכל", q: "" };
var $ = function(s){ return document.querySelector(s); };
var esc = function(s){ return String(s == null ? "" : s).replace(/[&<>"']/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]; }); };
var rng = function(s){ return esc(s).replace(/\d+(?:[.,]\d+)?\s*[–—-]\s*\d+(?:[.,]\d+)?/g, function(m){ return '<span class="num">'+m+'</span>'; }); };
var norm = function(s){ return String(s||"").replace(/[\u0591-\u05C7]/g,"").replace(/[״"׳']/g,"").toLowerCase(); };
var hap = {
  tap: function(){ try{ tg.HapticFeedback.impactOccurred("light"); }catch(e){} },
  sel: function(){ try{ tg.HapticFeedback.selectionChanged(); }catch(e){} },
  ok:  function(){ try{ tg.HapticFeedback.notificationOccurred("success"); }catch(e){} }
};
var store = {
  get: function(k){ try{ return JSON.parse(localStorage.getItem(k)) || {}; }catch(e){ return {}; } },
  set: function(k,v){ try{ localStorage.setItem(k, JSON.stringify(v)); }catch(e){} }
};
var ICON = {
  clock: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
  people: '<svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.6-3.6 3.2-5.5 6.5-5.5s5.9 1.9 6.5 5.5"/><path d="M16 4.8a3.3 3.3 0 0 1 0 6.4M18 14.8c2 .7 3.2 2.4 3.5 5.2"/></svg>',
  chef: '<svg viewBox="0 0 24 24"><path d="M7 14.5V20h10v-5.5"/><path d="M7 14.5a4 4 0 0 1-1.2-7.8A4.5 4.5 0 0 1 12 4a4.5 4.5 0 0 1 6.2 2.7A4 4 0 0 1 17 14.5z"/></svg>',
  play: '<svg viewBox="0 0 24 24"><path d="M8 5.5v13a1 1 0 0 0 1.5.9l10.4-6.5a1 1 0 0 0 0-1.8L9.5 4.6A1 1 0 0 0 8 5.5z"/></svg>',
  check: '<svg viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>'
};
var heDate = function(iso){
  try{ return new Date(iso + "T12:00:00").toLocaleDateString("he-IL",{day:"numeric",month:"long",year:"numeric"}); }catch(e){ return iso; }
};

if (tg) {
  try { tg.ready(); tg.expand(); } catch(e){}
  try { tg.setHeaderColor("secondary_bg_color"); tg.setBackgroundColor("secondary_bg_color"); } catch(e){}
  try { tg.BackButton.onClick(function(){ hap.sel(); history.length > 1 ? history.back() : (location.hash = ""); }); } catch(e){}
}

function counts(){
  var c = {};
  state.recipes.forEach(function(r){ c[r.category] = (c[r.category]||0) + 1; });
  return c;
}
function renderChips(){
  var c = counts();
  var cats = Object.keys(c).sort(function(a,b){ return c[b]-c[a] || a.localeCompare(b,"he"); });
  var all = [["הכל", state.recipes.length]].concat(cats.map(function(k){ return [k,c[k]]; }));
  $("#chips").innerHTML = all.map(function(p){
    return '<button class="chip" type="button" data-cat="'+esc(p[0])+'" aria-pressed="'+(state.cat===p[0])+'">'+esc(p[0])+' <small>'+p[1]+'</small></button>';
  }).join("");
  $("#chips").hidden = all.length < 2;
}
function filtered(){
  var q = norm(state.q).trim();
  return state.recipes.filter(function(r){
    if (state.cat !== "הכל" && r.category !== state.cat) return false;
    if (!q) return true;
    var hay = norm([r.title, r.title_en, r.description, r.category, r.creator].concat(r.tags||[], r.ingredients||[]).join(" "));
    return q.split(/\s+/).every(function(w){ return hay.indexOf(w) > -1; });
  });
}
function card(r, feature){
  var img = r.cover ? '<img src="'+esc(r.cover)+'" alt="" loading="lazy" decoding="async">' : '';
  return '<a class="card'+(feature?' feature':'')+'" href="#/r/'+encodeURIComponent(r.slug)+'">'+
    '<div class="ph">'+img+
      (feature ? '<span class="new">נוסף לאחרונה</span>' : '')+
      (r.time ? '<span class="time">'+ICON.clock+esc(r.time)+'</span>' : '')+
    '</div>'+
    '<h2>'+esc(r.title)+'</h2>'+
    (feature && r.description ? '<p class="desc">'+esc(r.description)+'</p>' : '<p class="cat">'+esc(r.category)+'</p>')+
  '</a>';
}
function renderList(){
  var n = state.recipes.length;
  $("#count-line").textContent = n === 0 ? "המתכונים מהסרטונים ששלחת יופיעו כאן" :
    (n === 1 ? "מתכון אחד שמור מהסרטונים ששלחת" : n + " מתכונים שמורים מהסרטונים ששלחת");
  var list = filtered();
  var browsing = state.cat === "הכל" && !state.q.trim();
  $("#grid").innerHTML = list.map(function(r,i){ return card(r, browsing && i === 0); }).join("");
  var empty = $("#empty");
  if (n === 0) { empty.hidden = false; empty.textContent = "עוד אין כאן מתכונים. שלח לבוט לינק לסרטון מתכון, והוא יופיע כאן."; }
  else if (!list.length) { empty.hidden = false; empty.textContent = "אין מתכון שמתאים לחיפוש. נסה מילה אחרת או בחר ״הכל״."; }
  else empty.hidden = true;
}

function renderDetail(r){
  var key = "rb:" + r.slug;
  var saved = store.get(key);
  var ing = saved.ing || {}, st = saved.st || {};
  var facts = [];
  if (r.time) facts.push('<li>'+ICON.clock+esc(r.time)+'</li>');
  if (r.servings) facts.push('<li>'+ICON.people+esc(r.servings)+'</li>');
  if (r.creator) facts.push('<li>'+ICON.chef+esc(r.creator)+'</li>');
  var html =
    '<div class="hero">'+(r.cover?'<img src="'+esc(r.cover)+'" alt="'+esc(r.title)+'">':'')+
      (inTg ? '' : '<a class="back-web" href="#" aria-label="חזרה לרשימה">→</a>')+'</div>'+
    '<article class="sheet">'+
      '<span class="cat-chip">'+esc(r.category)+'</span>'+
      '<h1>'+esc(r.title)+'</h1>'+
      (r.description ? '<p class="lede">'+esc(r.description)+'</p>' : '')+
      (facts.length ? '<ul class="facts">'+facts.join("")+'</ul>' : '')+
      (r.source_url ? '<button class="watch" type="button" id="watch">'+ICON.play+'לסרטון המקורי</button>' : '')+
      '<section class="block"><div class="block-head"><h2>מצרכים</h2><span class="progress" id="prog"></span></div>'+
        '<ul class="ing">'+(r.ingredients||[]).map(function(t,i){
          return '<li><button type="button" role="checkbox" data-i="'+i+'" aria-checked="'+(!!ing[i])+'"><span class="box">'+ICON.check+'</span><span class="t">'+rng(t)+'</span></button></li>';
        }).join("")+'</ul>'+
        '<div class="block-head" style="padding:4px 0 10px"><span></span><button class="reset" id="reset" type="button">ניקוי הסימונים</button></div>'+
      '</section>'+
      '<section class="block"><div class="block-head"><h2>אופן ההכנה</h2></div><ol class="steps">'+(r.steps||[]).map(function(t,i){
          return '<li><button type="button" data-s="'+i+'" aria-pressed="'+(!!st[i])+'"><span class="n">'+(i+1)+'</span><span class="s">'+rng(t)+'</span></button></li>';
        }).join("")+'</ol></section>'+
      ((r.tips&&r.tips.length) ? '<section class="block"><div class="block-head"><h2>טיפים</h2></div><ul class="tips">'+r.tips.map(function(t){ return '<li>'+rng(t)+'</li>'; }).join("")+'</ul></section>' : '')+
      ((r.notes&&r.notes.length) ? '<details class="notes"><summary>הערות על המתכון</summary><ul>'+r.notes.map(function(t){ return '<li>'+rng(t)+'</li>'; }).join("")+'</ul></details>' : '')+
      '<p class="credit">המתכון של <b>'+esc(r.creator||"יוצר לא ידוע")+'</b>'+(r.added_at ? '<br>נשמר בספר ב־'+esc(heDate(r.added_at)) : '')+'</p>'+
    '</article>';
  var v = $("#detail-view");
  v.innerHTML = html;
  function prog(){
    var total = (r.ingredients||[]).length, done = Object.keys(ing).filter(function(k){ return ing[k]; }).length;
    $("#prog").textContent = done ? (done + " מתוך " + total) : (total + " פריטים");
    $("#reset").hidden = !done && !Object.keys(st).some(function(k){ return st[k]; });
  }
  prog();
  v.onclick = function(e){
    var b = e.target.closest("button,a.back-web");
    if (!b) return;
    if (b.id === "watch") { hap.tap(); openLink(r.source_url); return; }
    if (b.id === "reset") { ing = {}; st = {}; store.set(key,{}); hap.sel(); renderDetail(r); return; }
    if (b.dataset.i != null) {
      var i = b.dataset.i; ing[i] = !ing[i]; b.setAttribute("aria-checked", !!ing[i]);
      store.set(key,{ing:ing,st:st}); prog();
      var total = (r.ingredients||[]).length, done = Object.keys(ing).filter(function(k){ return ing[k]; }).length;
      (done === total && ing[i]) ? hap.ok() : hap.sel();
      return;
    }
    if (b.dataset.s != null) {
      var s = b.dataset.s; st[s] = !st[s]; b.setAttribute("aria-pressed", !!st[s]);
      store.set(key,{ing:ing,st:st}); prog(); hap.sel();
    }
  };
}
function openLink(u){
  if (tg && tg.openLink && inTg) { try { tg.openLink(u); return; } catch(e){} }
  window.open(u, "_blank", "noopener");
}

var listScroll = 0;
function route(){
  var m = location.hash.match(/^#\/r\/(.+)$/);
  var r = m && state.recipes.find(function(x){ return x.slug === decodeURIComponent(m[1]); });
  if (r) {
    listScroll = window.scrollY;
    $("#list-view").hidden = true;
    renderDetail(r);
    $("#detail-view").hidden = false;
    window.scrollTo(0,0);
    document.title = r.title;
    try { tg.BackButton.show(); } catch(e){}
  } else {
    $("#detail-view").hidden = true; $("#detail-view").innerHTML = "";
    $("#list-view").hidden = false;
    document.title = "ספר המתכונים";
    window.scrollTo(0, listScroll);
    try { tg.BackButton.hide(); } catch(e){}
  }
}

$("#chips").addEventListener("click", function(e){
  var b = e.target.closest(".chip"); if (!b) return;
  state.cat = b.dataset.cat; hap.sel(); renderChips(); renderList();
});
$("#q").addEventListener("input", function(e){ state.q = e.target.value; renderList(); });
$("#grid").addEventListener("click", function(e){ if (e.target.closest(".card")) hap.tap(); });
window.addEventListener("hashchange", route);

// ---- per-user books -----------------------------------------------------
// data/<sha256("foodeyal:" + user.id)>.json, fallback data/<sha256("foodeyal:u:" + username_lowercase)>.json
function sha256hex(str){
  return crypto.subtle.digest("SHA-256", new TextEncoder().encode(str)).then(function(buf){
    return Array.prototype.map.call(new Uint8Array(buf), function(b){ return ("0" + b.toString(16)).slice(-2); }).join("");
  });
}
function fetchBook(hash){
  return fetch("data/" + hash + ".json?t=" + Date.now(), {cache:"no-store"}).then(function(r){
    if (r.status === 404) return null;
    if (!r.ok) throw new Error("http " + r.status);
    return r.json();
  });
}
function showNotice(title, text){
  $("#list-view").querySelector(".tools").hidden = true;
  $("#grid").innerHTML = "";
  $("#count-line").textContent = title;
  var e = $("#empty"); e.hidden = false; e.textContent = text;
}
function tgUser(){
  try { return (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) || null; } catch(e){ return null; }
}
function loadBook(){
  var u = tgUser();
  if (!u || (u.id == null && !u.username)) {
    showNotice("הספר האישי שלך", "כדי לראות את ספר המתכונים, פתח אותו מתוך הבוט @Foodeyalbot בטלגרם (הכפתור ״📖 המתכונים שלי״).");
    return;
  }
  if (!(window.crypto && crypto.subtle)) {
    $("#count-line").textContent = "לא הצלחתי לטעון את המתכונים. סגור ופתח שוב את ספר המתכונים.";
    return;
  }
  var uname = String(u.username || "").replace(/^@/, "").toLowerCase();
  var byId = (u.id != null) ? sha256hex("foodeyal:" + u.id).then(fetchBook) : Promise.resolve(null);
  byId.then(function(d){
    if (d) return d;
    return uname ? sha256hex("foodeyal:u:" + uname).then(fetchBook) : null;
  }).then(function(d){
    state.recipes = (d && d.recipes) || [];
    renderChips(); renderList(); route();
    if (!state.recipes.length) {
      var e = $("#empty"); e.hidden = false;
      e.textContent = "עדיין אין מתכונים, שלח לבוט לינק לסרטון";
    }
  }).catch(function(){
    $("#count-line").textContent = "לא הצלחתי לטעון את המתכונים. סגור ופתח שוב את ספר המתכונים.";
  });
}
loadBook();
})();
