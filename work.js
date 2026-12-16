'use strict';
let dash=null,refreshId=0;
function fileCards(t){
 const cards=t.files||[];
 return cards.map(f=>`<div class="resultfile"><button class="fileopen" data-asset="${esc(f.id)}">${ico('file',18)}<span>${esc(f.title||f.path)}<small>${esc(f.path)} · ${shortSize(f.size)}</small></span>${ico('right',17)}</button><div class="mini" data-mini="${esc(f.id)}"></div></div>`).join('')
}
function findFile(id){
 return [...turns,...(current?[current.t]:[])].flatMap(t=>t.files||[]).find(f=>f.id===id)
}
function fileBlob(f){
 return f.id?call('attachment',{chat,id:f.id},true):call('download',{path:f.path},true)
}
function kind(path){
 const ext=path.toLowerCase().split('.').at(-1);
 return {png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',webp:'image/webp',gif:'image/gif',mp4:'video/mp4',webm:'video/webm',mp3:'audio/mpeg',wav:'audio/wav'}[ext]||''
}
const urls=new Map();
function sweep(){
 for(const [n,url] of urls)if(!n.isConnected){URL.revokeObjectURL(url);urls.delete(n)}
}
new MutationObserver(sweep).observe(document.body,{childList:true,subtree:true});
async function svgMini(f,node){
 const blob=await fileBlob(f);
 if(blob.size>262144||!node.isConnected)return;
 const text=await blob.text();
 if(/<!|<\?(?!xml\s)|&/i.test(text))return;
 const root=new DOMParser().parseFromString(text,'image/svg+xml').documentElement;
 if(root.localName!=='svg'||root.namespaceURI!=='http://www.w3.org/2000/svg')return;
 const children=root.querySelectorAll('*');
 if(children.length>500)return;
 for(const el of [root,...children]){
   if(el.namespaceURI!==root.namespaceURI||!/^(svg|g|path|rect|ellipse|circle|polygon|polyline|line|title|desc)$/.test(el.tagName))return;
   for(const a of el.attributes){
     if(a.name==='xmlns'&&a.value===root.namespaceURI)continue;
     if(!/^(width|height|x|y|x1|y1|x2|y2|rx|ry|r|cx|cy|viewBox|d|points|fill|stroke|stroke-width|opacity|fill-opacity|stroke-opacity|transform|version|id)$/.test(a.name))return;
     if(!/^[\w\s.,#%()+-]+$/.test(a.value)||/url/i.test(a.value))return
   }
 }
 if(!node.isConnected)return;
 const img=document.createElement('img');
 const url=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(root)],{type:'image/svg+xml'}));
 img.alt=f.title||f.path;img.onclick=()=>showFile(f);
 img.onerror=()=>{img.remove();sweep()};
 node.replaceChildren(img);urls.set(img,url);img.src=url
}
async function mediaNode(f,node){
 if(/\.svg$/i.test(f.path))return svgMini(f,node);
 const mime=kind(f.path);if(!mime)return;
 const blob=await fileBlob(f);if(!node.isConnected)return;
 const elem=document.createElement(mime.startsWith('image')?'img':mime.split('/')[0]);
 const url=URL.createObjectURL(blob.slice(0,blob.size,mime));
 elem.src=url;elem.controls=true;elem.preload='metadata';elem.playsInline=true;
 elem.alt=f.title||f.path;
 if(elem.tagName==='IMG')elem.onclick=()=>showFile(f);
 node.replaceChildren(elem);urls.set(elem,url)
}
function hydrate(root){
 root.querySelectorAll('[data-asset]').forEach(b=>b.onclick=()=>{const f=findFile(b.dataset.asset);if(f)showFile(f)});
 root.querySelectorAll('[data-mini]').forEach(n=>{
   const f=findFile(n.dataset.mini);
   if(f&&(kind(f.path)||(/\.svg$/i.test(f.path)&&f.size<=262144))&&f.size<12000000){
    const obs=new IntersectionObserver(rows=>{if(!n.isConnected||rows.some(r=>r.isIntersecting)){obs.disconnect();if(n.isConnected)mediaNode(f,n).catch(err)}},{rootMargin:'180px'});
    obs.observe(n)
   }
 })
}
async function showFile(f){
 const name=f.path.toLowerCase(),model=/\.(glb|obj)$/.test(name);
 openPanel(f.path,`<div id="media" class="mini"></div>${section2(btn('exportAsset','Baixar','primary','download')+btn('returnFiles','Arquivos'))}${!f.id?btn('rawAsset','Detalhes e editor'):''}<p class="hint">${esc(f.title||'')} ${f.hash?' · SHA-256 '+esc(f.hash):''}</p>`,'media');
 const n=$('media');
 $('returnFiles').onclick=files;$('exportAsset').onclick=async()=>saveFile(f.path,await fileBlob(f));
 if(!f.id)$('rawAsset').onclick=()=>editor(f.path);
 if(kind(name))return mediaNode(f,n);
 if(model){
  n.innerHTML='<canvas width="800" height="450" id="viewport"></canvas><input type="range" min=".5" max="2.5" step=".05" value="1" id="zoom" aria-label="Zoom"><p>Arraste para girar</p>';
  const parts=await call('inspect3d',{path:f.path,chat,id:f.id});
  if(n.isConnected)preview($('viewport'),parts);
  return
 }
 if(/\.(html?|svg|txt|lua|luau|py|md|json|js|css|csv)$/.test(name)){
   const raw=await fileBlob(f);const txt=await raw.slice(0,512000).text();
   if(!n.isConnected)return;
   if(/\.(html?|svg)$/.test(name)){
     const frame=document.createElement('iframe');frame.sandbox='';frame.referrerPolicy='no-referrer';
     const parsed=new DOMParser().parseFromString('<template>'+txt.replace(/<\/?template[^>]*>/ig,'')+'</template>','text/html');
     const fragment=parsed.querySelector('template').content;
     fragment.querySelectorAll('meta,link,script,form,base,iframe,object,embed,animate,set,foreignObject,style').forEach(el=>el.remove());
     for(const el of fragment.querySelectorAll('*'))for(const a of [...el.attributes]){
        if(!/^(class|title|style|alt|viewBox|width|height|d|stroke|stroke-width|transform|x|y|x1|y1|x2|y2|cx|cy|r|rx|ry|points|fill)$/i.test(a.name))el.removeAttribute(a.name)
     }
     frame.srcdoc='<meta http-equiv="Content-Security-Policy" content="default-src \'none\';style-src \'unsafe-inline\';base-uri \'none\';form-action \'none\'"><style>body{font-family:system-ui;background:white}</style>'+parsed.querySelector('template').innerHTML;
     n.append(frame)
   }
   const pre=document.createElement('pre');pre.textContent=txt;n.append(pre)
 }
}
async function focusTask(j){
 if(j.project!==S.project)sync(await call('switch',{name:j.project,create:false}));
 await choose(j.chat)
}
function drawJobs(n,entries,done){
 n.innerHTML=entries.map((a,i)=>`<section class="task ${a.state==='aprovação'?'ask':''}"><button class="jobopen" data-idx="${i}"><span class="jobmeta">${esc(a.project)} · ${esc(a.role)} · ${esc(a.provider)}</span><b>${esc(a.label)}</b><span class="jobstate">${esc(a.state)} · etapa ${a.step}${a.files?' · '+a.files+' anexos':''}</span>${a.error?'<span class="error">'+esc(a.error)+'</span>':''}</button>${!done?section2(btn('ps'+i,a.state==='pausa'?'Retomar':'Pausar')+btn('end'+i,'Parar','danger')):['interrompida','cancelada','falhou'].includes(a.state)?btn('again'+i,'Retomar com revisão'):''}</section>`).join('')||'<p class="hint">Nenhuma tarefa aqui.</p>';
 n.querySelectorAll('.jobopen').forEach(b=>b.onclick=()=>focusTask(entries[+b.dataset.idx]));
 entries.forEach((a,i)=>{
   if(!done){
    $('ps'+i).onclick=async()=>{await jobControl(a,'pause',{paused:a.state!=='pausa'});refreshBoard()};
    $('end'+i).onclick=async()=>{if(confirm('Interromper a tarefa e seus agentes?')){await jobControl(a,'stop',{});refreshBoard()}}
   }else if($('again'+i))$('again'+i).onclick=async()=>{
     if(confirm('Retomar com o perfil atual em modo supervisionado? A orientação parcial será reenviada.')){const r=await call('resume',{id:a.id});await choose(r.chat)}
   }
 })
}
async function jobControl(a,op,x){
 if(a.project!==S.project){await focusTask(a);if(current?.id!==a.id)return toast('Tarefa já encerrada.')}
 return call(op,{id:a.id,...x})
}
async function refreshBoard(){
 const seq=++refreshId,project=S.project;
 let a;
 try{a=await call('dashboard')}
 catch(e){if(seq!==refreshId||project!==S.project)return;throw e}
 if(seq!==refreshId||project!==S.project)return;
 if(dash){
   for(const j of a.active)if(j.state==='aprovação'&&!dash.active.some(o=>o.id===j.id&&o.state===j.state)&&j.chat!==chat)toast('Uma tarefa aguarda aprovação.');
   if(a.history[0]&&a.history[0].project===S.project&&dash.active.some(o=>o.id===a.history[0].id))toast(a.history[0].role+' · '+a.history[0].state)
 }
 dash=a;
 const waiting=a.active.filter(t=>t.state==='aprovação').length;
 $('counter').textContent=a.active.length;$('board').classList.toggle('hot',waiting>0);
 $('tabs').innerHTML=a.active.map((t,i)=>`<button class="tab ${chat===t.chat?'selected':''} ${t.state==='aprovação'?'hot':''}"><i></i>${esc(t.parent?t.role:t.label.slice(0,18))}</button>`).join('');
 [...$('tabs').children].forEach((e,i)=>e.onclick=()=>focusTask(a.active[i]));
 if(view==='board'&&$('jobs')){
    $('jobsCount').textContent=a.active.length+' em execução';
    drawJobs($('jobs'),a.active,false);
    drawJobs($('past'),a.history,true)
 }
}
async function board(){
 openPanel('Central de tarefas',`${section2(btn('openFresh','Nova conversa','primary','plus')+btn('openTeam','Equipe','secondary','spark'))}<h3 id="jobsCount">Em execução</h3><div id="jobs"></div><h3>Recentes · ${esc(S.project)}</h3><div id="past"></div>`,'board');
 $('openFresh').onclick=newChat;$('openTeam').onclick=teamPanel;await refreshBoard()
}
async function teamPanel(){
 const data=await call('dashboard'),a=data.settings;
 const ready=Object.fromEntries(Object.entries(S.profiles).filter(([k,p])=>p.ready).map(([k,p])=>[k,k+' · '+friendly(p.model)]));
 openPanel('Equipe e notificações',`<p class="hint">${data.lowMemory?'Pouca memória disponível. Concorrência reduzida automaticamente. ':''}No modo Equipe, o coordenador pode delegar até quatro tarefas por grupo. Os perfis escolhidos recebem as instruções e os dados lidos no projeto.</p>
 ${field2('parallel','Consultas simultâneas · 1 a 6',a.parallel,'number')}
 ${tick2('economy','Economia · uma consulta por vez',a.eco)}
 ${tick2('notify','Notificações do Android',a.notify)}
 <p class="hint">Requer Termux:API, permissão de notificação e <code>lume install avisos</code>. O conteúdo das conversas fica oculto.</p>
 <h3>Modelo por função</h3>${S.roles.map((r,i)=>`<label class="field">${esc(r)}<select id="role${i}">${opt2({'':'Usar o perfil do coordenador',...ready},a.team[r]||'')}</select></label>`).join('')}
 ${section2(btn('saveTeam','Salvar','primary')+btn('teamChat','Usar equipe'))}`,'team');
 $('teamChat').onclick=()=>{$('mode').value='dev';modeSize();sheet.close()};
 $('saveTeam').onclick=async()=>{
    const team={};S.roles.forEach((r,i)=>{if($('role'+i).value)team[r]=$('role'+i).value});
    await call('options',{team,parallel:+$('parallel').value,eco:$('economy').checked,notify:$('notify').checked});
    sheet.close();toast('Equipe configurada.')
 }
}
async function skillsPanel(){
 const d=await call('skills');
 openPanel('Habilidades do projeto',`<p class="hint">Guarde procedimentos reutilizáveis. Os nomes ficam visíveis ao agente, que pode ler os textos durante uma tarefa.</p>
 <select id="savedSkills">${opt2({'':'Novo guia',...Object.fromEntries(Object.keys(d).map(k=>[k,k]))},'')}</select>
 ${field2('skillName','Nome')}<label class="field">Guia<textarea maxlength="5000" id="skillText"></textarea></label>
 ${section2(btn('keepGuide','Salvar','primary')+btn('dropGuide','Excluir','danger'))}`);
 $('savedSkills').onchange=e=>{$('skillName').value=e.target.value;$('skillText').value=d[e.target.value]||''};
 const save=async del=>{await call('skill',{name:$('skillName').value,text:$('skillText').value,delete:del});skillsPanel()};
 $('keepGuide').onclick=()=>save(false);$('dropGuide').onclick=()=>{if(confirm('Apagar guia?'))save(true)}
}
function gamePanel(){
 openPanel('Pomar das Ilhas',`<div class="orchard"><div class="land">${ico('roblox',32)}</div><b>Cinco biomas · 45 árvores</b><small>Colheita, safra dupla, entregas e coleção de ovos</small></div>
 ${field2('gameName','Título','Pomar das Ilhas')}${field2('gameOut','Arquivo de lugar','Pomar.rbxlx')}${field2('gameSeed','Semente',42,'number')}\n
 ${tick2('gameSave','Ativar DataStore no jogo',false)}
 <p class="hint">Cria um mapa local e um ZIP com os scripts e o projeto Rojo. Abra o mapa no Studio e inicie o servidor para ver as ilhas. Teste em um lugar privado antes de publicar.</p>
 ${section2(btn('generateGame','Criar jogo','primary')+btn('gameCancel','Voltar'))}<div id="gameDone"></div>`,'game');
 $('gameCancel').onclick=robloxPanel;
 $('generateGame').onclick=async e=>{
  const b=e.currentTarget;b.disabled=true;
  try{
    const result=await call('makegame',{title:$('gameName').value,path:$('gameOut').value,seed:+$('gameSeed').value,save:$('gameSave').checked});
    if(!b.isConnected)return;
    const xml=!result.relatorio.sem_xml;
    $('gameDone').innerHTML=`<p>Gerado localmente · ${result.relatorio.scripts} scripts. Falta testar no Studio.</p>${xml?'':'<p class="hint">Exportado sem releitura XML. Para inspecionar o mapa, execute lume repair no Termux.</p>'}${section2((xml?btn('openPlace','Ver mapa'):'')+btn('getPlace','RBXLX')+btn('getRojo','ZIP'))}`;
    if(xml)$('openPlace').onclick=()=>mapPanel(result.mapa);
    $('getPlace').onclick=()=>download(result.mapa);$('getRojo').onclick=()=>download(result.pacote)
  }finally{b.disabled=false}
 }
}
$('board').onclick=board;$('team').onclick=teamPanel;

