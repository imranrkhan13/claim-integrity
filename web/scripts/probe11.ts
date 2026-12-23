import { readFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join, normalize } from 'node:path';
import puppeteer from 'puppeteer-core';
const root = '/workspace/claim-integrity/web/dist/';
const data = '/workspace/claim-integrity/web/public/data/';
const types: Record<string,string> = { '.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json' };
const server = createServer((req,res)=>{ const url=(req.url??'/').split('?')[0];
  const file = url.startsWith('/data/') ? join(data,url.slice(6)) : join(root, normalize(url==='/'?'/index.html':url));
  try { const b=readFileSync(file); res.writeHead(200,{'content-type':types[extname(file)]??'application/octet-stream'}); res.end(b);} catch { res.writeHead(404).end('x'); }});
await new Promise<void>(r=>server.listen(4199,r));
const br = await puppeteer.launch({ executablePath:'/usr/bin/google-chrome', headless:true, args:['--no-sandbox','--disable-gpu'] });
const page = await br.newPage();
await page.goto('http://localhost:4199/#doc=US20220240916A1',{waitUntil:'networkidle0'});
await page.waitForSelector('.claim');
const info = await page.evaluate(() => {
  const claims = Array.from(document.querySelectorAll('.claim'));
  const c11 = claims.find((c) => (c.querySelector('.cnum')?.textContent ?? '') === '11');
  return {
    provenance: Array.from(document.querySelectorAll('.provenance')).map((e)=>e.textContent),
    claim11lines: Array.from(c11?.querySelectorAll('.line') ?? []).map((l) => (l.textContent ?? '').trim()),
  };
});
console.log(JSON.stringify(info,null,1));
await br.close(); server.close();
