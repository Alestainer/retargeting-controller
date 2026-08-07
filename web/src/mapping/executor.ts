import type { CommandFrame, ControlPort, MappingPlan, SignalFrame } from "../core/contracts";

export function executeMapping(frame:SignalFrame,plan:MappingPlan,ports:readonly ControlPort[]):CommandFrame {
  const portIds=ports.map(p=>p.id), values=new Float64Array(ports.length), valid=new Uint8Array(ports.length);
  ports.forEach((port,i)=>values[i]=(port.minimum+port.maximum)/2);
  for(const assignment of plan.assignments){const sourceIndex=frame.schema.indexById.get(assignment.sourceId),targetIndex=ports.findIndex(p=>p.id===assignment.targetId);if(sourceIndex===undefined||targetIndex<0||!frame.valid[sourceIndex])continue;const port=ports[targetIndex]!,normalized=assignment.inverted?1-frame.values[sourceIndex]!:frame.values[sourceIndex]!;values[targetIndex]=port.minimum+Math.min(1,Math.max(0,normalized))*(port.maximum-port.minimum);valid[targetIndex]=1;}
  return {portIds,values,valid};
}

