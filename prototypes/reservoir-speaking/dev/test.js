const E=require('./esn_core.js');
const text=`still, life is a hybrid performance installation and sculptural exhibition that stages the body as a shifting sculptural instrument, fusing movement, embodied sound, and discarded industrial materials. referencing m.c. escher's still life with mirror (1934), the work examines paradox, recursive perception, and the body's entanglement with decay, labor, power systems, and environment asserting that power is never neutral and always reflective of the observer. through improvisational dance methodologies, bespoke sonic technologies, and durational physical enmeshments with found objects, discarded materials become sculptural partners that embody both systemic failure and the potential for emergence. across cycles of activation and residue, the installation asks how eras of collapse generate new communal and individual mythologies, what remains unseen, and who determines the frame of meaning.`;
const N=+process.argv[2]||400, ridge=+process.argv[3]||1e-4;
(async()=>{
 const p={rho:0.95,leak:0.6,inScale:1,audioGain:0};
 let t0=Date.now();const m=E.buildESN(text,N,7);await E.trainESN(m,text,p,{ridge});
 console.log('N',N,'V',m.V,'train ms',Date.now()-t0);
 const r=E.makeRng(3);const y=new Float32Array(m.V);
 for(const [g,tau] of [[0,0.05],[0,0.12],[2,0.05],[5,0.05]]){
  let c=m.lastChar;m.x=new Float32Array(N);let s='';
  // warm with seed
  for(const ch of 'still, life ')c=m.idx.get(ch),E.stepESN(m,c,null,p),s+=ch;
  const pp={...p,audioGain:g};
  let t1=Date.now();
  for(let i=0;i<300;i++){E.readoutESN(m,c,y);c=E.sampleESN(y,tau,r);s+=m.chars[c];E.stepESN(m,c,g?[0.7,0.5,0.4]:null,pp)}
  console.log(`--- gain ${g} tau ${tau} (${Date.now()-t1}ms/300)\n${s}\n`);
 }
})();
