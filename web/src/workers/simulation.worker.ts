/// <reference lib="webworker" />
import loadMujoco, { type MainModule, type MjData, type MjModel } from "@mujoco/mujoco";
import armXml from "../../../src/retarget_controller/targets/models/seven_joint_arm.xml?raw";
import tentacleXml from "../../../src/retarget_controller/targets/models/seven_joint_tentacle.xml?raw";
import type { EmbodimentId } from "../simulation/embodiments";
import { advanceFixedStepClock } from "../simulation/fixedStepClock";

let mujoco:MainModule|undefined,model:MjModel|undefined,data:MjData|undefined,timer:number|undefined,lastTickMs:number|undefined,stepRemainderSeconds=0;
const ranges=[[-2.9,2.9],[-1.75,1.75],[-2.9,2.9],[-2.9,-.1],[-2.9,2.9],[-.1,3.7],[-2.9,2.9]] as const;
const models:Record<EmbodimentId,string>={arm:armXml,tentacle:tentacleXml};
function step(){if(!mujoco||!model||!data)return;const now=performance.now();if(lastTickMs===undefined)lastTickMs=now;const advance=advanceFixedStepClock(stepRemainderSeconds,(now-lastTickMs)/1000,model.opt.timestep);lastTickMs=now;stepRemainderSeconds=advance.remainderSeconds;for(let index=0;index<advance.steps;index++)mujoco.mj_step(model,data);const qpos=Array.from((data.qpos as Float64Array).slice(0,7));self.postMessage({type:"state",qpos});}
function resetClock(){lastTickMs=performance.now();stepRemainderSeconds=0;}
function loadModel(embodiment:EmbodimentId){if(!mujoco)return;data?.delete();model?.delete();model=mujoco.MjModel.from_xml_string(models[embodiment]);data=new mujoco.MjData(model);resetClock();self.postMessage({type:"ready",ranges,embodiment});}
self.onmessage=async(event:MessageEvent<{type:string;values?:number[];embodiment?:EmbodimentId}>)=>{
 try{
  if(event.data.type==="init"){
    mujoco=await loadMujoco();loadModel(event.data.embodiment??"arm");timer=self.setInterval(step,1000/60);
  }else if(event.data.type==="load"&&event.data.embodiment){loadModel(event.data.embodiment);
  }else if(event.data.type==="command"&&data){event.data.values?.forEach((value,i)=>{if(i<7)(data!.ctrl as Float64Array)[i]=Math.min(ranges[i]![1],Math.max(ranges[i]![0],value));});}
  else if(event.data.type==="reset"&&mujoco&&model&&data){mujoco.mj_resetData(model,data);resetClock();}
 }catch(error){self.postMessage({type:"error",message:error instanceof Error?error.message:String(error)});}
};
self.addEventListener("close",()=>{if(timer!==undefined)clearInterval(timer);data?.delete();model?.delete();});
