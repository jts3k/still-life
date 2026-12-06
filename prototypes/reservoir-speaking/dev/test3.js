const E=require('./esn_core.js');const fs=require('fs');
const text=fs.readFileSync('test.js','utf8').match(/`([^`]+)`/)[1];
(async()=>{const N=400,p={rho:0.95,leak:0.6,inScale:1,audioGain:0};
const m=E.buildESN(text,N,7);await E.trainESN(m,text,p,{ridge:1e-4});
const r=E.makeRng(5);const y=new Float32Array(m.V);
for(const g of [0.1,0.2,0.4,0.8]){let c=m.idx.get(' ');m.x=new Float32Array(N);let s='';
 for(let i=0;i<300;i++){const t=i/25;const lev=Math.max(0,Math.sin(t))**3;const a=[lev,(0.5+0.4*Math.sin(t*2.3))*lev,Math.abs(Math.sin(t*5))*lev];
  E.readoutESN(m,c,y);c=E.sampleESN(y,0.05+0.12*lev,r);s+=(lev>0.4?m.chars[c].toUpperCase():m.chars[c]);E.stepESN(m,c,a,{...p,audioGain:0.2,noise:g*lev})}
 console.log('--- g',g,'\n'+s+'\n')}})();
