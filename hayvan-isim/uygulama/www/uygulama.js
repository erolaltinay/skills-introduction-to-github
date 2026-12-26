{
const $=i=>document.getElementById(i),KEY='patiye-isim-begeni';
const SEX=['Dişi','Erkek','Bilmiyorum'],STYLE=['Karışık','Sevimli','Komik','Yiyecek','Doğa','Eski Türkçe','Kısa'];
const ERR={kota_cihaz:'Bugünkü öneri hakkınız bitti. Yarın yeniden deneyebilirsiniz.',
kota_ip:'Bu internet bağlantısından bugün çok fazla istek geldi. Yarın yeniden deneyin.',
kota_toplam:'Bugün çok ilgi gördük ve günlük sınırımıza ulaştık. Yarın yeniden deneyin.',
foto:'Bu fotoğraf kullanılamadı. Başka bir fotoğraf deneyin.',
reddedildi:'Bu fotoğraf için isim önerilemedi. Başka bir fotoğraf deneyin.',
baglanti:'İnternete bağlanılamadı. Bağlantınızı kontrol edip yeniden deneyin.',
sure:'Yanıt çok uzun sürdü. Yeniden deneyin.',
ayar:'Uygulama henüz sunucuya bağlanmadı.',
gecici:'Şu an isim öneremiyoruz. Biraz sonra yeniden deneyin.'};
const oku=(k,y)=>{try{return JSON.parse(localStorage.getItem(k))??y}catch{return y}},yaz=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch{}};
const CIHAZ=(()=>{let c=oku('cihaz','');if(!/^[0-9a-f-]{36}$/.test(c)){c=crypto.randomUUID();yaz('cihaz',c)}return c})();
async function api(yol,veri,signal){
  const kok=window.AYAR?.sunucu;if(!kok)throw{code:'ayar'};
  let y;
  try{y=await fetch(kok+'/'+yol,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({...veri,cihaz:CIHAZ}),signal})}
  catch(e){throw{code:e?.name==='AbortError'?'iptal':e?.name==='TimeoutError'?'sure':'baglanti'}}
  const v=await y.json().catch(()=>null);
  if(!y.ok||!v)throw{code:v?.hata||'gecici',kalan:v?.kalan};
  return v;
}
let s={photo:'',sex:SEX[2],style:STYLE[0],note:'',seen:'',names:[],old:[],pick:''},favs=[],ctl=null,turn=0,aday=null,kaynak=null,kutu=null;
{const f=oku(KEY,[]);if(Array.isArray(f))favs=f.filter(x=>typeof x==='string')}

const el=(t,p={},...k)=>{const e=Object.assign(document.createElement(t),p);e.append(...k);return e};
const say=t=>{$('msg').textContent=t||''};
const radios=(id,list)=>list.forEach((v,i)=>{
  const r=el('input',{type:'radio',name:id,id:id+i,value:v,checked:s[id]===v});
  r.onchange=()=>{s[id]=v};
  $(id).append(el('label',{},r,el('span',{textContent:v})))});

function heart(on){const n='http://www.w3.org/2000/svg',v=document.createElementNS(n,'svg'),p=document.createElementNS(n,'path');
  v.setAttribute('viewBox','0 0 24 24');p.setAttribute('d','M12 20.5C5 15.5 2.5 12 2.5 8.300a4.800 4.800 0 0 1 9.500-1.500 4.800 4.800 0 0 1 9.500 1.500C21.500 12 19 15.500 12 20.500Z');
  v.append(p);return v}
function toggle(n){favs=favs.includes(n)?favs.filter(x=>x!==n):[...favs,n];
  yaz(KEY,favs);draw()}
function draw(){
  $('photo').hidden=$('yeniKirp').hidden=!s.photo;$('cat').style.display=s.photo?'none':'';if(s.photo&&$('photo').src!==s.photo)$('photo').src=s.photo;
  $('plate').textContent=ctl?'Bakıyorum…':s.pick||(s.photo?'Adım ne olsun?':'Fotoğraf ekle');
  $('plate').classList.toggle('big',!ctl&&!!s.pick);
  $('plate').style.setProperty('--n',Math.max(6,s.pick.length));
  $('tag').classList.toggle('busy',!!ctl);
  $('go').disabled=$('more').disabled=!!ctl;$('go').textContent=ctl?'İsim arıyorum…':'İsim öner';$('stop').hidden=!ctl;
  $('out').hidden=!s.names.length;$('seen').textContent=s.seen;
  $('names').replaceChildren(...s.names.map(n=>{
    const f=favs.includes(n.isim),b=el('button',{type:'button',className:'fav',ariaLabel:n.isim+' ismini beğen',ariaPressed:String(f)},heart());
    b.onclick=()=>toggle(n.isim);
    const p=el('button',{type:'button',className:'pick',ariaLabel:n.isim+' ismini künyeye yaz. '+n.neden},el('b',{textContent:n.isim}),el('span',{textContent:n.neden}));
    p.onclick=()=>{s.pick=n.isim;draw()};
    return el('li',{className:s.pick===n.isim?'on':''},p,b)}));
  $('favbox').hidden=!favs.length;
  $('favs').replaceChildren(...favs.map(n=>{const b=el('button',{type:'button',ariaLabel:n+' ismini listeden çıkar'},n,el('i',{textContent:'Çıkar'}));b.onclick=()=>toggle(n);return el('li',{},b)}));
}

// Görselin bir bölümünü, uzun kenarı en çok "sinir" piksel olan yeni bir tuvale çizer.
function ciz(g,x,y,w,h,sinir){
  const k=Math.min(1,sinir/Math.max(w,h)),c=el('canvas',{width:Math.max(1,Math.round(w*k)),height:Math.max(1,Math.round(h*k))}),t=c.getContext('2d');
  t.fillStyle='#fff';t.fillRect(0,0,c.width,c.height);t.drawImage(g,x,y,w,h,0,0,c.width,c.height);return c}

// Kırpma penceresi. Kutu 0-1 arası oranlarla tutulur; "aday" onaylanana kadar eski fotoğraf yerinde kalır.
let b=null;
const kutuCiz=()=>{for(const[a,v]of[['left',b.x],['top',b.y],['width',b.w],['height',b.h]])$('kutu').style[a]=v*100+'%'};
function kirpAc(tuval,alan){
  aday=tuval;b={...alan};$('sahne').querySelector('canvas')?.remove();$('sahne').prepend(tuval);
  if(!$('kirp').open)$('kirp').showModal();$('kirp').scrollTop=0;kutuCiz()}
// kose: null ise kutu taşınır, [sağ mı, alt mı] ise o köşe çekilir.
function oynat(ilk,kose,dx,dy){
  const r=$('sahne').getBoundingClientRect(),ara=(v,a,z)=>Math.min(Math.max(v,a),z);
  const eksen=(bas,boy,d,uc,px)=>{const en=Math.min(96/px,1);
    if(uc===null)return[ara(bas+d,0,1-boy),boy];
    if(uc)return[bas,ara(boy+d,Math.min(en,1-bas),1-bas)];
    const son=bas+boy,y=ara(bas+d,0,Math.max(0,son-en));return[y,son-y]};
  const[x,w]=eksen(ilk.x,ilk.w,dx/r.width,kose&&kose[0],r.width),[y,h]=eksen(ilk.y,ilk.h,dy/r.height,kose&&kose[1],r.height);
  b={x,y,w,h};kutuCiz()}
function kirpKur(){
  const k=$('kutu'),kose=e=>e.target.dataset.k?.split(',').map(Number)??null;let t=null;
  k.onpointerdown=e=>{if(t||e.button)return;t={id:e.pointerId,x:e.clientX,y:e.clientY,ilk:b,kose:kose(e)};k.setPointerCapture(e.pointerId)};
  k.onpointermove=e=>{if(t?.id===e.pointerId)oynat(t.ilk,t.kose,e.clientX-t.x,e.clientY-t.y)};
  k.onpointerup=k.onpointercancel=e=>{if(t?.id===e.pointerId)t=null};
  k.onkeydown=e=>{const y={ArrowLeft:[-12,0],ArrowRight:[12,0],ArrowUp:[0,-12],ArrowDown:[0,12]}[e.key];if(y){e.preventDefault();oynat(b,kose(e),...y)}};
  $('kirpTamam').onclick=()=>{const w=aday.width,h=aday.height,c=ciz(aday,b.x*w,b.y*h,b.w*w,b.h*h,1024);
    ctl?.abort();ctl=null;kaynak=aday;kutu=b;
    Object.assign(s,{photo:c.toDataURL('image/jpeg',.82),names:[],old:[],seen:'',pick:''});$('kirp').close();say('');draw()};
  $('kirpVazgec').onclick=()=>$('kirp').close();
  $('kirp').onclose=()=>{aday=null;t=null;$('sahne').querySelector('canvas')?.remove()};
  $('yeniKirp').onclick=()=>kirpAc(kaynak,kutu)}

function load(file){
  if(!file)return;
  const mine=++turn,url=URL.createObjectURL(file),im=new Image();
  im.onload=()=>{URL.revokeObjectURL(url);if(mine!==turn)return;
    say('');kirpAc(ciz(im,0,0,im.naturalWidth,im.naturalHeight,2048),{x:.08,y:.08,w:.84,h:.84})};
  im.onerror=()=>{URL.revokeObjectURL(url);if(mine===turn)say('Bu dosya açılamadı. Başka bir fotoğraf deneyin.')};
  im.src=url}
const hak=n=>{if(Number.isInteger(n))$('hak').textContent=n?`Bugün ${n} öneri hakkınız kaldı.`:'Bugünkü öneri haklarınızı kullandınız.'};

async function ask(){
  if(ctl)return;
  if(!s.photo){say('Önce bir fotoğraf ekleyin.');return}
  if(!oku('onay',false)){$('onay').showModal();return}
  const c=ctl=new AbortController();say('');draw();
  let m='';
  try{
    const r=await api('oner',{foto:s.photo.split(',')[1],cinsiyet:s.sex,tarz:s.style,not:s.note,eski:s.old.slice(-60)},AbortSignal.any([c.signal,AbortSignal.timeout(140000)]));
    if(ctl!==c)return;
    hak(r.kalan);
    const list=(Array.isArray(r.isimler)?r.isimler:[]).filter(n=>typeof n?.isim==='string'&&n.isim).map(n=>({isim:n.isim,neden:String(n.neden??'')}));
    if(r.hayvan===false)m='Bu fotoğrafta bir hayvan göremedim. Hayvanın net göründüğü bir fotoğraf deneyin.';
    else if(!list.length)m=ERR.gecici;
    else Object.assign(s,{names:list,old:[...s.old,...list.map(n=>n.isim)],seen:String(r.gordugum??''),pick:list[0].isim});
  }catch(e){if(ctl===c){hak(e?.kalan);m=e?.code==='iptal'?'':ERR[e?.code]||ERR.gecici}}
  finally{if(ctl===c){ctl=null;say(m);draw();if(!m&&s.names.length)$('out').scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}}
}

function start(){
  kirpKur();radios('sex',SEX);radios('style',STYLE);$('note').value=s.note;
  $('note').oninput=e=>{s.note=e.target.value};
  $('file').onchange=e=>{load(e.target.files[0]);e.target.value=''};
  $('form').onsubmit=e=>{e.preventDefault();ask()};
  $('more').onclick=ask;
  $('stop').onclick=()=>{ctl?.abort();ctl=null;draw()};
  $('copy').onclick=async()=>{let ok=true;try{await navigator.clipboard.writeText(favs.join('\n'))}catch{ok=false}
    $('copy').textContent=ok?'Kopyalandı':'Kopyalanamadı';setTimeout(()=>{$('copy').textContent='Listeyi kopyala'},1800)};
  $('kamera').onchange=$('file').onchange;
  $('galeri').onclick=()=>$('file').click();$('cek').onclick=()=>$('kamera').click();
  $('onayla').onclick=()=>{yaz('onay',true);$('onay').close();ask()};$('vazgec').onclick=()=>$('onay').close();
  $('bildirAc').onclick=()=>{$('bIsim').replaceChildren(...s.names.map(n=>el('option',{textContent:n.isim})));$('bNeden').value='';$('bMsg').textContent='';$('bGonder').hidden=false;$('bGonder').disabled=false;$('bildir').showModal()};
  $('bKapat').onclick=()=>$('bildir').close();
  $('bGonder').onclick=async()=>{const isim=$('bIsim').value,n=s.names.find(n=>n.isim===isim);$('bGonder').disabled=true;$('bMsg').textContent='Gönderiliyor…';
    try{await api('bildir',{isim,neden:n?.neden||'',aciklama:$('bNeden').value},AbortSignal.timeout(20000));$('bMsg').textContent='Teşekkürler, bildiriminizi aldık.';$('bGonder').hidden=true}
    catch(e){$('bMsg').textContent=e?.code?.startsWith('kota')?'Bugün çok fazla bildirim gönderildi. Yarın yeniden deneyin.':ERR[e?.code]||ERR.gecici;$('bGonder').disabled=false}};
  // Android geri tuşu: açık pencereyi kapatır, yoksa uygulamadan çıkar.
  const A=window.Capacitor?.Plugins?.App;
  // Üst çubuk kırmızı tasmanın üstünde hep açık yazılıdır; alt çubuk zemine uyar.
  const koyu=matchMedia('(prefers-color-scheme:dark)'),cubuk=()=>window.Capacitor?.Plugins?.SystemBars?.setStyle?.({bar:'NavigationBar',style:koyu.matches?'DARK':'LIGHT'})?.catch?.(()=>{});
  cubuk();koyu.addEventListener('change',cubuk);
  A?.addListener?.('backButton',()=>{const d=document.querySelector('dialog[open]');d?d.close():A.exitApp()});
  addEventListener('dragover',e=>{e.preventDefault();$('disc').classList.add('over')});
  addEventListener('dragleave',e=>{if(!e.relatedTarget)$('disc').classList.remove('over')});
  addEventListener('drop',e=>{e.preventDefault();$('disc').classList.remove('over');load(e.dataTransfer.files[0])});
  addEventListener('paste',e=>{const f=[...e.clipboardData?.files||[]].find(f=>f.type.startsWith('image/'));if(f)load(f)});
  draw();
}
start();
}
