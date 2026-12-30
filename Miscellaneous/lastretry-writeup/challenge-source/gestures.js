/**
 * Geometry-only hand scanner. Works for either hand, any planar rotation.
 * World coordinates provide depth; image landmarks provide independent corroboration.
 * Every digit is evaluated separately. Pinches are keyed by the closest thumb contact.
 */
export const FINGER_NAMES=['thumb','index','middle','ring','pinky'];
export const PINCH_NAMES=FINGER_NAMES.slice(1);
const valid=p=>Array.isArray(p)&&p.length===3&&p.every(x=>Number.isFinite(x)&&Math.abs(x)<10);
const validHand=h=>Array.isArray(h)&&h.length===21&&h.every(valid);
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const norm=a=>Math.hypot(...a);
const dist=(a,b)=>norm(sub(a,b));
const dist2=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const clamp=x=>Math.max(0,Math.min(1,x));
const ramp=(x,a,b)=>clamp((x-a)/(b-a));
const dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0);
function cosine(a,b,c){
  const u=sub(b,a),v=sub(c,b),d=norm(u)*norm(v);
  return d>1e-6?u.reduce((n,x,i)=>n+x*v[i],0)/d:-1;
}
function shape(h){
  if(!validHand(h))return null;
  const width=dist(h[5],h[17]),length=dist(h[0],h[9]);
  if(width<.05||length<.08)return null;
  const scale=Math.max(width,length*.40);
  const axis=sub(h[9],h[0]).map(v=>v/length);
  const forward=(tip,root)=>sub(h[tip],h[root]).reduce((n,x,i)=>n+x*axis[i],0)/scale;
  const digitShapes=[5,9,13,17].map(m=>{
    const chain=dist(h[m],h[m+1])+dist(h[m+1],h[m+2])+dist(h[m+2],h[m+3]);
    const reach=dist(h[m],h[m+3])/Math.max(chain,.001);
    const pip=cosine(h[m],h[m+1],h[m+2]),dip=cosine(h[m+1],h[m+2],h[m+3]);
    const radial=dist(h[m+3],h[0])/Math.max(.01,dist(h[m+1],h[0]));
    const palmRay=sub(h[m],h[0]),rayLength=norm(palmRay);
    const towardTip=sub(h[m+3],h[m]),proximal=sub(h[m+1],h[m]);
    const outwardReach=Math.max(dot(towardTip,palmRay)/Math.max(.001,rayLength),forward(m+3,m)*scale)/Math.max(chain,.001);
    const proximalForward=dot(proximal,palmRay)/Math.max(.001,norm(proximal)*rayLength);
    const wristGain=(dist(h[m+3],h[0])-rayLength)/Math.max(chain,.001);
    let score=clamp(.48*ramp(reach,.45,.87)+.30*ramp(pip,-.45,.70)+.12*ramp(dip,-.48,.65)+.10*ramp(radial,.76,1.08));
    // A finger may remain extended with natural bend at the distal joint.
    if(reach>.78&&pip>.30&&forward(m+3,m)>.28)score=Math.max(score,.67);
    if(reach<.42&&pip<.15)score=Math.min(score,.30);
    // Straight PIP/DIP do not imply an open digit if the whole finger is
    // folded at the MCP across the palm. Conversely, allow spread and angled
    // fingers whose local ray points away from the wrist.
    if(outwardReach<.18&&proximalForward<.24&&wristGain<.22)score=Math.min(score,.27);
    if(outwardReach>.56&&wristGain>.48&&reach>.73&&pip>.20)score=Math.max(score,.73);
    if(outwardReach<.32&&wristGain<.30&&proximalForward<.35)score=Math.min(score,.47);
    // A real fist may have slightly visible/estimated fingertips; use curl and palm-relative reach.
    const compact=(forward(m+3,m)<.24&&score<.64)||(reach<.57&&pip<.40);
    return {score,compact,outwardReach,proximalForward,wristGain};
  });
  const extension=digitShapes.map(d=>d.score);
  const thumbReach=dist(h[2],h[4])/Math.max(.001,dist(h[2],h[3])+dist(h[3],h[4]));
  const thumbGap=dist(h[4],h[5])/scale,thumbAway=dist(h[4],h[9])/scale;
  let thumb=clamp(.36*ramp(thumbGap,.20,.66)+.31*ramp(thumbAway,.35,.88)+.22*ramp(thumbReach,.50,.91)+.11*ramp(cosine(h[2],h[3],h[4]),-.35,.75));
  const thumbSide=dot(sub(h[4],h[5]),sub(h[5],h[17]))/Math.max(.001,width*scale);
  if(thumbSide<.06&&thumbGap<.68&&thumbAway<.74)thumb=Math.min(thumb,.31);
  if(thumbSide>.32&&thumbGap>.55&&thumbReach>.70)thumb=Math.max(thumb,.76);
  const contacts=[8,12,16,20].map((tip,i)=>{
    const root=tip-3, gap=dist(h[4],h[tip])/scale;
    const projected=dist2(h[4],h[tip])/Math.max(dist2(h[5],h[17]),dist2(h[0],h[9])*.40,.04);
    const fingerAway=dist(h[tip],h[root])/scale;
    const thumbAway=dist(h[4],h[2])/scale;
    // A buried fingertip in a fist is not a deliberate thumb contact.
    const plausible=fingerAway>.19&&thumbAway>.15;
    const nearestOther=Math.min(...[8,12,16,20].filter(j=>j!==tip).map(j=>dist(h[tip],h[j])/scale));
    const deliberate=plausible&&(forward(tip,root)>.16||(fingerAway>.48&&nearestOther>.27&&forward(tip,root)>-.12));
    // A curled finger often rests beneath the thumb. A contact buried in the
    // palm, with neither digit reaching outward, is not a pinch signal.
    const resting=forward(tip,root)<.04&&fingerAway<.40&&digitShapes[i].score<.46&&thumbSide<.12;
    return {gap,projected,plausible,deliberate,resting,score:plausible?1-ramp(gap,.14,.58):0};
  });
  const outward=thumbAway>.90&&thumbGap>.80&&thumbReach>.76;
  const compact=digitShapes.filter(d=>d.compact).length;
  return {extension:[thumb,...extension],contacts,thumbSide,thumbUp:h[4][1]<h[2][1]-.10,
    fistLike:compact>=3&&extension.every(x=>x<.67)&&!outward,compact,outward,digitShapes};
}
export function scanHand(image,world){
  const a=shape(image);if(!a)return null;const b=shape(world);
  // World model is more reliable in foreshortened views, image is an independent check.
  const evidence=a.extension.map((x,i)=>{
    const y=b?.extension[i],diff=Math.abs((y??x)-x);
    let score=y===undefined?x:.43*x+.57*y;
    // One strong view can rescue a foreshortened digit, but never override a
    // clear opposing view. Disagreement lowers confidence, not correctness.
    if(y!==undefined&&Math.max(x,y)>.82&&Math.min(x,y)>.32&&score>.49)score=Math.max(score,.57);
    const certainty=clamp(Math.abs(score-.54)*2.12+.12)*(diff>.40?.58:diff>.27?.79:1);
    return {score,extended:score>=.54,certainty,conflict:diff>.33};
  });
  const imageRanks=a.contacts.map((c,i)=>({i,gap:.72*c.projected+.28*c.gap})).sort((x,y)=>x.gap-y.gap);
  const worldRanks=b?.contacts.map((c,i)=>({i,gap:c.gap})).sort((x,y)=>x.gap-y.gap);
  const contacts=a.contacts.map((x,i)=>{
    const y=b?.contacts[i];const shapeOK=(x.plausible||y?.plausible)&&!(x.resting&&(!y||y.resting));
    const imageGap=Math.min(x.gap,Math.max(x.projected,x.gap*.62));
    const gap=y?.gap??x.gap;
    const fused=y?(.62*y.gap+.38*imageGap):imageGap;
    const agree=imageRanks[0]?.i===i&&(!worldRanks||worldRanks[0]?.i===i);
    const uniqueImage=imageRanks[0]?.i===i&&(imageRanks[1].gap-imageRanks[0].gap)>.07;
    const uniqueWorld=worldRanks?.[0]?.i===i&&(worldRanks[1].gap-worldRanks[0].gap)>.09;
    // Two projected fingertips may overlap on a side-on hand. A strong
    // depth ranking can resolve this, but not if image evidence clearly
    // points to another digit. Apply the reverse check as well.
    const imageRankGap=imageRanks.find(r=>r.i===i).gap-imageRanks[0].gap;
    const worldRankGap=worldRanks?gap-worldRanks[0].gap:0;
    const worldDecisive=!!(y&&worldRanks[0].i===i&&worldRanks[1].gap-gap>.18&&gap<.30&&x.projected<.40&&imageRankGap<.12);
    const imageDecisive=!!(y&&uniqueImage&&x.projected<.18&&imageRanks[1].gap-imageRanks[0].gap>.14&&gap<.50&&worldRankGap<.10);
    const tipTolerance=i>=2?.60:.55;
    // If projected fingertips clearly meet and the world landmarks are only
    // slightly separated, accept contact only when this digit is uniquely
    // closest. This covers angled and partially occluded ring/pinky pinches.
    const touching=shapeOK&&(
      y?((y.gap<=.38&&x.projected<=.63&&x.gap<=.82)||
      (y.gap<=.49&&imageGap<=.43)||
      (y.gap<=tipTolerance&&x.projected<=.25&&x.gap<=.68&&agree&&(uniqueImage||uniqueWorld))||
      (worldDecisive&&x.gap<=.80)||(imageDecisive&&x.gap<=.65)):
      (x.gap<=.43||(x.projected<=.27&&x.gap<=.55&&uniqueImage)));
    let score=shapeOK?1-ramp(fused,.13,.65):0;
    const disagreement=!!worldRanks&&imageRanks[0].i!==worldRanks[0].i;
    if(disagreement&&!(y?.gap<.26&&uniqueWorld&&x.projected<.38))score=Math.min(score,.68);
    return {finger:PINCH_NAMES[i],gap,imageGap,projected:x.projected,worldGap:y?.gap??null,fused,score,touching:!!touching,deliberate:!!(x.deliberate||y?.deliberate),agree,uniqueImage,uniqueWorld:!!uniqueWorld,worldDecisive,imageDecisive};
  });
  // Distinguish a natural wrapped thumb from a purposeful pinch.
  // Strongly curled digits with a thumb resting over them are a fist, even if
  // estimated thumb and finger tips overlap in the camera image.
  const purposeful=contacts.some(c=>c.touching&&c.deliberate);
  const visibleThumb=evidence[0].score>=.63&&(a.thumbSide>.12||b?.thumbSide>.12||evidence[0].score>.84)&&(!evidence[0].conflict||evidence[0].score>=.78);
  const fist=!purposeful&&!visibleThumb&&(a.fistLike||b?.fistLike)&&evidence.slice(1).every(e=>!e.extended||(e.conflict&&e.score<.59))&&!(a.outward&&(!b||b.outward));
  if(fist){
    const confidence=Math.min(.98,.87+.025*Math.max(a.compact,b?.compact||0));
    for(const e of evidence){e.extended=false;e.score=Math.min(.18,e.score);e.certainty=Math.max(e.certainty,confidence);}
    for(const c of contacts)c.touching=false;
    return {thumb:false,fingers:[false,false,false,false],thumbUp:false,evidence,contacts,pinchFinger:null,pinchAmbiguous:false,pinch:false,pinchGap:contacts[0].gap,fist:true,fistConfidence:confidence};
  }
  const candidates=contacts.filter(x=>x.touching).sort((x,y)=>x.fused-y.fused);
  const best=candidates[0],runner=candidates[1];
  // If both 2D and 3D pick different close contacts, mark ambiguity. Never
  // report a highly confident wrong finger just because tips overlap.
  const decisive=best&&(best.worldDecisive||best.imageDecisive);
  const sufficient=best&&(!runner||best.agree&&(runner.fused-best.fused>.075)||runner.fused-best.fused>.15||decisive&&runner.fused-best.fused>.045);
  const rival=best&&contacts.find(c=>c!==best&&c.fused-best.fused<.075&&c.score>.32&&(c.projected<=.37||c.gap<=.42));
  const reliablePick=best&&(best.agree||decisive||(best.uniqueWorld&&best.worldGap!==null&&best.worldGap<=.27&&best.projected<.36)||(best.uniqueImage&&best.projected<=.19&&best.worldGap!==null&&best.worldGap<=.49&&best.worldGap-(worldRanks?.[0]?.gap??best.worldGap)<.12));
  const distinctRival=!rival||best.agree&&best.uniqueImage&&best.uniqueWorld||decisive&&best.fused+.045<rival.fused;
  const pinchFinger=sufficient&&reliablePick&&distinctRival?best.finger:null;
  const flags=evidence.map(x=>x.extended);
  return {thumb:flags[0],fingers:flags.slice(1),thumbUp:flags[0]&&(a.thumbUp||!!b?.thumbUp),
    evidence,contacts,pinchFinger,pinchAmbiguous:candidates.length>0&&!pinchFinger,
    pinch:pinchFinger==='index',pinchGap:contacts[0].gap};
}
export function matchHand(state,rule){
  if(!state||!rule)return {match:false,confidence:0};
  if(rule.fist&&state.fist)return {match:true,confidence:state.fistConfidence};
  if(rule.pinch){
    const contact=state.contacts.find(c=>c.finger===rule.pinch);
    if(state.pinchFinger!==rule.pinch)return {match:false,confidence:0};
    // Pinched digit itself has no extension requirement; other digits can be constrained.
    const required=rule.pattern||[null,null,null,null,null];
    const matching=required.every((v,i)=>v===null||state.evidence[i].extended===!!v);
    const min=required.reduce((n,v,i)=>v===null?n:Math.min(n,state.evidence[i].certainty),1);
    return {match:matching,confidence:matching?Math.min(.72+.27*(contact?.score??0),.69+.30*min):0};
  }
  if(state.pinchFinger||state.pinchAmbiguous)return {match:false,confidence:0};
  const required=rule.pattern;
  if(!required)return {match:false,confidence:0};
  const matches=required.every((v,i)=>v===null||state.evidence[i].extended===!!v);
  const min=required.reduce((n,v,i)=>v===null?n:Math.min(n,state.evidence[i].certainty),1);
  // Marginal matches are allowed but cannot establish a confident *wrong* pose.
  return {match:matches,confidence:matches?.70+.28*min:0};
}


// All coordinates use shoulders as origin and shoulder width as scale.
export const GESTURES = {
  up: {name:'HANDS UP',meme:'Not infected. Promise.',how:'Raise both hands well above your head.',pose:[[.24,.32],[.25,.08],[.76,.32],[.75,.08]]},
  wide: {name:'ARMS OUT',meme:'No loot? Seriously?',how:'Stretch both arms straight out sideways.',pose:[[.26,.53],[.05,.53],[.74,.53],[.95,.53]]},
  head: {name:'HOLD HEAD',meme:'When the flashlight dies.',how:'Touch both sides of your head with your hands.',pose:[[.17,.39],[.43,.29],[.83,.39],[.57,.29]]},
  mouth: {name:'COVER MOUTH',meme:'Do not make a sound.',how:'Put one hand over your mouth; keep the other down.',pose:[[.32,.69],[.50,.39],[.67,.73],[.67,.93]]},
  salute: {name:'SALUTE',meme:'Reporting for the doomed mission.',how:'Touch one temple with one hand; keep the other down.',pose:[[.20,.37],[.44,.25],[.67,.73],[.67,.93]]},
  one: {name:'ONE HAND UP',meme:'Anyone got spare supplies?',how:'Raise one hand high; keep the other at your side.',pose:[[.26,.39],[.29,.08],[.67,.73],[.67,.93]]},
  cross: {name:'CROSS ARMS',meme:'Absolutely not.',how:'Cross your forearms in an X over your chest.',pose:[[.28,.66],[.65,.48],[.72,.66],[.35,.48]]},
  hips: {name:'HANDS ON HIPS',meme:'Who left the gate open?',how:'Put both hands on your hips, elbows pointing out.',pose:[[.18,.72],[.39,.81],[.82,.72],[.61,.81]]},
  neutral:{name:'FREEZE',meme:'If you move, it hears you.',how:'Stay still with both hands lowered.',pose:[[.33,.73],[.32,.93],[.67,.73],[.68,.93]]},
  palm:{name:'FIVE FINGERS',meme:'Wait. I heard something.',how:'Show ONE open palm, spreading all five fingers including your thumb.',finger:[1,1,1,1],thumb:1},
  fist:{name:'CLOSED FIST',meme:'The supplies are MINE.',how:'Curl all four fingers into your palm. Wrap your thumb naturally over the outside of the curled fingers.',finger:[0,0,0,0],thumb:0},
  peace:{name:'PEACE SIGN',meme:'Two infected left. Probably.',how:'Raise index and middle fingers; fold the ring and little fingers.',finger:[1,1,0,0],thumb:0},
  point:{name:'ONE FINGER',meme:'That way to the safe zone.',how:'Raise your index finger; curl the other three fingers.',finger:[1,0,0,0],thumb:0},
  thumbs:{name:'THUMBS UP',meme:'Totally still human.',how:'Point your thumb upward while curling all four fingers.',finger:[0,0,0,0],thumb:1},
  rock:{name:'ROCK SIGN',meme:'The apocalypse has a soundtrack.',how:'Raise index and little fingers; curl middle and ring fingers.',finger:[1,0,0,1],thumb:0},
  okay:{name:'OK SIGN',meme:'Everything is absolutely fine.',how:'Touch the index fingertip to the thumb tip; extend the other three fingers.',finger:[0,1,1,1],thumb:1},
  pinch:{name:'PINCH',meme:'Just a tiny bit infected.',how:'Touch the tip of your thumb to the tip of your index finger. The other fingers can stay relaxed.',finger:[0,0,0,0],thumb:1}
};
// Every custom single hand pose specifies the five independent digits.
// null = relaxed/don't care. A pinch specifies exactly one thumb contact.
const add=(id,name,how,pattern,pinch=null)=>{GESTURES[id]={name,how,meme:'The quarantine scanner is watching.',finger:pattern.slice(1),thumb:pattern[0],pattern,pinch};};
for(const finger of PINCH_NAMES)add('pinch_'+finger,'PINCH '+finger.toUpperCase(),'Touch the tip of your thumb to your '+finger+' fingertip. Keep the other fingers relaxed.',[null,null,null,null,null],finger);
add('pinky_only','LITTLE FINGER','Extend only your little finger. Fold index, middle and ring; keep the thumb tucked.',[0,0,0,0,1]);
add('middle_only','MIDDLE FINGER','Extend only your middle finger. Fold the other three fingers; keep your thumb tucked.',[0,0,1,0,0]);
add('outer_two','OUTER TWO','Extend index and little fingers; fold middle and ring fingers. Thumb relaxed.',[null,1,0,0,1]);
add('inner_two','INNER TWO','Extend middle and ring fingers; fold index and little fingers. Thumb relaxed.',[null,0,1,1,0]);
add('ring_pinky','LAST TWO','Extend ring and little fingers; curl index and middle. Thumb relaxed.',[null,0,0,1,1]);
add('three','THREE FINGERS','Extend index, middle and ring; curl little finger and tuck thumb.',[0,1,1,1,0]);
add('shaka','SHAKA','Extend thumb and little finger; fold the other three.',[1,0,0,0,1]);
add('index_ring','SPLIT SIGNAL','Extend index and ring fingers; fold middle and little. Thumb relaxed.',[null,1,0,1,0]);
add('pinch_middle_open','MIDDLE LOCK','Touch thumb to middle fingertip and extend index and little fingers.',[null,1,null,null,1],'middle');
add('pinch_ring_open','RING LOCK','Touch thumb to ring fingertip and extend index and middle fingers.',[null,1,1,null,null],'ring');
const pair=(id,left,right,ordered=true)=>{const a=GESTURES[left],b=GESTURES[right];GESTURES[id]={name:a.name+' + '+b.name,how:ordered?'SCREEN LEFT: '+a.name+'. SCREEN RIGHT: '+b.name+'. Hold both at the same time.':'Show '+a.name+' on one hand and '+b.name+' on the other, at the same time.',meme:'Two hands. One chance.',pair:[left,right],ordered};};
pair('dual_1','pinch_index','pinch_middle',false);
pair('dual_2','pinch_ring','pinch_pinky',false);
pair('dual_3','palm','inner_two',false);
pair('dual_4','pinch_pinky','three',false);
pair('dual_5','pinch_middle','shaka');
pair('dual_6','pinch_ring','outer_two');
pair('dual_7','middle_only','pinch_index');
pair('dual_8','pinch_pinky','ring_pinky');
pair('dual_9','pinch_middle_open','pinch_ring');
pair('dual_10','pinch_ring_open','pinch_pinky');
pair('dual_11','pinky_only','three');
pair('dual_12','inner_two','shaka');
pair('dual_13','pinch_ring','pinch_middle');
pair('dual_14','pinch_pinky','pinch_index');
pair('dual_15','three','pinch_middle_open');
pair('dual_16','outer_two','pinch_ring_open');
GESTURES.pinch_index.meme="The ration is this small. Good luck.";
GESTURES.pinch_middle.meme="One spore too many.";
GESTURES.pinch_ring.meme="No, you cannot craft a cure with that.";
GESTURES.pinch_pinky.meme="The tiniest survivor made it through.";
GESTURES.pinky_only.meme="Promise you are not infected.";
GESTURES.middle_only.meme="A formal complaint to the quarantine gate.";
GESTURES.inner_two.meme="The lock is stuck. Again.";
GESTURES.ring_pinky.meme="Two bullets left. Make them count.";
GESTURES.three.meme="Three supplies. Zero patience.";
GESTURES.shaka.meme="Nothing to see here, just a very normal survivor.";
GESTURES.pinch_middle_open.meme="The laboratory forgot its own passcode.";
GESTURES.pinch_ring_open.meme="This is why nobody trusts the scanner.";
export const SINGLE_HARD=['pinch_index','pinch_middle','pinch_ring','pinch_pinky','inner_two','ring_pinky','three','shaka','pinky_only','middle_only','pinch_middle_open','pinch_ring_open'];
export const DUAL_EASY=['dual_1','dual_2','dual_3','dual_4'];
export const DUAL_HARD=Array.from({length:12},(_,i)=>'dual_'+(i+5));
export const isHandGesture=id=>Boolean(GESTURES[id]?.finger||GESTURES[id]?.pair);
export const isDual=id=>Boolean(GESTURES[id]?.pair);
export const ruleFor=id=>{const g=GESTURES[id];if(!g?.finger)return null;return {fist:id==='fist',pattern:id==='pinch'?[null,null,null,null,null]:id==='okay'?[null,null,1,1,1]:g.pattern||[g.thumb,...g.finger],pinch:g.pinch||((id==='pinch'||id==='okay')?'index':null)};};
const IDX=[0,11,12,13,14,15,16,23,24];
const rounded=v=>Math.round(v*1000)/1000;
const pointValid=p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y);
const poseValid=p=>pointValid(p)&&(p.visibility??1)>.24&&(p.presence??1)>.24;
const xy=(p,aspect)=>[p.x*aspect,p.y];
const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const d3=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
const sane=(p,n)=>Array.isArray(p)&&p.length===n&&p.every(v=>Number.isFinite(v)&&Math.abs(v)<10);
const normalizeHand=(p,minScale)=>{const s=d3(p[0],p[9]);if(s<minScale)return null;const out=p.map(v=>v.map((x,i)=>rounded((x-p[0][i])/s)));return out.every(v=>sane(v,3))?out:null;};
const knownHints={Open_Palm:'palm',Closed_Fist:'fist',Victory:'peace',Pointing_Up:'point',Thumb_Up:'thumbs'};
export function features(landmarks,handLandmarks=[],aspect=1,worldLandmarks=[],modelGestures=[]){
  aspect=Math.max(.5,Math.min(3,aspect||1));
  const pairs=(Array.isArray(handLandmarks)?handLandmarks:[]).map((h,i)=>({h,i})).filter(({h})=>h?.length===21&&h.every(pointValid)).slice(0,2);
  const rawHands=[],hands=[],world=[],hints=[],positions=[],quality=[];
  for(const {h,i} of pairs){const image=normalizeHand(h.map(v=>[v.x*aspect,v.y,(v.z||0)*aspect]),.012);if(!image)continue;rawHands.push(h);hands.push(image);positions.push(rounded(1-h[0].x));const palmSpan=Math.max(distance(xy(h[0],aspect),xy(h[9],aspect)),distance(xy(h[5],aspect),xy(h[17],aspect)));const inFrame=h.filter(v=>v.x>-.015&&v.x<1.015&&v.y>-.015&&v.y<1.015).length/21;quality.push(rounded(Math.min(inFrame,clamp((palmSpan-.04)/.09))));const w=worldLandmarks?.[i];world.push(w?.length===21&&w.every(pointValid)?normalizeHand(w.map(v=>[v.x,v.y,v.z||0]),.0001):null);const hint=modelGestures?.[i]?.[0];hints.push(knownHints[hint?.categoryName]&&Number.isFinite(hint.score)?[knownHints[hint.categoryName],Math.max(0,Math.min(1,rounded(hint.score)))]:null);}
  let pose=null;
  if(landmarks&&poseValid(landmarks[11])&&poseValid(landmarks[12])){
    const l=xy(landmarks[11],aspect),r=xy(landmarks[12],aspect),cx=(l[0]+r[0])/2,cy=(l[1]+r[1])/2,s=distance(l,r);
    if(s>.035){const norm=p=>[(p[0]-cx)/s,(p[1]-cy)/s].map(rounded);pose=IDX.map(i=>poseValid(landmarks[i])?norm(xy(landmarks[i],aspect)):null);
      // Dedicated hand wrists rescue low-confidence pose wrists without guessing invisible hands.
      const wrists=rawHands.map(h=>norm(xy(h[0],aspect)));
      const assignments=[];for(let k=0;k<wrists.length;k++)for(const j of [5,6]){const body=pose[j],elbow=pose[j-2],side=pose[j-4];const ref=body||elbow||side;assignments.push({k,j,dist:ref?distance(wrists[k],ref):100});}
      const used=new Set(),slots=new Set();assignments.sort((a,b)=>a.dist-b.dist);for(const a of assignments){if(a.dist>1.6||used.has(a.k)||slots.has(a.j))continue;used.add(a.k);slots.add(a.j);if(!pose[a.j]||a.dist<.45)pose[a.j]=wrists[a.k];}
    }
  }
  return pose||hands.length?{pose,hands,world,hints,positions,quality}:null;
}
export const fingerStates=scanHand;
const singleIds=Object.keys(GESTURES).filter(id=>GESTURES[id].finger);
function labelState(state){
  if(!state)return {label:null,confidence:0,tracking:false};
  if(state.fist)return {label:'fist',confidence:state.fistConfidence,tracking:true,states:state};
  // Prefer exact contact, then constrained digit patterns, over generic labels.
  const candidates=singleIds.map(id=>({id,...matchHand(state,ruleFor(id))})).filter(r=>r.match);
  const priority=id=>id==='okay'?2:id==='pinch'?1:id.startsWith('pinch_')?3:0;
  candidates.sort((a,b)=>b.confidence-a.confidence||(priority(b.id)-priority(a.id)));
  if(state.pinchFinger){
    const contact=state.contacts.find(c=>c.finger===state.pinchFinger);
    return {label:'pinch_'+state.pinchFinger,confidence:.72+.27*(contact?.score||0),tracking:true,states:state};
  }
  const best=candidates[0];return {label:best?.id||null,confidence:best?.confidence||0,tracking:true,states:state};
}
function targetUncertain(state,id){
  const rule=ruleFor(id);if(!state||!rule)return true;
  if(state.pinchAmbiguous)return true;
  if(rule.pinch&&state.pinchFinger!==rule.pinch){
    const c=state.contacts.find(x=>x.finger===rule.pinch);
    if((!state.pinchFinger&&c?.score>.28)||(c?.touching&&c?.score>.35))return true;
  }
  return (rule.pattern||[]).some((v,i)=>v!==null&&!!v!==state.evidence[i].extended&&state.evidence[i].certainty<.72);
}
function handResult(h,w,hint,target,precomputed,quality=1){
  const state=precomputed??scanHand(h,w);if(!state)return {label:null,confidence:0,tracking:false};
  const own=target?matchHand(state,ruleFor(target)):null;
  if(own?.match)return {label:target,confidence:own.confidence,tracking:true,states:state};
  const best=labelState(state);
  // During uncertain extension or contacts, refrain from giving confident wrong feedback.
  if(target&&(best.label===target||targetUncertain(state,target)||quality<.35)){best.label=null;best.confidence=0;best.tracking=quality>=.35;}
  return best;
}
export function recognizeHand(h,w,hint){return handResult(h,w,hint,null).label;}
export function labelFromState(state){return labelState(state).label;}
function pairResult(f,target,precomputed){
  const g=GESTURES[target],hands=f.hands||[];
  if(hands.length<2)return {label:null,confidence:0,tracking:false};
  const states=precomputed||hands.slice(0,2).map((h,i)=>scanHand(h,f.world?.[i]));
  if(states.some(x=>!x))return {label:null,confidence:0,tracking:false};
  let order=[0,1];
  if(g.ordered){
    const positions=f.positions;
    if(!Array.isArray(positions)||positions.length!==2||positions.some(x=>!Number.isFinite(x))||Math.abs(positions[0]-positions[1])<.07)return {label:null,confidence:0,tracking:false};
    order=positions[0]<positions[1]?[0,1]:[1,0];
  }
  const check=indices=>g.pair.map((id,i)=>matchHand(states[indices[i]],ruleFor(id)));
  let a=check(order);if(!g.ordered&&!a.every(x=>x.match))a=check([...order].reverse());
  if(a.every(x=>x.match))return {label:target,confidence:Math.min(...a.map(x=>x.confidence)),tracking:true,states};
  // A stable, confidently identified pair which is not the requested pair is a mistake.
  // Unknown/marginal digits or close fingers cannot cause a fail.
  const labels=states.map(labelState);
  const viableOrders=g.ordered?[order]:[order,[...order].reverse()];
  const allClearlyWrong=viableOrders.every(indices=>indices.some((idx,i)=>!matchHand(states[idx],ruleFor(g.pair[i])).match&&!targetUncertain(states[idx],g.pair[i])));
  const confident=labels.every(x=>x.label&&x.confidence>=.94)&&allClearlyWrong&&!(f.quality||[]).some(q=>q<.35);
  return {label:confident?'wrong_pair:'+order.map(idx=>labels[idx].label).join('+'):null,confidence:confident?.94:0,tracking:true,states};
}
function recognizePose(f){
  if(!Array.isArray(f)||f.length!==9||f.some(p=>p!==null&&!sane(p,2))||!f[1]||!f[2])return null;
  const [nose,s1,s2,e1,e2,w1,w2,h1,h2]=f,n=nose||[0,-.68];
  const [left,right]=s1[0]<s2[0]?[[s1,e1,w1,h1],[s2,e2,w2,h2]]:[[s2,e2,w2,h2],[s1,e1,w1,h1]];
  const [ls,le,lw,lh]=left,[rs,re,rw,rh]=right;
  const low=(w,e)=>w?w[1]>.26:!!e&&e[1]>.25;
  const high=w=>!!w&&w[1]<n[1]-.12;
  const nearHead=w=>!!w&&Math.abs(w[0]-n[0])<.73&&Math.abs(w[1]-n[1])<.52;
  const nearTemple=w=>nearHead(w)&&Math.abs(w[0]-n[0])>.14&&w[1]<n[1]+.17;
  if(nearHead(lw)&&nearHead(rw)&&lw[0]<n[0]&&rw[0]>n[0]&&(!le||le[0]<-.28)&&(!re||re[0]>.28))return 'head';
  if(high(lw)&&high(rw)&&Math.abs(lw[0]-rw[0])>.42)return 'up';
  if(lw&&rw&&lw[0]<-.88&&rw[0]>.88&&Math.abs(lw[1])<.68&&Math.abs(rw[1])<.68)return 'wide';
  if(lw&&rw&&lw[0]>.04&&rw[0]<-.04&&lw[1]>-.44&&rw[1]>-.44&&lw[1]<.78&&rw[1]<.78)return 'cross';
  if((nearTemple(lw)&&low(rw,re))||(nearTemple(rw)&&low(lw,le)))return 'salute';
  const mouth=w=>!!w&&Math.abs(w[0]-n[0])<.36&&w[1]>n[1]+.04&&w[1]<n[1]+.62;
  if((mouth(lw)&&low(rw,re))||(mouth(rw)&&low(lw,le)))return 'mouth';
  if((high(lw)&&!nearHead(lw)&&low(rw,re))||(high(rw)&&!nearHead(rw)&&low(lw,le)))return 'one';
  if(lw&&rw&&lh&&rh&&le&&re&&distance(lw,lh)<.47&&distance(rw,rh)<.47&&le[0]<ls[0]-.13&&re[0]>rs[0]+.13)return 'hips';
  if(low(lw,le)&&low(rw,re)&&(!lw||Math.abs(lw[0]-ls[0])<.65)&&(!rw||Math.abs(rw[0]-rs[0])<.65)&&(!le||!lw||lw[1]>le[1]+.05)&&(!re||!rw||rw[1]>re[1]+.05))return 'neutral';
  return null;
}
export function recognizeDetailed(f,target,precomputed){
  if(Array.isArray(f)){const label=recognizePose(f);return {label,confidence:label ? .92 : 0,tracking:!!f[1]&&!!f[2]};}
  if(!f||typeof f!=='object')return {label:null,confidence:0,tracking:false};
  if(isDual(target))return pairResult(f,target,precomputed);
  if(!target||isHandGesture(target)){const results=Array.isArray(f.hands)?f.hands.slice(0,2).map((h,i)=>handResult(h,f.world?.[i],f.hints?.[i],target,precomputed?.[i],f.quality?.[i]??1)):[];const correct=results.filter(r=>r.label===target).sort((a,b)=>b.confidence-a.confidence)[0];if(correct)return correct;if(target&&results.length>1&&(!results.every(r=>r.label&&r.confidence>=.92)||results[0].label!==results[1].label))return {label:null,confidence:0,tracking:true};const strongest=results.sort((a,b)=>b.confidence-a.confidence)[0];if(target||strongest?.label)return strongest||{label:null,confidence:0,tracking:false};}
  const label=recognizePose(f.pose);const visible=f.pose?.filter(Boolean).length||0;return {label,confidence:label?(visible>=6?.94:.73):0,tracking:!!f.pose?.[1]&&!!f.pose?.[2]};
}
export function recognize(f,target){return recognizeDetailed(f,target).label;}
