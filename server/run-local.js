// 在自己的电脑或云主机上运行同步服务器： node run-local.js
// 数据存在同目录的 data.json；端口用 PORT 改，默认 8787。
import http from 'node:http';import fs from 'node:fs';
import worker from './worker.js';
const FILE=process.env.DATA||'data.json',PORT=process.env.PORT||8787;
let db={};try{db=JSON.parse(fs.readFileSync(FILE,'utf8'))}catch{}
const save=()=>fs.writeFileSync(FILE,JSON.stringify(db));
const KV={async get(k,t){const v=db[k];return v==null?null:(t==='json'?JSON.parse(v):v)},async put(k,v){db[k]=v;save()},async delete(k){delete db[k];save()}};
http.createServer(async(q,s)=>{
  const ch=[];for await(const c of q)ch.push(c);
  const r=new Request('http://x'+q.url,{method:q.method,headers:q.headers,body:['GET','HEAD'].includes(q.method)?undefined:Buffer.concat(ch)});
  const res=await worker.fetch(r,{KV});
  s.writeHead(res.status,Object.fromEntries(res.headers));s.end(Buffer.from(await res.arrayBuffer()));
}).listen(PORT,()=>console.log('同步服务器已启动，端口',PORT));
