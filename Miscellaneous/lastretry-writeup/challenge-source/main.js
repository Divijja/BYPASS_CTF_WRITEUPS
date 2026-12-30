import {GESTURES,features,recognizeDetailed,recognizeHand,labelFromState,fingerStates,isHandGesture,isDual,ruleFor,SINGLE_HARD,DUAL_EASY,DUAL_HARD} from './gestures.js?v=8';
import {GestureGate,recoveryCredit,RUN_GRACE_MS} from './tracking.js?v=8';
const $=id=>document.getElementById(id), screens=['intro','game','result'];
let handModel,handMethod='detectForVideo',stream,current=null,active=false,inFlight=false,calibrated=false,frameId=0,frameTime=0,lastVideo=-1,trackingFrames=0,handFrames=0,poseFrame=null,poseTime=0,handFrame=null,handTime=0,recoveryMs=0,lastRecoveryTime=0,practiceTarget='palm',actualFps=0,lastFpsAt=0,lastLabAt=0,lastPracticeHit=0,lastDiagnostic=null,attempts=+(localStorage.getItem('lastRetryAttempts')||0),best=+(localStorage.getItem('lastRetryBest')||0),sound=true,ctxAudio,clockOffset=0,roundLength=0,startedAt=0,counting=false,runEpoch=0,bossMasked=false;
const gate=new GestureGate();
let videoFrameMode=false,diagnosticHistory=[],lastDiagnosticTarget=null;
function scheduleFrame(){const v=$('camera');videoFrameMode=typeof v.requestVideoFrameCallback==='function';frameId=videoFrameMode?v.requestVideoFrameCallback(frame):requestAnimationFrame(frame);}
function cancelFrame(){const v=$('camera');if(videoFrameMode&&typeof v.cancelVideoFrameCallback==='function')v.cancelVideoFrameCallback(frameId);else cancelAnimationFrame(frameId);frameId=0;}
const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
function show(id){for(const v of screens)$(v).classList.toggle('hidden',v!==id);window.scrollTo({top:0,behavior:'instant'});}
function soundBeep(type){if(!sound)return;try{ctxAudio??=new (window.AudioContext||window.webkitAudioContext)();const a=ctxAudio.createOscillator(),g=ctxAudio.createGain(),t=ctxAudio.currentTime;a.type=type==='lose'?'sawtooth':'sine';a.frequency.value=type==='lose'?110:type==='good'?660:360;g.gain.setValueAtTime(.045,t);g.gain.exponentialRampToValueAtTime(.001,t+.2);a.connect(g).connect(ctxAudio.destination);a.start();a.stop(t+.22);}catch{}}
$('sound').onclick=()=>{sound=!sound;$('sound').classList.toggle('muted',!sound);$('sound').setAttribute('aria-pressed',String(!sound));};
function art(canvas,gesture,variant='round'){
  if(canvas.hidden)return;
  if(isHandGesture(gesture)){const c=canvas.getContext('2d');c.fillStyle='#20271e';c.fillRect(0,0,canvas.width,canvas.height);drawHandReference(c,canvas.width,canvas.height,gesture);return;}
  const c=canvas.getContext('2d'),W=canvas.width,H=canvas.height;const g=c.createLinearGradient(0,0,W,H);g.addColorStop(0,variant==='fail'?'#351b19':'#303d29');g.addColorStop(.65,'#152017');g.addColorStop(1,'#090e0a');c.fillStyle=g;c.fillRect(0,0,W,H);
  const glow=c.createRadialGradient(W*.48,H*.40,15,W*.48,H*.40,W*.65);glow.addColorStop(0,'#bfca7a38');glow.addColorStop(1,'#03060300');c.fillStyle=glow;c.fillRect(0,0,W,H);
  if(isHandGesture(gesture)){drawHandReference(c,W,H,gesture);return;}
  // Original abandoned-station backdrop: window panes, roots, drifting specks.
  c.globalAlpha=.27;c.strokeStyle='#818c5b';c.lineWidth=2;for(let i=0;i<7;i++){const x=(i+.5)*W/7;c.strokeRect(x-39,H*.05,76,H*.88);}c.globalAlpha=1;
  let seed=19;const rand=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296;};
  for(let j=0;j<22;j++){const x=rand()*W,y=rand()*H;c.strokeStyle=j%3===0?'#b8b76f35':'#52634440';c.lineWidth=1+rand()*3;c.beginPath();c.moveTo(x,0);c.bezierCurveTo(x+40,y*.2,x-100,y*.6,x+30,y);c.stroke();}
  for(let i=0;i<550;i++){c.fillStyle=i%5===0?'#d5cba92b':'#090b0920';c.fillRect(rand()*W,rand()*H,rand()*3+1,rand()*2+1);}
  c.save();c.scale(W,H);const dark='#101a13',outline='#151c13',coat=variant==='fail'?'#79534b':'#858e5d',lit='#b1b78b',skin='#d2b58b';
  const limb=(a,b,d,col,width)=>{c.lineCap='round';c.lineJoin='round';c.beginPath();c.moveTo(...a);c.lineTo(...b);c.lineTo(...d);c.strokeStyle=outline;c.lineWidth=width+.016;c.stroke();c.strokeStyle=col;c.lineWidth=width;c.stroke();c.strokeStyle='#e2dfae28';c.lineWidth=.009;c.stroke();};
  // Figure: patched survival jacket, utility belt and scarf. No copied game assets.
  const shL=[.38,.49],shR=[.62,.49];c.beginPath();c.moveTo(.39,.47);c.lineTo(.61,.47);c.lineTo(.7,.90);c.lineTo(.30,.90);c.closePath();c.fillStyle=coat;c.fill();c.lineWidth=.009;c.strokeStyle=outline;c.stroke();c.fillStyle='#354132';c.fillRect(.46,.5,.08,.40);c.fillStyle='#a5ab7c';c.fillRect(.34,.68,.10,.11);c.fillRect(.56,.68,.10,.11);c.fillStyle='#253421';c.fillRect(.30,.86,.4,.055);c.fillStyle='#c0ae6c';c.fillRect(.475,.865,.05,.04);c.strokeStyle='#c0c58d70';c.lineWidth=.004;c.strokeRect(.345,.69,.09,.08);c.strokeRect(.565,.69,.09,.08);
  c.fillStyle=dark;c.beginPath();c.ellipse(.5,.29,.122,.167,0,0,Math.PI*2);c.fill();c.fillStyle=skin;c.beginPath();c.ellipse(.5,.30,.075,.112,0,0,Math.PI*2);c.fill();c.strokeStyle='#7a6549';c.lineWidth=.006;c.beginPath();c.moveTo(.49,.295);c.lineTo(.49,.33);c.lineTo(.51,.33);c.stroke();c.fillStyle=dark;c.fillRect(.454,.278,.02,.008);c.fillRect(.527,.278,.02,.008);c.strokeStyle='#583e32';c.beginPath();c.moveTo(.473,.36);c.lineTo(.528,.36);c.stroke();c.fillStyle='#3b4935';c.fillRect(.40,.40,.20,.071);c.fillStyle='#bac291';c.fillRect(.42,.416,.16,.015);
  const p=GESTURES[gesture]?.pose||GESTURES.neutral.pose;limb(shL,p[0],p[1],coachColor(coat),.058);limb(shR,p[2],p[3],coachColor(coat),.058);
  for(const q of [p[1],p[3]]){c.fillStyle=skin;c.strokeStyle=outline;c.lineWidth=.007;c.beginPath();c.ellipse(q[0],q[1],.028,.039,0,0,Math.PI*2);c.fill();c.stroke();c.strokeStyle='#b48e67';c.lineWidth=.003;c.beginPath();c.moveTo(q[0]-.009,q[1]-.02);c.lineTo(q[0]-.009,q[1]+.018);c.stroke();}
  c.fillStyle='#dbd9a5';c.fillRect(.38,.54,.047,.035);c.fillStyle=dark;c.fillRect(.389,.552,.028,.013);c.restore();
  c.strokeStyle='#acc08147';c.lineWidth=1;c.strokeRect(16,16,W-32,H-32);c.strokeStyle='#b2ce75';c.lineWidth=3;for(const [x,y,sx,sy]of [[20,20,1,1],[W-20,20,-1,1],[20,H-20,1,-1],[W-20,H-20,-1,-1]]){c.beginPath();c.moveTo(x+sx*29,y);c.lineTo(x,y);c.lineTo(x,y+sy*29);c.stroke();}
  if(variant==='hero'||variant==='fail'||variant==='won'){c.fillStyle='#111813e8';c.fillRect(0,H-88,W,88);c.fillStyle=variant==='fail'?'#ff7868':'#b2ce75';c.font='bold 20px monospace';c.textAlign='center';c.fillText(variant==='hero'?'SURVIVOR  /  UNKNOWN':variant==='fail'?'INFECTION DETECTED':'CLEARANCE APPROVED',W/2,H-50);c.fillStyle='#aab4a0';c.font='12px monospace';c.fillText('CONTAINMENT PROTOCOL 09',W/2,H-28);}
}
function coachColor(col){return col;}
function drawHandReference(c,W,H,id){
  const g=GESTURES[id];
  const hands=g.pair||[id];const count=hands.length;
  c.save();c.scale(W,H);
  for(let n=0;n<count;n++){
    const rule=ruleFor(hands[n]);const gg=GESTURES[hands[n]];
    const x0=count===2?(.025+n*.5):.19,w=count===2?.45:.62;
    c.save();c.translate(x0,.105);c.scale(w,.75);
    const skin='#dfdfd3',line='#292f27',xs=[.30,.43,.57,.70],ends=[.16,.07,.12,.24];
    const contact=rule.pinch?['index','middle','ring','pinky'].indexOf(rule.pinch):-1;
    const contactPoint=contact>=0?[xs[contact]-.035,.46]:null;
    c.fillStyle=skin;c.strokeStyle=line;c.lineWidth=.022;c.beginPath();c.roundRect(.23,.46,.54,.38,.08);c.fill();c.stroke();
    c.fillStyle='#7f8b70';c.beginPath();c.roundRect(.37,.80,.26,.18,.035);c.fill();c.stroke();
    for(let i=0;i<4;i++){
      const x=xs[i],setting=rule.pattern[i+1],up=setting===1;
      c.lineCap='round';c.lineJoin='round';c.beginPath();c.moveTo(x,.49);
      if(i===contact)c.quadraticCurveTo(x+.04,.27,contactPoint[0],contactPoint[1]);else if(up)c.lineTo(x,ends[i]);else c.quadraticCurveTo(x+.03,.35,x+.015,.49);
      c.strokeStyle=line;c.lineWidth=.116;c.stroke();c.strokeStyle=setting===null&&i!==contact?'#999f90':skin;c.lineWidth=.086;c.stroke();
      if(up){c.fillStyle='#b2ce75';c.beginPath();c.arc(x,ends[i],.017,0,Math.PI*2);c.fill();}
    }
    c.beginPath();c.moveTo(.25,.67);
    if(contactPoint)c.quadraticCurveTo(.14,.48,contactPoint[0],contactPoint[1]);else if(rule.pattern[0]===1)c.quadraticCurveTo(.10,.61,.08,.38);else c.quadraticCurveTo(.13,.55,.36,.54);
    c.strokeStyle=line;c.lineWidth=.13;c.stroke();c.strokeStyle=skin;c.lineWidth=.095;c.stroke();
    if(contactPoint){c.strokeStyle='#b2ce75';c.lineWidth=.015;c.beginPath();c.arc(...contactPoint,.074,0,Math.PI*2);c.stroke();c.fillStyle='#d4f7a7';c.beginPath();c.arc(...contactPoint,.025,0,Math.PI*2);c.fill();}
    c.restore();
    if(count===2){c.fillStyle='#cbd6b1';c.textAlign='center';c.font='600 .026px sans-serif';c.fillText(g.ordered?(n===0?'LEFT':'RIGHT'):(n===0?'HAND A':'HAND B'),x0+w/2,.07);
      c.fillStyle='#e4e8d9';c.font=(gg.name.length>15?'600 .024px':'600 .029px')+' sans-serif';c.fillText(gg.name,x0+w/2,.90,w);}
  }
  if(count===2){c.strokeStyle='#acc0816e';c.lineWidth=.004;c.beginPath();c.moveTo(.5,.035);c.lineTo(.5,.94);c.stroke();}
  c.restore();
}
art($('heroArt'),'head','hero');art($('promptArt'),'palm');
function paintStages(done=0,step=0){$('stages').replaceChildren(...Array.from({length:24},(_,i)=>{let s=document.createElement('span');s.className='stage'+(i<done?' done':'')+(i+1===step?' current':'')+(i>=19?' boss':'');return s;}));$('stageText').textContent=`${done} / 24`;}
paintStages();$('best').textContent=String(best).padStart(2,'0');
function clearStable(){gate.reset();$('holdBar').style.width='0%';}
function stopStream(){cancelFrame();stream?.getTracks().forEach(t=>t.stop());stream=null;$('camera').srcObject=null;calibrated=false;lastPracticeHit=0;lastDiagnostic=null;diagnosticHistory=[];lastDiagnosticTarget=null;trackingFrames=0;handFrames=0;poseFrame=null;poseTime=0;handFrame=null;handTime=0;clearStable();}
async function cameraSetup(){
  show('game');$('message').textContent='Requesting camera permission.';$('phase').textContent='Calibration';$('statusTitle').textContent='Show both hands.';$('start').disabled=true;$('start').classList.remove('hidden');$('resetCamera').classList.add('hidden');$('cameraCover').classList.remove('hidden');$('poseTitle').textContent='Awaiting camera';$('instruction').textContent='Show both hands, palms facing the camera.';
  try{
    if(!navigator.mediaDevices?.getUserMedia)throw Error('Camera needs HTTPS or localhost.');stopStream();
    stream=await navigator.mediaDevices.getUserMedia({video:{width:{ideal:1280},height:{ideal:720},frameRate:{ideal:30,max:60},facingMode:'user'},audio:false});
    $('camera').srcObject=stream;await $('camera').play();$('cameraCover').classList.add('hidden');$('cameraStatus').textContent='LIVE';$('message').textContent='Loading tracker…';
    if(!handModel){const {FilesetResolver,HandLandmarker}=await import('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/+esm');const files=await FilesetResolver.forVisionTasks('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm');
      const options={runningMode:'VIDEO',numHands:2,minHandDetectionConfidence:.40,minHandPresenceConfidence:.40,minTrackingConfidence:.42,baseOptions:{modelAssetPath:'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'}};
      try{handModel=await HandLandmarker.createFromOptions(files,{...options,baseOptions:{...options.baseOptions,delegate:'GPU'}});}catch{handModel=await HandLandmarker.createFromOptions(files,options);}
    }
    $('message').textContent='Show both open palms.';lastVideo=-1;frameTime=0;lastFpsAt=0;lastLabAt=0;actualFps=0;handTime=0;handFrame=null;scheduleFrame();
  }catch(err){stopStream();$('cameraStatus').textContent='OFFLINE';$('cameraCover').classList.remove('hidden');$('message').textContent='Camera/model unavailable: '+err.message+' - Check permission and connection, then retry.';$('resetCamera').classList.remove('hidden');$('tracking').textContent='OFFLINE';}
}
$('enable').onclick=cameraSetup;$('resetCamera').onclick=cameraSetup;
const bones=[[0,1],[1,2],[2,3],[3,7],[0,4],[4,5],[5,6],[6,8],[9,10],[11,12],[11,13],[13,15],[12,14],[14,16],[15,17],[15,19],[15,21],[16,18],[16,20],[16,22],[11,23],[12,24],[23,24],[23,25],[25,27],[27,29],[29,31],[24,26],[26,28],[28,30],[30,32]];
const handBones=[[0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],[10,11],[11,12],[9,13],[13,14],[14,15],[15,16],[13,17],[0,17],[17,18],[18,19],[19,20]];
function drawSkeleton(l,hands){const video=$('camera'),canvas=$('overlay'),c=canvas.getContext('2d');if(canvas.width!==video.videoWidth||canvas.height!==video.videoHeight){canvas.width=video.videoWidth;canvas.height=video.videoHeight;}c.clearRect(0,0,canvas.width,canvas.height);const draw=(points,connections,color,confidence)=>{if(!points)return;const valid=p=>p&&(p.visibility??1)>confidence&&(p.presence??1)>confidence;c.strokeStyle=color;c.lineWidth=Math.max(2,canvas.width/400);for(const [a,b]of connections){if(!valid(points[a])||!valid(points[b]))continue;c.beginPath();c.moveTo(points[a].x*canvas.width,points[a].y*canvas.height);c.lineTo(points[b].x*canvas.width,points[b].y*canvas.height);c.stroke();}c.fillStyle=color;for(const p of points){if(!valid(p))continue;c.beginPath();c.arc(p.x*canvas.width,p.y*canvas.height,Math.max(2.5,canvas.width/300),0,Math.PI*2);c.fill();}};draw(l,bones,'#b2ce75b8',.24);for(const h of hands)draw(h,handBones,'#5ee8ff',0);}
const lab=document.createElement('div');lab.className='tracking-lab';
lab.innerHTML='<div id="practiceControls" class="practice-controls"><label for="practiceSelect">Practice gesture</label><select id="practiceSelect"></select><b id="practiceStatus">Show both hands</b></div><details class="diagnostics"><summary>Tracking details <b id="trackingFps">-- FPS</b></summary><div id="handDiagnostics"></div><button id="copyDiagnostics" class="secondary diagnostics-copy" type="button">Copy tracking diagnostics</button></details>';
document.querySelector('.feedback').after(lab);
const fingerNames=['THUMB','INDEX','MIDDLE','RING','PINKY'];
for(let n=0;n<2;n++){const row=document.createElement('div');row.className='hand-diagnostic';row.innerHTML='<div class="finger-line"><b>'+ (n?'SCREEN RIGHT':'SCREEN LEFT') +'</b><span class="hand-status">NO HAND</span></div><div class="finger-chips">'+fingerNames.map(x=>'<span class="finger-chip not-seen">'+x+'</span>').join('')+'</div><div class="pinch-chips">'+['INDEX','MIDDLE','RING','PINKY'].map(x=>'<span class="pinch-chip">T + '+x+'</span>').join('')+'</div>'; $('handDiagnostics').append(row);}
for(const id of ['palm','fist','peace','point','thumbs','outer_two',...SINGLE_HARD,...DUAL_EASY,...DUAL_HARD]){const o=document.createElement('option');o.value=id;o.textContent=GESTURES[id].name+(GESTURES[id].ordered?' [L/R]':'');$('practiceSelect').append(o);}
const shortNames={palm:'Open palm',fist:'Closed fist',peace:'Peace sign',point:'Index only',thumbs:'Thumbs up',outer_two:'Index + pinky',inner_two:'Middle + ring',ring_pinky:'Ring + pinky',three:'Index + middle + ring',shaka:'Thumb + pinky',pinky_only:'Pinky only',middle_only:'Middle only',index_ring:'Index + ring',pinch_index:'Thumb to index',pinch_middle:'Thumb to middle',pinch_ring:'Thumb to ring',pinch_pinky:'Thumb to pinky',pinch_middle_open:'Thumb to middle, index + pinky extended',pinch_ring_open:'Thumb to ring, index + middle extended',okay:'OK sign',pinch:'Thumb to index',rock:'Index + pinky'};
const titles={pinch_index:'Index pinch',pinch_middle:'Middle pinch',pinch_ring:'Ring pinch',pinch_pinky:'Pinky pinch',pinch_middle_open:'Middle lock',pinch_ring_open:'Ring lock',inner_two:'Inner two',ring_pinky:'Last two',three:'Three fingers',index_ring:'Split signal',outer_two:'Outer two'};
const singleTitle=id=>titles[id]||shortNames[id]||GESTURES[id].name;
const nameFor=id=>GESTURES[id].pair?GESTURES[id].pair.map(singleTitle).join(' / '):singleTitle(id);
function describe(id){const g=GESTURES[id];if(g.pair)return g.pair.map((x,i)=>(g.ordered?(i===0?'Left: ':'Right: '):(i===0?'A: ':'B: '))+(shortNames[x]||GESTURES[x].name)).join(' · ');const r=ruleFor(id);if(r?.pinch)return (shortNames[id]||'Touch the fingertips')+'. '+(r.pattern.some(x=>x===1)?'':'Relax the other fingers.');if(r)return r.fist?'Curl all fingers and wrap your thumb.':(shortNames[id]||'Extend the indicated fingers')+(r.pattern[0]===null?'. Thumb relaxed.':r.pattern[0]===0?'. Thumb tucked.':'.');return g.how;}
function practicePrompt(){if(active)return;document.querySelector('.prompt-visual').classList.remove('memory-lock');$('poseTitle').textContent=nameFor(practiceTarget);$('instruction').textContent=describe(practiceTarget);art($('promptArt'),practiceTarget);$('mode').textContent='Practice';$('mode').classList.remove('danger');}
$('practiceSelect').onchange=()=>{practiceTarget=$('practiceSelect').value;lastPracticeHit=0;practicePrompt();};
$('copyDiagnostics').onclick=async()=>{if(!lastDiagnostic){$('copyDiagnostics').textContent='Show a hand first';return;}try{await navigator.clipboard.writeText(JSON.stringify({...lastDiagnostic,recent:diagnosticHistory},null,2));$('copyDiagnostics').textContent='Copied';}catch{$('copyDiagnostics').textContent='Clipboard unavailable';}setTimeout(()=>{$('copyDiagnostics').textContent='Copy tracking diagnostics';},3000);};

function fingersUI(f,t,states,target,detail){
  const rows=[...$('handDiagnostics').children],ordered=(f?.hands||[]).map((h,i)=>({state:states[i],x:f.positions?.[i]??.5,quality:f.quality?.[i]??1})).sort((a,b)=>a.x-b.x);
  const chosen=ordered.length===1?(ordered[0].x<.5?[ordered[0],null]:[null,ordered[0]]):ordered;
  rows.forEach((row,n)=>{const state=chosen[n]?.state;row.querySelector('.hand-status').textContent=state?(chosen[n].quality<.35?'MOVE CLOSER':state.pinchAmbiguous?'CONTACT UNCLEAR':state.pinchFinger?'PINCH '+state.pinchFinger.toUpperCase():state.fist?'CLOSED FIST':state.evidence.filter(e=>e.extended).length+' / 5 EXTENDED'):'NO HAND';
    [...row.querySelectorAll('.finger-chip')].forEach((chip,i)=>{const e=state?.evidence[i];chip.classList.toggle('extended',!!e?.extended);chip.classList.toggle('not-seen',!e);chip.classList.toggle('uncertain',!!e&&(e.conflict||e.certainty<.48));chip.title=e?Math.round(e.score*100)+'% extension evidence':'No hand';});
    [...row.querySelectorAll('.pinch-chip')].forEach((chip,i)=>{const contact=state?.contacts[i];chip.classList.toggle('contact',!!contact?.touching&&state.pinchFinger===contact.finger);chip.classList.toggle('uncertain',!!contact?.touching&&state.pinchAmbiguous);chip.classList.toggle('not-seen',!state);chip.title=contact?'Contact '+Math.round(contact.score*100)+'%; image gap '+contact.projected?.toFixed(2)+'; depth gap '+(contact.worldGap?.toFixed(2)??'n/a'):'No hand';});
  });
  $('trackingFps').textContent=actualFps?actualFps.toFixed(0)+' FPS':'-- FPS';
  lastDiagnostic={version:7,requested:target,detected:detail.label,confidence:Math.round(detail.confidence*100),fps:Math.round(actualFps),hands:chosen.map(h=>h?.state?{quality:Math.round(h.quality*100),fingers:h.state.evidence.map(e=>({extension:Math.round(e.score*100),certain:Math.round(e.certainty*100),extended:e.extended})),pinch:h.state.pinchFinger,ambiguous:h.state.pinchAmbiguous,contacts:h.state.contacts.map(c=>({finger:c.finger,evidence:Math.round(c.score*100),touching:c.touching,imageGap:Math.round((c.projected??0)*100)/100,depthGap:c.worldGap===null?null:Math.round((c.worldGap??0)*100)/100}))}:null)};
  if(target!==lastDiagnosticTarget){lastDiagnosticTarget=target;diagnosticHistory=[];}
  diagnosticHistory.push({label:detail.label,confidence:lastDiagnostic.confidence,fps:lastDiagnostic.fps,hands:lastDiagnostic.hands.map(h=>h?{quality:h.quality,extension:h.fingers.map(e=>e.extension),pinch:h.pinch,ambiguous:h.ambiguous,contacts:h.contacts.map(c=>[c.imageGap,c.depthGap])}:null)});
  if(diagnosticHistory.length>20)diagnosticHistory.shift();

}
function drawPinches(raw,f,states){const canvas=$('overlay'),c=canvas.getContext('2d');const colors=['#5ee8ff','#ffbf70','#d7a0ff','#84e99c'];for(let i=0;i<raw.length;i++){const h=raw[i],index=f?.positions?.findIndex(x=>Math.abs(x-(1-h[0].x))<.004);const state=states[index];if(!state)continue;
  for(let j=0;j<4;j++){const tip=h[8+j*4],contact=state.contacts[j];if(!tip)continue;const touching=state.pinchFinger===contact.finger;c.fillStyle=touching?'#d8ff9e':colors[j];c.strokeStyle=touching?'#d8ff9e':colors[j];c.lineWidth=touching?Math.max(4,canvas.width/210):Math.max(1.5,canvas.width/750);c.beginPath();c.arc(tip.x*canvas.width,tip.y*canvas.height,Math.max(5,canvas.width/190),0,Math.PI*2);c.stroke();if(touching||contact.touching){c.setLineDash(touching?[]:[5,6]);c.beginPath();c.moveTo(h[4].x*canvas.width,h[4].y*canvas.height);c.lineTo(tip.x*canvas.width,tip.y*canvas.height);c.stroke();c.setLineDash([]);}}
}}
function frame(t,metadata){
  if(!stream||!handModel)return;scheduleFrame();const v=$('camera'),mediaTime=metadata?.mediaTime??v.currentTime;
  if(t-frameTime<15||v.readyState<2||mediaTime===lastVideo)return;frameTime=t;lastVideo=mediaTime;
  try{
    const target=active?current?.target:practiceTarget;
    const hr=handModel[handMethod](v,t),hands=hr.landmarks||[],f=features(null,hands,v.videoWidth/Math.max(1,v.videoHeight),hr.worldLandmarks||[],[]);
    const count=f?.hands?.length||0,states=(f?.hands||[]).map((h,i)=>fingerStates(h,f.world?.[i])),detail=recognizeDetailed(f,target,states);
    const ambiguous=states.some(q=>q?.pinchAmbiguous),lowQuality=!!count&&(f.quality||[]).some(q=>q<.35);
    if(lastFpsAt){const instant=1000/Math.max(1,t-lastFpsAt);actualFps=actualFps?actualFps*.8+instant*.2:instant;}lastFpsAt=t;
    drawSkeleton(null,hands);drawPinches(hands,f,states);
    if(t-lastLabAt>=90){lastLabAt=t;fingersUI(f,t,states,target,detail);
      const seen=states.map(q=>q?.pinchFinger?'PINCH '+q.pinchFinger.toUpperCase():labelFromState(q)).filter(Boolean);
      $('detected').textContent=detail.label===target?'TARGET VERIFIED':ambiguous?'AMBIGUOUS CONTACT':lowQuality?'MOVE HANDS CLOSER':seen.length?seen.map(x=>GESTURES[x]?.name||x).join(' / '):count?'HAND TRACKED':'SHOW HANDS';
      $('tracking').textContent=count+' / 2 HANDS';}
    if(count===2&&!lowQuality&&Math.abs((f.positions?.[0]??.5)-(f.positions?.[1]??.5))>.07)handFrames++;else handFrames=Math.max(0,handFrames-1);
    if(!calibrated&&handFrames>=4){calibrated=true;$('statusTitle').textContent='Choose a gesture.';$('phase').textContent='Practice';$('message').textContent='Ready. Practice or start the run.';$('start').disabled=false;practicePrompt();}
    else if(!calibrated){$('message').textContent=count===2?(lowQuality?'Move hands closer.':'Separate your hands.'):count===1?'Show your second hand.':'Show both hands.';}
    $('practiceControls').classList.toggle('hidden',active||counting);lab.classList.toggle('in-run',active||counting);
    if(!active){if(detail.label===practiceTarget&&detail.confidence>=.65)lastPracticeHit=t;const recent=lastPracticeHit>0&&t-lastPracticeHit<380;
      $('practiceStatus').textContent=recent?'Correct':ambiguous?'Separate fingertips.':lowQuality?'Move closer.':actualFps>0&&actualFps<10?'Low FPS — improve lighting.':detail.tracking?'Match the gesture.':'Waiting for '+(isDual(practiceTarget)?'both separated hands':'your hand');$('practiceStatus').classList.toggle('pinch-ok',recent);return;}
    if(!current||inFlight)return;
    const now=performance.now(),dt=lastRecoveryTime?now-lastRecoveryTime:0;lastRecoveryTime=now;
    recoveryMs=recoveryCredit(recoveryMs,detail.tracking&&!ambiguous&&!lowQuality,dt,current.graceLeft??RUN_GRACE_MS);
    if(detail.label===target)$('message').textContent='Correct — hold briefly.';else if(ambiguous)$('message').textContent='Contact unclear — separate the other fingertips. Brief recovery grace.';else if(lowQuality)$('message').textContent='Move closer.';else if(!detail.tracking)$('message').textContent='TRACKING LOST — show '+(isDual(target)?'both hands apart.':'your fingertips.');else $('message').textContent=detail.label&&detail.confidence>=.94?'Different gesture — adjust quickly.':'Match the prompt.';
    if(now-startedAt<500&&detail.label!==target)return;
    const step=gate.update(detail,f,now,target);$('holdBar').style.width=step.progress*100+'%';if(step.send)submit(step.send);
  }catch(e){$('message').textContent='Tracking interrupted: '+e.message+' - improve lighting or retry the camera.';clearStable();}
}
async function api(data){
  const options=data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{method:'GET'};
  const r=await fetch('/api/run',{...options,cache:'no-store',signal:AbortSignal.timeout(9000)});
  if(!r.ok)throw Error('Screening service unavailable (HTTP '+r.status+')');return r.json();
}
const validStart=d=>d?.ok&&typeof d.token==='string'&&GESTURES[d.target]&&GESTURES[d.art]&&Number.isFinite(d.serverNow)&&Number.isFinite(d.deadline)&&d.deadline>d.serverNow&&Number.isFinite(d.globalDeadline)&&d.step===1&&d.total===24;
function resetStartUi(message){counting=false;active=false;inFlight=false;current=null;clearStable();$('countdown').classList.add('hidden');$('start').classList.remove('hidden');$('start').disabled=!calibrated;$('practiceControls').classList.remove('hidden');$('roundTimer').textContent='--.-';$('globalTimer').textContent='01:28';$('roundBar').style.width='100%';$('roundTimer').parentElement.classList.remove('danger');$('statusTitle').textContent='Choose a gesture.';$('phase').textContent='Practice';practicePrompt();$('message').textContent=message;}
function stage(data){bossMasked=false;document.querySelector('.prompt-visual').classList.remove('memory-lock');current=data;clockOffset=data.serverNow-Date.now();roundLength=Math.max(1,data.deadline-data.serverNow);startedAt=performance.now();recoveryMs=0;lastRecoveryTime=startedAt;clearStable();$('phase').textContent=data.boss?`Memory chain ${data.bossStep}/5`:data.step<=4?'Contacts':data.step<=8?'Finger cipher':data.step<=12?'Dual signals':'Containment breach';$('statusTitle').textContent=`Stage ${String(data.round).padStart(2,'0')}`;$('poseTitle').textContent=nameFor(data.target);$('instruction').textContent=describe(data.target);$('mode').textContent=data.mode==='reverse'?'Follow text, not image':data.boss?'Memory':'Match pose';$('mode').classList.toggle('danger',data.mode==='reverse'||data.boss);art($('promptArt'),data.art);paintStages(data.step-1,data.step);$('message').textContent=data.boss?'Shared 14s timer. Prompt fades after 1.8s.':'Hold briefly.';}
function updateTimers(){requestAnimationFrame(updateTimers);if(!active||!current)return;if(current.boss&&!bossMasked&&performance.now()-startedAt>1800){bossMasked=true;document.querySelector('.prompt-visual').classList.add('memory-lock');$('poseTitle').textContent='Signal lost';$('instruction').textContent='Recall both signs.';$('meme').textContent='DO NOT LET THE SPORES IN.';$('mode').textContent='Memory';}const now=Date.now()+clockOffset,remaining=Math.max(0,current.deadline+recoveryMs-now),total=Math.max(0,current.globalDeadline+recoveryMs-now);$('roundTimer').textContent=(remaining/1000).toFixed(1);$('roundBar').style.width=Math.max(0,Math.min(100,remaining/roundLength*100))+'%';$('roundTimer').parentElement.classList.toggle('danger',remaining<1800);const sec=Math.ceil(total/1000);$('globalTimer').textContent=String(Math.floor(sec/60)).padStart(2,'0')+':'+String(sec%60).padStart(2,'0');if((remaining===0||total===0)&&!inFlight)lose('TIME EXPIRED');}
requestAnimationFrame(updateTimers);
async function begin(){
  if(counting||active||!calibrated)return;
  const epoch=++runEpoch;counting=true;current=null;inFlight=false;show('game');clearStable();
  $('start').classList.add('hidden');$('practiceControls').classList.add('hidden');$('countdown').classList.remove('hidden');
  const caption=$('countdown').querySelector('span'),hint=$('countdown').querySelector('small');
  caption.textContent='Checking connection';$('count').textContent='⋯';hint.textContent='';
  try{
    const ready=await api();if(epoch!==runEpoch)return;
    if(!ready?.ok||ready.version!==8)throw Error('Screening service not ready');
    caption.textContent='Get ready';hint.textContent='Neutral hands';
    for(let n=3;n>0;n--){if(epoch!==runEpoch)return;$('count').textContent=n;soundBeep('tick');await new Promise(r=>setTimeout(r,800));}
    if(epoch!==runEpoch)return;
    caption.textContent='OPENING Practice';$('count').textContent='⋯';hint.textContent='';
    const data=await api({action:'start'});if(epoch!==runEpoch)return;
    if(!validStart(data))throw Error('Invalid start response');
    // Attempt counter and timer advance only after an actual valid start.
    stage(data);attempts++;localStorage.setItem('lastRetryAttempts',attempts);$('attempt').textContent=String(attempts).padStart(3,'0');
    active=true;counting=false;inFlight=false;$('countdown').classList.add('hidden');soundBeep('good');
  }catch(e){if(epoch===runEpoch)resetStartUi('Could not connect to the screening server. Your attempt was NOT counted. Retry Start Run. '+e.message);}
}
$('start').onclick=begin;
async function submit(input){if(inFlight||!active)return;inFlight=true;const epoch=runEpoch;try{const data=await api({action:'answer',token:current.token,samples:input.slice(-6),recoveryMs});if(epoch!==runEpoch)return;if(data.retry){clearStable();$('message').textContent=data.reason;return;}if(!data.ok){lose(data.reason);return;}if(current.step>best){best=current.step;localStorage.setItem('lastRetryBest',best);$('best').textContent=String(best).padStart(2,'0');}soundBeep('good');if(data.won){win(data);return;}stage(data);if(!reduced){$('promptArt').classList.add('flash');setTimeout(()=>$('promptArt').classList.remove('flash'),220);}}catch(e){if(epoch===runEpoch)lose('CONNECTION INTERRUPTED');}finally{if(epoch===runEpoch)inFlight=false;}}
const failureJokes=['You survived the apocalypse but couldn’t copy a meme.','Skill issue. Containment has been restored.','The infected have better reaction times.','Another one bites the spores.','The quarantine gate would like a word.'];
function end(){active=false;counting=false;inFlight=false;runEpoch++;clearStable();$('countdown').classList.add('hidden');}
function lose(reason){const streak=current?current.step-1:0;end();current=null;soundBeep('lose');$('result').classList.remove('won');$('resultEyebrow').textContent=reason;$('resultTitle').innerHTML='Back to<br><em>day one.</em>';$('resultMessage').textContent=failureJokes[Math.floor(Math.random()*failureJokes.length)];$('resultStreak').textContent=String(streak).padStart(2,'0');$('resultAttempts').textContent=String(attempts).padStart(3,'0');$('flagBox').classList.add('hidden');$('retry').classList.remove('hidden');$('retry').textContent='Try again';paintStages();show('result');}
function win(data){end();current=null;$('result').classList.add('won');$('resultEyebrow').textContent='Clearance granted';$('resultTitle').innerHTML='You made<br><em>it out.</em>';$('resultMessage').textContent=`24 stages · ${(data.elapsed/1000).toFixed(1)}s`;$('resultStreak').textContent='24';$('resultAttempts').textContent=String(attempts).padStart(3,'0');$('flagBox').classList.remove('hidden');$('flag').textContent=data.flag;$('retry').classList.add('hidden');show('result');stopStream();}
$('retry').onclick=()=>{if(stream&&calibrated){begin();}else cameraSetup();};
$('home').onclick=$('exit').onclick=()=>{end();current=null;stopStream();paintStages();show('intro');};
$('copyFlag').onclick=async()=>{try{await navigator.clipboard.writeText($('flag').textContent);$('copyFlag').textContent='COPIED';}catch{$('copyFlag').textContent='SELECT THE FLAG TO COPY';}};
window.addEventListener('pagehide',()=>{end();stopStream();});
