/* Veri yükleyici: önce Firestore (bulut), olmazsa yerel .js dosyası.
   firebase-config.js doldurulmamışsa sadece yerel dosyalarla çalışır. */
window.BAGLAN=(function(){
var C=window.FIREBASE_AYAR||{},
BULUT=!!(C.projectId&&C.apiKey&&String(C.projectId).indexOf("BURAYA")<0&&String(C.apiKey).indexOf("BURAYA")<0),
TABAN=BULUT?"https://firestore.googleapis.com/v1/projects/"+C.projectId+"/databases/(default)/documents":"",
ANH=BULUT?"?key="+encodeURIComponent(C.apiKey):"",
YEREL={harita:"HARITA",veri:"VERI",katalog:"KATALOG",tahmin:"TAHMIN",yorum:"YORUM"};
function js(src){return new Promise(function(ok,no){var s=document.createElement("script");s.src=src;s.onload=function(){ok()};s.onerror=function(){no(new Error("yerel dosya yok: "+src))};document.head.appendChild(s)})}
function belge(yol){return fetch(TABAN+yol+ANH).then(function(r){if(!r.ok)throw new Error("Firestore "+r.status+" "+yol);return r.json()})}
var dzP=null;function dizin(){return dzP||(dzP=belge("/paketler/_dizin").then(function(d){var o={},f=d.fields||{};for(var k in f)o[k]=f[k].stringValue;return o}))}
var DB=null;function idb(){return DB||(DB=new Promise(function(ok){try{var r=indexedDB.open("nufus-atlasi",1);r.onupgradeneeded=function(){r.result.createObjectStore("p")};r.onsuccess=function(){ok(r.result)};r.onerror=function(){ok(null)}}catch(e){ok(null)}}))}
function oku(k){return idb().then(function(d){return new Promise(function(ok){if(!d)return ok(null);try{var q=d.transaction("p").objectStore("p").get(k);q.onsuccess=function(){ok(q.result||null)};q.onerror=function(){ok(null)}}catch(e){ok(null)}})})}
function yaz(k,v){return idb().then(function(d){if(!d)return;try{d.transaction("p","readwrite").objectStore("p").put(v,k)}catch(e){}})}
function bulut(key){return dizin().then(function(dz){var m=dz[key];if(!m)throw new Error("pakette yok: "+key);var p=m.split("|"),ad=p[0],n=+p[1],sv=p[2];
return oku(key).then(function(c){if(c&&c.sv===sv)return{ad:ad,v:c.v};var ps=[];for(var i=0;i<n;i++)ps.push(belge("/paketler/"+key+"__"+i).then(function(d){return d.fields.json.stringValue}));
return Promise.all(ps).then(function(a){var v=JSON.parse(a.join(""));yaz(key,{sv:sv,v:v});return{ad:ad,v:v}})})})}
function yerel(key){var t=key.indexOf("t_")==0,ad=t?"TABLO":YEREL[key],src=t?"data/"+key.slice(2)+".js":key+".js";if(!ad)return Promise.reject(new Error("bilinmeyen paket: "+key));return js(src).then(function(){return{ad:ad,v:window[ad]}})}
var EK={},ekP=null;function ekYukle(){return ekP||(ekP=js("data/katalog_ek.js").then(function(){var ek=window.KATALOG_EK||{};(ek.guncelle||[]).concat(ek.ekle||[]).forEach(function(t){EK[t.id]=1});return ek}).catch(function(){return null}))}
function katalogBirlestir(base,ek){if(!ek||!Array.isArray(base))return base;var out=base.slice(),gMap={};(ek.guncelle||[]).forEach(function(t){gMap[t.id]=t});for(var i=0;i<out.length;i++)if(gMap[out[i].id])out[i]=gMap[out[i].id];(ek.ekle||[]).forEach(function(t){var idx=-1;for(var j=0;j<out.length;j++)if(out[j].g===t.g)idx=j;if(idx>=0)out.splice(idx+1,0,t);else out.push(t)});return out}
function getir(key){return BULUT?bulut(key).catch(function(e){console.warn("Bulut okunamadı, yerel dosya denenecek:",e.message);return yerel(key)}):yerel(key)}
function ver(key){if(key==="katalog")return Promise.all([getir(key),ekYukle()]).then(function(a){var v=katalogBirlestir(a[0].v,a[1]);window[a[0].ad]=v;return v});return getir(key).then(function(r){window[r.ad]=r.v;return r.v})}
function tablo(id){return ekYukle().then(function(){return EK[id]?yerel("t_"+id):getir("t_"+id)}).then(function(r){window.TABLO=r.v;return r.v})}
function baslat(id,zor,ops){var y=document.getElementById("yk");
var hata=function(e){console.error(e);document.body.innerHTML='<div style="padding:40px;font:15px sans-serif;max-width:640px"><h2>Veriler yüklenemedi</h2><p>'+(BULUT?"Firestore okunamadı ve yerel dosyalar da bulunamadı.":"firebase-config.js doldurulmamış ve yerel veri dosyaları (harita.js, veri.js ...) bulunamadı.")+'</p><p style="color:#666">'+String(e.message||e).replace(/</g,"&lt;")+"</p></div>"};
Promise.all([Promise.all(zor.map(ver)),Promise.all((ops||[]).map(function(k){return ver(k).catch(function(){})}))]).then(function(){if(y)y.remove();var s=document.createElement("script");s.text=document.getElementById(id).text;document.body.appendChild(s)}).catch(hata)}
function tip(v){if(v===null||v===undefined)return{nullValue:null};if(typeof v==="number")return Number.isInteger(v)?{integerValue:String(v)}:{doubleValue:v};if(typeof v==="boolean")return{booleanValue:v};if(typeof v==="string")return{stringValue:v};if(Array.isArray(v))return{arrayValue:{values:v.map(tip)}};var f={};for(var k in v)f[k]=tip(v[k]);return{mapValue:{fields:f}}}
function kaydet(kol,obj){if(!BULUT)return Promise.reject(new Error("Firestore ayarı yok"));return fetch(TABAN+"/"+kol+ANH,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({fields:tip(obj).mapValue.fields})}).then(function(r){if(!r.ok)throw new Error("Kayıt reddedildi: "+r.status);return r.json()})}
return{hazir:BULUT,yukle:function(a){return Promise.all(a.map(ver))},tablo:tablo,baslat:baslat,kaydet:kaydet}
})();
