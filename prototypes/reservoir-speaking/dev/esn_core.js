// Echo state network character model — core (shared by the page and the Node test)
function makeRng(seed){let s=seed>>>0||1;return()=>{s^=s<<13;s>>>=0;s^=s>>17;s^=s<<5;s>>>=0;return s/4294967296}}
function gauss(r){let u=0,v=0;while(!u)u=r();v=r();return Math.sqrt(-2*Math.log(u))*Math.cos(2*Math.PI*v)}

function buildESN(text,N,seed){
  const r=makeRng(seed||7);
  const chars=[...new Set(text)].sort();const V=chars.length;const idx=new Map(chars.map((c,i)=>[c,i]));
  const K=10; // incoming connections per neuron
  const Wj=new Int32Array(N*K),Ww=new Float32Array(N*K);
  for(let i=0;i<N;i++)for(let k=0;k<K;k++){Wj[i*K+k]=Math.floor(r()*N);Ww[i*K+k]=gauss(r)}
  // normalise spectral radius to 1 by power iteration
  let v=new Float32Array(N).map(()=>r()-.5),est=1;
  for(let it=0;it<80;it++){const w=new Float32Array(N);for(let i=0;i<N;i++){let s=0;for(let k=0;k<K;k++)s+=Ww[i*K+k]*v[Wj[i*K+k]];w[i]=s}
    let n=0;for(let i=0;i<N;i++)n+=w[i]*w[i];n=Math.sqrt(n)||1;est=n;for(let i=0;i<N;i++)v[i]=w[i]/n}
  // average a few more iterations to smooth oscillation from complex eigenvalues
  let acc=0;for(let it=0;it<20;it++){const w=new Float32Array(N);for(let i=0;i<N;i++){let s=0;for(let k=0;k<K;k++)s+=Ww[i*K+k]*v[Wj[i*K+k]];w[i]=s}
    let n=0;for(let i=0;i<N;i++)n+=w[i]*w[i];n=Math.sqrt(n)||1;acc+=n;for(let i=0;i<N;i++)v[i]=w[i]/n}
  est=acc/20;for(let i=0;i<N*K;i++)Ww[i]/=est;
  const Win=new Float32Array(V*N).map(()=>(r()<.5?-1:1)*(0.3+0.7*r()));
  const Wa=new Float32Array(3*N).map(()=>gauss(r));
  const b=new Float32Array(N).map(()=>gauss(r)*0.2);
  return{N,K,V,chars,idx,Wj,Ww,Win,Wa,b,F:N+V+1,Wout:null,x:new Float32Array(N)};
}

// one reservoir step. p = {rho, leak, inScale, audioGain}, a = [level, brightness, flux]
function stepESN(m,c,a,p){
  const{N,K,Wj,Ww,Win,Wa,b,x}=m;const nx=new Float32Array(N);
  for(let i=0;i<N;i++){let s=0;for(let k=0;k<K;k++)s+=Ww[i*K+k]*x[Wj[i*K+k]];
    let pre=p.rho*s+p.inScale*Win[c*N+i]+b[i];
    if(a)pre+=p.audioGain*(Wa[i]*a[0]+Wa[N+i]*a[1]+Wa[2*N+i]*a[2]);
    if(p.noise)pre+=p.noise*(Math.random()*2-1);
    nx[i]=(1-p.leak)*x[i]+p.leak*Math.tanh(pre)}
  m.x=nx;return nx;
}

// ridge regression readout, chunked so the page stays responsive
async function trainESN(m,text,p,opts){
  const{N,V,F,idx}=m;const ids=[...text].map(ch=>idx.get(ch));
  const maxT=opts.maxT||12000;let seq=ids;while(seq.length<4000)seq=seq.concat(ids);seq=seq.slice(0,maxT+1);
  const A=new Float64Array(F*F),B=new Float64Array(F*V);const wash=60;m.x=new Float32Array(N);
  const phi=new Float64Array(F);const nz=new Int32Array(N+2);
  for(let t=0;t<seq.length-1;t++){
    const x=stepESN(m,seq[t],null,p);
    if(t>=wash){
      for(let i=0;i<N;i++){phi[i]=x[i];nz[i]=i}
      const ci=N+seq[t];phi[ci]=1;nz[N]=ci;phi[F-1]=1;nz[N+1]=F-1;
      for(let ai=0;ai<N+2;ai++){const a=nz[ai],pa=phi[a],row=a*F;for(let bi=0;bi<N+2;bi++){const bb=nz[bi];if(bb>=a)A[row+bb]+=pa*phi[bb]}}
      const y=seq[t+1];for(let ai=0;ai<N+2;ai++){const a=nz[ai];B[a*V+y]+=phi[a]}
      phi[ci]=0;
    }
    if(opts.onProgress&&t%300===0){opts.onProgress(t/(seq.length-1));await new Promise(r=>setTimeout(r,0))}
  }
  for(let a=0;a<F;a++)for(let bb=0;bb<a;bb++)A[a*F+bb]=A[bb*F+a];
  const T=seq.length-1-wash;const lam=(opts.ridge||1e-4)*T;for(let a=0;a<F;a++)A[a*F+a]+=lam;
  // Cholesky solve A W = B
  const L=new Float64Array(F*F);
  for(let i=0;i<F;i++){for(let j=0;j<=i;j++){let s=A[i*F+j];for(let k=0;k<j;k++)s-=L[i*F+k]*L[j*F+k];
    L[i*F+j]=i===j?Math.sqrt(Math.max(s,1e-12)):s/L[j*F+j]}}
  const W=new Float32Array(F*V);const y=new Float64Array(F);
  for(let v=0;v<V;v++){for(let i=0;i<F;i++){let s=B[i*V+v];for(let k=0;k<i;k++)s-=L[i*F+k]*y[k];y[i]=s/L[i*F+i]}
    for(let i=F-1;i>=0;i--){let s=y[i];for(let k=i+1;k<F;k++)s-=L[k*F+i]*y[k];y[i]=s/L[i*F+i]}
    for(let i=0;i<F;i++)W[i*V+v]=y[i]}
  m.Wout=W;m.lastChar=seq[seq.length-1];if(opts.onProgress)opts.onProgress(1);return m;
}

// readout + sampling. tau = temperature
function readoutESN(m,c,out){const{N,V,F,Wout,x}=m;out.fill(0);
  for(let i=0;i<N;i++){const xi=x[i],row=i*V;for(let v=0;v<V;v++)out[v]+=xi*Wout[row+v]}
  const r1=(N+c)*V,r2=(F-1)*V;for(let v=0;v<V;v++)out[v]+=Wout[r1+v]+Wout[r2+v];return out}
function sampleESN(y,tau,r){let mx=-1e9;for(const v of y)if(v>mx)mx=v;let s=0;const p=new Float64Array(y.length);
  for(let i=0;i<y.length;i++){p[i]=Math.exp((y[i]-mx)/tau);s+=p[i]}let u=r()*s;for(let i=0;i<p.length;i++){u-=p[i];if(u<=0)return i}return p.length-1}

if(typeof module!=='undefined')module.exports={buildESN,stepESN,trainESN,readoutESN,sampleESN,makeRng};
