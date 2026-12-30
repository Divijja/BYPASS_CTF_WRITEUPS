// Rolling evidence gate: a transient wrong/ambiguous frame cannot erase a valid
// finger contact. Separately accumulate sustained, high-confidence wrong poses.
export const MIN_CORRECT_MS=180, MIN_WRONG_MS=1450, MAX_DROPOUT_MS=420;
export const ROUND_GRACE_MS=1500, RUN_GRACE_MS=6000;
export class GestureGate{
  constructor(){this.reset();}
  reset(){this.target=null;this.correct=[];this.lastCorrect=null;this.wrong=[];this.wrongLabel=null;this.lastWrong=null;}
  clearWrong(){this.wrong=[];this.wrongLabel=null;this.lastWrong=null;}
  update(result,frame,t,target){
    if(this.target!==target){this.reset();this.target=target;}
    const right=result?.label===target&&result.confidence>=.65;
    const wrong=!!result?.label&&result.label!==target&&result.confidence>=.94&&!(target!=='neutral'&&result.label==='neutral');
    if(this.lastCorrect!==null&&t-this.lastCorrect>MAX_DROPOUT_MS){this.correct=[];this.lastCorrect=null;}
    if(this.lastWrong!==null&&t-this.lastWrong>MAX_DROPOUT_MS)this.clearWrong();
    if(right){
      this.clearWrong();
      this.lastCorrect=t;this.correct.push({t,frame});
      this.correct=this.correct.filter(e=>t-e.t<=950).slice(-12);
      const hold=target==='neutral'?650:MIN_CORRECT_MS;
      const elapsed=t-this.correct[0].t,progress=Math.min(1,elapsed/hold,this.correct.length/4);
      if(elapsed>=hold&&this.correct.length>=4)return {progress:1,send:this.correct.slice(-6).map(e=>e.frame),right:true};
      return {progress};
    }
    // A false contact (especially an adjacent digit) may flicker for 1-2
    // frames. Don't accumulate wrong evidence until recent correct samples expire.
    if(wrong&&(this.lastCorrect===null||t-this.lastCorrect>MAX_DROPOUT_MS)){
      if(this.wrongLabel!==result.label){this.clearWrong();this.wrongLabel=result.label;}
      this.wrong.push({t,frame});this.lastWrong=t;
      const elapsed=t-this.wrong[0].t;
      if(elapsed>=MIN_WRONG_MS&&this.wrong.length>=6)return {progress:1,send:this.wrong.slice(-6).map(e=>e.frame),right:false};
      if(this.wrong.length>60)this.wrong=this.wrong.slice(-60);
    }else if(!wrong&&this.lastWrong!==null&&t-this.lastWrong>250)this.clearWrong();
    // Preserve visible hold progress through brief uncertainty, but don't
    // submit stale/uncertain frames to the server.
    let progress=0;
    if(this.correct.length&&this.lastCorrect!==null){const age=t-this.lastCorrect,hold=target==='neutral'?650:MIN_CORRECT_MS;progress=Math.min(.95,(this.lastCorrect-this.correct[0].t)/hold,this.correct.length/4)*Math.max(0,1-age/MAX_DROPOUT_MS);}
    return {progress};
  }
}
export function recoveryCredit(previous,current,delta,budget){return current?previous:Math.min(ROUND_GRACE_MS,Math.max(0,budget),previous+Math.max(0,Math.min(delta,250)));}
