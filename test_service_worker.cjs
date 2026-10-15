const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
(async()=>{
 const handlers={},stored=new Map([['/',new Response('<div id="sidebar-brand">Interface instalada</div>')]]);
 let release,networkCalls=0;
 const cache={match:async k=>stored.get(k)?.clone(),put:async(k,v)=>stored.set(k,v),addAll:async()=>{}};
 const ctx={URL,Response,Promise,caches:{open:async()=>cache},fetch:()=>{networkCalls++;return new Promise(r=>release=r);},self:{location:{origin:'https://crm.test'},addEventListener:(name,fn)=>handlers[name]=fn}};
 vm.createContext(ctx);vm.runInContext(fs.readFileSync('frontend/sw.js','utf8'),ctx);
 function request(url,mode='cors',method='GET'){
  const waits=[];let response;
  handlers.fetch({request:{url,mode,method},waitUntil:p=>waits.push(p),respondWith:p=>response=p});
  return {waits,response};
 }
 const nav=request('https://crm.test/?verify=secret','navigate');
 assert((await (await nav.response).text()).includes('Interface instalada'));
 release(new Response('<div id="sidebar-brand">Nova interface</div>'));await Promise.all(nav.waits);
 assert.deepEqual([...stored.keys()],['/']);
 const oldCalls=networkCalls;
 assert.equal(request('https://crm.test/api/patients').response,undefined);
 assert.equal(request('https://storage.test/private-file?token=secret').response,undefined);
 assert.equal(request('https://crm.test/static/private-file.jpg').response,undefined);
 assert.equal(networkCalls,oldCalls);
 const loading=request('https://crm.test/','navigate');await loading.response;
 release(new Response('<html>Página temporária do provedor</html>'));await Promise.all(loading.waits);
 assert((await stored.get('/').clone().text()).includes('Nova interface'));
 console.log('Cache: interface imediata, atualização em paralelo e exclusão de APIs, tokens e arquivos clínicos passaram.');
})().catch(e=>{console.error(e);process.exit(1);});
