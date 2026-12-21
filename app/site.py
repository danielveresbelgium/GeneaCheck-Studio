from .report import *
import json


def site(pub):
    T = pub.t
    data = {
        "title": pub.title,
        "author": pub.author,
        "people": [[i, v] for i, v in pub.people.items()],
        "families": [[i, v] for i, v in pub.families.items()],
        "docs": pub.docs,
        "sources": list(pub.sources.values()),
        "text": [
            T(s)
            for s in [
                "Home|Start",
                "People|Personen",
                "Families|Gezinnen",
                "Sources|Bronnen",
                "Documents|Documenten",
                "Search the index|Zoek in de index",
                "Parents|Ouders",
                "Partners",
                "Children|Kinderen",
                "Life events|Levensgebeurtenissen",
                "Family tree|Stamboom",
                "Research notes|Onderzoeksnotities",
                "Browse people|Bekijk personen",
                "Recorded information. Check original sources before drawing conclusions.|Geregistreerde gegevens. Controleer de oorspronkelijke bronnen voordat u conclusies trekt.",
                "Family archive|Familiearchief",
                "Family members|Gezinsleden",
                "No entries|Geen gegevens",
                "Additional names|Andere namen",
            ]
        ],
    }
    payload = (
        json.dumps(data, ensure_ascii=True, separators=(",", ":"))
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )
    return (
        """<!doctype html><html lang="LANG"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:"><title>GeneaCheck Studio</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#163445;background:#f2f6f5;font:16px/1.5 "Segoe UI",sans-serif}header,nav,main{max-width:1130px;margin:auto;padding:20px 30px}header{display:flex;align-items:center;justify-content:space-between;font-size:21px;font-weight:700}em{color:#087767;font-style:normal}nav{display:flex;gap:8px;flex-wrap:wrap;padding-top:0}button,input{font:inherit;border:1px solid #d5e0df;background:white;padding:10px 18px;border-radius:8px;color:inherit}button{cursor:pointer;text-align:left}nav button{background:transparent;border-color:transparent;font-weight:600}button:hover,button.active{background:#087767;color:white}h1,h2,p{margin:0 0 16px;overflow-wrap:anywhere}h1{font:clamp(34px,5vw,55px)/1.15 Georgia,serif}h2{font-size:20px}section{border-radius:16px;padding:26px;margin:0 0 18px;background:white;border:1px solid #d7e5e3}.hero{background:#123447;color:white;padding:38px;border:0}.hero button{color:#123447}.hero button:hover{color:white}.hero small{color:#9fe2cb;letter-spacing:2px;text-transform:uppercase;display:block;margin-bottom:12px}small{display:block;color:#567380;font-size:14px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:12px}.grid button{font-weight:600;padding:18px;overflow-wrap:anywhere}.grid button:hover small{color:white}input{width:100%;margin-bottom:18px}article{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:12px;text-align:center}article strong{background:#087767;color:white;border-radius:10px;padding:15px 28px}hr{width:1px;height:24px;border:0;background:#91adac;margin:0 auto}p{white-space:pre-wrap}img{max-width:100%;max-height:600px;object-fit:contain}header small{font-weight:400}.pair{display:grid;grid-template-columns:1fr 1fr;gap:18px}@media(max-width:670px){.pair{display:block}main,nav,header{padding:12px}button{padding:8px}section,.hero{padding:20px}header small{display:none}}
</style><header><span>GeneaCheck <em>Studio</em></span><small></small></header><nav></nav><main></main>
<script id="data" type="application/json">PAYLOAD</script><script>
const d=JSON.parse(document.getElementById('data').textContent),t=d.text,main=document.querySelector('main'),nav=document.querySelector('nav'),P=new Map(d.people),F=new Map(d.families);
document.title=d.title;document.querySelector('header small').textContent=d.author;
function el(tag,box,text,css){const a=document.createElement(tag);if(css)a.className=css;if(text!=null)a.textContent=text;box.append(a);return a}
function action(box,text,url){let b=el('button',box,text);b.onclick=()=>location.hash=url;return b}
function card(box,i,f=false){const item=(f?F:P).get(i);if(!item)return;let b=action(box,item.name,(f?'f':'p')+i);el('small',b,f?item.marriage:[item.birth,item.death].filter(Boolean).join(' — '))}
function panel(title,box=main){let s=el('section',box);el('h2',s,title);return s}
function image(box,b64,cap){if(b64){let im=el('img',box);im.alt=cap;im.src='data:image/jpeg;base64,'+b64;el('small',box,cap)}}
function list(title,lines,box=main){if(!lines.length)return;let p=panel(title,box);lines.forEach(s=>el('p',p,s))}
function index(f){let a=f?d.families:d.people;el('h1',main,t[f?2:1]);let input=el('input',main);input.placeholder=t[5];let box=el('div',main,null,'grid');function refresh(){box.replaceChildren();let filtered=a.filter(([i,v])=>(v.name+' '+v.aliases).toLocaleLowerCase().includes(input.value.toLocaleLowerCase()));if(!filtered.length)el('p',box,t[16]);for(const [i] of filtered)card(box,i,f)}input.oninput=refresh;refresh()}
function view(i,f){let v=(f?F:P).get(i);if(!v)return;let h=el('section',main,null,'hero');el('small',h,t[f?2:1]);el('h1',h,v.name);el('p',h,[v.birth,v.death,v.marriage].filter(Boolean).join(' — '));let branch=panel(t[10]);function relatives(ids,k){if(!ids.length)return;el('small',branch,t[k]);let b=el('article',branch);for(const j of new Set(ids))card(b,j)}
if(!f&&v.parents.length){relatives(v.parents,6);el('hr',branch)}let center=el('article',branch);if(!f)el('strong',center,v.name);for(const j of new Set(v.partners))card(center,j);if(v.children.length){el('hr',branch);relatives(v.children,8)}
let pair=el('div',main,null,'pair');list(t[9],v.events.map(x=>x.join('   ')),pair);list(t[3],v.sources,pair);
if(v.aliases)list(t[17],[v.aliases]);if(v.families.length){let fam=panel(t[2]);for(const j of v.families)card(fam,j,true)}
list(t[11],v.notes);v.images.forEach(([cap,b])=>image(panel(cap),b,cap))}
function render(){main.replaceChildren();let route=location.hash.slice(1)||'home';let routes=['home','people','families','sources','documents'];nav.replaceChildren();routes.forEach((s,j)=>{if((j===3&&!d.sources.length)||(j===4&&!d.docs.length))return;let b=action(nav,t[j],s);if(s===route||(j===1&&/^p\\d+$/.test(route))||(j===2&&/^f\\d+$/.test(route)))b.className='active'});
if(route==='people'||route==='families')index(route==='families');
else if(route==='sources'){el('h1',main,t[3]);for(let [n,...rest] of d.sources)el('p',panel(n),rest.filter(Boolean).join('\\n'))}
else if(route==='documents'){el('h1',main,t[4]);for(let [n,ty,dt,desc,tr,b] of d.docs){let p=panel(n);el('p',p,[ty,dt,desc].filter(Boolean).join(' — '));image(p,b,n);el('p',p,tr)}}
else if(/^[pf]\\d+$/.test(route))view(Number(route.slice(1)),route[0]==='f');
else{let h=el('section',main,null,'hero');el('small',h,t[14]);el('h1',h,d.title);el('p',h,t[13]);action(h,t[12],'people');let grid=el('div',main,null,'grid');[d.people,d.families,d.sources].forEach((a,i)=>{if(a.length)action(grid,a.length+'  '+t[i+1],routes[i+1])});let s=panel(t[1]);let b=el('div',s,null,'grid');d.people.slice(0,6).forEach(([i])=>card(b,i))}scrollTo(0,0)}
addEventListener('hashchange',render);render()
</script></html>""".replace("LANG", "nl" if pub.o.nl else "en").replace(
            "PAYLOAD", payload
        )
    ).encode()
