#!/usr/bin/env python3
"""Generate the private-ROM local patcher from exact user-owned inputs."""
from build_late_spell_fixture import *
import base64

def make_html(inputs):
    variants={}
    for source in inputs:
        before=Path(source).read_bytes();after,r=build(before)
        spans=((off(HOOK),4),(off(SETUP),r['setup_bytes']),(off(CHECKSUM),4))
        ops=[[p,base64.b64encode(after[p:p+n]).decode()] for p,n in spans]
        assert all(a==b or any(p<=i<p+n for p,n in spans) for i,(a,b) in enumerate(zip(before,after)))
        suffix='_CoffresObjets' if r['variant']=='item-chests' else ''
        variants[sha(before)]=dict(hash=r['sha256'],label=r['variant'],name='Arcana_SOR_3.1b9_Test32b_LateAudit'+suffix+'.sfc',ops=ops)
    assert set(variants)==set(INPUTS)
    return '''<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Test32b LateAudit — Création locale</title>
<style>body{font:16px/1.6 system-ui,sans-serif;background:#f4f6fa;color:#17233c;max-width:740px;margin:40px auto;padding:0 20px}main{background:white;border:1px solid #dfe4eb;border-radius:12px;padding:24px}button{background:#214a8b;color:white;padding:12px 18px;font:inherit;border:0;border-radius:6px;cursor:pointer}button:disabled{opacity:.5;cursor:default}#status{padding:10px 0;overflow-wrap:anywhere}input{max-width:100%}h1{line-height:1.2}</style></head>
<body><main><h1>Test32b LateAudit</h1>
<p>Création locale d'une copie de diagnostic pour la magie de fin de jeu et les pouvoirs des équipements.</p>
<ol><li>Sélectionne ta ROM <strong>Test32b</strong> (normale ou CoffresObjets).</li>
<li>Crée la nouvelle ROM, ouvre-la dans Mesen et utilise une <strong>nouvelle partie</strong>, avec le script Lua LateAudit.</li>
<li>Sors de Galia sans acheter d'équipements : la configuration de test s'initialise une seule fois au niveau 1. Les objets, cartes et GP ne sont pas modifiés par elle.</li></ol>
<p>Aucune ROM n'est transmise. Le fichier source reste intact et les trois anciens catalogues restent neutralisés.</p>
<label for="rom">ROM Test32b :</label><br><input type="file" id="rom" accept=".sfc,.smc">
<p id="status" role="status">En attente du fichier.</p><button id="create" disabled>Créer ma ROM LateAudit</button>
</main><script>
"use strict";
const VARIANTS='''+json.dumps(variants,separators=(',',':'))+''';
async function hash(data){if(!globalThis.crypto?.subtle)throw new Error("Ouvre ce fichier dans un navigateur moderne compatible SHA-256.");return [...new Uint8Array(await crypto.subtle.digest("SHA-256",data))].map(x=>x.toString(16).padStart(2,"0")).join("");}
async function selectVariant(source){if(source.length!==2097152)throw new Error("Taille incorrecte : sélectionne une ROM Test32b sans en-tête.");const v=VARIANTS[await hash(source)];if(!v)throw new Error("Version incorrecte : sélectionne exactement la Test32b normale ou CoffresObjets.");return v;}
async function patch(source){const v=await selectVariant(source);const out=new Uint8Array(source);for(const [p,data] of v.ops)out.set(Uint8Array.from(atob(data),c=>c.charCodeAt(0)),p);if(await hash(out)!==v.hash)throw new Error("Vérification du résultat échouée.");return out;}
const input=document.getElementById("rom"), status=document.getElementById("status"), button=document.getElementById("create");let source=null,serial=0;
input.addEventListener("change",async()=>{const id=++serial;source=null;button.disabled=true;if(!input.files.length){status.textContent="En attente du fichier.";return;}status.textContent="Vérification…";try{const bytes=new Uint8Array(await input.files[0].arrayBuffer());const v=await selectVariant(bytes);if(id!==serial)return;source=bytes;status.textContent="Test32b reconnue ("+v.label+"). Prêt.";button.disabled=false;}catch(e){if(id===serial)status.textContent=e.message;}});
button.addEventListener("click",async()=>{if(!source)return;const id=serial,bytes=source;button.disabled=true;status.textContent="Création et vérification…";try{const v=await selectVariant(bytes),out=await patch(bytes);if(id!==serial)return;const url=URL.createObjectURL(new Blob([out],{type:"application/octet-stream"}));const a=document.createElement("a");a.href=url;a.download=v.name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);status.textContent="ROM vérifiée : "+v.name;}catch(e){if(id===serial)status.textContent=e.message;}finally{if(id===serial)button.disabled=false;}});
</script></body></html>
'''

if __name__=='__main__':
    dest=Path(sys.argv[1]);dest.write_text(make_html(sys.argv[2:]),encoding='utf-8')
