import type { Landmark } from "./landmarks";
const REST:[[number,number],[number,number],[number,number],[number,number],[number,number]][]=[
 [[.5,.84],[.40,.72],[.34,.59],[.29,.48],[.24,.38]],
 [[.5,.84],[.43,.61],[.42,.43],[.41,.28],[.40,.14]],
 [[.5,.84],[.50,.59],[.50,.39],[.50,.23],[.50,.09]],
 [[.5,.84],[.57,.61],[.59,.43],[.60,.29],[.61,.17]],
 [[.5,.84],[.64,.66],[.68,.51],[.70,.39],[.72,.29]],
];
export function syntheticHand(timeMs:number):Landmark[]{const t=timeMs/1000,points:Landmark[]=[];REST.forEach((finger,f)=>finger.forEach(([x,y],i)=>{if(f>0&&i===0)return;const curl=(.5+.5*Math.sin(t*(.7+f*.13)+f))*i*.035;points.push({x:x+.08*Math.sin(t*.43)+.008*Math.sin(t*1.7+i),y:y+curl+.04*Math.cos(t*.37),z:.03*Math.sin(t+f)});}));return points;}

