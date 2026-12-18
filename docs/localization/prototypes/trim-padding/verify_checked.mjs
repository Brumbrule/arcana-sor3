// Exercise actual offline HTML script in a mocked DOM (not a browser render).
// All ROM-like data is synthetic, never from a game ROM.
import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const dir = path.dirname(fileURLToPath(import.meta.url));
const SIZE=0x200000, SITES=[0x3A9C1,0x3BE48];
const clean=new Uint8Array(SIZE).fill(0xA5);
clean.set(Buffer.from('SOR V3.1B9    '),0x7FC7);
for(const p of SITES) clean.set([0xC9,0x20],p);
const expected=new Uint8Array(clean); for(const p of SITES) expected.set([0x89,0xDF],p);
const copy=new Uint8Array(clean);
const elements={rom:{files:[]},status:{},apply:{disabled:true}};
for(const el of Object.values(elements)) el.addEventListener=(type,fn)=>el[type]=fn;
let blob=null,download=null;
const sandbox={Uint8Array,Blob,URL:{createObjectURL(b){blob=b;return 'blob:test';},revokeObjectURL(){}},
  document:{getElementById:id=>elements[id],body:{appendChild(){}},
    createElement(tag){assert.equal(tag,'a');return {click(){download=this.download;},remove(){}};}}};
const source=fs.readFileSync(path.join(dir,'apply_checked.html'),'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
vm.createContext(sandbox); vm.runInContext(source,sandbox);
async function select(bytes,name='synthetic.sfc'){
  elements.rom.files=[{name,arrayBuffer:async()=>bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength)}];
  await elements.rom.change();
}
const wrong=new Uint8Array(clean); wrong[0x7FC7]=0;
const partial=new Uint8Array(clean); partial.set([0x89,0xDF],SITES[0]);
const wrongCode=new Uint8Array(clean); wrongCode[SITES[1]]=0;
for(const [name,bytes,message] of [
 ['short',new Uint8Array(4),'Taille inattendue'],
 ['header',new Uint8Array(SIZE+512),'en-tête de copieur'],
 ['wrong version',wrong,'Identifiant de version différent'],
 ['partially patched',partial,'Instruction inattendue'],
 ['wrong opcode',wrongCode,'Instruction inattendue'],
 ['already patched',expected,'déjà présentes']]){
  await select(bytes); assert.ok(elements.apply.disabled,name); assert.ok(elements.status.textContent.includes(message),name);
}
await select(clean); assert.equal(elements.apply.disabled,false); assert.match(elements.status.textContent,/Vérification réussie/);
elements.apply.click(); assert.equal(download,'synthetic-trim-padding-test.sfc');
assert.deepEqual(new Uint8Array(await blob.arrayBuffer()),expected); assert.deepEqual(clean,copy);
// Recheck changing file after a valid candidate: no stale output can be generated.
await select(wrong); assert.equal(elements.apply.disabled,true); download=null; elements.apply.click(); assert.equal(download,null);
console.log('PASS: offline HTML JavaScript executed; six refusal paths, checked download bytes, original unchanged, stale selection blocked (mock DOM)');
