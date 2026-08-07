/// <reference lib="webworker" />
import loadMujoco, { type MainModule, type MjData, type MjModel } from "@mujoco/mujoco";
import modelXml from "../../../src/retarget_controller/targets/models/seven_joint_arm.xml?raw";

let mujoco:MainModule|undefined,model:MjModel|undefined,data:MjData|undefined,timer:number|undefined;
const ranges=[[-2.9,2.9],[-1.75,1.75],[-2.9,2.9],[-2.9,-.1],[-2.9,2.9],[-.1,3.7],[-2.9,2.9]] as const;
function step(){if(!mujoco||!model||!data)return;mujoco.mj_step(model,data);const qpos=Array.from((data.qpos as Float64Array).slice(0,7));self.postMessage({type:"state",qpos});}
self.onmessage=async(event:MessageEvent<{type:string;values?:number[]}>)=>{
 try{
  if(event.data.type==="init"){
    mujoco=await loadMujoco();model=mujoco.MjModel.from_xml_string(modelXml);data=new mujoco.MjData(model);
    timer=self.setInterval(step,1000/60);self.postMessage({type:"ready",ranges});
  }else if(event.data.type==="command"&&data){event.data.values?.forEach((value,i)=>{if(i<7)(data!.ctrl as Float64Array)[i]=Math.min(ranges[i]![1],Math.max(ranges[i]![0],value));});}
  else if(event.data.type==="reset"&&mujoco&&model&&data){mujoco.mj_resetData(model,data);}
 }catch(error){self.postMessage({type:"error",message:error instanceof Error?error.message:String(error)});}
};
self.addEventListener("close",()=>{if(timer!==undefined)clearInterval(timer);data?.delete();model?.delete();});

