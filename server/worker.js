// 同步服务器：一个文件，可以跑在 Cloudflare Workers（需要绑定一个名叫 KV 的存储），
// 也可以用 run-local.js 在任何装了 Node 18 以上的电脑或云主机上运行。
// 它只做一件事：按"密钥"分开存每个人的记录，并把新记录发给同一个密钥的人。
const H={'access-control-allow-origin':'*','access-control-allow-headers':'content-type,x-key,x-role','access-control-allow-methods':'GET,PUT,OPTIONS','content-type':'application/json; charset=utf-8'};
const J=(o,s=200)=>new Response(JSON.stringify(o),{status:s,headers:H});
const sha=async s=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s)))].map(b=>b.toString(16).padStart(2,'0')).join('');
const OK=/^(d:\d{4}-\d\d-\d\d|b:\d{4}-\d\d-\d\d|m:[a-z]+:\d{4}-\d\d-\d\d|p)$/;
export default{async fetch(req,env){
  if(req.method==='OPTIONS')return new Response(null,{status:204,headers:H});
  const url=new URL(req.url);
  if(url.pathname==='/'||url.pathname==='/ping')return J({ok:true});
  if(url.pathname!=='/sync')return J({error:'地址不对'},404);
  const key=req.headers.get('x-key')||'';
  const role=req.headers.get('x-role')==='read'?'read':'write';
  if(key.length<16)return J({error:'密钥太短'},400);
  const h=await sha(key);let id=h;
  if(role==='read'){id=await env.KV.get('rk:'+h);if(!id)return J({error:'只读密钥不对'},403)}
  const raw=(await env.KV.get('ns:'+id,'json'))||{readHash:null,recs:{}};
  if(req.method==='GET'){
    const since=+url.searchParams.get('since')||0;const recs={};let cursor=0;
    for(const k in raw.recs){const r=raw.recs[k];if(r.at>cursor)cursor=r.at;if(r.at>=since)recs[k]=r}
    return J({role,recs,cursor});
  }
  if(req.method==='PUT'){
    if(role!=='write')return J({error:'只读密钥不能修改'},403);
    const b=await req.json().catch(()=>null);
    if(!b||typeof b.recs!=='object'||!b.recs)return J({error:'格式不对'},400);
    const at=Date.now();let n=0;
    for(const k in b.recs){
      if(!OK.test(k))continue;const r=b.recs[k];const ts=+r.ts;if(!(ts>0))continue;
      const old=raw.recs[k];if(old&&old.ts>=ts)continue;
      raw.recs[k]={ts,del:!!r.del,data:r.del?null:(r.data||null),at};n++;
    }
    if(typeof b.readKey==='string'&&b.readKey.length>=16){
      const rh=await sha(b.readKey);
      if(raw.readHash&&raw.readHash!==rh)await env.KV.delete('rk:'+raw.readHash);
      raw.readHash=rh;await env.KV.put('rk:'+rh,id);
    }
    const s=JSON.stringify(raw);if(s.length>20e6)return J({error:'空间满了'},413);
    await env.KV.put('ns:'+id,s);return J({ok:true,saved:n});
  }
  return J({error:'不支持这种请求'},405);
}};
