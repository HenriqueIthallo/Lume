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
     if(confirm(a.role==='Blender'?'Retomar no Blender com o perfil atual e salvar a cena por etapas?':'Retomar com o perfil atual em modo supervisionado? A orientação parcial será reenviada.')){const r=await call('resume',{id:a.id});await choose(r.chat)}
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
 <label class="field">Usar um modelo<select id="library4">${opt2({'':'Escolher entre 10 guias',...Object.fromEntries(Object.keys(guides4).map(k=>[k,k]))},'')}</select></label>
 <select id="savedSkills">${opt2({'':'Novo guia',...Object.fromEntries(Object.keys(d).map(k=>[k,k]))},'')}</select>
 ${field2('skillName','Nome')}<label class="field">Guia<textarea maxlength="5000" id="skillText"></textarea></label>
 ${section2(btn('keepGuide','Salvar','primary')+btn('dropGuide','Excluir','danger'))}`);
 $('library4').onchange=e=>{const k=e.target.value;if(k){$('skillName').value=k;$('skillText').value=guides4[k]}};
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


let pieceCache=new Map(),displayRev=null,studying=false;
let studioOn=false,revision=null,model3={objects:[]},watch3,studioSeq=0;
function studioClose(){
 displayRev=null;pieceCache.clear();studying=false;studioOn=false;studioSeq++;clearTimeout(watch3);revision=null;model3={objects:[]};
 $('atelier').hidden=true;$('atelier').classList.remove('wide');$('studioToggle').setAttribute('aria-pressed','false');
 document.body.classList.remove('inStudio');
 $('atelierCanvas').release?.();$('atelierCanvas').release=null;
 $('prompt').placeholder=busy?'Oriente o agente enquanto trabalha…':'Peça algo ao Lume…'
}
async function studioOpen(){
 if(['oc','restricted'].includes($('mode').value))return toast('Selecione o modo Agente para abrir o estúdio.');
 if(studioOn)return;
 studioOn=true;document.body.classList.add('inStudio');
 $('atelier').hidden=false;$('studioToggle').setAttribute('aria-pressed','true');
 $('prompt').placeholder=active().quality==='ultra'?'Ultra profundo · descreva o que refinar…':'Descreva o modelo ou peça uma mudança…';
 $('studioInfo').textContent='Abrindo Estudio.json…';
 await pullScene()
}
function paintStudio(result){
 const c=$('atelierCanvas');
 if(result.order){
    const pieces=new Map(result.order.map(k=>[k,result.delta[k]||pieceCache.get(k)]));
    if([...pieces.values()].some(m=>!m)){pieceCache.clear();displayRev=null;return}
    preview(c,[...pieces.values()],$('studioZoom'));pieceCache=pieces;displayRev=result.display;
 }else if(result.parts){
    preview(c,result.parts,$('studioZoom'));pieceCache.clear();displayRev=null
 }
 if(result.scene){model3=result.scene;revision=result.hash}
 studying=!!result.draft;
 $('studioInfo').textContent=studying?'Ao vivo · prévia de '+pieceCache.size+' peças':(result.desktop||((c.dataset.engine||'Prévia')+(result.engine?' · Blender disponível':' · sem Blender')))+' · '+(model3.objects.length?model3.objects.length+' objetos':'Adicione uma forma ou peça um modelo')
}
async function pullScene(){
 const seq=++studioSeq;
 clearTimeout(watch3);
 try{
   if(!document.hidden||!revision){
    const r=await call('atelier',{live:true,known:revision,display:displayRev,pieces:[...pieceCache.keys()]});
    if(seq===studioSeq)paintStudio(r)
   }
 }catch(e){if(seq===studioSeq)$('studioInfo').textContent=e.message}
 finally{if(seq===studioSeq&&studioOn)watch3=setTimeout(pullScene,busy?320:S.desktop?600:1800)}
}
$('studioToggle').onclick=()=>studioOn?studioClose():studioOpen();
$('more3').onclick=()=>$('atelier').classList.toggle('wide');
async function timeline(){
 const hash=revision,rows=await call('atelier',{timeline:true});
 if(!rows.length)return toast('As próximas alterações salvas aparecerão aqui.');
 openPanel('Histórico 3D',`<canvas id="timeView" width="800" height="450" style="width:100%;background:#262936;touch-action:none;border-radius:12px"></canvas>
 <p id="timeInfo"></p><input style="width:100%" aria-label="Versão" type="range" id="timePick" min="0" max="${rows.length-1}" value="${rows.length-1}">
 <div class="row">${btn('timePrev','Anterior')}${btn('timeNext','Próxima')}${btn('timeRestore','Restaurar','primary')}</div>`);
 const slider=$('timePick'),canvas=$('timeView'),restore=$('timeRestore');
 let seq=0,chosen=null;rows.reverse();
 const show=async()=>{
    const id=++seq,row=rows[+slider.value];restore.disabled=true;
    const result=await call('atelier',{replay:row.id});
    if(id!==seq||!canvas.isConnected)return;
    preview(canvas,result.parts,null);chosen=row;
    $('timeInfo').textContent=(+slider.value+1)+' / '+rows.length+' · '+new Date(row.stamp*1000).toLocaleString('pt-BR')+' · '+result.parts.length+' peças';
    restore.disabled=false
 };
 slider.oninput=show;
 $('timePrev').onclick=()=>{slider.stepDown();show()};
 $('timeNext').onclick=()=>{slider.stepUp();show()};
 sheet.addEventListener('close',()=>canvas.release?.(),{once:true});
 restore.onclick=async()=>{
   if(!chosen||!confirm('Restaurar esta cena? A alteração pode ser desfeita.'))return;
   const result=await call('atelier',{restoreLive:chosen.id,hash});
   if(studioOn){studioSeq++;paintStudio(result);sheet.close();pullScene()}
 };
 await show()
}
$('time3').onclick=timeline;
function sceneObjects(){
 openPanel('Objetos · Estudio.json',`<p class="hint">O chat atualiza esta cena automaticamente. Para abrir o Blender completo, feche o servidor e execute <code>lume studio</code> com o Termux:X11 ativo.</p>
 ${revision==='-'?btn('demoFire','Exemplo · Bola de fogo'):''}${btn('newShape','Adicionar forma','primary')}${model3.objects.map((o,i)=>`<button class="tile" data-part="${i}"><i style="background:${o.color};width:16px;height:16px;border-radius:4px"></i>${esc(o.name)} · ${esc(o.type)}</button>`).join('')}
 ${btn('versions3','Versões do Ultra')}${btn('undo3','Desfazer última edição')}${btn('from3','Importar cena JSON')}`,'objects3');
 panel.querySelectorAll('[data-part]').forEach(b=>b.onclick=()=>editPart(+b.dataset.part));
 if($('demoFire'))$('demoFire').onclick=async()=>{
    const r=await call('atelier',{hash:'-',demo:'fogo'});
    if(studioOn){studioSeq++;paintStudio(r);sheet.close();pullScene()}
 };
 $('versions3').onclick=async()=>{
    const hash=revision,rows=await call('atelier',{versions:true});
    openPanel('Versões do Ultra',rows.map((r,i)=>btn('rev'+i,esc(r.title+' · '+new Date(r.stamp*1000).toLocaleString('pt-BR')),'tile')).join('')||'<p>Nenhuma versão salva neste projeto.</p>');
    rows.forEach((r,i)=>$('rev'+i).onclick=async()=>{
       if(!confirm('Restaurar esta versão da cena? Você pode desfazer a troca.'))return;
       const data=await call('atelier',{restoreVersion:r.id,hash});
       if(studioOn){studioSeq++;paintStudio(data);sheet.close();pullScene()}
    })
 };
 $('newShape').onclick=()=>editPart(-1);
 $('undo3').onclick=async()=>{if(confirm('Desfazer a última edição da cena?')){await call('undo',{path:'Estudio.json'});sheet.close();pullScene()}};
 $('from3').onclick=async()=>{
   const files=(await call('files')).files.filter(f=>f.path.endsWith('.json')&&f.size<=512000&&f.path!=='Estudio.json');
   const hash=revision;
   openPanel('Importar cena',files.map((f,i)=>btn('load'+i,esc(f.path),'tile')).join('')||'<p>Sem outros JSON de até 512 kB.</p>');
   files.forEach((f,i)=>$('load'+i).onclick=async()=>{
     const data=JSON.parse((await call('open',{path:f.path})).text);
     if(hash==='-'||confirm('Substituir Estudio.json?'))await saveStudio(data,hash)
   })
 }
}
async function saveStudio(scene,hash){
 if(!studioOn||hash===null)throw Error('Reabra o estúdio.');
 const result=await call('atelier',{scene,hash});
 if(!studioOn)return;
 studioSeq++;paintStudio(result);sheet.close();pullScene()
}
function editPart(i){
 const hash=revision,data=structuredClone(model3),obj=data.objects[i]||{name:'Peça '+(data.objects.length+1),type:'box',color:'#EB8A45',pos:[0,0,0],rot:[0,0,0],size:[1,1,1]};
 const axes=(key,title)=>`<h3>${title}</h3><div class="axes">${obj[key].map((x,n)=>field2(key+n,'XYZ'[n],x,'number')).join('')}</div>`;
 openPanel(i<0?'Adicionar forma':obj.name,`${field2('objectName','Nome',obj.name)}
 <div class="axes"><label class="field">Forma<select id="shape3">${opt2(obj.type==='curve'?{curve:'Curva 3D'}:obj.type==='mesh'?{mesh:'Malha'}:{box:'Cubo',sphere:'Esfera',cone:'Cone',cylinder:'Cilindro',torus:'Anel'},obj.type)}</select></label>${field2('color3','Material',obj.color,'color')}</div>
 <div class="axes">${field2('metal','Metal',obj.metal??.06,'number')}${field2('rough','Rugosidade',obj.rough??.4,'number')}${field2('glow','Emissão',obj.glow??0,'number')}</div><small>Metal e rugosidade de 0 a 1 · emissão de 0 a 8</small>
 ${axes('pos','Posição')}${axes('size','Tamanho')}${axes('rot','Rotação em graus')}
 ${section2(btn('savePart','Aplicar','primary')+(i>=0?btn('duplicate3','Duplicar')+(data.objects.length>1?btn('remove3','Remover','danger'):'') :''))}`,'edit3');
 const apply=duplicate=>{
   for(const k of ['metal','rough','glow'])obj[k]=$(k).valueAsNumber;
   obj.name=$('objectName').value.trim();obj.type=$('shape3').value;obj.color=$('color3').value;
   for(const key of ['pos','size','rot'])obj[key]=[0,1,2].map(n=>$(key+n).valueAsNumber);
   if(!obj.name)return toast('Nome obrigatório.');
   const next=structuredClone(model3);
   if(duplicate){obj.name+=' cópia';obj.pos[0]+=obj.size[0]}
   if(i<0||duplicate)next.objects.push(obj);else next.objects[i]=obj;
   return saveStudio(next,hash)
 };
 $('savePart').onclick=()=>apply(false);
 if(i>=0)$('duplicate3').onclick=()=>apply(true);
 if($('remove3'))$('remove3').onclick=()=>{data.objects.splice(i,1);saveStudio(data,hash)}
}
$('objects3').onclick=sceneObjects;
$('add3').onclick=()=>editPart(-1);
$('export3').onclick=async()=>{
 if(!model3.objects.length)return toast('Adicione uma forma primeiro.');
 const scene=structuredClone(model3),d=await call('integrations');
 const kinds=d.blender?['glb','obj','blend','png','mp4','zip']:['glb','obj','zip'];
 openPanel('Exportar cena',field2('studioName','Nome sem extensão','Modelo-'+Date.now().toString().slice(-6))+section2(kinds.map(k=>btn('out'+k,k.toUpperCase())).join(''))+(d.blender?'':'<p>Para renderizar, execute <code>lume install blender</code>.</p>'));
 for(const kind of kinds)$('out'+kind).onclick=async e=>{
   const b=e.currentTarget;b.disabled=true;
   try{const r=await call('generate',{kind,scene,path:$('studioName').value+'.'+kind});await download(r.path);toast('Salvo · '+r.path)}finally{b.disabled=false}
 }
};

const guides4={
 'Escultura orgânica':'Bloqueie silhueta e massa em três vistas. Varie o raio ao longo de curvas, encaixe as juntas, refine dobras assimétricas e revise a malha antes de exportar. Salve cada etapa útil.',
 'Blender · acabamento':'Separe metal, pintura e borracha. Ajuste rugosidade, chanfros coerentes com a escala e transições. Se houver Blender, confirme as operações pelo retorno e compare vistas. Liste pendências.',
 'Roblox · servidor':'Mapeie remotos. Valide tipo, distância, propriedade e frequência no servidor. Calcule recompensas no servidor. Teste duas pessoas concorrendo pelo mesmo item.',
 'Rojo · estrutura':'Inspecione default.project.json. Mapeie cliente, servidor e módulos compartilhados sem duplicar instâncias. Consulte o repositório rojo se necessário e descreva como sincronizar.',
 'TestEZ · Luau':'Identifique módulos puros. Para cada função escreva specs com caso comum, entrada limite e falha esperada. Isole estado com beforeEach e indique quais testes executou.',
 'Luau · revisão':'Confira tipos opcionais, conexões abandonadas e trabalho por quadro. Consulte luau, selene e stylua sob aprovação. Proponha alterações pequenas e preserve APIs.',
 'GLB · celular':'Confira escala, eixos, normais, limites de triângulos e texturas. Reutilize materiais. Verifique o arquivo exportado e documente orçamento e perdas.',
 'Web · acessibilidade':'Revise a 360 px, com teclado aberto, fonte grande e tema escuro. Confira foco, nomes acessíveis, alvos de toque e contraste. Liste o que não conseguiu testar.',
 'Pixel art':'Defina paleta curta e direção de luz. Trabalhe em resolução nativa. Compare silhueta a 1x e ampliada sem interpolação. Confira emendas das texturas.',
 'Revisão de entrega':'Compare entregáveis ao pedido. Abra os arquivos, confira referências e valide formatos. Liste problemas por impacto, testes realizados e passos que faltam.'
};
async function brasaPanel(){
 const d=await call('brasa',{action:'seen'}),ai=d.mode==='ai';
 $('brasa').textContent='Brasa';
 openPanel('Brasa',`<div class="ember"><b>${esc(S.project)} · ${d.mode==='off'?'Pausado':ai?'IA · '+d.remaining+' revisões restantes':'Monitor local'}</b>
 <p>${d.mode==='off'?'Acompanhe mudanças e encontre o que merece atenção.':'Próxima verificação a partir de '+new Date(d.due*1000).toLocaleString('pt-BR')}</p>
 ${section2(btn('scan4',ai?'Revisar agora':'Conferir agora','primary')+btn('off4','Desativar'))}</div>
 <h3>Caixa de entrada</h3>${d.inbox.map((m,i)=>`<button class="tile" data-note="${i}" ${m.chat?'':'disabled'}><span>${esc(m.text)}<br><small>${new Date(m.time*1000).toLocaleString('pt-BR')}</small></span>${m.chat?ico('right'):''}</button>`).join('')||'<p class="hint">Nenhuma mudança registrada.</p>'}
 ${d.inbox.length?btn('clear4','Limpar avisos'):''}
 <h3>Configurar rotina</h3><p class="hint">Só no projeto ativo enquanto o Lume estiver rodando. A verificação local compara nomes, tamanhos e datas sem gastar tokens.</p>
 <label class="field">Ao detectar mudanças<select id="routine4">${opt2({local:'Avisar localmente',ai:'Revisar com IA'},ai?'ai':'local')}</select></label>
 <label class="field">Verificar a cada<select id="interval4">${opt2({5:'5 min',15:'15 min',30:'30 min',60:'1 hora',180:'3 horas',720:'12 horas',1440:'1 dia'},String(d.minutes))}</select></label>
 <div id="ai4"><label class="field">Instrução<textarea id="guide4" maxlength="800">${esc(d.prompt||'Revise o projeto, aponte regressões e sugira os próximos passos.')}</textarea></label>
 <p class="hint">Até 6 revisões, 4 etapas por vez. Pode enviar conteúdo dos arquivos a ${esc(S.active)} · ${esc(active().model)} e consumir créditos. Sem editar arquivos.</p></div>
 ${btn('apply4','Ativar rotina','primary')}`,'brasa');
 const refresh=()=>$('ai4').hidden=$('routine4').value!=='ai';$('routine4').onchange=refresh;refresh();
 const act=async(action,data={})=>{await call('brasa',{action,...data});await brasaPanel()};
 $('off4').onclick=()=>act('off');
 $('scan4').onclick=()=>act('now');
 if(d.inbox.length)$('clear4').onclick=()=>act('clear');
 panel.querySelectorAll('[data-note]').forEach(b=>b.onclick=()=>choose(d.inbox[b.dataset.note].chat));
 $('apply4').onclick=()=>{const mode=$('routine4').value;
 if(mode==='ai'&&!confirm('Permitir até 6 revisões com envio de dados do projeto ao provedor ativo?'))return;
 return act('save',{mode,minutes:+$('interval4').value,prompt:$('guide4').value,confirm:mode==='ai',profile:d.profile})}
}
$('brasa').onclick=brasaPanel;

async function ocPanel(){
 const oc=await call('oc');
 openPanel('OpenCode',`<div class="ocCard"><strong>${oc.installed?'Motor local disponível':'Motor não encontrado'}</strong>
 <p>${S.mobile?'O APK ARM64 inclui o porte comunitário para Android.':'A CLI procura o OpenCode no diretório bin do ambiente.'} O modelo escolhido pode usar internet e cobrar por uso.</p></div>
 <label class="field">Modelo · provedor/ID<input id="ocId" autocomplete="off" placeholder="opencode/…" value="${esc(oc.model)}" maxlength="210"></label>
 <button class="secondary" id="ocScan">Consultar catálogo</button>
 <label class="field" hidden id="ocCatalog">Modelos disponíveis no catálogo<select id="ocList"></select></label>
 <p class="hint" id="ocState">A presença no catálogo não confirma acesso ou gratuidade.</p>
 <label class="field">Chave OpenCode Zen · opcional<input type="password" id="ocKey" autocomplete="off" placeholder="${oc.hasKey?'Já salva · em branco mantém':'Somente para opencode/'}"></label>
 ${tick2('ocClear','Remover a chave salva',false)}
 <div class="row">${btn('ocLeave','Usar Lume')}${btn('ocUse','Usar OpenCode','primary')}</div>
 <p class="hint">Só o texto e até seis turnos deste motor e modelo acompanham o pedido. Sem montagem da pasta, shell ou ações de edição. A chave Zen fica neste app e é compartilhada pelos projetos.</p>
 <details><summary>Créditos e funcionamento</summary><p>Interface Lume Lab. Motor OpenCode · Copyright (c) 2025 opencode, licença MIT. Porte Android por hi77x/opencode-android. O executável roda com o mesmo usuário do aplicativo em diretório temporário. As permissões de ferramentas dependem do motor. Não há isolamento de sistema entre os processos.</p><pre id="ocLegal"></pre></details>`);
 $('ocLegal').textContent=await call('ocLicense');
 $('ocScan').onclick=async e=>{
  const b=e.currentTarget;b.disabled=true;$('ocState').textContent='Consultando o motor…';
  try{
    const r=await call('oc',{action:'models'});if(!b.isConnected)return;
    $('ocList').innerHTML='<option value="">Escolha um modelo</option>'+r.models.map(m=>'<option>'+esc(m)+'</option>').join('');
    $('ocCatalog').hidden=false;$('ocState').textContent=r.models.length+' modelos no catálogo. Confira preço e acesso.';
  }catch(err){if(b.isConnected)$('ocState').textContent=err.message}
  finally{b.disabled=false}
 };
 $('ocList').onchange=e=>{if(e.target.value)$('ocId').value=e.target.value};
 $('ocLeave').onclick=()=>{$('mode').value='work';modeSize();sheet.close()};
 $('ocUse').disabled=!oc.installed;
 $('ocUse').onclick=async()=>{
   S.oc=await call('oc',{action:'save',model:$('ocId').value,key:$('ocKey').value,clear:$('ocClear').checked});
   $('ocKey').value='';if(studioOn)studioClose();
   $('mode').value='oc';modeSize();sheet.close();toast('OpenCode · '+S.oc.model);
 }
}
$('ocMenu').onclick=ocPanel;
