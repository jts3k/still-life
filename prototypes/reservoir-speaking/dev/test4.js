const E=require('./esn_core.js');const fs=require('fs');
const text=fs.readFileSync('test.js','utf8').match(/`([^`]+)`/)[1];
(async()=>{const N=400,p={rho:0.95,leak:0.6,inScale:1,audioGain:0};
const m=E.buildESN(text,N,7);await E.trainESN(m,text,p,{ridge:1e-4});
const r=E.makeRng(5);const y=new Float32Array(m.V);
for(const [rho,leak] of [[0.85,0.6],[1.1,0.6],[1.3,0.6],[0.95,0.3],[0.95,0.9]]){let c=m.idx.get(' ');m.x=new Float32Array(N);let s='';
 for(let i=0;i<200;i++){E.readoutESN(m,c,y);c=E.sampleESN(y,0.06,r);s+=m.chars[c];E.stepESN(m,c,null,{...p,rho,leak})}
 console.log('--- rho',rho,'leak',leak,'\n'+s+'\n')}})();
