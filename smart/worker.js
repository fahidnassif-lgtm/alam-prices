import * as ort from './v1/ort.mjs';
// Smart photo search: DINOv2-small beside the page. Index: emb2.json (every photo of every product).
const at=p=>new URL(p,import.meta.url).href,ok=r=>{if(!r.ok)throw new Error(r.url+' '+r.status);return r};
let ready=null,ses,ids,V,N;
async function run(px){const a=new Float32Array(150528);for(let i=0,j=0;j<50176;i+=4,j++){a[j]=(px[i]/255-.485)/.229;a[j+50176]=(px[i+1]/255-.456)/.224;a[j+100352]=(px[i+2]/255-.406)/.225}
 const o=await ses.run({[ses.inputNames[0]]:new ort.Tensor('float32',a,[1,3,224,224])});const v=o[ses.outputNames[0]].data.slice(0,384);const n=Math.hypot(...v);return v.map(x=>x/n)}
async function init(){
 const [m,w,e]=await Promise.all([fetch(at('v1/model.onnx')).then(ok).then(r=>r.arrayBuffer()),fetch(at('v1/ort.wasm')).then(ok).then(r=>r.arrayBuffer()),fetch(at('../emb2.json')).then(ok).then(r=>r.json())]);
 postMessage({st:'start'});
 ort.env.wasm.numThreads=1;ort.env.wasm.wasmBinary=w;ses=await ort.InferenceSession.create(new Uint8Array(m),{executionProviders:['wasm']});
 const b=atob(e.b64);V=new Int8Array(b.length);for(let i=0;i<b.length;i++)V[i]=b.charCodeAt(i);ids=e.ids;
 N=ids.map((_,i)=>{let n=0;for(let j=i*384;j<i*384+384;j++)n+=V[j]*V[j];return Math.sqrt(n)||1});
 await run(new Uint8ClampedArray(200704));postMessage({st:'ready'})}
const get=()=>ready||(ready=init().catch(e=>{ready=null;throw e}));
onmessage=async({data:m})=>{try{await get();if(!m.px)return postMessage({n:m.n,ids:[]});
 const best=new Map();for(const p of m.px){const q=await run(p);for(let i=0,o=0;i<ids.length;i++,o+=384){let a=0;for(let j=0;j<384;j++)a+=q[j]*V[o+j];a/=N[i];if(!(best.get(ids[i])>=a))best.set(ids[i],a)}}
 postMessage({n:m.n,ids:[...best].sort((a,b)=>b[1]-a[1]).slice(0,40).map(x=>x[0])})}catch(e){postMessage({n:m.n,err:String(e)})}};
