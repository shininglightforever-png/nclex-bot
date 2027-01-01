'use strict';
/* Glow colors. A theme is three colors; every glow, card edge and light beam is worked out from them.
   Market greens and reds and the Bitcoin orange never change, because those colors carry meaning. */
(()=>{
const key='lifeos-theme-v1';
const THEMES=[['aurora','Aurora','#a763ff','#2de2d0','#ff6ece'],['ocean','Ocean','#2f7bff','#1fd0ff','#2af0b0'],['sunset','Sunset','#ff5a3d','#ffae34','#ff3d94'],['emerald','Emerald','#12b981','#9cf04a','#22c9e6'],['cherry','Cherry','#ff2f5e','#ff8ad8','#9a4dff'],['gold','Gold','#e69a00','#ffd76a','#ff6a3d'],['ice','Ice','#6f9cff','#bfe6ff','#a894ff'],['neon','Neon','#c026ff','#00e5ff','#ff2e97']];
// Light beams: the first set is the original Aurora look; a chosen theme replaces it.
const AURORA={tint:[.36,.20,1,.12,.62,1,.74,.22,1,1,.24,.62,.10,.90,.86,1,.46,.30,.58,.34,1],glow:[.85,.62,1],base:[.4,.145,1]};
window.LifeOSLight=()=>window.LifeOSBeams||AURORA;
const hex=/^#[0-9a-f]{6}$/i,read=()=>{try{return JSON.parse(localStorage.getItem(key))}catch{return null}};
const colors=t=>{const p=THEMES.find(x=>x[0]===t?.id);if(p)return p.slice(2);const c=[t?.c1,t?.c2,t?.c3];return c.every(x=>hex.test(x))?c:THEMES[0].slice(2)};
const plain=t=>!t||t.id==='aurora'||!THEMES.some(x=>x[0]===t.id)&&![t.c1,t.c2,t.c3].every(x=>hex.test(x));
// Color math in linear light, so brightness limits match what the eye sees.
const lin=h=>[1,3,5].map(i=>{const v=parseInt(h.slice(i,i+2),16)/255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4});
const rgb=l=>l.map(v=>Math.round(255*(v<=.0031308?v*12.92:1.055*v**(1/2.4)-.055)));
const light=l=>.2126*l[0]+.7152*l[1]+.0722*l[2],mix=(a,b,k)=>a.map((v,i)=>v+(b[i]-v)*k);
// Keeps a color bright enough to glow and dark enough for white text on top.
function keep(l,low,high){const y=light(l);return y>high?l.map(v=>v*high/y):y<low?mix(l,[1,1,1],(low-y)/(1-y)):l}
function apply(t){
 let tag=document.getElementById('themeStyle');if(plain(t)){tag?.remove();window.LifeOSBeams=null}
 else{
  const [m,s,a]=colors(t).map(lin),tri=(l,low,high)=>rgb(keep(l,low,high)).join(),back=(l,high=.16)=>'rgb('+rgb(keep(l,.03,high)).join()+')';
  const page=(name,h,x,y,z)=>`html body[data-page=${name}]{--h:var(--${h});--a:${back(x)};--b:${back(y)};--c:${back(z)}}`;
  if(!tag){tag=document.createElement('style');tag.id='themeStyle';document.head.append(tag)}
  tag.textContent=`html:root{--violet:${tri(m,.12,.3)};--aqua:${tri(s,.16,.6)};--pink:${tri(a,.14,.38)};--rose:${tri(mix(a,m,.45),.14,.36)};--blue:${tri(mix(m,s,.45),.14,.42)};--sky:${tri(mix(a,s,.35),.14,.4)}}`+
   page('home','violet',m,a,s)+page('planner','violet',m,mix(m,s,.3),a)+page('nursing','aqua',s,mix(s,m,.5),m)+page('fitness','rose',a,s,m)+page('bitcoin','violet',m,mix(m,a,.4),s)+page('notes','pink',a,m,s)+
   ['up','down'].map(x=>`html body[data-page=bitcoin][data-trend=${x}]{--h:var(--${x==='up'?'green':'coral'});--a:${x==='up'?'#009650':'#e8402f'};--b:${x==='up'?'#008f86':'#d42a72'};--c:${back(m)}}`).join('');
  const beam=l=>{const c=keep(l,.07,.45),top=Math.max(...c);const out=c.map(v=>(v/top)**(1/1.6)),y=light(out);return y>.42?out.map(v=>v*.42/y):out};
  window.LifeOSBeams={tint:[m,mix(m,s,.55),a,mix(a,m,.35),s,mix(a,s,.4),mix(m,a,.3)].flatMap(beam),glow:beam(mix(m,[1,1,1],.35)),base:beam(m)};
 }
 document.dispatchEvent(new CustomEvent('lifeos:theme'));
}
apply(read());
document.addEventListener('lifeos:sync',e=>{if(e.detail===key){apply(read());draw()}});
const el=id=>document.getElementById(id),make=(t,c,x)=>{const n=document.createElement(t);if(c)n.className=c;if(x!==undefined)n.textContent=x;return n};
let saving;
function choose(t){apply(t);clearTimeout(saving);saving=setTimeout(()=>{try{localStorage.setItem(key,JSON.stringify(t));window.LifeOSSync?.changed()}catch{}},250)}
let now=null;
function draw(){
 const box=el('themeList');if(!box)return;now=read()||{id:'aurora'};const mine=colors(now.id==='custom'||now.c1?{...now,id:'custom'}:now);
 const mark=()=>{for(const b of box.children)b.setAttribute('aria-checked',String(b.dataset.theme===now.id))};
 const paint=(n,c)=>['--s1','--s2','--s3'].forEach((v,i)=>n.style.setProperty(v,c[i]));
 const option=(id,name,c)=>{const b=make('button','theme-option');b.type='button';b.dataset.theme=id;b.setAttribute('role','radio');const dot=make('i','theme-dot');paint(dot,c);b.append(dot,make('span','',name));b.onclick=()=>{now={...now,id};if(id==='custom')['c1','c2','c3'].forEach((k,i)=>now[k]=mine[i]);choose(now);mark()};return b};
 box.replaceChildren(...THEMES.map(([id,name,...c])=>option(id,name,c)),option('custom','Your own',mine));mark();
 const fields=el('themeCustom');fields.replaceChildren(...['Main','Second','Accent'].map((name,i)=>{const l=make('label','theme-pick',name),input=make('input');input.type='color';input.value=mine[i].toLowerCase();l.append(input);
  input.oninput=()=>{mine[i]=input.value;now={id:'custom',c1:mine[0],c2:mine[1],c3:mine[2]};paint(box.lastChild.firstChild,mine);choose(now);mark()};return l}));
}
document.addEventListener('DOMContentLoaded',()=>{const d=el('themeDialog');draw();el('openThemes').onclick=()=>{el('widgetsDialog').close();draw();d.showModal()};
 d.querySelector('.modal-close').onclick=el('themeDone').onclick=()=>d.close();d.addEventListener('click',e=>{if(e.target===d&&e.clientY<d.getBoundingClientRect().top)d.close()})});
})();
