// Runs the app's own script in a stub DOM and prints every authored exercise for proofreading.
const fs=require('fs'),vm=require('vm');
const html=fs.readFileSync(process.argv[2],'utf8');
let code=html.slice(html.lastIndexOf('<script>')+8,html.lastIndexOf('</script>'));
const el=()=>new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':k==='length'?0:k==='querySelectorAll'?()=>[]:k==='style'||k==='classList'||k==='dataset'?el():el(),set:()=>true,apply:()=>el()});
const ctx={console,Date,Math,JSON,Object,Array,String,Number,RegExp,Promise,parseInt,setTimeout(){},setInterval(){},document:el(),navigator:{},location:{protocol:'http:'},localStorage:{getItem:()=>null,setItem(){}},matchMedia:()=>({matches:false}),speechSynthesis:{getVoices:()=>[]},SpeechSynthesisUtterance:function(){}};
ctx.window=ctx;
vm.createContext(ctx);
try{vm.runInContext(code,ctx)}catch(e){console.log('// stopped at:',e.message)}
const P={};ctx.LV.forEach((L,i)=>{const s=new Set();L.words.forEach(w=>s.add(w[0]));L.say.forEach(x=>s.add(x));L.les.forEach(l=>l.s.forEach(x=>{if(x[0]==='t')x[3].forEach(e=>s.add(e[0]));if(x[0]==='w')x[1].forEach(e=>s.add(e[0]));if(x[0]==='a')s.add(x[1])}));P[i]=[...s]});
P.x=[...ctx.RD.filter(r=>r.au).map(r=>r.x),...ctx.RA,'Hi! I am Kevin. Let’s learn English together!'];
fs.writeFileSync(process.argv[3],JSON.stringify(P));console.log(Object.entries(P).map(([k,v])=>k+':'+v.length).join(' '),'unique',new Set(Object.values(P).flat()).size);
