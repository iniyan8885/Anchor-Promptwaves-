const $=id=>document.getElementById(id);
const h=(tag,attrs={},...kids)=>{const e=document.createElement(tag);for(const[k,v]of Object.entries(attrs||{}))k==='class'?e.className=v:k.startsWith('on')?e[k]=v:e.setAttribute(k,v);for(const k of kids.flat())if(k!=null&&k!==false)e.append(k);return e};
const pct=(v,d=0)=>v==null?'—':(100*v).toFixed(d)+'%';
const inr=v=>'₹'+Math.round(v).toLocaleString('en-IN');
const LIMITS={capital:100000,company:0.1,sector:0.25,cash:0.2,drawdown:0.1};
const STAGES=['Evidence gate','Opening','Cross-exam','Rebuttal','Judge','Red Team','Forecast','Portfolio'];
const COLORS=['#1d6b66','#a97a2c','#5d7fa3','#8a5a83','#6f8f3a','#b2462f'];
function brand(active){document.body.prepend(h('header',{},
 h('div',{class:'brand'},anchorIcon(),'ANCHOR'),h('span',{id:'mode'}),
 h('nav',{},h('a',{href:'/research',class:active==='r'?'on':''},'Research'),h('a',{href:'/judge',class:active==='j'?'on':''},'Judge workspace'))));
 fetch('/profile').then(r=>r.json()).then(d=>$('mode').textContent=d.synthetic?'Synthetic rehearsal · locally signed':d.mode==='demo'?'Fictional demo data':d.mode+' mode').catch(()=>{})}
function anchorIcon(){const s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.setAttribute('viewBox','0 0 24 24');s.innerHTML='<g fill="none" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="5" r="2"/><path d="M12 7v14M7 11h10M4 14c0 4 4 7 8 7s8-3 8-7"/></g>';return s}
function stepper(){const ol=h('ol',{class:'steps'},STAGES.map(s=>h('li',{},s)));let i=0,t;
 return{el:ol,start(){i=0;ol.hidden=false;[...ol.children].forEach(li=>li.className='');t=setInterval(()=>{if(i<STAGES.length-1){ol.children[i].className='done';ol.children[++i].className='go'}},260);ol.children[0].className='go'},
 finish(ok){clearInterval(t);[...ol.children].forEach(li=>li.className=ok?'done':'')}}}
async function runDesk(body){const r=await fetch('/run',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({item:'',scenario:'none',limits:LIMITS,...body})});
 if(!r.ok){let m=await r.text();try{m=JSON.parse(m).detail||m}catch{}throw Error(r.status===429?'Rate limit reached — wait a minute and retry.':m)}return r.json()}
function gauge(p,abstain){const ns='http://www.w3.org/2000/svg',s=document.createElementNS(ns,'svg');s.setAttribute('viewBox','0 0 120 120');s.setAttribute('class','gauge');
 const C=2*Math.PI*50,col=abstain?'var(--warn)':p>=.5?'var(--ok)':'var(--no)';
 s.innerHTML=`<circle cx="60" cy="60" r="50" fill="none" stroke="var(--line)" stroke-width="10"/><circle cx="60" cy="60" r="50" fill="none" stroke="${col}" stroke-width="10" stroke-linecap="round" transform="rotate(-90 60 60)" stroke-dasharray="${abstain?'4 8':(C*(p||0))+' '+C}"/><text x="60" y="68" text-anchor="middle">${abstain?'—':Math.round(100*p)+'%'}</text>`;
 s.setAttribute('role','img');s.setAttribute('aria-label',abstain?'Abstained':Math.round(100*p)+' percent');return s}
function spark(vals){if(!vals||vals.length<2)return h('span');const ns='http://www.w3.org/2000/svg',s=document.createElementNS(ns,'svg'),W=400,H=70,mn=Math.min(...vals),sp=Math.max(...vals)-mn||1;
 s.setAttribute('viewBox',`0 0 ${W} ${H}`);s.style.width='100%';s.style.height='70px';const pts=vals.map((v,i)=>`${(i*W/(vals.length-1)).toFixed(1)},${(H-4-(v-mn)*(H-8)/sp).toFixed(1)}`).join(' ');
 s.innerHTML=`<polyline points="${pts}" fill="none" stroke="var(--sea)" stroke-width="2"/>`;return s}
function allocation(weights,cash){const rows=Object.entries(weights||{}).filter(([,w])=>w>0.0005);rows.push(['Cash',cash??(1-rows.reduce((s,[,w])=>s+w,0))]);
 return h('div',{},h('div',{class:'alloc'},rows.map(([c,w],i)=>h('span',{title:c+' '+pct(w,1),style:`width:${100*w}%;background:${c==='Cash'?'var(--line)':COLORS[i%COLORS.length]}`}))),
 h('table',{},rows.map(([c,w],i)=>h('tr',{},h('td',{},h('span',{style:`display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:8px;background:${c==='Cash'?'var(--line)':COLORS[i%COLORS.length]}`}),c),h('td',{},pct(w,1)),h('td',{},inr(LIMITS.capital*w))))))}
function loadCompanies(sel,chips){return fetch('/companies').then(r=>r.json()).then(xs=>{xs.forEach(x=>sel.add(new Option(x,x)));return xs})}
