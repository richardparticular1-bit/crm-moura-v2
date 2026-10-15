/* Estado efêmero: não grava dados clínicos no armazenamento do navegador. */
(function(global){
  const paths={patients:'/patients',appointments:'/appointments',surveys:'/surveys',settings:'/settings',profissionais:'/profissionais',tarefas:'/tarefas',aniversariantes:'/aniversariantes',lancamentos:'/financeiro',orcamentos:'/orcamentos',retornos:'/retornos',despesas:'/despesas',anamneseRemota:'/anamnese-remota',waitlist:'/waitlist'};
  const affected={patients:['patients','aniversariantes','retornos','lancamentos','orcamentos','anamneseRemota'],appointments:['appointments','retornos'],surveys:['surveys'],settings:['settings','retornos'],profissionais:['profissionais','appointments','lancamentos','orcamentos','retornos'],tarefas:['tarefas'],financeiro:['lancamentos','orcamentos'],orcamentos:['orcamentos','lancamentos'],despesas:['despesas'],retornos:['retornos','patients'],'anamnese-remota':['anamneseRemota','patients'],waitlist:['waitlist']};
  class DataCache{
    constructor(load,apply,reset){this.load=load;this.apply=apply;this.reset=reset;this.scope=null;this.epoch=0;this.ready=false;this.dirty=new Set();this.versions={};this.pending=new Map();}
    setScope(scope){
      if(scope===this.scope)return;
      this.scope=scope;this.epoch++;this.ready=false;this.dirty=new Set(Object.keys(paths));this.versions={};this.pending.clear();this.reset();
    }
    invalidate(keys=Object.keys(paths)){for(const k of keys){this.dirty.add(k);this.versions[k]=(this.versions[k]||0)+1;}}
    mutation(path,body={}){
      const parts=path.split('?')[0].split('/').filter(Boolean),root=parts[0];
      if(['auth','chat','push','backup','feedback','usuarios','clinica','plataforma'].some(p=>root===p||root?.startsWith(p+'-')))return;
      const keys=affected[root]?[...affected[root]]:Object.keys(paths);
      if(root==='appointments'&&body?.status==='concluido')keys.push('patients');
      if(root==='appointments'&&body?.waitlistId)keys.push('waitlist');
      if(root==='appointments'&&['cancelado','faltou'].includes(body?.status))keys.push('waitlist');
      this.invalidate(keys);
    }
    async refresh(force=false){
      if(force)this.invalidate();
      const epoch=this.epoch,keys=this.ready?[...this.dirty]:Object.keys(paths);
      const failed=[];
      await Promise.all(keys.map(async k=>{
        const version=this.versions[k]||0;
        let task=this.pending.get(k);
        if(!task||task.version!==version||task.epoch!==epoch){
          task={version,epoch,promise:Promise.resolve().then(()=>this.load(paths[k]))};this.pending.set(k,task);
        }
        try{
          const value=await task.promise;
          if(epoch===this.epoch&&version===(this.versions[k]||0)){this.apply(k,value);this.dirty.delete(k);}
        }catch(error){failed.push({key:k,error});}
        finally{if(this.pending.get(k)===task)this.pending.delete(k);}
      }));
      if(epoch===this.epoch&&failed.length===0)this.ready=true;
      return {failed,keys,obsolete:epoch!==this.epoch};
    }
  }
  class Connection{
    constructor({fetcher=global.fetch.bind(global),now=()=>Date.now(),sleep=ms=>new Promise(r=>setTimeout(r,ms)),isOnline=()=>global.navigator?.onLine!==false,onState=()=>{},url='/api/health',budget=90000,freshFor=240000}={}){
      Object.assign(this,{fetcher,now,sleep,isOnline,onState,url,budget,freshFor});this.lastResponse=0;this.pending=null;
    }
    touch(){this.lastResponse=this.now();}
    async ready(force=false){
      if(!this.isOnline()){this.onState('offline');throw new Error('Dispositivo sem conexão.');}
      if(this.pending)return this.pending;
      if(!force&&this.lastResponse&&this.now()-this.lastResponse<this.freshFor)return;
      this.pending=this.wake();
      try{return await this.pending;}finally{this.pending=null;}
    }
    async wake(){
      const deadline=this.now()+this.budget;let attempt=0;
      this.onState('waking');
      try{
        while(this.now()<deadline){
          const controller=new AbortController();
          const timer=setTimeout(()=>controller.abort(),Math.min(20000,deadline-this.now()));
          try{
            const r=await this.fetcher(this.url,{cache:'no-store',signal:controller.signal});
            if(r.ok){
              const data=await r.json();
              if(data?.ready===true){this.touch();this.onState('online');return;}
            }
            if(![408,429,502,503,504].includes(r.status))throw Object.assign(new Error('Servidor indisponível.'),{permanent:true});
          }catch(e){if(e.permanent)throw e;}
          finally{clearTimeout(timer);}
          const wait=Math.min(1000*2**Math.min(attempt++,2),Math.max(0,deadline-this.now()));
          if(wait)await this.sleep(wait);
        }
        throw new Error('Não foi possível reconectar ao servidor.');
      }catch(e){this.lastResponse=0;this.onState('offline');throw e;}
    }
  }
  const api={DataCache,Connection,paths};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;else global.CrmRuntime=api;
})(globalThis);
