import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../public/', import.meta.url));
function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const full = path.join(dir, entry.name);
    return entry.isDirectory() ? walk(full) : ['index.html', 'termin.html'].includes(entry.name) ? [full] : [];
  });
}
function element(initial = {}) {
  const attrs = new Map(Object.entries(initial)), handlers = new Map(), classes = new Set();
  return {
    textContent: '☰',
    classList: {
      toggle(c) { const add = !classes.has(c); if (add) classes.add(c); else classes.delete(c); return add; },
      remove(c) { classes.delete(c); },
      contains(c) { return classes.has(c); }
    },
    setAttribute(k,v) { attrs.set(k,String(v)); },
    getAttribute(k) { return attrs.get(k); },
    addEventListener(k,fn) { handlers.set(k,fn); },
    fire(k) { assert.ok(handlers.has(k), 'missing handler '+k); handlers.get(k)(); }
  };
}
const pages = walk(root).sort();
assert.ok(pages.length >= 17, 'expected all website pages');
let failed = 0;
for (const file of pages) {
  try {
    const html = fs.readFileSync(file, 'utf8');
    const markup = html.match(/<button\b[^>]*\bid=["']menu-toggle["'][^>]*>/i)?.[0];
    assert.ok(markup, 'missing mobile toggle');
    const initial = Object.fromEntries([...markup.matchAll(/(aria-[\w-]+)=["']([^"']*)["']/g)].map(m=>[m[1],m[2]]));
    const b = element(initial), n = element(), a = element();
    n.querySelectorAll = selector => selector === 'a' ? [a] : [];
    const document = { getElementById: id => id === 'menu-toggle' ? b : id === 'site-nav' ? n : null, querySelectorAll: () => [] };
    const scripts = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/gi)].map(m=>m[1]).filter(s=>s.includes('menu-toggle'));
    assert.equal(scripts.length,1,'expected one menu script');
    vm.runInNewContext(scripts[0], {document,window:{}}, {timeout:1000});
    const state = open => {
      assert.equal(n.classList.contains('open'),open,'open class');
      assert.equal(b.getAttribute('aria-expanded'),String(open),'expanded');
      assert.equal(b.getAttribute('aria-label'),open?'Menü schließen':'Menü öffnen','accessible name');
      assert.equal(b.textContent,open?'×':'☰','visible icon');
    };
    state(false);
    b.fire('click'); state(true);
    b.fire('click'); state(false);
    b.fire('click'); state(true);
    a.fire('click'); state(false);
    assert.equal(b.getAttribute('aria-controls'),'site-nav','controlled menu');
  } catch (error) {
    failed++;
    console.error(path.relative(root,file)+': '+error.message);
  }
}
assert.equal(failed,0,'navigation state failed on '+failed+' page(s)');
console.log('Mobile menu: '+pages.length+' pages, accessible name, aria-expanded, icon and link-close.');
