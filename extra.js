'use strict';
const field2=(id,label,value='',type='text')=>`<label class="field">${esc(label)}<input autocomplete="off" id="${id}" type="${type}" value="${esc(value)}"></label>`;
const tick2=(id,label,on)=>`<label class="check"><input id="${id}" type="checkbox" ${on?'checked':''}>${esc(label)}</label>`;
const opt2=(o,x)=>Object.entries(o).map(([k,v])=>`<option value="${esc(k)}" ${x===k?'selected':''}>${esc(v)}</option>`).join('');
const section2=(body)=>`<div class="row wrap">${body}</div>`;
const statsNum=x=>Number(x||0).toLocaleString('pt-BR');
function usageText(t){
 const m=t.metrics||{};
 return ' · '+(t.tokens?statsNum(t.tokens):'≈'+statsNum(t.estimated))+' tokens'+(t.speed?' · '+(m.completion_tokens?'':'≈')+t.speed+' t/s':'')+(t.ttft?' · início '+t.ttft+' s':'')+(m.cached?' · cache '+statsNum(m.cached):'')
}
function liveText(j){
 const p=$('part'),q=$('thought'),a=$('arguments');
 if(!p)return;
 const paint=(node,text)=>{
    if(text.startsWith(node.textContent))node.append(document.createTextNode(text.slice(node.textContent.length)));
    else node.textContent=text
 };
 paint(p,j.partial||'');$('thinking').hidden=!j.thought;
 if(j.thought){let near=q.scrollTop+q.clientHeight>=q.scrollHeight-50;paint(q,j.thought);if(near)q.scrollTop=q.scrollHeight}
 a.hidden=!j.args;if(j.args){a.textContent=j.args;a.scrollTop=a.scrollHeight}
 $('stats').textContent=(j.paused?'Pausa no próximo passo · ':'')+'Etapa '+j.t.step+(j.estimate?' · ≈'+statsNum(j.estimate)+' tokens · ≈'+(j.rate||0)+' t/s':' · '+(j.wait||0)+' s');
 $('pause').textContent=j.paused?'Retomar':'Pausar'
}
$('pause').onclick=async()=>{if(current){const paused=!current.paused;await call('pause',{id:current.id,paused});$('pause').textContent=paused?'Retomar':'Pausar';if(paused)toast('Pausa antes da próxima ação. A chamada atual pode terminar.')}};
let connection;
async function followStream(j,gen){
 if(connection)connection.abort();
 connection=new AbortController();
 const r=await fetch('/api/stream',{method:'POST',headers:{'Authorization':'Bearer '+secret,'Content-Type':'application/json','X-Lume-Project':btoa(unescape(encodeURIComponent(S.project)))},body:JSON.stringify({id:j.id}),signal:connection.signal});
 if(!r.ok)throw Error('Reconectando ao Lume…');
 const rd=r.body.getReader(),decoder=new TextDecoder();
 let buf='';
 while(true){
    const {done,value}=await rd.read();
    if(done||gen!==generation)return;
    buf+=decoder.decode(value,{stream:true});
    let pos;
    while((pos=buf.indexOf('\n\n'))>=0){
       const s=buf.slice(0,pos);buf=buf.slice(pos+2);
       if(!s.startsWith('data: '))continue;
       const d=JSON.parse(s.slice(6));
       if(d.done)return;
       for(const k of ['partial','thought'])d[k]=(d.reset||d[k+'Reset']?'':j[k]||'')+(d[k]||'');
       if(d.pending?.same)d.pending=j.pending;
       if(!d.t)d.t=j.t;
       j=current=d;renderJob(d)
    }
 }
}
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&busy&&connection)connection.abort()});
const access={read:'Ler e buscar arquivos',write:'Propor alterações com aprovação',studio:'Criar modelos 3D',repos:'Testes e repositórios',rbx:'Ações Roblox com confirmação',web:'Permitir botão Web'};
async function projectsPanel(){
 const d=await call('projects');
 openPanel('Projetos',`<p class="small">Cada projeto tem arquivos, conversas e acesso ao Roblox próprios. Os perfis dos modelos são compartilhados.</p>
 <label class="field">Projeto atual<select id="selectPr">${opt2(Object.fromEntries(d.projects.map(n=>[n,n])),d.project)}</select></label>
 ${field2('newPr','Nome do novo projeto')}${section2(btn('addPr','Criar projeto','secondary','plus')+btn('checkpoints','Checkpoints'))}
 <h3>Permissões de ${esc(d.project)}</h3>${Object.entries(access).map(([k,x])=>tick2('allow_'+k,x,d.rights[k]??(k!=='rbx'))).join('')}
 <label class="field">Memória enviada ao modelo<textarea maxlength="12000" id="memory" placeholder="Regras e decisões do projeto"></textarea></label>
 ${section2(btn('savePr','Salvar preferências','primary'))}`,'projects');
 $('memory').value=d.memory;
 const change=async(name,create)=>{sync(await call('switch',{name,create}));await choose('');toast('Projeto · '+S.project)};
 $('selectPr').onchange=e=>change(e.target.value,false);
 $('addPr').onclick=()=>change($('newPr').value.trim(),true);
 $('checkpoints').onclick=snapPanel;
 $('savePr').onclick=async()=>{
   await call('preferences',{memory:$('memory').value,rights:Object.fromEntries(Object.keys(access).map(k=>[k,$('allow_'+k).checked]))});
   sync(await call('status'));sheet.close();toast('Preferências salvas.')
 }
}
async function snapPanel(){
 const entries=await call('snapshots');
 openPanel('Checkpoints',`<p class="hint">Guarde até oito cópias dos arquivos de ${esc(S.project)}. Antes de restaurar, o Lume cria outra cópia da pasta atual.</p>${section2(btn('snap','Criar checkpoint','primary','plus'))}${entries.map((e,i)=>`<div class="tile"><span>${esc(e.name.slice(0,19).replace('_',' ').replace(/(\d\d)-(\d\d)-(\d\d)$/,'$1:$2:$3'))}<br><small>${shortSize(e.size)}</small></span><button id="down${i}" aria-label="Baixar ZIP">${ico('download')}</button>${btn('re'+i,'Restaurar')}</div>`).join('')}`);
 $('snap').onclick=async()=>{await call('checkpoint');snapPanel()};
 entries.forEach((e,i)=>{
   $('down'+i).onclick=async()=>saveFile(e.name+'.zip',await call('snapshot_file',{name:e.name},true));
   $('re'+i).onclick=async()=>{if(confirm('Substituir os arquivos pelo checkpoint selecionado?')){await call('restore',{name:e.name});await files();toast('Arquivos restaurados.')}}
 })
}
function tree(a){
 const root={children:new Map(),files:[]};
 a.forEach((f,i)=>{const parts=f.path.split('/');let b=root;for(const s of parts.slice(0,-1)){if(!b.children.has(s))b.children.set(s,{children:new Map(),files:[]});b=b.children.get(s)}b.files.push([parts.at(-1),i])});
 const draw=b=>[...b.children].map(([k,c])=>`<details open class="branch"><summary>${ico('folder',16)} ${esc(k)}</summary>${draw(c)}</details>`).join('')+b.files.map(([k,i])=>`<button data-file="${i}" class="tile">${ico('file',17)}<span>${esc(k)}</span><small>${shortSize(a[i].size)}</small></button>`).join('');
 return draw(root)
}
function highlight(s){
 const pattern=/("(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|--[^\n]*|\/\/[^\n]*|#[^\n]*|\b(?:let|var|const|def|import|return|end|local|function|async|await|break|from|for|in|if|else|then|true|false|null|nil|while|class|try|except)\b|\b\d+(?:\.\d+)?\b)/g;
 return s.split(pattern).map((t,i)=>i%2?`<span class="tok${(/^['"]/.test(t)?1:/^[-/#]/.test(t)?2:/^\d/.test(t)?3:4)}">${esc(t)}</span>`:esc(t)).join('')
}
function decorateEditor(path,d){
 $('source').parentElement.insertAdjacentHTML('afterend',section2(btn('high','Sintaxe')+btn('diff','Comparar')+(path?btn('renamePath','Mover'):''))+'<pre hidden id="inspect"></pre>');
 if(/\.lua(u)?$/i.test(path)){
   $('inspect').insertAdjacentHTML('beforebegin',btn('lint','Revisar script salvo'));
   $('lint').onclick=async()=>{const r=await call('review_lua',{path});$('inspect').hidden=false;$('inspect').textContent=JSON.stringify(r,null,2)}
 }
 $('high').onclick=()=>{const p=$('inspect');p.hidden=false;p.innerHTML=highlight($('source').value)};
 $('diff').onclick=()=>{const a=d.text.split('\n'),b=$('source').value.split('\n');let lines=[];for(let i=0;i<Math.max(a.length,b.length);i++)if(a[i]!==b[i])lines.push((a[i]==null?'':`<span class="tok1">− ${esc(a[i])}</span>\n`)+(b[i]==null?'':`<span class="tok2">+ ${esc(b[i])}</span>`));$('inspect').hidden=false;$('inspect').innerHTML=lines.join('\n')||'Sem alterações.'};
 if(path)$('renamePath').onclick=async()=>{let dest=prompt('Novo caminho do arquivo salvo',path);if(dest&&dest!==path){await call('rename_file',{path,dest,hash:d.hash});files()}}
}
async function asset(path){
 if(/\.(glb|obj|mp4|mp3|wav|webm|html?|svg)$/i.test(path))return showFile({path});
 if(/\.rbx[lm]x?$/i.test(path))return mapPanel(path);
 if(/\.(zip|mcpack|mcaddon)$/i.test(path)){
    openPanel('Arquivo compactado',`<b>${esc(path)}</b>${field2('destFolder','Pasta nova','Importado')}${section2(btn('extract','Extrair','primary')+btn('dl','Baixar'))}`);
    $('dl').onclick=()=>download(path);
    $('extract').onclick=async()=>{const r=await call('importzip',{path,folder:$('destFolder').value});await files();toast(r.total+' arquivos extraídos.')};return
 }
 await editor(path);
 if(/\.(png|jpe?g|webp)$/i.test(path)){
    const blob=await call('download',{path},true);if(view!=='editor')return;
    const img=new Image();img.className='picture';img.src=URL.createObjectURL(blob);img.onload=img.onerror=()=>URL.revokeObjectURL(img.src);panel.prepend(img)
 }
}
async function mapPanel(path){
 openPanel('Mapa Roblox',`<b>${esc(path)}</b>${section2(btn('dl','Baixar')+btn('backF','Arquivos'))}${section2(btn('play','Simular')+btn('scene','Render 3D')+btn('ui','Render UI'))}<div class="hint">Motores isolados opcionais. Se estiverem ausentes, um pacote de teste será criado para computador.</div>${section2(btn('structure','Hierarquia')+btn('checkGame','Validar')+btn('simulate','Economia'))}<pre id="analysis" hidden></pre><h3>Scripts</h3><div id="luau">Analisando mapa…</div>`,'map');
 for(const [id,op] of [['structure','outline'],['checkGame','validate_game'],['simulate','rehearse']])$(id).onclick=async()=>{const r=await call(op,{path});$('analysis').hidden=false;$('analysis').textContent=JSON.stringify(r,null,2)};
 $('dl').onclick=()=>download(path);$('backF').onclick=files;
 for(const mode of ['play','scene','ui'])$(mode).onclick=async()=>{
  let r=await call('headless',{name:mode==='play'?'testes':'render',mode,path});openPanel('Resultado',`<pre>${esc(r.text)}</pre>${btn('mapback','Arquivos')}`);$('mapback').onclick=files
 };
 try{
  const {data}=await call('scripts',{path});
  if(view!=='map')return;
  $('luau').innerHTML=data.map((s,i)=>`<button class="tile" id="src${i}"><span>${esc(s.name)}<br><small>${esc(s.kind)}</small></span>${shortSize(s.bytes)}</button>`).join('')||'Nenhum script de texto.';
  data.forEach((s,i)=>$('src'+i).onclick=async()=>{
   const r=await call('scripts',{path,index:s.index});
   openPanel(s.name,`<label class="field">Luau<textarea class="code" spellcheck="false" id="luasrc"></textarea></label>${section2(btn('return','Voltar')+btn('luasave','Salvar cópia no mapa','primary'))}<div class="hint">A gravação cria um checkpoint antes de editar o mapa local.</div>`);
   $('luasrc').value=r.data;
   $('return').onclick=()=>mapPanel(path);
   $('luasave').onclick=async()=>{await call('save_script',{path,index:s.index,hash:r.hash,text:$('luasrc').value});mapPanel(path)}
  })
 }catch(e){if($('luau'))$('luau').textContent=e.message}
}
async function robloxPanel(){
 const info=await call('integrations'),r=info.roblox;
 openPanel('Roblox · '+S.project,`${section2(btn('newGame','Criar jogo local','primary','roblox')+btn('localGames','Arquivos'))}<div class="rbhead">${ico('roblox',30)}<div><b>Open Cloud</b><div>${r.hasKey?'Chave salva localmente':'Configure o acesso'} · ${S.rights.rbx?'IA autorizada':'IA desconectada'}</div></div></div>
 <details ${r.hasKey?'':'open'}><summary>Projeto e chave</summary>
 ${field2('universe','Universe ID',r.universe||'')}${field2('place','Place ID',r.place||'')}
 ${field2('creator','ID do criador para imagens · opcional',r.creator||'')}${tick2('group','Criador é um grupo',r.group)}
 ${field2('cloudkey',r.hasKey?'Nova chave · em branco mantém a atual':'Chave Open Cloud','','password')}
 <p class="hint">Use permissões mínimas. A chave fica no Termux. Trocar de universo ou place remove a chave antiga. Conceda acesso ao agente em Projetos e permissões.</p>
 ${section2(btn('savecloud','Vincular','primary')+btn('removecloud','Esquecer','danger'))}</details>
 ${section2(btn('access','Permissões')+btn('maps','Arquivos')+btn('portal','Criar lobby'))}
 <label class="field">Ação<select id="action">${opt2(r.actions,'universo')}</select></label>
 <label class="field" id="param">Parâmetros JSON<textarea id="payload" spellcheck="false"></textarea></label>
 <p class="hint" id="guide"></p>${section2(btn('apply','Executar ação','primary'))}
 <pre hidden id="result"></pre>
 <details><summary>Backups de mapas · ${info.maps.length}</summary>${info.maps.map((m,i)=>btn('bk'+i,esc(m),'tile','download')).join('')}</details>
 <h3>Repositórios</h3>${Object.entries(info.repos).map(([k,n])=>`<button id="repo${k}" class="tile"><span>${esc(n)}<br><small>${info.available[k]?'Motor detectado':'Exportação portátil'} · consultar GitHub</small></span>${ico('code',18)}</button>`).join('')}<pre hidden id="gitout"></pre>`,'roblox');
 const refresh=()=>{const a=$('action').value,x=r.examples[a];$('payload').value=JSON.stringify(x||{},null,2);$('param').hidden=!x;
 $('guide').textContent=({publicar:'Publica no place selecionado. Exige backup automático.',previas:'Substitui a lista inteira de prévias.',produto:'ID vazio cria um produto. Confira o preço.',passe:'ID vazio cria um passe.',config:'Apenas o DataStore LumeTest.',gravar_config:'Grava apenas no DataStore LumeTest.',teste:'Executa código no Roblox com permissões da experiência. Revise o script antes.',mensagem:'A mensagem pode chegar aos servidores ativos.',mapa:'Salva uma cópia do mapa na pasta da IA. Remova segredos antes de permitir leituras.'})[a]||'Operação limitada pelos escopos da chave.'};
 refresh();$('action').onchange=refresh;
 $('newGame').onclick=gamePanel;$('localGames').onclick=files;
 $('savecloud').onclick=async()=>{await call('configure',{universe:$('universe').value,place:$('place').value,key:$('cloudkey').value,creator:$('creator').value,group:$('group').checked});await robloxPanel();toast('Configuração local salva. Teste a leitura.')};
 $('removecloud').onclick=async()=>{if(confirm('Remover a chave?')){await call('configure',{clear:true});robloxPanel()}};
 $('access').onclick=projectsPanel;$('maps').onclick=files;
 $('portal').onclick=async()=>{await call('lobby',{path:'Portal.server.luau'});editor('Portal.server.luau')};
 $('apply').onclick=async e=>{
   let action=$('action').value,args=JSON.parse($('payload').value);
   if(!r.hasKey)return toast('Vincule a chave primeiro.');
   if(!confirm(r.actions[action]+'?\nUniverso '+r.universe+' · Place '+r.place+'\n'+JSON.stringify(args)))return;
   let b=e.currentTarget;b.disabled=true;
   try{let result=await call('cloud',{action,args,confirm:true});if(b.isConnected){$('result').hidden=false;$('result').textContent=result.text}}finally{b.disabled=false}
 };
 info.maps.forEach((name,i)=>$('bk'+i).onclick=async()=>saveFile(name,await call('map_file',{name},true)));
 Object.keys(info.repos).forEach(k=>$('repo'+k).onclick=async()=>{const info=await call('repo',{name:k});$('gitout').hidden=false;$('gitout').textContent=JSON.stringify(info,null,2)})
}
$('project').onclick=projectsPanel;$('rbx').onclick=robloxPanel;$('savepoint').onclick=snapPanel;

function preview(canvas,items){
 const ctx=canvas.getContext('2d');
 let yaw=.61,pitch=.45,prev=null,zoom=1;
 const lower=[Infinity,Infinity,Infinity],upper=lower.map(x=>-x);
 for(const item of items)for(const pt of item.points)pt.forEach((x,i)=>{lower[i]=Math.min(lower[i],x);upper[i]=Math.max(upper[i],x)});
 const mid=upper.map((q,i)=>(q+lower[i])/2);
 const extent=Math.hypot(...upper.map((q,i)=>q-lower[i]))||1;
 function draw(){
  const k=zoom*450/extent;
  const co=Math.cos(yaw),si=Math.sin(yaw),ct=Math.cos(pitch),st=Math.sin(pitch);
  function project([x,y,z]){
    x-=mid[0];y-=mid[1];z-=mid[2];
    const u=x*co-y*si,v=x*si+y*co;
    return [400+k*u,226+k*(v*st-z*ct),k*(v*ct+z*st)]
  }
  ctx.clearRect(0,0,800,450);const faces=[];
  for(const m of items){
    const pts=m.points.map(project);
    for(const f of m.faces){
      const a=f.map(i=>pts[i]);const [x,y,z]=a[0];let normal=[0,0,0];
      for(let i=1;i<a.length-1;i++){
        const [u,v,w]=a[i],[r,s,t]=a[i+1];
        normal[0]+=(v-y)*(t-z)-(w-z)*(s-y);normal[1]+=(w-z)*(r-x)-(u-x)*(t-z);normal[2]+=(u-x)*(s-y)-(v-y)*(r-x)
      }
      const len=Math.hypot(...normal);if(!len)continue;
      const intensity=.63+.42*Math.abs((normal[0]*.42+normal[1]*.74-normal[2]*.51)/len);
      const color=[1,3,5].map(j=>Math.min(255,Math.round(parseInt(m.color.slice(j,j+2),16)*intensity)));
      faces.push({poly:a,z:a.reduce((sum,q)=>sum+q[2],0)/a.length,c:'rgb('+color.join(',')+')'})
    }
  }
  faces.sort((a,b)=>a.z-b.z);
  for(const {poly,c} of faces){ctx.fillStyle=c;ctx.strokeStyle=c;ctx.lineWidth=.8;ctx.beginPath();for(let i=0;i<poly.length;i++)ctx.lineTo(poly[i][0],poly[i][1]);ctx.closePath();ctx.fill();ctx.stroke()}
 }
 canvas.onpointerdown=e=>{prev=e;canvas.setPointerCapture(e.pointerId)};
 canvas.onpointermove=e=>{if(!prev)return;yaw+=(e.clientX-prev.clientX)*.013;pitch=Math.max(-1.5,Math.min(1.5,pitch+(e.clientY-prev.clientY)*.014));prev=e;draw()};
 canvas.onpointerup=canvas.onpointercancel=()=>prev=null;
 $('zoom').oninput=e=>{zoom=+e.target.value;draw()};
 draw()
}
async function scenePanel(){
 const d=await call('integrations'),f=(await call('files')).files.filter(f=>f.path.endsWith('.json'));
 openPanel('Blender · Estúdio 3D',`${section2(btn('plant','Gerar árvore','secondary','spark')+btn('crystal','Cristal'))}<canvas id="viewport" width="800" height="450"></canvas><div class="row"><small id="count" class="fill">Arraste para girar</small><input aria-label="Zoom" type="range" id="zoom" min=".5" max="2.5" value="1" step=".05"></div>
 <label class="field">Cena<select id="loadscene"><option value="">Cristal · exemplo</option>${f.map((x,i)=>`<option value="${i}">${esc(x.path)}</option>`).join('')}</select></label>
 <details><summary>Editar geometria JSON</summary><label class="field">Posição, tamanho, rotação e cor<textarea id="geometry" class="code" spellcheck="false"></textarea></label>${section2(btn('refresh3d','Atualizar prévia')+btn('save3d','Salvar JSON'))}</details>
 ${field2('base3d','Nome sem extensão','Cristal')}
 <h3>Exportar modelo</h3><div class="hint">${d.blender?'Blender local detectado. PNG usa Cycles na CPU.':'A exportação GLB funciona neste aparelho. Para gerar .blend e PNG, extraia o pacote em um computador com Blender e siga o guia incluído.'}</div>
 ${section2(btn('glb','GLB','primary')+btn('obj','OBJ')+btn('zip3d','Pacote Blender')+(d.blender?btn('blend','.blend')+btn('png','PNG')+btn('mp4','Giro MP4'):''))}
 <div id="made"></div>`,'scene');
 const read=()=>JSON.parse($('geometry').value);
 const output=ext=>$('base3d').value.trim()+'.'+ext;
 const refresh=async()=>{const parts=await call('mesh',{scene:read()});if(view!=='scene')return;$('count').textContent=parts.length+' objetos · arraste para girar';$('zoom').value=1;preview($('viewport'),parts)};
 $('geometry').value=JSON.stringify(d.sample,null,2);
 $('loadscene').onchange=async e=>{
   const k=e.target.value;
   if(k===''){$('geometry').value=JSON.stringify(d.sample,null,2);$('base3d').value='Cristal'}
   else{const path=f[+k].path;$('geometry').value=(await call('open',{path})).text;$('base3d').value=path.slice(0,-5)}
   refresh()
 };
 $('plant').onclick=async()=>{
  const seed=Math.floor(Math.random()*99999);
  const x=await call('tree',{seed,density:5});$('geometry').value=JSON.stringify(x);$('base3d').value='Arvore-'+seed;$('loadscene').value='';refresh()
 };
 $('crystal').onclick=()=>scenePanel();
 $('refresh3d').onclick=refresh;
 $('save3d').onclick=async()=>{await refresh();await call('edit',{path:output('json'),text:JSON.stringify(read(),null,2),hash:'-'});toast('Cena salva. Para editar, abra Arquivos.')};
 for(const kind of ['glb','zip','blend','png','obj','mp4']){
   const b=$(kind==='zip'?'zip3d':kind);if(!b)continue;
   b.onclick=async()=>{b.disabled=true;$('made').textContent='Gerando arquivo…';
    try{
     const o=await call('generate',{path:output(kind),kind,scene:read()});
     if(!b.isConnected)return;
     $('made').innerHTML=section2(btn('take3d','Baixar '+esc(o.path)+' · '+shortSize(o.size),'primary','download'));
     $('take3d').onclick=()=>download(o.path)
    }catch(e){if(b.isConnected)$('made').textContent=e.message}finally{b.disabled=false}
   }
 }
 await refresh()
}
$('design').onclick=scenePanel;
