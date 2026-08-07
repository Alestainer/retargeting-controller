import type { Assignment, ControlPort, MappingPlan, SignalSchema } from "../core/contracts";

export const PALETTE = ["#ff4d6d","#ffd166","#06d6a0","#00bbf9","#8b5cf6","#ff8c42","#f15bb5"] as const;
function mulberry32(seed:number){return()=>{let t=seed+=0x6d2b79f5;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296;};}
function shuffle<T>(items:readonly T[],random:()=>number):T[]{const result=[...items];for(let i=result.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[result[i],result[j]]=[result[j]!,result[i]!];}return result;}

export function createRandomMapping(schema:SignalSchema,ports:readonly ControlPort[],seed:number,count=7):MappingPlan {
  const random=mulberry32(seed>>>0), sources=shuffle(schema.specs.filter(s=>s.selectable!==false),random).slice(0,count), targets=shuffle(ports,random).slice(0,count);
  if(sources.length<count||targets.length<count)throw new Error(`Need ${count} source signals and target ports`);
  const assignments:Assignment[]=sources.map((source,index)=>({sourceId:source.id,targetId:targets[index]!.id,inverted:random()>=0.5,color:PALETTE[index]!}));
  return {seed,assignments};
}

