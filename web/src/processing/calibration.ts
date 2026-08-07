import type { Processor, Sample, SignalFrame } from "../core/contracts";

export class CalibratedRangeNormalizer implements Processor<SignalFrame> {
  ready=false; private started?:number; private samples:number[][]=[]; private lower?:Float64Array; private upper?:Float64Array;
  constructor(readonly durationMs=3000,readonly minimumSamples=12){}
  reset(){this.ready=false;this.started=undefined;this.samples=[];this.lower=undefined;this.upper=undefined;}
  progress(now:number){return this.ready?1:this.started===undefined?0:Math.min(1,(now-this.started)/this.durationMs);}
  process(sample:Sample<SignalFrame>):Sample<SignalFrame>{if(!this.ready)this.observe(sample);if(!this.ready)return sample;const frame=sample.value,values=new Float64Array(frame.values.length);for(let i=0;i<values.length;i++)values[i]=frame.valid[i]?Math.min(1,Math.max(0,(frame.values[i]!-this.lower![i]!)/(this.upper![i]!-this.lower![i]!))):Number.NaN;return{...sample,value:{...frame,values,confidence:frame.confidence.slice(),valid:frame.valid.slice()}};}
  private observe(sample:Sample<SignalFrame>){const frame=sample.value;if(this.started===undefined){this.started=sample.timestampMs;this.samples=frame.schema.specs.map(()=>[]);}frame.values.forEach((value,i)=>{if(frame.valid[i]&&Number.isFinite(value))this.samples[i]!.push(value);});if(sample.timestampMs-this.started>=this.durationMs)this.finish(frame);}
  private finish(frame:SignalFrame){this.lower=new Float64Array(frame.values.length);this.upper=new Float64Array(frame.values.length);frame.schema.specs.forEach((spec,i)=>{const fallback=spec.expectedRange??[0,1],sorted=[...this.samples[i]!].sort((a,b)=>a-b);let lo=fallback[0],hi=fallback[1];if(sorted.length>=this.minimumSamples){const q5=percentile(sorted,.05),q95=percentile(sorted,.95);if(Number.isFinite(q5+q95)&&q95-q5>=.05*Math.max(fallback[1]-fallback[0],1e-6)){const pad=.05*(q95-q5);lo=q5-pad;hi=q95+pad;}}this.lower![i]=lo;this.upper![i]=hi;});this.ready=true;}
}
function percentile(sorted:number[],q:number){const pos=(sorted.length-1)*q,base=Math.floor(pos),rest=pos-base;return sorted[base]!+(sorted[base+1]===undefined?0:rest*(sorted[base+1]!-sorted[base]!));}

