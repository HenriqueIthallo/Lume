'use strict';
const $=s=>document.getElementById(s), panel=$('panel'), sheet=$('sheet'), scrollbox=$('scroll');
const icons={
roblox:'M5 1 23 5 19 23 1 19ZM10 9l5 1-1 5-5-1Z',box:'M12 2 2 7v10l10 5 10-5V7zM2 7l10 5 10-5M12 12v10',
menu:'M3 6h18M3 12h13M3 18h18',down:'m6 9 6 6 6-6',right:'m9 6 6 6-6 6',compose:'M11 4H5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h13a2 2 0 0 0 2-2v-6M16 5l3 3M10 11l8-8a2.12 2.12 0 0 1 3 3l-8 8-4 1Z',
pulse:'M2 12h5l3-9 4 18 3-9h5',code:'m7 7-5 5 5 5m10-10 5 5-5 5M14 4 10 20',scan:'M8 3H5a2 2 0 0 0-2 2v3m13-5h3a2 2 0 0 1 2 2v3M3 16v3a2 2 0 0 0 2 2h3m13-5v3a2 2 0 0 1-2 2h-3M8 12l3 3 5-6',
list:'m3 6 1 1 2-2m-3 7 1 1 2-2m-3 7 1 1 2-2M10 6h11M10 12h11m-11 6h11',globe:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M2 12h20M12 2C6 7 6 17 12 22 18 17 18 7 12 2',
key:'M14 14a6 6 0 1 0-4-4l-8 8v4h4v-3h3v-3h3ZM16 8h.1',plus:'M12 4v16M4 12h16',up:'M12 20V4m-7 7 7-7 7 7',close:'m5 5 14 14M19 5 5 19',stop:'M6 6h12v12H6z',
spark:'M12 2v20M2 12h20M5 5l14 14M5 19 19 5',shield:'M12 2 3 6v5q1 8 9 11 8-3 9-11V6ZM8 12l3 3 5-6',folder:'M3 5h6l2 2h10v13H3zM3 10h18',copy:'M9 9h12v12H9zM15 5V3H3v12h2',
chat:'M21 15a3 3 0 0 1-3 3H9l-6 4V6a3 3 0 0 1 3-3h12a3 3 0 0 1 3 3Z',moon:'M21 14A9 9 0 1 1 10 3a8 8 0 0 0 11 11Z',file:'M5 2h9l5 5v15H5zM14 2v6h5M9 13h6m-6 4h6',download:'M12 2v13m-5-5 5 5 5-5M4 15v6h16v-6',retry:'M3 4v6h6M3 10a9 9 0 1 1 1 7'};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const ico=(name,size=21)=>`<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[name]}"/></svg>`;
document.querySelectorAll('[data-i]').forEach(e=>e.innerHTML=ico(e.dataset.i));
let S,chat='',turns=[],busy=false,current=null,images=[],timer,updating=false,jobTimer,view='',shown='',actionId='',lastRender=0;
const secret=location.hash.slice(1)||sessionStorage.getItem('lume');
if(secret)sessionStorage.setItem('lume',secret);
history.replaceState(null,'',location.pathname);
function theme(dark){document.documentElement.classList.toggle('dark',dark);document.querySelector('meta[name="theme-color"]').content=dark?'#10121a':'#f7f8fc'}
theme((localStorage.getItem('theme')||'light')==='dark');
function toast(msg){
 let e=$('toast');(sheet.open?sheet:document.body).append(e);e.textContent=msg;e.hidden=false;clearTimeout(timer);timer=setTimeout(()=>e.hidden=true,4100)
}
function err(e){toast(e.message||String(e))}
window.addEventListener('unhandledrejection',e=>{e.preventDefault();err(e.reason)});
async function call(action,data={},binary=false){
 const scope=S?.project;
 const r=await fetch('/api/'+action,{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+secret,'X-Lume-Project':S?btoa(unescape(encodeURIComponent(S.project))):''},body:JSON.stringify(data)});
 if(scope&&scope!==S?.project&&!['switch','status','fresh'].includes(action))throw new Error('O projeto mudou.');
 if(r.ok&&binary)return r.blob();
 const obj=await r.json();
 if(!r.ok)throw new Error(obj.error);
 if(action==='status'&&scope&&scope!==obj.project)throw new Error('Projeto alterado em outra aba. Recarregue.');
 return obj
}
function saveFile(name,blob){
 if(window.LumeAndroid){
  if(blob.size>35000000)return toast('Exporte em partes de até 35 MB.');
  const r=new FileReader();r.onload=()=>window.LumeAndroid.save(secret,name.split('/').pop(),r.result.split(',')[1]);r.onerror=()=>toast('Falha ao ler o arquivo.');r.readAsDataURL(blob);return
 }
 const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download=name.split('/').pop();link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000)
}
async function download(path=''){saveFile(path||'Projeto-Lume.zip',await call('download',{path},true))}
function openPanel(title,html,id=''){
 view=id;$('title').textContent=title;panel.innerHTML=html;
 if(!sheet.open)sheet.showModal();
 sheet.scrollTop=0
}
$('close').onclick=()=>sheet.close();
sheet.onclose=()=>{view='';panel.replaceChildren();document.body.append($('toast'))};
sheet.onclick=e=>{if(e.target===sheet&&e.clientY<sheet.getBoundingClientRect().top)sheet.close()};
const btn=(id,title,cls='secondary',i='')=>`<button id="${id}" class="${cls}">${i?ico(i,18):''}${title}</button>`;
const nav=(id,i,title)=>btn(id,`<span>${title}</span>${ico('right',15)}`,'nav',i);
const shortSize=n=>n<1024?n+' B':n<1048576?(n/1024).toFixed(1)+' KiB':(n/1048576).toFixed(1)+' MiB';
const active=()=>S.profiles[S.active];
const friendly=m=>m===S.models[0]?'V4.1 Flash · grátis':m===S.models[1]?'V4.1 Flash 1214':m.split('/').pop();
function meter(q){
 $('meter').hidden=!q;
 $('meter').textContent=q?q.used+'/'+q.cap+' por min':'';
}
$('meter').onclick=async()=>{let q=await call('quota');meter(q);if(q)toast('Cota · '+q.used+' de '+q.cap+' chamadas locais nos últimos 60 s. '+(q.wait?'Próxima em '+q.wait+' s.':'Disponível.'))};
setInterval(async()=>{if(!busy&&S&&S.quota&&!document.hidden)try{meter(await call('quota'))}catch{}},5000);
const drafts=new Map();
let composeProject='';
const draftId=(project,id)=>JSON.stringify([project,id]);
function remember(){
 const key=draftId(composeProject,chat),text=$('prompt').value;
 drafts.delete(key);
 if(text||images.length){
   drafts.set(key,{text,images:images.slice(),mode:$('mode').value,web:$('web').getAttribute('aria-pressed')});
   if(drafts.size>30)drafts.delete(drafts.keys().next().value)
 }
}
function restoreDraft(){
 if(composeProject!==S.project){$('mode').value=S.isolated?'auto':'work';modeSize()}
 composeProject=S.project;
 const draft=drafts.get(draftId(composeProject,chat));
 $('prompt').value=draft?.text||'';
 images=draft?.images.slice()||[];
 if(draft){$('mode').value=draft.mode;modeSize()}
 $('web').setAttribute('aria-pressed',draft?.web==='true'?'true':'false');
 paintImages();resize();
 if(draft)toast('Rascunho recuperado.')
}
function sync(s){
 if(typeof s.dark==='boolean')theme(s.dark);
 $('brasa').textContent='Brasa'+(s.unread?' · '+s.unread:'');
 if(!composeProject){composeProject=s.project;if(s.isolated){$('mode').value='auto';modeSize()}}
 if(S&&S.project!==s.project)studioClose();
 meter(s.quota);
 S=s;$('workspace').textContent=S.project;$('modelname').textContent=friendly(active().model);
 $('connect').hidden=active().ready;$('connect').querySelector('span').textContent='Conectar à '+S.active;
 $('model').title=S.active+' · '+active().model;reflectEngine()
}
function settings(name=S.active){
 const p=S.profiles[name]||{name,base:S.presets[name]||'',model:'',limit:8192,steps:10,stream:true,auth:'Bearer'};
 const names=[...new Set([...Object.keys(S.profiles),...Object.keys(S.presets)])];
 const opts=(arr,x)=>arr.map(s=>`<option ${s===x?'selected':''}>${esc(s)}</option>`).join('');
 const field=(id,label,val='',type='text',more='')=>`<label class="field">${label}<input type="${type}" id="${id}" autocomplete="off" spellcheck="false" value="${esc(val)}" ${more}></label>`;
 const tick=(id,label,val)=>`<label class="check"><input type="checkbox" id="${id}" ${val?'checked':''}>${label}</label>`;
 const sand=name==='SandBase',custom=!Object.hasOwn(S.presets,name);
 openPanel('Provedor e modelo',`<label class="field">Provedor<select id="provider">${opts(names,name)}<option value="" ${!name?'selected':''}>＋ Personalizado</option></select></label>
 ${custom?field('prof','Nome do perfil',name,'text',name?'readonly':''):''}
 ${field('base','URL base · Chat Completions',p.base,'url',custom?'placeholder="https://api.exemplo.com/v1"':'readonly')}
 ${field('key',p.ready?'Chave de API · salva neste aparelho':'Chave de API','', 'password',p.ready?'placeholder="Em branco mantém a atual"':'placeholder="Cole sua chave aqui"')}
 <div class="small">Chave guardada ${S.mobile?"no aplicativo":"no Termux"}, fora da pasta da IA. ${custom?'Use apenas servidores de confiança.':''}</div>
 ${sand?`<div class="row">${btn('free','Flash grátis',p.model===S.models[0]?'primary':'secondary')}${btn('latest','1214 · pago',p.model===S.models[1]?'primary':'secondary')}</div>`:''}
 ${field('mid','ID do modelo',p.model,'text','list="catalog" placeholder="Digite ou consulte a lista"')}<datalist id="catalog">${opts(sand?S.models:[])}</datalist>
 <button id="detectCaps" class="secondary">Detectar limites e esforço</button>
 <div id="capInfo" class="hint"></div>
 <label class="field">Esforço de raciocínio<select id="effort"></select></label>
 <div class="small" id="effortHint"></div><button class="secondary" id="tryEffort">Testar esforço selecionado</button>
 <label class="field">Detalhe da modelagem<select id="quality">${opt2({rascunho:'Rascunho',detalhado:'Detalhado',refinado:'Refinado · mais etapas',ultra:'Ultra profundo · 6 passes'},p.quality||'detalhado')}</select></label>
 <div id="ultraHint" class="hint">Ultra profundo no Blender · até 6 passes e 72 etapas. Pode levar vários minutos e gastar mais tokens. Confira Chamadas por vez em Ajustes avançados. <button type="button" class="secondary" id="setUltraLimit">Usar 36 etapas</button></div>
 ${tick('visionLive','Ultra · enviar 3 vistas da cena ao modelo com visão',p.visionLive===true)}
 <p class="small">Opcional. Envia três imagens da cena em até três revisões. Usa o renderizador local quando o Blender está indisponível. Consome tokens. Desative para modelos sem visão.</p>
 ${tick('autoBlend','Gerar .blend ao concluir no estúdio se instalado',p.autoBlend!==false)}
 <div id="bill"  class="hint"></div><div class="row">${btn('load','Consultar modelos','secondary','list')}${btn('save','Salvar e usar','primary')}</div><div id="found"></div>
 ${name===S.active&&p.ready?btn('probe','Medir latência do perfil salvo'):''}
 <details><summary>Ajustes avançados</summary>
 <label class="field">Autenticação<select id="auth">${opts(['Bearer','api-key','x-api-key','Nenhuma'],p.auth)}</select></label>
 <div class="row">${field('limit','Tokens de saída',p.limit,'number')}${field('steps','Chamadas por vez',p.steps,'number')}</div>
 <div class="hint">0 chamadas permite continuar até a conclusão ou interrupção. Um limite alto pode gerar custos.</div>
 ${field('rpm','Chamadas por minuto · limite compartilhado pelo servidor',p.rpm??30,'number','min="1" step="1"')}<div class="hint" id="rpmInfo"></div>
 ${field('context','Histórico em caracteres',p.context??100000,'number')}
 ${field('budget','Orçamento de tokens por tarefa · 0 desativa',p.budget??0,'number')}
 ${tick('showReason','Mostrar raciocínio fornecido pela API',p.showReason!==false)}
 ${tick('reportUsage','Pedir contagem no streaming',p.reportUsage)}
 ${field('temp','Temperatura · 0 a 2',p.temp,'number','placeholder="Padrão do modelo" step="0.1"')}
 ${tick('stream','Resposta em tempo real',p.stream)}${tick('legacy','Usar max_completion_tokens',p.legacy)}
 <label class="field">Instruções pessoais<textarea id="instructions" maxlength="4000" placeholder="Como a IA deve trabalhar?">${esc(p.prompt)}</textarea></label>
 </details><p class="small">A conversa recente e o conteúdo lido pela IA vão ao provedor selecionado. A cobrança depende do modelo e do número de chamadas. Não há troca automática.</p>
 ${Object.hasOwn(S.profiles,name)?btn('remove','Remover perfil e chave','danger'):''}`,'settings');
 if($('probe'))$('probe').onclick=async()=>{if(confirm('Enviar um teste de até 512 tokens ao perfil salvo? Pode haver cobrança.')){const r=await call('probe');toast('Resposta em '+r.tempo+' s · primeiro token '+(r.primeiro??'–')+' s')}};
 $('setUltraLimit').onclick=()=>{$('steps').value=36;toast('36 etapas por tarefa neste perfil. Salve para aplicar.')};
 $('quality').onchange=()=>{$('ultraHint').hidden=$('quality').value!=='ultra'};
 $('quality').onchange();
 $('provider').onchange=e=>settings(e.target.value);
 let caps=null,route='';
 const identity=()=>JSON.stringify([$('base').value,$('mid').value.trim(),$('auth').value]);
 function levels(selected,declared=[]){
   const values=declared.length?declared:['none','minimal','low','medium','high','xhigh','max'];
   const labels={none:'Desligado',minimal:'Mínimo',low:'Baixo',medium:'Médio',high:'Alto',xhigh:'Muito alto',max:'Máximo'};
   $('effort').innerHTML='<option value="">Padrão do provedor</option>'+[...new Set([...values,selected])].filter(Boolean).map(k=>'<option value="'+esc(k)+'">'+esc(labels[k]?labels[k]+' · '+k:k)+'</option>').join('');
   $('effort').value=selected;
   $('effortHint').textContent=declared.length?'Níveis declarados pela API.':'Opções manuais sem confirmação. O padrão omite reasoning_effort.';
 }
 function bill(){
   if(route!==identity()){
     caps=null;$('capInfo').textContent='';levels(!route?p.effort||'':'');route=identity()
   }
   let sb=sand;
   try{sb=new URL($('base').value).hostname==='api.sandbase.ai'}catch{}
   $('rpm').max=sb?30:6000;
   $('rpmInfo').textContent=(sb?'SandBase · 1 a 30':'Limite local · 1 a 6.000')+' por minuto. Confira a cota contratada no provedor.';
   const m=$('mid').value;
   $('bill').textContent=sand&&m===S.models[0]?'Rota grátis · 30 chamadas/min no Lume. Verifique a cota no catálogo.':sand&&m===S.models[1]?'Rota sem indicação de gratuidade. Confira o preço na SandBase.':'Verifique preço e disponibilidade no provedor.';
   if(sand){$('free').className=m===S.models[0]?'primary':'secondary';$('latest').className=m===S.models[1]?'primary':'secondary'}
 }
 bill();$('mid').oninput=bill;
 if(sand){$('free').onclick=()=>{$('mid').value=S.models[0];bill()};$('latest').onclick=()=>{$('mid').value=S.models[1];bill()}}
 $('base').oninput=$('auth').onchange=bill;
 $('detectCaps').onclick=async e=>{
   const b=e.currentTarget,id=identity();b.disabled=true;
   try{
     const data=await call('capabilities',values());if(!b.isConnected||identity()!==id)return;
     caps=data;const fmt=x=>x?x.toLocaleString('pt-BR')+' tokens':'não informado';
     $('capInfo').textContent='Contexto · '+fmt(data.context)+' | Saída máxima · '+fmt(data.output)+' | Esforços · '+(data.efforts.join(', ')||'não informados');
     const cur=$('effort').value;
     levels(data.efforts.length&&!data.efforts.includes(cur)?'':cur,data.efforts);
     if(data.output&&+$('limit').value>data.output){$('limit').value=data.output;toast('Saída ajustada ao limite informado. Salve para aplicar.')}
   }finally{b.disabled=false}
 };
 $('tryEffort').onclick=async e=>{
    if(!$('effort').value)return toast('Selecione um nível manual.');
    if(!confirm('Enviar “Responda OK” com até 32 tokens de saída? Pode haver cobrança.'))return;
    const b=e.currentTarget,id=identity(),level=$('effort').value;b.disabled=true;
    try{await call('effort_test',{...values(),confirm:true});if(b.isConnected&&id===identity()&&level===$('effort').value)$('effortHint').textContent='A API aceitou o pedido com '+level+'. Ela pode ignorar o parâmetro.'}finally{b.disabled=false}
 };
 const values=()=>({effort:$('effort').value,quality:$('quality').value,visionLive:$('visionLive').checked,autoBlend:$('autoBlend').checked,name:custom?$('prof').value:name,base:$('base').value,key:$('key').value,auth:$('auth').value,model:$('mid').value,limit:+$('limit').value,steps:+$('steps').value,rpm:+$('rpm').value,context:+$('context').value,budget:+$('budget').value,showReason:$('showReason').checked,reportUsage:$('reportUsage').checked,temp:$('temp').value,stream:$('stream').checked,legacy:$('legacy').checked,prompt:$('instructions').value});
 $('save').onclick=async()=>{
   const d=values();
   if(d.visionLive&&(!p.visionLive||p.base!==d.base||p.model!==d.model)&&!confirm('Autorizar o envio automático das vistas do Ultra ao modelo '+d.model+' neste perfil? Pode haver cobrança.'))return;
   if(caps?.output&&d.limit>caps.output)return toast('Saída acima do máximo informado pela API.');
   if((!$('steps').value||!Number.isSafeInteger(d.steps)||d.steps<0))return toast('Use um inteiro ou 0 para modo contínuo.');
   if((d.steps===0||d.steps>100)&&d.steps!==p.steps&&!confirm('Essa tarefa poderá continuar por muito tempo. O uso de modelos pagos gera custos. Salvar?'))return;
   if(!d.key&&!p.ready&&d.auth!=='Nenhuma')return toast('Cole sua chave de API.');
   if(chat&&(name!==S.active||p.base!==d.base)&&!confirm('Enviar o histórico recente ao novo provedor ao continuar esta conversa?'))return;
   sync(await call('save',d));sheet.close();toast('Perfil salvo · '+d.name)
 };
 $('load').onclick=async e=>{
   const b=e.currentTarget;b.disabled=true;b.textContent='Consultando…';
   try{
     const models=await call('models',values());if(!b.isConnected)return;
     $('catalog').innerHTML=opts(models);
     $('found').innerHTML=field('filter',models.length+' modelos disponíveis','','search','placeholder="Filtrar por nome"')+'<div id="results"></div>';
     const filter=()=>{const matches=models.filter(s=>s.toLowerCase().includes($('filter').value.toLowerCase())).slice(0,80);
      $('results').innerHTML=matches.map(m=>`<button class="tile">${esc(m)}</button>`).join('');
      [...$('results').children].forEach((el,i)=>el.onclick=()=>{$('mid').value=matches[i];bill();$('found').replaceChildren();$('mid').scrollIntoView({block:'center'})})};
     $('filter').oninput=filter;filter()
   }finally{b.disabled=false;b.textContent='Consultar modelos'}
 };
 if($('remove'))$('remove').onclick=async()=>{if(confirm('Remover as configurações e a chave salvas para '+name+'?')){sync(await call('remove',{name}));settings()}}
}
$('model').onclick=$('connect').onclick=()=>$('mode').value==='oc'?ocPanel():settings();
function security(){
 openPanel('Limites da sandbox',`<h3>Uma pasta para os projetos</h3><p>O agente usa apenas arquivos em <code>~/Lume</code>. Só o projeto ativo fica disponível em cada conversa. Links e arquivos ocultos ficam de fora.</p>
 <h3>Você escolhe o acesso</h3><p><b>Conversa</b> não lê arquivos por conta própria. <b>Leitura</b> permite buscar, ler e validar JSON. <b>Agente</b> também propõe edições. Nos modos Autônomo e Equipe, textos e recursos gerados podem ser gravados sem nova pergunta após o checkpoint inicial. Ações externas ainda exigem aprovação.</p>
 <h3>Internet sob aprovação</h3><p>Web permite abrir URLs HTTPS públicas após sua confirmação. O chat sempre envia suas mensagens, imagens selecionadas e resultados das ferramentas ao provedor. Remova segredos antes de importar.</p>
 <h3>Limite do isolamento</h3><p>O Lume controla as ferramentas da IA. Sem shell livre. Motores opcionais usam ações predefinidas. Outros processos do mesmo Termux podem ter acesso aos seus dados. Não compartilhe o link de acesso.</p>`)
}
$('security').onclick=security;
function menu(){
 openPanel('Lume '+S.version,`<input id="search" type="search" aria-label="Buscar no projeto" maxlength="100" placeholder="Buscar título ou mensagem…" autocomplete="off"><div id="matches"></div>${tick2('followChat','Rolagem automática',follow)}${S.mobile?nav('updateApp','retry','Verificar atualizações')+nav('offApp','moon','Encerrar serviço do Lume'):''}${nav('openEngine','code','OpenCode · motor local')}${nav('routine','spark','Brasa · rotinas e avisos')}${nav('boardMenu','pulse','Tarefas e sessões')}${nav('teamMenu','spark','Equipe e notificações')}${nav('skillsMenu','list','Biblioteca de habilidades')}${nav('projects','folder','Projetos e permissões')}${nav('games','roblox','Roblox e repositórios')}${nav('art','box','Blender e GLB')}${nav('snaps','retry','Checkpoints')}${nav('newchat','compose','Nova conversa')}${nav('explore','folder','Arquivos do projeto')}${nav('providers','key','Provedores e modelos')}${nav('log','pulse','Atividade e uso')}${nav('dark','moon','Alternar tema')}${nav('limits','shield','Como funciona a sandbox')}<hr>
 <h3>Conversas</h3><div id="history"></div>`,'menu');
 $('followChat').onchange=async e=>{const val=e.target.checked;await call('follow',{value:val});follow=val;bottom()};
 $('openEngine').onclick=ocPanel; $('routine').onclick=brasaPanel;
 if(S.mobile)$('updateApp').onclick=()=>window.LumeAndroid.checkVersion(secret);
 if(S.mobile)$('offApp').onclick=()=>{if(confirm('Encerrar o Lume e interromper tarefas em andamento?'))window.LumeAndroid.closeSession(secret)};
 $('boardMenu').onclick=board;$('teamMenu').onclick=teamPanel;$('skillsMenu').onclick=skillsPanel;
 $('projects').onclick=projectsPanel;$('games').onclick=robloxPanel;$('art').onclick=scenePanel;$('snaps').onclick=snapPanel;$('newchat').onclick=newChat;$('explore').onclick=files;$('providers').onclick=()=>settings();$('log').onclick=activity;$('limits').onclick=security;
 $('dark').onclick=()=>{const d=!document.documentElement.classList.contains('dark');theme(d);S.dark=d;call('theme',{dark:d});localStorage.setItem('theme',d?'dark':'light')};
 const search=$('search'),matches=$('matches');
 let seq=0,delay;
 const fold=x=>x.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase('pt-BR');
 function list(){
   const n=++seq,q=search.value.trim();
   clearTimeout(delay);
   const render=(out,rows)=>{
     out.innerHTML=rows.map(c=>`<div class="row"><button class="tile result">${ico('chat',18)}<span><b class="clip">${esc(c.title)}</b>${c.snippet?`<small>${esc(c.snippet)}</small>`:''}</span></button><button aria-label="Opções" style="flex:0">•••</button></div>`).join('');
     [...out.children].forEach((el,i)=>{el.firstElementChild.onclick=()=>choose(rows[i].id,rows[i].turnId);el.lastElementChild.onclick=()=>manage(rows[i])})
   };
   $('history').hidden=!!q;
   if(!q){
     matches.replaceChildren();render($('history'),S.chats);
     if(!S.chats.length)$('history').innerHTML='<p class="hint">Nenhuma conversa.</p>';
     return
   }
   const draw=(hits,info)=>{
     const byId=new Map(hits.map(h=>[h.id,h]));
     const rows=S.chats.filter(c=>byId.has(c.id)||fold(c.title).includes(fold(q))).map(c=>({...c,...byId.get(c.id)}));
     render(matches,rows);
     const label=document.createElement('p');label.className='hint';label.textContent=rows.length+' resultado(s) · '+info;matches.append(label)
   };
   draw([],q.length<2?'Digite mais para buscar mensagens.':'Buscando nas mensagens…');
   if(q.length<2)return;
   delay=setTimeout(async()=>{
     if(n!==seq||view!=='menu'||search!==$('search'))return;
     try{
       const hits=await call('search_chats',{query:q});
       if(n===seq&&view==='menu'&&search===$('search'))draw(hits,'Títulos e mensagens recentes deste projeto.')
     }catch(e){if(n===seq&&view==='menu'&&search===$('search'))draw([],'Busca de mensagens indisponível.')}
   },260)
 }
 search.oninput=list;list()
}
async function manage(c){
 openPanel('Conversa',`<label class="field">Título<input id="rename" value="${esc(c.title)}"></label><div class="row">${btn('ren','Renomear','primary')}${btn('export','Exportar .md')}</div>${btn('forget','Excluir conversa','danger')}`);
 $('ren').onclick=async()=>{await call('rename',{chat:c.id,title:$('rename').value});sync(await call('status'));menu()};
 $('export').onclick=async()=>{
   const a=await call('turns',{chat:c.id});
   saveFile('Conversa.md',new Blob(['# '+c.title+'\n\n'+a.map(t=>'## Você\n\n'+t.user+'\n\n## '+t.model+'\n\n'+t.answer+'\n'+t.error).join('\n\n')],{type:'text/markdown'}))
 };
 $('forget').onclick=async()=>{if(confirm('Excluir esta conversa? Os arquivos serão mantidos.')){await call('forget',{chat:c.id});drafts.delete(draftId(S.project,c.id));if(c.id===chat){$('prompt').value='';images=[]}sync(await call('status'));if(c.id===chat)newChat();else menu()}}
}
$('menu').onclick=menu;
async function files(){
 const r=await call('files'),all=r.files;
 openPanel('Arquivos',`<div class="small">${esc(S.project)} · ${all.length} arquivos · ${shortSize(all.reduce((s,f)=>s+f.size,0))} de 128 MiB</div>
 <div class="row">${btn('import','Importar','primary','plus')}${btn('create','Novo arquivo','secondary','file')}</div>
 <input type="search" id="filter" placeholder="Buscar na pasta"><div id="listfiles"></div>
 <div class="row">${btn('zip','Baixar projeto .zip','secondary','download')}</div>
 <div class="hint">Importe arquivos de até 24 MiB. A IA pode ler os textos desta pasta nos modos Agente e Leitura. Para enviar imagens, selecione o arquivo e toque em Anexar.</div>
 <h3>Últimas alterações</h3><div id="edits"></div>`,'files');
 $('import').onclick=()=>$('upload').click();$('create').onclick=()=>editor();$('zip').onclick=()=>download();
 function list(){
   const a=all.filter(i=>i.path.toLowerCase().includes($('filter').value.toLowerCase()));
   $('listfiles').innerHTML=tree(a)||'<p class="hint">Nenhum arquivo encontrado.</p>';
   $('listfiles').querySelectorAll('button[data-file]').forEach(e=>e.onclick=()=>asset(a[+e.dataset.file].path))
 }
 $('filter').oninput=list;list();
 const paths=[...new Set(r.edits.map(x=>x.path))];
 $('edits').innerHTML=paths.map(p=>`<button class="tile">${ico('retry',18)}<span>${esc(p)}</span><small>Desfazer</small></button>`).join('')||'<p class="hint">Nenhuma edição.</p>';
 [...$('edits').children].forEach((e,i)=>e.onclick=async()=>{if(confirm('Desfazer a última alteração de '+paths[i]+'? Se foi uma criação, o arquivo será removido.')){await call('undo',{path:paths[i]});await files();toast('Alteração desfeita.')}})
}
$('plus').onclick=$('folder').onclick=files;
$('upload').onchange=async e=>{
 let count=0,failures=[];
 for(const f of e.target.files){
   try{
     if(f.size>25165824)throw new Error('Acima de 24 MiB.');
     const data=await new Promise((ok,no)=>{let reader=new FileReader();reader.onload=()=>ok(reader.result.split(',')[1]);reader.onerror=no;reader.readAsDataURL(f)});
     await call('upload',{path:f.name,data});count++
   }catch(ex){failures.push(f.name+' · '+ex.message)}
 }
 e.target.value='';await files();toast(count+' importado(s). '+failures.slice(0,2).join(' '))
};
async function editor(path=''){
 let d={text:'',hash:'-'},warning='';
 if(path)try{d=await call('open',{path})}catch(e){warning=e.message}
 const image=/\.(png|jpe?g|webp)$/i.test(path);
 openPanel(path?'Arquivo':'Criar arquivo',`<label class="field">Caminho<input id="filename" ${path?'readonly':''} value="${esc(path)}" placeholder="src/arquivo.js"></label>
 ${warning?`<p>${esc(warning)}</p>`:'<label class="field">Texto UTF-8<textarea class="code" id="source" spellcheck="false"></textarea></label>'}
 <div class="row">${btn('back','Voltar')}${!warning?btn('write','Salvar','primary'):''}${path?btn('download','Baixar'):''}</div>
 ${path?`<div class="row">${btn('attach',image?'Anexar imagem':'Citar na mensagem','secondary','plus')}${!warning?btn('delete','Excluir','danger'):''}</div>`:''}`,'editor');
 $('back').onclick=files;
 if(!warning){
   $('source').value=d.text;
   decorateEditor(path,d);
   $('write').onclick=async()=>{await call('edit',{path:$('filename').value,text:$('source').value,hash:d.hash});await files();toast('Salvo.')};
   if(path)$('delete').onclick=async()=>{if(confirm('Excluir '+path+'?')){await call('delete',{path,hash:d.hash});await files()}}
 }
 if(path){
   $('download').onclick=()=>download(path);
   $('attach').onclick=()=>{
      if(image){if(images.length>=3)return toast('Até três imagens por mensagem.');if(!images.includes(path))images.push(path);paintImages()}
      else{if($('mode').value==='chat'){$('mode').value='read';modeSize()}$('prompt').value+=' '+JSON.stringify(path)+' ';resize()}
      sheet.close();$('prompt').focus()
   }
 }
}
function paintImages(){
 $('attachments').innerHTML=images.map(p=>`<button class="tag">${esc(p)} ${ico('close',14)}</button>`).join('');
 [...$('attachments').children].forEach((e,i)=>e.onclick=()=>{images.splice(i,1);paintImages()})
}
function eventHTML(a,expanded=false){
 return a.map(e=>`<details ${expanded||e.label==='plano'?'open':''}><summary class="${e.status==='warn'?'error':''}">${e.status==='warn'?'!':'✓'} ${esc(e.label)} <small>· ${e.ms!=null?esc(e.ms)+' ms':'aos '+esc(e.sec)+' s'}</small></summary><pre>${esc(e.detail)}</pre></details>`).join('')
}
function activity(){
 const a=current?[...turns,current.t]:turns;
 openPanel('Atividade',`<div class="hint">${a.reduce((sum,t)=>sum+(t.requests??t.step),0)} chamadas · ${a.reduce((sum,t)=>sum+t.tokens,0).toLocaleString('pt-BR')} tokens informados pela API</div>
 ${current?`<div class="running">${esc(current.current)}</div>`:''}
 ${a.slice().reverse().map(t=>`<h3>${esc(t.user.slice(0,90))}</h3><div class="hint">${esc(t.provider)} · ${esc(t.model)}<br>${new Date(t.stamp*1000).toLocaleString('pt-BR')} · ${t.requests??t.step} chamadas · ${t.duration??'…'} s</div>${eventHTML(t.events)}${t.error?`<p class="error">${esc(t.error)}</p>`:''}`).join('')||'<p>As chamadas, leituras, consultas e edições desta conversa aparecem aqui.</p>'}`,'activity')
}
$('activity').onclick=activity;
function format(text){
 return text.split('```').map((s,i)=>{
   if(i%2){
      let pos=s.indexOf('\n');if(pos<0||pos>35)pos=0;
      return `<div class="codebar">${esc(s.slice(0,pos)||'Código')}<button class="copycode">${ico('copy',16)} Copiar</button></div><pre>${esc(s.slice(pos?pos+1:0))}</pre>`
   }
   return esc(s).replace(/^#{1,4} (.+)$/gm,'<b>$1</b>').replace(/\*\*([^*\n]+)\*\*/g,'<b>$1</b>').replace(/`([^`\n]+)`/g,'<code>$1</code>')
 }).join('')
}
function turnHTML(t,i,live=false){
 return `<article class="turn"><div class="user">${esc(t.user)}${t.images.length?`<div class="small">${t.images.map(esc).join(' · ')}</div>`:''}</div>
 <div class="who">${ico('spark',18)}Lume · ${esc(t.role||'Agente')} <span class="small">· ${esc(friendly(t.model))}</span></div>
 ${eventHTML(t.events)}${(t.notes||[]).map(n=>`<div class="user">${esc(n)}</div>`).join('')}${fileCards(t)}<div class="answer">${format(t.answer)}</div>
 ${t.error?`<p class="error">${esc(t.error)}</p>`:''}
 ${live?'<div class="running"></div><details id="thinking" hidden><summary>Raciocínio do provedor</summary><pre id="thought"></pre></details><pre id="arguments" hidden></pre><div id="part" class="answer"></div><div id="pending"></div>':`<div class="tools"><button aria-label="Copiar resposta" data-copy="${i}">${ico('copy')}</button><button aria-label="Reutilizar mensagem" data-reuse="${i}">${ico('retry')}</button>${esc(t.duration)} s · ${t.requests??t.step} chamadas ${usageText(t)}</div>`}</article>`
}
async function copy(s){await navigator.clipboard.writeText(s);toast('Copiado.')}
scrollbox.onclick=e=>{
 let b=e.target.closest('button');if(!b)return;
 if(b.matches('.copycode'))copy(b.parentElement.nextElementSibling.textContent);
 if(b.dataset.copy)copy(turns[+b.dataset.copy].answer);
 if(b.dataset.reuse){let t=turns[+b.dataset.reuse];if(t.role==='Blender'&&!busy)studioOpen();$('prompt').value=t.user;images=t.images.slice();paintImages();resize();$('prompt').focus()}
};
let follow=false;
$('jumpEnd').onclick=()=>{scrollbox.scrollTop=scrollbox.scrollHeight};
const grants=new Set();
function bottom(){if(follow)scrollbox.scrollTop=scrollbox.scrollHeight}
function paint(){
 const savedScroll=scrollbox.scrollTop;
 $('empty').hidden=!!turns.length||busy;
 $('thread').innerHTML=turns.map((t,i)=>turnHTML(t,i)).join('');
 hydrate($('thread'));$('live').replaceChildren();shown='';actionId='';if(follow)bottom();else scrollbox.scrollTop=savedScroll
}
function working(value){
 busy=value;$('livebar').hidden=!value;$('stats').textContent='Conectando…';$('send').innerHTML=ico('up');$('prompt').placeholder=value?'Oriente o agente enquanto trabalha…':'Peça algo ao Lume…'
}
function renderJob(j){ meter(j.quota);
 const near=scrollbox.scrollHeight-scrollbox.scrollTop-scrollbox.clientHeight<110;
 let tag=[j.id,j.t.step,j.t.events.length,j.t.events.at(-1)?.sec,j.t.files?.length,j.t.notes?.length].join('-');
 if(tag!==shown){$('live').innerHTML=turnHTML(j.t,0,true);shown=tag;actionId='';hydrate($('live'))}
 $('live').querySelector('.running').textContent=j.current;
 liveText(j);
 const p=j.pending;
 if(p&&p.id!==actionId){
    actionId=p.id;
    $('pending').innerHTML=`<div class="pending"><b>${esc(p.title)}</b><div dir="ltr">${esc(p.target)}</div><pre dir="ltr">${esc(p.preview)}</pre><div class="row">${btn('deny','Recusar')}${btn('approve','Permitir uma vez','primary')}</div></div>`;
    const decide=async ok=>{await call('decide',{id:j.id,request:p.id,ok});if(current?.id===j.id&&actionId===p.id)$('pending')?.replaceChildren()};
    $('deny').onclick=()=>decide(false);$('approve').onclick=()=>decide(true);
    if(view==='activity')sheet.close();bottom()
 }else if(!p&&actionId){$('pending').replaceChildren();actionId=''}
 if(near)bottom();
 if(view==='activity'&&Date.now()-lastRender>2500){lastRender=Date.now();let pos=sheet.scrollTop;activity();sheet.scrollTop=pos}
}
let generation=0;
async function poll(gen=generation){
 clearTimeout(jobTimer);
 try{
  let j=await call('poll',{chat});
  if(gen!==generation)return;
  if(!j.id||j.done){
    const [a,s]=await Promise.all([call('turns',{chat}),call('status')]);
    if(gen!==generation)return;
    turns=a;sync(s);current=null;working(false);paint();refreshBoard();if(view==='activity')activity();return
  }
  current=j;renderJob(j);await followStream(j,gen);
 }catch(e){if(gen===generation&&e.name!=='AbortError')toast('Reconectando…')}
 if(gen===generation&&busy)jobTimer=setTimeout(()=>poll(gen),450)
}
async function choose(id,turnId){
 remember();
 const gen=++generation;
 shown='';actionId='';
 connection?.abort();clearTimeout(jobTimer);
 if(sheet.open)sheet.close();
 scrollbox.scrollTop=0;chat=id;current=null;working(false);turns=[];restoreDraft();paint();
 if(id){
   const [t,j]=await Promise.all([call('turns',{chat:id}),call('poll',{chat:id})]);
   if(gen!==generation)return;
   turns=t;working(!!j.id);paint();
   const role=j.t?.role||t.at(-1)?.role;
   if(role==='Blender')studioOpen();else if(role&&studioOn)studioClose();
   if(j.id){current=j;renderJob(j);poll(gen)}
   if(turnId){
     const row=$('thread').children[t.findIndex(x=>x.turnId===turnId)];
     if(row){row.classList.add('found');row.scrollIntoView({block:'start'});setTimeout(()=>row.classList.remove('found'),4500)}
   }
 }
 refreshBoard()
}
async function newChat(){
 if(updating)return;
 studioClose();
 const next=await call('fresh');
 sync(next);await choose('');
 toast('Pasta exclusiva · '+S.project+' · edições locais automáticas.')
}
$('new').onclick=newChat;
async function submit(){
 if(busy&&studioOn&&current?.t?.role!=='Blender')return toast('A tarefa atual é do chat comum. Aguarde ou feche o editor para orientá-la.');
 if(updating)return;
 if(composeProject!==S.project)return toast('Reabra a conversa no projeto atual.');
 const isOc=$('mode').value==='oc';
 if(isOc&&(!S.oc?.model||!S.oc?.installed))return ocPanel();
 if(!isOc&&!active().ready&&!busy)return settings();
 if((isOc||$('mode').value==='restricted')&&(studioOn||images.length||$('web').getAttribute('aria-pressed')==='true'))return toast('Feche o estúdio, remova imagens e desligue Web. Este modo é de texto.');
 const prompt=$('prompt').value.trim();if(!prompt)return $('prompt').focus();
 const mode=$('mode').value;
 if(!busy&&!studioOn&&(mode==='dev'||(mode==='auto'&&!S.isolated))){
   const key=JSON.stringify([S.project,mode,S.active]);
   if(!grants.has(key)){
     if(!confirm((mode==='dev'?'A equipe poderá usar os perfis configurados e compartilhar os arquivos lidos. ':'')+'Permitir edições automáticas neste projeto até recarregar esta aba?'))return;
     grants.add(key)
   }
 }
 updating=true;
 const gen=generation,from=draftId(composeProject,chat),sent=$('prompt').value,paths=JSON.stringify(images);
 const consume=()=>{
    const d=drafts.get(from);
    if(d?.text===sent&&JSON.stringify(d.images)===paths)drafts.delete(from);
    if(draftId(composeProject,chat)===from&&$('prompt').value===sent&&JSON.stringify(images)===paths){
      $('prompt').value='';images=[];paintImages();resize()
    }
 };
 try{
   if(busy){
     if(!current)return toast('Aguarde a conexão.');
     await call('steer',{id:current.id,text:prompt,images});
     consume();if(gen===generation)toast('Orientação recebida para a próxima etapa.')
     return
   }
   const r=await call('start',{chat,prompt,images,mode,studio:studioOn,web:$('web').getAttribute('aria-pressed')==='true'});
   if(!S.chats.some(c=>c.id===r.chat))S.chats.unshift({id:r.chat,title:prompt.slice(0,64)});
   consume();if(gen!==generation)return refreshBoard();
   chat=r.chat;working(true);$('empty').hidden=true;bottom();poll(gen);refreshBoard()
 }finally{updating=false}
}
$('halt').onclick=()=>current&&call('stop',{id:current.id});
$('send').onclick=submit;
function resize(){let p=$('prompt');p.style.height='auto';p.style.height=(p.scrollHeight+2)+'px'}
$('prompt').oninput=resize;
$('prompt').onkeydown=e=>{if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)&&!busy){e.preventDefault();submit()}};
function reflectEngine(){
 const mode=$('mode').value,oc=mode==='oc',limited=oc||mode==='restricted';
 $('ocMenu').classList.toggle('selected',oc);
 $('web').hidden=limited;$('plus').hidden=limited;
 if(limited)$('web').setAttribute('aria-pressed','false');
 if(S){
 $('modelname').textContent=oc?(S.oc?.model||'Configurar OpenCode'):friendly(active().model);
 $('model').title=oc?'OpenCode':S.active;
 $('connect').hidden=oc||active().ready;
 }
}
function modeSize(){reflectEngine();$('mode').style.width=({oc:94,restricted:76,work:51,dev:52,auto:75,read:50,chat:67})[$('mode').value]+'px'}
$('mode').onchange=()=>{modeSize();if($('mode').value==='oc')return ocPanel();toast(({restricted:'Apenas esta mensagem, sem arquivos, histórico ou ferramentas.',dev:'O coordenador pode criar agentes paralelos.',auto:'Edições locais automáticas com checkpoint.',work:'A IA pode propor alterações para você aprovar.',read:'A IA pode ler os textos do projeto.',chat:'Sem ferramentas de arquivos.'})[$('mode').value])};
function web(v){$('web').setAttribute('aria-pressed',String(v));toast(v?'Cada URL pede sua autorização.':'Consultas a páginas desativadas.')}
$('web').onclick=()=>web($('web').getAttribute('aria-pressed')!=='true');
document.querySelectorAll('#ideas button').forEach((b,i)=>b.onclick=()=>{if(i===3)web(true);const edit=S.isolated?'auto':'work';$('mode').value=[edit,'read',edit,'chat'][i];modeSize();$('prompt').value=b.dataset.p;resize();$('prompt').focus()});
async function init(){
 try{
   sync(await call('status'));
   follow=!!S.follow;
   if(S.running||S.recent)await choose(S.running||S.recent);else await refreshBoard();
   if(S.desktop)await studioOpen();setInterval(()=>{if(!document.hidden)refreshBoard().catch(()=>{})},2300)
 }catch(e){openPanel('Link de acesso',`<p>${esc(e.message)}</p><p>Abra o endereço completo que apareceu ao executar <code>lume</code>, incluindo a parte depois de #.</p>`)}
}
window.addEventListener("DOMContentLoaded",init);
