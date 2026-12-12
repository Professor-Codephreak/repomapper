/* repomapper: the board, for a map whose config has "layout": "board".
   Tabs hold groups of categories; each category is an accordion panel; tools are dragged into a kit and put in order there.
   Everything dragging does, a button or a key does too. The panel order, sorting and kit stay in this browser. */
{
const root=document.getElementById('board'),org=document.body.dataset.org,KEY=`repomapper-board-${org}`;
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const {meta,repos}=(window.BANKON_MAPS||{})[org]||{repos:[]};
const pre={dataset:'datasets/',space:'spaces/'},id=r=>(r.t?r.t+'/':'')+r.n,by=new Map(repos.map(r=>[id(r),r]));
const url=r=>meta.base+(pre[r.t]||'')+meta.login+'/'+encodeURIComponent(r.n);
const state=r=>r.o?'original':r.u?(r.a?'upstream archived':'upstream open'):'upstream gone';
const SORT={
  name:['Name, A to Z',()=>0],
  newest:['Newest first',(a,b)=>b.cr.localeCompare(a.cr)],
  oldest:['Oldest first',(a,b)=>a.cr.localeCompare(b.cr)],
  language:['Language',(a,b)=>(a.l||'~').localeCompare(b.l||'~')],
  upstream:['Upstream still open first',(a,b)=>['original','upstream open','upstream archived','upstream gone'].indexOf(state(a))-['original','upstream open','upstream archived','upstream gone'].indexOf(state(b))]};
const st={tab:0,sort:'name',kit:[],order:[],open:[]};
try{Object.assign(st,JSON.parse(localStorage.getItem(KEY)||'{}'))}catch(e){}
const groups=meta?.groups||[];
const known=groups.flatMap(g=>g.categories);
if(!groups[st.tab])st.tab=0;
if(!SORT[st.sort])st.sort='name';
st.kit=[].concat(st.kit||[]).filter(k=>by.has(k));
st.order=[...new Set([].concat(st.order||[]).filter(c=>known.includes(c)).concat(known))];
st.open=[].concat(st.open||[]);
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}};
const say=t=>{root.querySelector('.say').textContent=t};

root.innerHTML=`<div class="b-top"><div role="tablist" aria-label="Groups of tools">${groups.map((g,i)=>`<button role="tab" type="button" id="tab${i}" aria-controls="panel" data-i="${i}">${esc(g.name)} <i>${repos.filter(r=>g.categories.includes(r.c)).length}</i></button>`).join('')}</div>
<label>Sort <select>${Object.entries(SORT).map(([k,[t]])=>`<option value="${k}">${t}</option>`).join('')}</select></label></div>
<div class="b-main"><div id="panel" role="tabpanel"></div>
<aside aria-label="Your kit"><h3>Your kit <i></i></h3><ol></ol><p class="hint"></p><div class="b-act"><button type="button" data-do="copy">Copy list</button><button type="button" data-do="clear">Clear</button></div></aside></div>
<p class="say" role="status"></p>`;
const panel=root.querySelector('#panel'),aside=root.querySelector('aside'),ol=aside.querySelector('ol'),sel=root.querySelector('select');

const tools=c=>repos.filter(r=>r.c===c).sort((a,b)=>SORT[st.sort][1](a,b)||a.n.localeCompare(b.n,undefined,{sensitivity:'base'}));
const tool=r=>{const k=id(r),on=st.kit.includes(k);
  return `<li draggable="true" data-k="${esc(k)}"><div><a href="${esc(url(r))}" draggable="false">${esc(r.n)}</a><span>${esc(r.d)||'No description'}</span><small>${esc([r.l,r.cr.slice(0,4),state(r)].filter(Boolean).join(' · '))}</small></div><button type="button" data-do="${on?'drop':'add'}" aria-label="${on?'Remove':'Add'} ${esc(r.n)} ${on?'from':'to'} your kit">${on?'In kit':'Add'}</button></li>`};
const drawPanel=()=>{
  const g=groups[st.tab];if(!g)return;
  const cats=st.order.filter(c=>g.categories.includes(c));
  panel.setAttribute('aria-labelledby','tab'+st.tab);
  panel.innerHTML=cats.map(c=>`<details data-c="${esc(c)}"${st.open.includes(c)?' open':''}><summary draggable="true">${esc(c)} <i>${repos.filter(r=>r.c===c).length}</i></summary><ul>${tools(c).map(tool).join('')}</ul></details>`).join('');
  root.querySelectorAll('[role=tab]').forEach((t,i)=>{const on=i===st.tab;t.setAttribute('aria-selected',on);t.tabIndex=on?0:-1});
  sel.value=st.sort;
};
const drawKit=()=>{
  aside.querySelector('h3 i').textContent=st.kit.length||'';
  ol.innerHTML=st.kit.map((k,i)=>{const r=by.get(k);return `<li draggable="true" data-k="${esc(k)}"><a href="${esc(url(r))}" draggable="false">${esc(r.n)}</a><span class="b-mv"><button type="button" data-do="up"${i?'':' disabled'} aria-label="Move ${esc(r.n)} up">↑</button><button type="button" data-do="down"${i<st.kit.length-1?'':' disabled'} aria-label="Move ${esc(r.n)} down">↓</button><button type="button" data-do="drop" aria-label="Remove ${esc(r.n)} from your kit">×</button></span></li>`}).join('');
  aside.querySelector('.hint').textContent=st.kit.length?'Drag to put them in order.':'Drag tools here, or press Add, to put together your own set.';
  aside.querySelector('.b-act').hidden=!st.kit.length;
};
const mark=k=>{const li=[...panel.querySelectorAll('li')].find(l=>l.dataset.k===k);if(!li)return;
  const had=li.contains(document.activeElement);li.outerHTML=tool(by.get(k));
  if(had)[...panel.querySelectorAll('li')].find(l=>l.dataset.k===k).querySelector('button').focus()};
const put=(k,at=st.kit.length)=>{if(!by.has(k))return;const was=st.kit.indexOf(k);
  if(was>=0){st.kit.splice(was,1);if(was<at)at--}
  st.kit.splice(at,0,k);save();drawKit();mark(k);say(`${by.get(k).n} is number ${at+1} in your kit.`)};
const out=k=>{st.kit=st.kit.filter(x=>x!==k);save();drawKit();mark(k);say(`${by.get(k).n} removed from your kit.`)};
const movePanel=(c,before)=>{if(c===before)return;st.order=st.order.filter(x=>x!==c);
  st.order.splice(before?st.order.indexOf(before):st.order.length,0,c);save();drawPanel()};
const tab=i=>{st.tab=(i+groups.length)%groups.length;save();drawPanel()};

root.addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b)return;
  if(b.getAttribute('role')==='tab')return tab(+b.dataset.i);
  const k=b.closest('li')?.dataset.k,i=st.kit.indexOf(k),act=b.dataset.do;
  if(act==='add')put(k);
  if(act==='drop')out(k);
  if(act==='up'||act==='down'){put(k,act==='up'?i-1:i+2);const li=[...ol.children].find(l=>l.dataset.k===k);(li.querySelector(`[data-do=${act}]:not(:disabled)`)||li.querySelector('button:not(:disabled)')).focus()}
  if(act==='clear'){const old=st.kit;st.kit=[];save();drawKit();old.forEach(mark);say('Your kit is empty.')}
  if(act==='copy'){const text=st.kit.map(k=>{const r=by.get(k);return `${r.n}: ${url(r)}`}).join('\n');
    Promise.resolve().then(()=>navigator.clipboard.writeText(text)).then(()=>say('List copied.'),()=>say('This browser did not allow copying.'))}
});
root.addEventListener('keydown',e=>{
  if(e.target.getAttribute('role')==='tab'){
    const to={ArrowRight:st.tab+1,ArrowLeft:st.tab-1,Home:0,End:groups.length-1}[e.key];
    if(to!==undefined){e.preventDefault();tab(to);root.querySelector('#tab'+st.tab).focus()}}
  if(e.target.tagName==='SUMMARY'&&e.altKey&&(e.key==='ArrowUp'||e.key==='ArrowDown')){
    e.preventDefault();const all=[...panel.children],d=e.target.parentElement,i=all.indexOf(d),c=d.dataset.c;
    const j=e.key==='ArrowUp'?i-1:i+2;if(j<0||j>all.length)return;
    movePanel(c,all[j]?.dataset.c);[...panel.children].find(x=>x.dataset.c===c).querySelector('summary').focus()}
});
sel.addEventListener('change',()=>{st.sort=sel.value;save();drawPanel()});
panel.addEventListener('toggle',e=>{const c=e.target.dataset?.c;if(!c||!e.target.isConnected)return;
  st.open=st.open.filter(x=>x!==c);if(e.target.open)st.open.push(c);save()},true);

/* dragging: a tool goes to the kit; a panel goes before another panel */
let drag=null;
const clear=()=>root.querySelectorAll('.over,.lift').forEach(x=>x.classList.remove('over','lift'));
root.addEventListener('dragstart',e=>{
  const li=e.target.closest('li'),sum=e.target.closest('summary');if(!li&&!sum)return;
  drag=li?{k:li.dataset.k,kit:ol.contains(li)}:{c:sum.parentElement.dataset.c};
  (li||sum.parentElement).classList.add('lift');
  e.dataTransfer.effectAllowed='move';
  if(li)e.dataTransfer.setData('text/uri-list',url(by.get(drag.k)));
  e.dataTransfer.setData('text/plain',li?url(by.get(drag.k)):drag.c);
});
const spot=e=>!drag?null:drag.c?e.target.closest('details'):e.target.closest('aside');
root.addEventListener('dragover',e=>{const s=spot(e);root.querySelectorAll('.over').forEach(x=>x.classList.remove('over'));if(!s)return;
  e.preventDefault();e.dataTransfer.dropEffect='move';(drag.k&&e.target.closest('ol li')||s).classList.add('over')});
root.addEventListener('drop',e=>{const s=spot(e);if(!s)return;e.preventDefault();
  if(drag.c)movePanel(drag.c,s.dataset.c);
  else{const li=e.target.closest('ol li');put(drag.k,li?[...ol.children].indexOf(li):st.kit.length)}
  drag=null;clear()});
root.addEventListener('dragend',()=>{drag=null;clear()});

drawPanel();drawKit();
}
