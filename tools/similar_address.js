// 28.12.2026: человек пришёл по похожему, но неверному адресу (их придумывает ИИ) — открываем нужную страницу.
// Работает только на странице «не найдено». S — адреса наших страниц, G — удалённые (их не трогаем: остаются «не найдено»).
function similar(path, S, G) {
  try { path = decodeURIComponent(path); } catch (e) {}
  var p = path.toLowerCase().replace(/\/+$/, "").replace(/\.html$/, "");
  if (/\.(jpg|jpeg|png|webp|gif|js|css|xml|txt|json|php|ico|mp3)\b/.test(p) || /^\/(t|w|c|img|audio|pics|api|wp-[a-z]+)(\/|$)/.test(p)) return "";
  var parts = p.split("/").filter(Boolean), s = "", i, j;
  if (!parts.length || parts.length > 3) return "";
  s = parts[parts.length - 1];
  if (parts[0] === "x" && parts.length > 1 && !/^[a-z0-9]/.test(s)) s = parts[1];
  s = s.replace(/['’]/g, "").split(/[^a-z0-9-]/)[0].replace(/^-+|-+$/g, "");
  if (parts[0] === "x" && parts.length > 2 && S.indexOf(parts[1]) >= 0) s = parts[1];
  if (!s || G.indexOf(s) >= 0) return "";
  if (S.indexOf(s) >= 0) return s;
  // обрезанный адрес или лишний хвост
  var hit = S.filter(function (x) { return s.length >= 14 && x.indexOf(s) === 0; });
  if (hit.length === 1) return hit[0];
  hit = S.filter(function (x) { return x.length >= 16 && s.indexOf(x + "-") === 0; }).sort(function (a, b) { return b.length - a.length; });
  if (hit.length) return hit[0];
  if (/(^|-)(19\d\d|200\d|201\d|202[0-5])(-|$)/.test(s) && !/2026|2027/.test(s)) return "";
  // те же главные слова, что у нашей страницы
  var DROP = " what whats what-s is are the a an and of on in for to at us right now today this week weeks current currently latest new viral trending trend trends popular top best going list with explained meaning mean means does do how why who s ai tiktok meme memes challenge december dec ";
  function core(x, drop) {
    var r = x.split("-").filter(function (w) { return w && drop.indexOf(" " + w + " ") < 0; }).sort();
    return r.filter(function (w, k) { return w !== r[k - 1]; });
  }
  var c = core(s, DROP), key = c.join(" ");
  if (c.length >= 2 || (c.length === 1 && c[0].length >= 6)) {
    hit = S.filter(function (x) { return core(x, DROP).join(" ") === key; });
    if (hit.length === 1) return hit[0];
  }
  // общие вопросы — в живые списки
  var LIST = " what whats is are the a an and of on in for to at us right now today this week weeks current currently latest new viral trending trend trends popular top best going list s december dec 2026 internet round monday tuesday wednesday thursday friday saturday sunday words word ";
  var r = core(s, LIST).filter(function (w) { return !/^\d{1,2}$/.test(w); });
  function only(list) { return r.every(function (w) { return list.indexOf(w) >= 0; }); }
  function has(a) { return a.some(function (w) { return r.indexOf(w) >= 0; }); }
  var song = ["song", "songs", "sound", "sounds", "audio", "audios", "music"], reel = ["instagram", "reels", "reel"], dance = ["dance", "dances"], to = "";
  if (has(["eve"]) && has(["years", "year"]) && only(["eve", "years", "year", "tiktok", "ai", "2027"])) to = "new-years-eve-tiktok-trends";
  else if (has(song) && has(reel) && only(song.concat(reel))) to = "trending-instagram-reels-songs-right-now";
  else if (has(song) && only(song.concat(["tiktok"]))) to = "trending-tiktok-songs-right-now";
  else if (has(dance) && only(dance.concat(["tiktok"]))) to = "trending-tiktok-dances-right-now";
  else if (has(reel) && only(reel)) to = "trending-instagram-reels-right-now";
  else if (has(["challenge", "challenges"]) && only(["challenge", "challenges", "tiktok"])) to = "viral-challenges-right-now";
  else if (has(["ai"]) && only(["ai", "tiktok"])) to = "viral-ai-trends-right-now";
  else if (has(["meme", "memes"]) && only(["meme", "memes", "internet"])) to = "new-memes-this-week";
  else if (has(["slang"]) && only(["slang"]) || !r.length && /^new-words|^slang/.test(s)) to = "new-slang-words-this-week";
  else if (has(["tiktok"]) && only(["tiktok"])) to = "whats-trending-on-tiktok-right-now";
  else if (!r.length && /trend|viral/.test(s)) to = "whats-trending-on-the-internet-today";
  return S.indexOf(to) >= 0 ? to : "";
}
