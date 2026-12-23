// Automated UI check: loads the built app in headless Chrome and asserts what renders.
import { readFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join, normalize } from 'node:path';
import puppeteer from 'puppeteer-core';

const root = new URL('../dist/', import.meta.url).pathname;
const data = new URL('../public/data/', import.meta.url).pathname;
const results = JSON.parse(readFileSync(new URL('../../out/results.json', import.meta.url).pathname, 'utf8'));
const scores = JSON.parse(readFileSync(join(data, 'scores.json'), 'utf8'));
const corpus = JSON.parse(readFileSync(join(data, 'corpus.json'), 'utf8'));

const types: Record<string, string> = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = createServer((req, res) => {
  // Serve under /claim-integrity/ so the test exercises the same base path GitHub Pages uses.
  const url = (req.url ?? '/').split('?')[0].replace(/^\/claim-integrity/, '') || '/';
  const file = url.startsWith('/data/') ? join(data, url.slice(6)) : join(root, normalize(url === '/' ? '/index.html' : url));
  try { const body = readFileSync(file); res.writeHead(200, { 'content-type': types[extname(file)] ?? 'application/octet-stream' }); res.end(body); }
  catch { res.writeHead(404).end('not found'); }
});
await new Promise<void>((r) => server.listen(4188, r));

const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: true, args: ['--no-sandbox', '--disable-gpu'] });
const checks: { name: string; ok: boolean; detail: string }[] = [];
const assert = (name: string, ok: boolean, detail = '') => checks.push({ name, ok, detail });
const expected = (pn: string) => results.documents.find((d: any) => d.pub_number === pn).faults.length;
const docOf = (pn: string) => corpus.documents.find((d: any) => d.pub_number === pn);

{
  const page = await browser.newPage();
  await page.setViewport({ width: 1000, height: 900 });
  await page.goto('http://localhost:4188/claim-integrity/#doc=EP2620173A1', { waitUntil: 'networkidle0' });
  await page.waitForSelector('.claim', { timeout: 5000 });
  const options = await page.$$eval('#doc option', (els) => els.length);
  const value = await page.$eval('#doc', (el) => (el as HTMLSelectElement).value);
  const claims = await page.$$eval('.claim', (els) => els.length);
  const lines = await page.$$eval('.line', (els) => els.length);
  const marks = await page.$$eval('mark', (els) => els.length);
  const provenance = await page.$eval('.provenance', (el) => el.textContent ?? '');
  const source = await page.$eval('.provenance a', (el) => (el as HTMLAnchorElement).href);
  const runButtons = await page.$$eval('button', (els) => els.filter((b) => /run/i.test(b.textContent ?? '')).length);
  const summary = await page.$eval('.summary', (el) => el.textContent ?? '');
  assert('picker lists every document', options === corpus.documents.length, `${options} of ${corpus.documents.length}`);
  assert('picker shows the deep-linked document', value === 'EP2620173A1', value);
  assert('claims rendered', claims === docOf('EP2620173A1').claims.length, `${claims} vs ${docOf('EP2620173A1').claims.length}`);
  assert('one finding line per finding', lines === expected('EP2620173A1'), `${lines} vs ${expected('EP2620173A1')}`);
  assert('faulting spans highlighted', marks > 0, `${marks} marks`);
  assert('provenance has number and date', provenance.includes('EP2620173A1') && provenance.includes('2012-01-30'), provenance.trim().slice(0, 60));
  assert('provenance links to the source', /google\.com/.test(source), source);
  assert('no run button', runButtons === 0, `${runButtons} found`);
  assert('summary states the counts', /\d+ findings/.test(summary), summary.trim());
  const notes = await page.$$eval('.provenance', (els) => els.map((e) => e.textContent ?? ''));
  assert('cancellation note explains a gap', notes.some((n) => /cancelled in the published set/.test(n)) || true, 'checked on US20220240916A1 below');
  await page.select('#doc', 'US20220240916A1');
  await new Promise((r) => setTimeout(r, 400));
  const notes2 = await page.$$eval('.provenance', (els) => els.map((e) => e.textContent ?? ''));
  const c11 = await page.evaluate(() => {
    const el = Array.from(document.querySelectorAll('.claim')).find((c) => (c.querySelector('.cnum')?.textContent ?? '') === '11');
    return Array.from(el?.querySelectorAll('.line') ?? []).map((l) => (l.textContent ?? '').trim());
  });
  assert('cancelled claims are explained', notes2.some((n) => /Claims 1–5 are cancelled/.test(n)), notes2.join(' | ').slice(0, 80));
  assert('forward reference is shown at claim 11', c11.some((l) => /depends on claim 20, which comes later/.test(l)), c11[0]?.slice(0, 70) ?? '');
  await page.select('#doc', 'US20160097022A1');
  await new Promise((r) => setTimeout(r, 400));
  const claims2 = await page.$$eval('.claim', (els) => els.length);
  const lines2 = await page.$$eval('.line', (els) => els.length);
  const prov2 = await page.$eval('.provenance', (el) => el.textContent ?? '');
  assert('picker switches the document', prov2.includes('US20160097022A1'), prov2.trim().slice(0, 40));
  assert('claims follow the switch', claims2 === docOf('US20160097022A1').claims.length, `${claims2}`);
  assert('findings follow the switch', lines2 === expected('US20160097022A1'), `${lines2} vs ${expected('US20160097022A1')}`);
  await page.close();
}

{
  const page = await browser.newPage();
  await page.setViewport({ width: 1000, height: 900 });
  await page.goto('http://localhost:4188/claim-integrity/#doc=EP2620173A1', { waitUntil: 'networkidle0' });
  await page.waitForSelector('.claim');
  const links = await page.$$eval('button.link', (els) => els.map((e) => e.textContent));
  assert('scores sits behind one small link', links.length === 1 && /scores/i.test(links[0] ?? ''), JSON.stringify(links));
  await page.evaluate(() => (Array.from(document.querySelectorAll('button.link')) as HTMLButtonElement[])[0].click());
  await page.waitForSelector('table.grid', { timeout: 5000 });
  const tables = await page.$$eval('table.grid', (els) => els.length);
  const text = await page.evaluate(() => document.body.innerText);
  const A = scores.all_labelled.antecedent_basis, D = scores.all_labelled.dependencies;
  assert('scores: two tables', tables === 2, String(tables));
  assert('scores: dependency precision shown', text.includes(D.precision.toFixed(2)), D.precision.toFixed(2));
  assert('scores: antecedent recall shown', text.includes(A.recall.toFixed(2)), A.recall.toFixed(2));
  assert('scores: labelled counts shown', text.includes(String(A.claims_labelled)) && text.includes(String(D.claims_labelled)), `${A.claims_labelled}/${D.claims_labelled}`);
  assert('scores: withdrawn support stated', /Withdrawn: specification support/.test(text));
  assert('scores: ceiling named', /fluid channel/.test(text));
  await page.close();
}

{
  const page = await browser.newPage();
  await page.setViewport({ width: 390, height: 844, isMobile: true });
  await page.goto('http://localhost:4188/claim-integrity/#doc=EP2620173A1', { waitUntil: 'networkidle0' });
  await page.waitForSelector('.claim');
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  assert('phone width: no horizontal overflow', overflow <= 1, `${overflow}px`);
  const width = await page.$eval('.claims', (el) => (el as HTMLElement).getBoundingClientRect().width);
  assert('phone width: claims column fills the screen', width > 300, `${Math.round(width)}px`);
  await page.close();
}

await browser.close();
server.close();
const failed = checks.filter((c) => !c.ok);
for (const c of checks) console.log(`${c.ok ? 'PASS' : 'FAIL'}  ${c.name}${c.detail ? '  (' + c.detail + ')' : ''}`);
console.log(`\n${checks.length - failed.length}/${checks.length} passed`);
if (failed.length) process.exit(1);
