import type { ControlPort } from "../core/contracts";
import type { EmbodimentId } from "./embodiments";

const RANGES=[[-2.9,2.9],[-1.75,1.75],[-2.9,2.9],[-2.9,-.1],[-2.9,2.9],[-.1,3.7],[-2.9,2.9]] as const;
export const ARM_PORTS:readonly ControlPort[]=RANGES.map(([minimum,maximum],index)=>({id:`joint_${index+1}`,label:`Joint ${index+1}`,mode:"position",minimum,maximum,unit:"rad",visualBinding:{elementNames:[`link_${index+1}`]}}));
export class SimulationClient {
 private worker=new Worker(new URL("../workers/simulation.worker.ts",import.meta.url),{type:"module"});ready=false;onState?:(qpos:number[])=>void;onError?:(message:string)=>void;
 constructor(embodiment:EmbodimentId="arm"){this.worker.onerror=event=>{event.preventDefault();this.fail("Physics worker failed to load. Reload the page to get the latest deployment.");};this.worker.onmessageerror=()=>this.fail("Physics worker returned an unreadable response. Reload the page and try again.");this.worker.onmessage=event=>{const m=event.data as {type:string;qpos:number[];message:string};if(m.type==="ready")this.ready=true;else if(m.type==="state")this.onState?.(m.qpos);else if(m.type==="error")this.fail(m.message);};this.worker.postMessage({type:"init",embodiment});}
 command(values:ArrayLike<number>){this.worker.postMessage({type:"command",values:Array.from(values)});}
 load(embodiment:EmbodimentId){this.ready=false;this.worker.postMessage({type:"load",embodiment});}
 reset(){this.worker.postMessage({type:"reset"});}dispose(){this.worker.terminate();}
 private fail(message:string){this.ready=false;this.onError?.(message);}
}
