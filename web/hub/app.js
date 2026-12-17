const $ = (id) => document.getElementById(id);
const labels = {egg:'Huevo',baby:'Sparkmon',rookie:'Firemon',champion:'Flamemon',ultimate:'Dragfiremon'};
const actions = {idle:'Reposo',walk:'Caminar',eat:'Comer',sleep:'Dormir',hatch:'Eclosión',punch:'Golpe',cast:'Llama',evolution:'Evolución',hit:'Impacto',hurt:'Daño',block:'Guardia',dodge:'Esquivar',happy:'Alegría',sad:'Tristeza',tired:'Cansancio',angry:'Enojo',hit_react:'Reacción'};
let data, stage, clip, atlas, start=0, paused=false, generation=0;
let devicePort=null, deviceReader=null, lastStatus=null, installBusy=false;
const CHUNK=4096;

function tab(name){for(const [key,id] of [['catalog','catalog'],['import','import'],['device','device-view'],['create','create']])$(id).hidden=key!==name;document.querySelectorAll('[data-tab]').forEach(b=>{b.classList.toggle('active',b.dataset.tab===name);b.setAttribute('aria-current',b.dataset.tab===name?'page':'false');});}
document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>tab(b.dataset.tab));
$('device').onclick=()=>tab('device');
const hasSerial='serial' in navigator;
$('serial-support').textContent=hasSerial?'Web Serial disponible. STATUS consulta capacidad; INSTALL escribe solo staging/packages.':'Web Serial no está disponible. Usa Chrome o Edge en computadora para conectar la placa.';
$('connect-device').disabled=!hasSerial;

function bytes(n){if(n<1024)return `${n} B`;if(n<1048576)return `${(n/1024).toFixed(1)} KiB`;return `${(n/1048576).toFixed(2)} MiB`;}
function setInstallEnabled(on){
  $('install-pack').disabled=!on;
  $('install-device').disabled=!on;
  $('install-hint').textContent=on?'Piloto listo para transferir. No añade otra mascota a Collection.':'Piloto de definición: no añade otra mascota a Collection.';
}
function setDeviceState(title, connected){
  $('device-title').textContent=title;
  $('device-dot').classList.toggle('connected',connected);
  $('connect-device').hidden=connected;
  $('disconnect-device').hidden=!connected;
  if(!connected){lastStatus=null;setInstallEnabled(false);}
}
async function parseBoardLine(line){
  const response=await fetch('/api/hub/parse',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({line})});
  const result=await response.json();
  if(!response.ok)throw Error(result.error||'Respuesta no válida');
  return result;
}
async function readHubLine(port, timeoutMs=8000){
  const decoder=new TextDecoder();let buffer='';
  const reader=port.readable.getReader();deviceReader=reader;const deadline=Date.now()+timeoutMs;
  try{
    while(Date.now()<deadline){
      const remaining=deadline-Date.now();let timer;
      const outcome=await Promise.race([reader.read(),new Promise(resolve=>{timer=setTimeout(()=>resolve({timeout:true}),remaining);})]);
      clearTimeout(timer);
      if(outcome.timeout){await reader.cancel();break;}
      const{value,done}=outcome;if(done)break;buffer+=decoder.decode(value,{stream:true});
      while(buffer.includes('\n')){
        const idx=buffer.indexOf('\n');
        const line=buffer.slice(0,idx).replace(/\r$/,'');
        buffer=buffer.slice(idx+1);
        const parsed=await parseBoardLine(line);
        if(parsed.ignored)continue;
        return parsed;
      }
    }
    throw Error('La placa no respondió a tiempo. ¿Firmware con enlace Hub / INSTALL cargado?');
  }finally{try{reader.releaseLock();}catch(_){}deviceReader=null;}
}
async function writeSerial(port, bytesOrText){
  const writer=port.writable.getWriter();
  try{
    const payload=typeof bytesOrText==='string'?new TextEncoder().encode(bytesOrText):bytesOrText;
    await writer.write(payload);
  }finally{writer.releaseLock();}
}
function toB64(u8){
  let s='';const step=0x8000;
  for(let i=0;i<u8.length;i+=step)s+=String.fromCharCode(...u8.subarray(i,i+step));
  return btoa(s);
}
async function sha256Hex(u8){
  const hash=await crypto.subtle.digest('SHA-256', u8);
  return [...new Uint8Array(hash)].map(b=>b.toString(16).padStart(2,'0')).join('');
}
async function disconnectDevice(){
  try{if(deviceReader)await deviceReader.cancel();}catch(_){}
  try{if(devicePort)await devicePort.close();}catch(_){}
  devicePort=null;setDeviceState('Sin conexión',false);
  $('device-status').textContent='Desconectado. Respaldo sigue cerrado.';
}
$('disconnect-device').onclick=disconnectDevice;
$('connect-device').onclick=async()=>{
  if(!hasSerial)return;
  $('device-status').textContent='Elige el puerto USB de la T-Display…';
  try{
    const port=await navigator.serial.requestPort();
    await port.open({baudRate:115200});
    devicePort=port;
    await writeSerial(port,'HUB STATUS\n');
    const status=await readHubLine(port);
    if(!status.ok){
      await disconnectDevice();
      $('device-status').textContent=`La placa respondió error: ${status.code||'desconocido'}. Instalación no disponible.`;
      return;
    }
    lastStatus=status;
    setDeviceState('Conectado · listo para instalar',true);
    setInstallEnabled(true);
    const free=status.fs_total-status.fs_used;
    $('device-status').textContent=`Protocolo ${status.protocol} · manifiesto ${status.manifest} · heap libre ${bytes(status.heap_free)} (mín ${bytes(status.heap_min)}) · flash ${bytes(status.flash)} · LittleFS ${bytes(status.fs_used)} / ${bytes(status.fs_total)} (libre ${bytes(free)}).`;
  }catch(e){
    await disconnectDevice();
    $('device-status').textContent=e&&e.name==='NotFoundError'?'No se eligió puerto.':(e.message||String(e));
  }
};

async function installPilotPack(){
  if(!devicePort||!lastStatus||installBusy)return;
  installBusy=true;setInstallEnabled(false);
  const statusEl=$('device-status');
  try{
    statusEl.textContent='Descargando paquete piloto…';
    const packResp=await fetch('/api/vpetpack/pilot');
    if(!packResp.ok)throw Error('No se pudo obtener el paquete piloto');
    const pack=new Uint8Array(await packResp.arrayBuffer());
    statusEl.textContent='Validando paquete en host…';
    const validate=await fetch('/api/vpetpack/validate',{
      method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({pack_b64:toB64(pack),fs_total:lastStatus.fs_total,fs_used:lastStatus.fs_used})
    });
    const report=await validate.json();
    if(!validate.ok)throw Error(report.error||'Paquete rechazado');
    if(!report.budget||!report.budget.ok)throw Error('Sin espacio suficiente en LittleFS para staging+reserva');
    const digest=await sha256Hex(pack);
    statusEl.textContent=`Instalando ${report.id} ${report.version} (${bytes(pack.length)})…`;
    await writeSerial(devicePort,`HUB INSTALL BEGIN id=${report.id} ver=${report.version} bytes=${pack.length} sha256=${digest}\n`);
    const began=await readHubLine(devicePort,15000);
    if(!began.ok||began.install!=='begin')throw Error(`BEGIN falló: ${began.code||began.install||'?'}`);
    for(let offset=0;offset<pack.length;offset+=CHUNK){
      const slice=pack.subarray(offset,Math.min(offset+CHUNK,pack.length));
      const chunkSha=await sha256Hex(slice);
      await writeSerial(devicePort,`HUB INSTALL CHUNK off=${offset} len=${slice.length} sha256=${chunkSha}\n`);
      await writeSerial(devicePort,slice);
      const ack=await readHubLine(devicePort,20000);
      if(!ack.ok||ack.install!=='chunk')throw Error(`CHUNK @${offset} falló: ${ack.code||'?'}`);
      statusEl.textContent=`Instalando… ${Math.min(100,Math.round(100*(offset+slice.length)/pack.length))}%`;
    }
    await writeSerial(devicePort,'HUB INSTALL COMMIT\n');
    const done=await readHubLine(devicePort,20000);
    if(!done.ok||done.install!=='activated')throw Error(`COMMIT falló: ${done.code||done.install||'?'}`);
    statusEl.textContent=`Paquete piloto ${done.id} ${done.version} transferido. No añade otra mascota a Collection.`;
    setInstallEnabled(true);
  }catch(e){
    try{if(devicePort){await writeSerial(devicePort,'HUB INSTALL ABORT\n');await readHubLine(devicePort,5000);}}catch(_){}
    statusEl.textContent=e.message||String(e);
    setInstallEnabled(!!devicePort&&!!lastStatus);
  }finally{installBusy=false;}
}
$('install-pack').onclick=()=>{if(!devicePort){tab('device');$('device-status').textContent='Conecta la placa primero, luego instala.';return;}installPilotPack();};
$('install-device').onclick=installPilotPack;
$('download-pack').onclick=async()=>{
  const button=$('download-pack');button.disabled=true;
  try{
    const response=await fetch('/api/vpetpack/pilot');
    if(!response.ok)throw Error('No se pudo descargar el paquete piloto.');
    const url=URL.createObjectURL(await response.blob());
    const link=document.createElement('a');link.href=url;link.download='firemon-pilot.vpetpack';
    document.body.append(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
    $('install-hint').textContent='Piloto descargado. La incorporación de mascotas a Collection sigue pendiente.';
  }catch(e){$('install-hint').textContent=e.message||String(e);}
  finally{button.disabled=false;}
};

async function loadClip(){const token=++generation;atlas=null;clip=stage.clips[$('action').value];const img=new Image();img.onload=()=>{if(token!==generation)return;atlas=img;start=performance.now();$('preview-error').textContent='';};img.onerror=()=>{if(token===generation)$('preview-error').textContent='Vista previa no disponible.';};img.src=`/api/preview?role=${encodeURIComponent(stage.role)}&action=${encodeURIComponent($('action').value)}`;}
function selectStage(role){stage=data.stages.find(s=>s.role===role);$('pet-name').textContent=stage.name;document.querySelectorAll('[data-role]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.role===role)));$('action').replaceChildren(...stage.actions.map(a=>new Option(actions[a]||a,a)));loadClip();}
$('action').onchange=loadClip;
$('pause').onclick=()=>{paused=!paused;$('pause').textContent=paused?'Reanudar':'Pausar';$('pause').setAttribute('aria-pressed',String(paused));};
let frozen=0;
function draw(now){const canvas=$('sprite'),ctx=canvas.getContext('2d');if(!paused)frozen=now;ctx.clearRect(0,0,canvas.width,canvas.height);if(atlas&&clip){const side=atlas.height;const frame=Math.max(0,Math.floor((frozen-start)/clip.interval_ms))%clip.frames;ctx.imageSmoothingEnabled=false;ctx.drawImage(atlas,frame*side,0,side,side,40,0,240,240);}requestAnimationFrame(draw);}
requestAnimationFrame(draw);
fetch('/api/catalog').then(r=>{if(!r.ok)throw Error('Catálogo no disponible');return r.json();}).then(d=>{data=d;$('definition-id').textContent=d.id;for(const s of d.stages){const b=document.createElement('button');b.textContent=labels[s.role]||s.name;b.dataset.role=s.role;b.onclick=()=>selectStage(s.role);$('stages').append(b);}selectStage('rookie');}).catch(e=>$('preview-error').textContent=e.message);
$('firemon').onclick=()=>selectStage('rookie');
$('file').onchange=async()=>{const file=$('file').files[0];if(!file)return;const target=$('import-result');target.className='result';target.textContent='Validando…';try{if(file.size>65536)throw Error('El archivo supera el límite de 64 KiB.');const response=await fetch('/api/validate',{method:'POST',headers:{'Content-Type':'application/json'},body:await file.text()});const result=await response.json();if(!response.ok)throw Error(result.error);target.className='result good';const title=document.createElement('h2');title.textContent='Definición válida';const info=document.createElement('p');info.textContent=`${result.id} · ${result.version} · ${result.stages.length} etapas`;const note=document.createElement('p');note.textContent='Validación de metadatos F1 completada. Assets, firma, autoría y espacio en placa no verificados. No es un paquete instalable; no se ha creado ninguna mascota.';const stages=document.createElement('p');stages.textContent=result.stages.map(s=>s.name).join(' → ');target.replaceChildren(title,info,stages,note);}catch(e){target.className='result bad';target.textContent=e.message;}};
