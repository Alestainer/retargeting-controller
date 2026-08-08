import { createSchema, type Sample, type SignalFrame, type SignalSchema, type SignalSpec } from "../core/contracts";
import type { LandmarkObservation, LandmarkTopology } from "../recognition/landmarks";

type Definition = { kind: "bend"|"orientation"|"distance"|"centroid_x"|"centroid_y"|"bbox_width"|"bbox_height"; ids: readonly number[] };

export class LandmarkGeometryExtractor {
  readonly schema: SignalSchema;
  private readonly definitions: Definition[] = [];

  constructor(private readonly topology: LandmarkTopology) {
    const specs: SignalSpec[] = [];
    for (const [a,c,b] of topology.angleTriplets) {
      this.definitions.push({ kind: "bend", ids: [a,c,b] });
      specs.push({ id: `${topology.id}.bend.${topology.nodeNames[c]}`, label: `${topology.nodeNames[c]} bend`, unit: "rad", expectedRange: [0,Math.PI], visualBinding: { pointIndices:[c], edges:[[a,c],[c,b]] } });
    }
    for (const [a,b] of topology.edges) {
      this.definitions.push({ kind: "orientation", ids:[a,b] });
      specs.push({ id:`${topology.id}.orientation.${a}.${b}`, label:`${topology.nodeNames[a]}–${topology.nodeNames[b]} angle`, unit:"rad", expectedRange:[-Math.PI,Math.PI], cyclicPeriod:2*Math.PI, visualBinding:{edges:[[a,b]]}, selectable:false });
    }
    for (const [a,b] of topology.normalizedDistancePairs) {
      this.definitions.push({ kind:"distance", ids:[a,b] });
      specs.push({ id:`${topology.id}.distance.${a}.${b}`, label:`${topology.nodeNames[a]}–${topology.nodeNames[b]} distance`, unit:"palm width", expectedRange:[0,4], visualBinding:{pointIndices:[a,b],edges:[[a,b]]}, selectable:false });
    }
    const all = topology.nodeNames.map((_,i)=>i);
    for (const [kind,label,binding] of [
      ["centroid_x","hand center x",{pointIndices:all,centroid:true}],
      ["centroid_y","hand center y",{pointIndices:all,centroid:true}],
      ["bbox_width","hand width",{pointIndices:all,boundingBox:true}],
      ["bbox_height","hand height",{pointIndices:all,boundingBox:true}],
    ] as const) {
      this.definitions.push({kind,ids:all});
      specs.push({id:`${topology.id}.${kind}`,label,unit:"image fraction",expectedRange:[0,1],visualBinding:binding,selectable:kind==="centroid_x"||kind==="centroid_y"});
    }
    this.schema = createSchema(specs);
  }

  extract(sample: Sample<LandmarkObservation>): Sample<SignalFrame> {
    if (sample.value.topologyId !== this.topology.id) throw new Error("Unexpected landmark topology");
    const points=sample.value.points, values=new Float64Array(this.definitions.length), confidence=new Float64Array(this.definitions.length), valid=new Uint8Array(this.definitions.length);
    values.fill(Number.NaN);
    const normEdge=this.topology.normalizationEdge;
    const norm=normEdge ? distance(points[normEdge[0]]!,points[normEdge[1]]!) : 1;
    this.definitions.forEach((definition,index)=>{
      confidence[index]=Math.min(...definition.ids.map(id=>sample.value.confidence[id] ?? 0));
      const p=definition.ids.map(id=>points[id]!); let value: number | undefined;
      if(definition.kind==="bend") { const [a,c,b]=p as [typeof p[0],typeof p[0],typeof p[0]]; const ux=a.x-c.x,uy=a.y-c.y,vx=b.x-c.x,vy=b.y-c.y,den=Math.hypot(ux,uy)*Math.hypot(vx,vy); if(den>1e-8)value=Math.PI-Math.acos(clamp((ux*vx+uy*vy)/den,-1,1)); }
      else if(definition.kind==="orientation") { const [a,b]=p as [typeof p[0],typeof p[0]]; if(distance(a,b)>1e-8)value=Math.atan2(b.y-a.y,b.x-a.x); }
      else if(definition.kind==="distance" && norm>1e-8)value=distance(p[0]!,p[1]!)/norm;
      else if(definition.kind==="centroid_x")value=p.reduce((s,q)=>s+q.x,0)/p.length;
      else if(definition.kind==="centroid_y")value=p.reduce((s,q)=>s+q.y,0)/p.length;
      else if(definition.kind==="bbox_width")value=Math.max(...p.map(q=>q.x))-Math.min(...p.map(q=>q.x));
      else if(definition.kind==="bbox_height")value=Math.max(...p.map(q=>q.y))-Math.min(...p.map(q=>q.y));
      if(value!==undefined && Number.isFinite(value) && confidence[index]>=0.05){values[index]=value;valid[index]=1;}
    });
    return {...sample,value:{schema:this.schema,values,confidence,valid}};
  }
}
const clamp=(v:number,lo:number,hi:number)=>Math.min(hi,Math.max(lo,v));
const distance=(a:{x:number;y:number},b:{x:number;y:number})=>Math.hypot(b.x-a.x,b.y-a.y);
