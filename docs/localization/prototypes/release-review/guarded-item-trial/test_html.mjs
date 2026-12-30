import fs from 'node:fs'; import vm from 'node:vm'; import {createHash,webcrypto} from 'node:crypto';
const [file,sourcePath,targetPath]=process.argv.slice(2);
if(!targetPath)throw Error('usage: node test_html.mjs HTML TEST33 TEST34');
const js=fs.readFileSync(file,'utf8').match(/<script>([\s\S]*?)<\/script>/)[1];
const node={addEventListener(){}};
const ctx=vm.createContext({crypto:webcrypto,Uint8Array,atob,document:{getElementById:()=>node}});
vm.runInContext(js+'\n;globalThis.applyPatch=patch;',ctx);
{
 const src=fs.readFileSync(sourcePath), before=Buffer.from(src),target=fs.readFileSync(targetPath);
 const out=Buffer.from(await ctx.applyPatch(new Uint8Array(src)));
 if(!out.equals(target)||!src.equals(before))throw Error('Different output or mutated input');
 for(const bad of [src.subarray(0,100),Buffer.from(src).fill(src[0]^1,0,1)]){
  let refused=false;try{await ctx.applyPatch(new Uint8Array(bad))}catch(e){refused=true}
  if(!refused)throw Error('Bad input accepted');
 }
 console.log(sourcePath,'HTML byte-exact and invalid input rejected',createHash('sha256').update(out).digest('hex'));
}
