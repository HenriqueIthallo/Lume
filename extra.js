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
 if(j.thought){let near=q.scrollTop+q.clientHeight>=q.scrollHeight-50;paint(q,j.thought);if(follow&&near)q.scrollTop=q.scrollHeight}
 a.hidden=!j.args;if(j.args){a.textContent=j.args;if(follow)a.scrollTop=a.scrollHeight}
 $('stats').textContent=(j.paused?'Pausa no próximo passo · ':'')+(j.t.cycle?'Ultra '+j.t.cycle+'/6 · ':'')+'Etapa '+j.t.step+(j.estimate?' · ≈'+statsNum(j.estimate)+' tokens · ≈'+(j.rate||0)+' t/s':' · '+(j.wait||0)+' s');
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
 const change=async(name,create)=>{sync(await call('switch',{name,create}));await choose(S.recent||'');toast('Projeto · '+S.project)};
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
 <h3>Repositórios</h3>${Object.entries(info.repos).map(([k,n])=>`<button id="repo${k}" class="tile"><span>${esc(n)}<br><small>${info.available[k]?'Motor detectado':k in info.available?'Exportação portátil':'Referência · '+esc(k)} · consultar GitHub</small></span>${ico('code',18)}</button>`).join('')}<pre hidden id="gitout"></pre>`,'roblox');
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

function preview(canvas,items,slider=$('zoom')){
 const state=canvas.camera||{yaw:.61,pitch:.45,zoom:1};
 canvas.release?.();canvas.camera=state;
 if(slider)slider.value=state.zoom;
 const lo=[Infinity,Infinity,Infinity],hi=lo.map(x=>-x);
 let count=0;
 for(const m of items){
   for(const p of m.points)for(let i=0;i<3;i++){lo[i]=Math.min(lo[i],p[i]);hi[i]=Math.max(hi[i],p[i])}
   for(const f of m.faces)count+=f.length-2
 }
 const mid=lo.map((x,i)=>(x+hi[i])/2),scale=2/(Math.hypot(...hi.map((x,i)=>x-lo[i]))||1);
 const dots=items.filter(m=>!m.faces.length).flatMap(m=>m.points);
 const tri=new Float32Array(count*36+dots.length*12);
 let k=0;
 for(const m of items){
   const points=m.points.map(p=>p.map((x,i)=>(x-mid[i])*scale)),rgb=[1,3,5].map(i=>parseInt(m.color.slice(i,i+2),16)/255);
   for(const f of m.faces)for(let i=2;i<f.length;i++){
    const a=points[f[0]],b=points[f[i-1]],c=points[f[i]];
    const u=b[0]-a[0],v=b[1]-a[1],w=b[2]-a[2],x=c[0]-a[0],y=c[1]-a[1],z=c[2]-a[2];
    const n=[v*z-w*y,w*x-u*z,u*y-v*x],len=Math.hypot(...n)||1;
    for(const index of [f[0],f[i-1],f[i]]){tri.set(points[index],k);tri.set(m.normals?.[index]||n.map(q=>q/len),k+3);tri.set(rgb,k+6);tri.set([m.metal??.06,m.rough??.4,m.glow||0],k+9);k+=12}
   }
 }
 for(const p of dots){tri.set(p.map((x,i)=>(x-mid[i])*scale),k);tri.set([0,0,1,1,.55,.2,0,.6,1],k+3);k+=12}
 let gl=canvas.getContext('webgl',{antialias:true,alpha:true,depth:true});
 if(!gl?.createShader)gl=null;
 let render,free=()=>{},frame=0,last=0,prev=null;
 if(gl){
  const pg=gl.createProgram();
  function shader(type,source){
   const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);
   if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
   gl.attachShader(pg,s);gl.deleteShader(s)
  }
  shader(gl.VERTEX_SHADER,`attribute vec3 pos,norm,tint,surface;uniform vec4 r;uniform vec2 size;varying mediump vec3 col;
  vec3 turn(vec3 a){float v=dot(a.xy,r.yx);return vec3(a.x*r.x-a.y*r.y,a.z*r.z-v*r.w,v*r.z+a.z*r.w);}
  void main(){vec3 q=turn(pos);gl_PointSize=5.;gl_Position=vec4(q.xy*size,-q.z*.8,1.);vec3 N=turn(norm);float diffuse=abs(dot(N,vec3(-.45,.7,.55)));float rim=pow(max(0.,1.-abs(N.z)),3.);float spec=pow(abs(dot(N,vec3(-.23,.38,.89))),mix(78.,5.,surface.y));col=tint*(.43+.63*diffuse+.49*sqrt(surface.z))+mix(vec3(1.),tint,surface.x)*spec*(.2+.65*surface.x)+vec3(.16,.18,.22)*rim;}`);
  shader(gl.FRAGMENT_SHADER,'precision mediump float; varying mediump vec3 col; void main(){gl_FragColor=vec4(col,1.);}');
  gl.linkProgram(pg);if(!gl.getProgramParameter(pg,gl.LINK_STATUS))throw Error('Falha ao iniciar WebGL.');
  gl.useProgram(pg);gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
  const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,tri,gl.STATIC_DRAW);
  ['pos','norm','tint','surface'].forEach((name,i)=>{const id=gl.getAttribLocation(pg,name);gl.enableVertexAttribArray(id);gl.vertexAttribPointer(id,3,gl.FLOAT,false,48,i*12)});
  const rot=gl.getUniformLocation(pg,'r'),size=gl.getUniformLocation(pg,'size');
  render=(co,si,ct,st,z)=>{
    if(canvas.clientHeight&&canvas.clientWidth){
      const width=Math.min(1600,Math.max(120,Math.round(canvas.height*canvas.clientWidth/canvas.clientHeight)));
      if(canvas.width!==width)canvas.width=width
    }
    gl.viewport(0,0,canvas.width,canvas.height);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    z*=Math.min(1,canvas.width/canvas.height);gl.uniform4f(rot,co,si,ct,st);gl.uniform2f(size,z*canvas.height/canvas.width,z);gl.drawArrays(gl.TRIANGLES,0,count*3);if(dots.length)gl.drawArrays(gl.POINTS,count*3,dots.length)
  };
  free=()=>{gl.deleteBuffer(buf);gl.deleteProgram(pg)}
 }else{
  const ctx=canvas.getContext('2d'),colors=[];if(canvas.style)canvas.style.objectFit='contain';
  for(let i=0;i<count*36;i+=36)colors.push('rgb('+[6,7,8].map(q=>Math.round(tri[i+q]*235)).join(',')+')');
  render=(co,si,ct,st,z)=>{
    const faces=[],step=prev?Math.max(1,Math.ceil(count/1400)):1;
    for(let i=0;i<count;i+=step){
      const a=[0,i];
      for(let j=i*36;j<i*36+36;j+=12){
        let v=tri[j]*si+tri[j+1]*co;
        a.push(400+225*z*(tri[j]*co-tri[j+1]*si),225+225*z*(v*st-tri[j+2]*ct));a[0]+=v*ct+tri[j+2]*st
      }
      faces.push(a)
    }
    ctx.clearRect(0,0,800,450);faces.sort((a,b)=>a[0]-b[0]);
    for(const [,i,x,y,u,v,r,s] of faces){ctx.fillStyle=colors[i];ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.lineTo(r,s);ctx.fill()}
    ctx.fillStyle='#ffac58';
    for(let i=count*36;i<tri.length;i+=12)ctx.fillRect(398+225*z*(tri[i]*co-tri[i+1]*si),223+225*z*((tri[i]*si+tri[i+1]*co)*st-tri[i+2]*ct),4,4)
  }
 }
 canvas.dataset.engine=gl?'WebGL':'Canvas';
 function draw(){frame=0;render(Math.cos(state.yaw),Math.sin(state.yaw),Math.cos(state.pitch),Math.sin(state.pitch),state.zoom)}
 function schedule(){if(!frame)frame=requestAnimationFrame(draw)}
 canvas.onpointerdown=e=>{if(prev)return;prev=e;canvas.setPointerCapture(e.pointerId)};
 canvas.onpointermove=e=>{if(!prev||prev.pointerId!==e.pointerId)return;state.yaw-=(e.clientX-prev.clientX)*.013;state.pitch=Math.max(-1.5,Math.min(1.5,state.pitch+(e.clientY-prev.clientY)*.014));prev=e;schedule()};
 canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=e=>{if(prev?.pointerId===e.pointerId){prev=null;schedule()}};
 canvas.onwebglcontextlost=e=>e.preventDefault();
 canvas.onwebglcontextrestored=()=>preview(canvas,items,slider);
 if(slider)slider.oninput=e=>{state.zoom=+e.target.value;schedule()};
 let resize;
 if(gl&&typeof ResizeObserver!=='undefined'){resize=new ResizeObserver(schedule);resize.observe(canvas)}
 canvas.release=()=>{resize?.disconnect();cancelAnimationFrame(frame);free();canvas.onwebglcontextrestored=null;canvas.onpointerdown=canvas.onpointermove=canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=null;if(slider)slider.oninput=null};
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
