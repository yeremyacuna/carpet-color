// Run from the repository root with @resvg/resvg-js 2.6.2 and simple-icons 16.34.0.
const {Resvg}=require('@resvg/resvg-js');
const fs=require('fs');
const names={star:'star',heart:'heart',ring:'circle',planet:'orbit',bolt:'zap',music:'music',plane:'plane',plant:'sprout',football:'volleyball'};
async function download(url){
 const response=await fetch(url,{signal:AbortSignal.timeout(15000)});
 if(!response.ok)throw Error(response.status);
 return response.text();
}
async function main(){
 for(const [key,name] of Object.entries(names)){
 const svg=await download('https://api.iconify.design/lucide/'+name+'.svg');
 if(!svg.startsWith('<svg')||svg.length>5000||/href|script|foreignObject/i.test(svg))throw Error(key);
 const img=new Resvg(svg.replaceAll('currentColor','#ffffff'),{fitTo:{mode:'width',value:384}}).render().asPng();
 fs.writeFileSync('assets/symbols/'+key+'.png',img);
 }
 const kofi=fs.readFileSync('node_modules/simple-icons/icons/kofi.svg','utf8');
 fs.writeFileSync('assets/symbols/kofi.png',new Resvg(kofi.replace('<path ','<path fill="#FF5E5B" '),{fitTo:{mode:'width',value:192}}).render().asPng());
 fs.writeFileSync('assets/symbols/LUCIDE-LICENSE.txt',await download('https://raw.githubusercontent.com/lucide-icons/lucide/main/LICENSE'));
 fs.copyFileSync('node_modules/simple-icons/LICENSE.md','assets/symbols/SIMPLE-ICONS-LICENSE.txt');
}
main().catch(e=>{console.error(e.message);process.exitCode=1})
