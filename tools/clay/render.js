// node render.js <game> <out.mp4> [--probe]  (three@0.160.0, galmuri, playwright 필요)
const {chromium}=require('playwright'),{spawn}=require('child_process'),fs=require('fs'),path=require('path');
const [,,game,out,probe]=process.argv,N=6;let s=[...game].reduce((a,c)=>a*31+c.charCodeAt(0)|0,2027)>>>0;const rnd=()=>(s=(s*1664525+1013904223)>>>0)/2**32,ri=(a,b)=>a+Math.floor(rnd()*(b-a+1));
const F=[],hits=[];const D={type:10,when:10,friend:10}[game];if(D){for(let i=0;i<70;i++){F.push([Math.floor(i%2?0:0)||(i*7%D),1,1]);F.push(F[F.length-1])}hits.push(0)}else for(let n=1;n<=N;n++){const pre=Math.max(9,14-n);for(let i=ri(6,13);i--;)F.push([null,pre,n]);for(let r=-pre;r<=6;r++){if(r===0)hits.push(F.length/30);F.push([r,pre,n])}}
(async()=>{const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--allow-file-access-from-files']}),p=await b.newPage({viewport:{width:1080,height:1920}});
p.on('pageerror',e=>{console.error(e);process.exit(1)});await p.goto('file://'+path.resolve('scene.html'));await p.evaluate(g=>{init(g);return document.fonts.load('40px P','가')},game);await p.evaluate(()=>document.fonts.ready);
const shot=async i=>{await p.evaluate(a=>draw(...a),[i,...F[i],N]);return p.screenshot({type:'jpeg',quality:95})};
if(probe){const z=F.findIndex(x=>x[0]===0)+(D?20:0);for(const d of [-8,-3,-1,0,1])fs.writeFileSync(`${out}_${d}.jpg`,await shot(z+d));await b.close();return}
const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-c:v','mjpeg','-r','30','-i','-','-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p','-r','30',out],{stdio:['pipe','inherit','inherit']});
for(let i=0;i<F.length;i++){const j=await shot(i);if(!ff.stdin.write(j))await new Promise(r=>ff.stdin.once('drain',r))}ff.stdin.end();await new Promise(r=>ff.on('close',r));
fs.writeFileSync(out+'.json',JSON.stringify({dur:F.length/30,hits}));await b.close();console.log(game,F.length,'frames')})();
