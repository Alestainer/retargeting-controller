import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { MappingPlan, Sample } from "./core/contracts";
import { HAND_TOPOLOGY } from "./features/handTopology";
import { LandmarkGeometryExtractor } from "./features/landmarkGeometry";
import { executeMapping } from "./mapping/executor";
import { createRandomMapping } from "./mapping/randomMapping";
import { CalibratedRangeNormalizer } from "./processing/calibration";
import type { Landmark, LandmarkObservation } from "./recognition/landmarks";
import { syntheticHand } from "./recognition/syntheticHand";
import { VisionClient } from "./recognition/visionClient";
import { drawHand } from "./rendering/handOverlay";
import { RobotRenderer } from "./rendering/robotRenderer";
import { ARM_PORTS, SimulationClient } from "./simulation/simulationClient";

type RunState="loading"|"ready"|"waiting"|"calibrating"|"running"|"paused"|"lost"|"error";
const extractor=new LandmarkGeometryExtractor(HAND_TOPOLOGY);
const synthetic=new URLSearchParams(location.search).get("synthetic")==="1";
const INITIAL_SEED=crypto.getRandomValues(new Uint32Array(1))[0]!;
const INITIAL_PLAN=createRandomMapping(extractor.schema,ARM_PORTS,INITIAL_SEED);

export default function App(){
 const videoRef=useRef<HTMLVideoElement>(null),overlayRef=useRef<HTMLCanvasElement>(null),robotRef=useRef<HTMLCanvasElement>(null),visionRef=useRef<VisionClient|undefined>(undefined),simulationRef=useRef<SimulationClient|undefined>(undefined),rendererRef=useRef<RobotRenderer|undefined>(undefined),streamRef=useRef<MediaStream|undefined>(undefined),cameraFrameRef=useRef(0),sequenceRef=useRef(0),normalizerRef=useRef(new CalibratedRangeNormalizer()),planRef=useRef<MappingPlan>(INITIAL_PLAN),pausedRef=useRef(false);
 const [state,setState]=useState<RunState>("loading"),[detail,setDetail]=useState("Loading browser runtimes…"),[progress,setProgress]=useState(0),[seed,setSeed]=useState(INITIAL_SEED),[plan,setPlan]=useState(INITIAL_PLAN),[paused,setPaused]=useState(false),[physicsReady,setPhysicsReady]=useState(false),[cameraStarted,setCameraStarted]=useState(synthetic),[cameraStarting,setCameraStarting]=useState(false);
 const selected=useMemo(()=>plan.assignments.map(a=>({assignment:a,spec:extractor.schema.specs[extractor.schema.indexById.get(a.sourceId)!]!,port:ARM_PORTS.find(p=>p.id===a.targetId)!})),[plan]);

 const consume=useCallback((timestampMs:number,points:Landmark[])=>{if(points.length!==21){setState("lost");setDetail("Show one hand to the camera");return;}const observation:LandmarkObservation={topologyId:HAND_TOPOLOGY.id,points,confidence:new Float64Array(21).fill(1)},sample:Sample<LandmarkObservation>={timestampMs,sequence:sequenceRef.current++,value:observation};const raw=extractor.extract(sample);const normalized=normalizerRef.current.process(raw);const p=normalizerRef.current.progress(timestampMs);setProgress(p);drawHand(overlayRef.current!,points,extractor.schema,planRef.current!.assignments);if(!normalizerRef.current.ready){setState("calibrating");setDetail("Move naturally through a comfortable range");return;}if(pausedRef.current){setState("paused");setDetail("Control held — press Space to resume");return;}const command=executeMapping(normalized.value,planRef.current!,ARM_PORTS);simulationRef.current?.command(command.values);setState("running");setDetail("Live control");},[]);

 useEffect(()=>{const simulation=new SimulationClient();simulationRef.current=simulation;simulation.onState=q=>{setPhysicsReady(true);rendererRef.current?.setJoints(q);};simulation.onError=message=>{setState("error");setDetail(`MuJoCo: ${message}`);};if(!synthetic){const vision=new VisionClient();visionRef.current=vision;vision.onResult=consume;vision.onError=message=>{setState("error");setDetail(`Vision: ${message}`);};void vision.initialize();}return()=>{cancelAnimationFrame(cameraFrameRef.current);visionRef.current?.dispose();simulation.dispose();streamRef.current?.getTracks().forEach(track=>track.stop());};},[consume]);

 useEffect(()=>{if(!robotRef.current)return;rendererRef.current?.dispose();rendererRef.current=new RobotRenderer(robotRef.current,plan.assignments);return()=>rendererRef.current?.dispose();},[plan]);

 useEffect(()=>{if(!synthetic)return;let frame=0;const loop=(now:number)=>{consume(now,syntheticHand(now));frame=requestAnimationFrame(loop);};frame=requestAnimationFrame(loop);return()=>cancelAnimationFrame(frame);},[consume]);

 const startCamera=async()=>{if(cameraStarting||cameraStarted)return;try{setCameraStarting(true);setState("waiting");setDetail("Requesting camera permission…");const stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:"user",width:{ideal:1280},height:{ideal:720}},audio:false});streamRef.current=stream;const video=videoRef.current!;video.srcObject=stream;await video.play();setCameraStarted(true);setState("waiting");setDetail("Show one hand to begin calibration");const loop=async(now:number)=>{if(video.readyState>=2&&visionRef.current?.ready){const bitmap=await createImageBitmap(video);visionRef.current.submit(bitmap,now);}cameraFrameRef.current=requestAnimationFrame(loop);};cameraFrameRef.current=requestAnimationFrame(loop);}catch(error){setState("error");setDetail(error instanceof Error?error.message:String(error));}finally{setCameraStarting(false);}};
 const calibrate=useCallback(()=>{if(!cameraStarted){setState("ready");setDetail("Enable the camera before calibrating");return;}normalizerRef.current.reset();setProgress(0);simulationRef.current?.reset();setState("calibrating");setDetail("Move naturally through a comfortable range");},[cameraStarted]);
 const remap=useCallback(()=>{const next=crypto.getRandomValues(new Uint32Array(1))[0]!;const nextPlan=createRandomMapping(extractor.schema,ARM_PORTS,next);planRef.current=nextPlan;setSeed(next);setPlan(nextPlan);calibrate();},[calibrate]);
 const togglePause=useCallback(()=>setPaused(value=>{pausedRef.current=!value;return !value;}),[]);
 useEffect(()=>{const keys=(event:KeyboardEvent)=>{if(event.repeat)return;if(event.key.toLowerCase()==="c")calibrate();else if(event.key.toLowerCase()==="r")remap();else if(event.code==="Space"){event.preventDefault();togglePause();}};addEventListener("keydown",keys);return()=>removeEventListener("keydown",keys);},[calibrate,remap,togglePause]);
 useEffect(()=>{if(state==="loading"){const timer=setInterval(()=>{if(simulationRef.current?.ready&&(synthetic||visionRef.current?.ready)){setState("ready");setDetail(synthetic?"Synthetic source loaded":"Camera and runtimes ready");}},100);return()=>clearInterval(timer);}},[state]);

 return <main className="shell">
  <header><div><div className="eyebrow"><span className="pulse"/> UNIVERSAL RETARGETING LAB</div><h1>Move anything.<br/><em>Control anything.</em></h1></div><div className="runtime"><span>LOCAL / BROWSER</span><strong>7 DoF · MuJoCo</strong></div></header>
  <section className="stage">
   <article className="panel source"><PanelTop index="01" title="Human signal" tag={synthetic?"SYNTHETIC":"MEDIAPIPE"}/><div className="viewport camera"><video ref={videoRef} muted playsInline/><canvas ref={overlayRef}/>{!synthetic&&!cameraStarted&&<div className="camera-gate"><p>Camera input is off</p><button className="start" disabled={cameraStarting} onClick={startCamera}>{cameraStarting?"Requesting access…":"Enable camera"} <span>↗</span></button><small>Your video stays on this device.</small></div>}{synthetic&&<div className="synthetic-label">GENERATED LANDMARK STREAM</div>}<Status state={state} detail={detail} progress={progress}/></div>
   </article>
   <div className="bridge"><span>7×</span><i>→</i><small>RANDOM<br/>MAPPING</small></div>
   <article className="panel target"><PanelTop index="02" title="Robot target" tag="MUJOCO WASM"/><div className="viewport robot"><canvas ref={robotRef}/><div className="axes">Z<br/>↑&nbsp;&nbsp; Y →</div><Status state={physicsReady?"running":"loading"} detail={physicsReady?"Physics ready for commands":"Loading physics…"} progress={0}/></div></article>
  </section>
  <section className="mapping"><div className="mapping-head"><div><span className="eyebrow">ACTIVE PATCH</span><h2>Signal map</h2></div><div className="seed">SEED <code>{seed.toString(16).toUpperCase().padStart(8,"0")}</code></div></div><div className="mapping-grid">{selected.map(({assignment,spec,port},index)=><div className="map-row" key={assignment.sourceId} style={{"--signal":assignment.color} as React.CSSProperties}><span className="map-number">{String(index+1).padStart(2,"0")}</span><span className="swatch"/><div><strong>{spec.label}</strong><small>{spec.unit}</small></div><span className="direction">{assignment.inverted?"←":"→"}</span><div><strong>{port.label}</strong><small>{port.minimum.toFixed(1)}…{port.maximum.toFixed(1)} rad</small></div></div>)}</div></section>
  <footer><div className="controls"><button onClick={calibrate}><kbd>C</kbd> Calibrate</button><button onClick={remap}><kbd>R</kbd> New mapping</button><button onClick={togglePause}><kbd>Space</kbd> {paused?"Resume":"Pause"}</button></div><p>No video leaves this device. Recognition and physics run locally.</p></footer>
 </main>;
}
function PanelTop({index,title,tag}:{index:string;title:string;tag:string}){return <div className="panel-top"><span>{index}</span><h2>{title}</h2><small>{tag}</small></div>;}
function Status({state,detail,progress}:{state:RunState;detail:string;progress:number}){return <div className={`status ${state}`}><span/><div><strong>{state.replace("lost","tracking lost")}</strong><small>{detail}</small></div>{state==="calibrating"&&<b>{Math.round(progress*100)}%</b>}</div>;}
