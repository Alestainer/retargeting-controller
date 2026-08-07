import type { Landmark } from "./landmarks";

export class VisionClient {
  private worker?:Worker; private busy=false; ready=false;
  onResult?:(timestampMs:number,landmarks:Landmark[])=>void; onError?:(message:string)=>void;
  async initialize(){this.worker=new Worker(new URL("../workers/vision.worker.ts",import.meta.url),{type:"module"});this.worker.onmessage=event=>{const m=event.data as {type:string;timestampMs:number;landmarks:Landmark[];message:string};if(m.type==="ready")this.ready=true;else if(m.type==="result"){this.busy=false;this.onResult?.(m.timestampMs,m.landmarks);}else if(m.type==="error"){this.busy=false;this.onError?.(m.message);}};this.worker.postMessage({type:"init",wasmBase:new URL("vendor/mediapipe/",document.baseURI).href,modelUrl:new URL("models/hand_landmarker.task",document.baseURI).href});}
  submit(bitmap:ImageBitmap,timestampMs:number){if(!this.worker||!this.ready||this.busy){bitmap.close();return false;}this.busy=true;this.worker.postMessage({type:"frame",bitmap,timestampMs},[bitmap]);return true;}
  dispose(){this.worker?.terminate();}
}

