/** Short-lived server authorization follows explicit UI capture, not model output. */
export function captureSession(){
  const owner=crypto.randomUUID();let token=null,timer=null,revision=0;
  async function call(body){const r=await fetch('/api/capture',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({owner,...body})});const result=await r.json();if(!r.ok)throw Error(result.error||'Capture authorization failed');return result;}
  async function stop(){revision++;clearInterval(timer);timer=null;const previous=token;token=null;if(previous)await call({action:'stop',token:previous}).catch(()=>{});}
  return {
    get token(){return token;},
    async start(kind,onExpired=()=>{}){
      const current=revision+1;await stop();if(current!==revision)throw Error('Capture was cancelled.');
      const data=await call({action:'start',kind});
      if(current!==revision){await call({action:'stop',token:data.token}).catch(()=>{});throw Error('Capture was cancelled.');}
      token=data.token;
      timer=setInterval(()=>{if(token)call({action:'renew',token}).catch(()=>{void stop();onExpired();});},5000);
      return token;
    },stop
  };
}
