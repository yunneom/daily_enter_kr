// 창작 블록 아이돌 + 무대. 모든 게임은 rel(프레임) = 0 에서 물리적으로 '닿는다'.
const T=THREE,W=1080,H=1920,$=i=>document.getElementById(i);
const GAMES={
 hat:  {t:'산타 모자가 머리에 닿는 순간',sky:0x2b1a55,a:0xff5d73,b:0x46c98b},
 mic:  {t:'날아온 마이크를 잡는 순간',sky:0x14275c,a:0x4db8ff,b:0xffd24d},
 five: {t:'둘의 하이파이브가 닿는 순간',sky:0x4a1b52,a:0xff7ac2,b:0x7de3ff},
 star: {t:'점프해서 별을 콩! 닿는 순간',sky:0x16204a,a:0xffd24d,b:0x9b7bff},
 heart:{t:'하트 반쪽이 합쳐지는 순간',sky:0x541c40,a:0xff6f9c,b:0xffc7dc}};
let G,key,S,cam,R,O={},wall=[],sticks=[],spark=[],beams=[];
const mat=c=>new T.MeshLambertMaterial({color:c});
function box(p,w,h,d,c,x=0,y=0,z=0,emi=0){const m=new T.Mesh(new T.BoxGeometry(w,h,d),mat(c));if(emi){m.material.emissive=new T.Color(c);m.material.emissiveIntensity=emi}
 m.position.set(x,y,z);m.castShadow=m.receiveShadow=true;p.add(m);return m}
const grp=(p,x=0,y=0,z=0)=>{const g=new T.Group();g.position.set(x,y,z);p.add(g);return g};
function idol(o){ // 큰 머리 치비 비율(높이 약 3)
 const g=grp(S,o.x||0,0,o.z||0),sk=0xffdcc2;g.scale.setScalar(o.s||1);
 g.legL=grp(g,-.24,.8);g.legR=grp(g,.24,.8);
 for(const l of [g.legL,g.legR]){box(l,.34,.5,.36,o.pants,0,-.24);box(l,.38,.3,.48,o.boot,0,-.63,.05)}
 g.body=grp(g,0,.8);box(g.body,.98,.86,.56,o.top,0,.45);box(g.body,1.1,.24,.66,o.trim,0,.08);box(g.body,.16,.6,.03,o.trim,0,.5,.3);
 box(g.body,.2,.2,.05,0xffe05c,.28,.62,.31);
 g.head=grp(g.body,0,.9);const h=g.head;box(h,1.36,1.16,1.14,sk,0,.6);
 box(h,1.5,.36,1.28,o.hair,0,1.2);box(h,1.5,1.02,.36,o.hair,0,.72,-.5);box(h,.16,.86,.9,o.hair,-.72,.78,-.1);box(h,.16,.86,.9,o.hair,.72,.78,-.1);
 for(const [x,w,q] of [[-.5,.4,.3],[-.14,.3,.2],[.2,.34,.26],[.54,.34,.34]])box(h,w,q,.1,o.hair,x,1.02-q/2+.06,.61);
 if(o.style=='twin')for(const s of [-1,1]){box(h,.24,.24,.24,o.trim,s*.86,1.02);box(h,.36,.9,.36,o.hair,s*1.02,.56);box(h,.26,.24,.26,o.hair,s*1.06,0)}
 if(o.style=='long')for(const s of [-1,1])box(h,.24,1.1,.3,o.hair,s*.7,.1,-.36);
 if(o.style=='bun')for(const s of [-1,1])box(h,.48,.44,.48,o.hair,s*.52,1.56,-.1);
 g.eyes=[-.32,.32].map(x=>{const e=grp(h,x,.52,.58);e.a=box(e,.2,.3,.04,0x2a1b3d);e.w=box(e,.08,.1,.05,0xffffff,.04,.07,.01);e.w.material.emissive.set(0xffffff);return e});
 g.happy=[-.32,.32].map(x=>{const e=grp(h,x,.54,.58);box(e,.12,.07,.04,0x2a1b3d,-.09,-.04);box(e,.12,.07,.04,0x2a1b3d,0,.03);box(e,.12,.07,.04,0x2a1b3d,.09,-.04);return e});
 for(const x of [-.5,.5])box(h,.2,.1,.03,0xff9fb0,x,.3,.58);
 g.mouth=box(h,.16,.07,.04,0xc9455f,0,.24,.58);
 g.armL=grp(g.body,-.62,.8);g.armR=grp(g.body,.62,.8);
 for(const a of [g.armL,g.armR]){box(a,.28,.56,.34,o.top,0,-.22);box(a,.26,.24,.3,sk,0,-.6)}
 g.smile=v=>{g.eyes.forEach(e=>e.visible=!v);g.happy.forEach(e=>e.visible=v);g.mouth.scale.set(v?1.8:1,v?2.4:1,1)};g.smile(false);return g}
function voxels(p,rows,s,cmap,d=1){const g=grp(p),n=rows[0].length;rows.forEach((r,j)=>[...r].forEach((c,i)=>{if(cmap[c]!==undefined)box(g,s,s,s*d,cmap[c],(i-(n-1)/2)*s,((rows.length-1)/2-j)*s,0,.35)}));return g}
window.init=k=>{key=k;G=GAMES[k];$('t1').textContent=G.t;S=new T.Scene();S.background=new T.Color(G.sky);S.fog=new T.Fog(G.sky,20,38);
 R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setSize(W,H);R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;document.body.prepend(R.domElement);
 cam=new T.PerspectiveCamera(36,W/H,.1,60);cam.position.set(0,3.9,18);cam.lookAt(0,2.67,0);
 S.add(new T.HemisphereLight(0xffffff,0x8a6fb0,1.7));const L=new T.DirectionalLight(0xfff2dd,2.1);L.position.set(3,9,8);L.castShadow=true;L.shadow.mapSize.set(2048,2048);
 Object.assign(L.shadow.camera,{left:-7,right:7,top:9,bottom:-4});L.shadow.bias=-.0008;L.shadow.normalBias=.03;S.add(L);
 for(let x=-5;x<=5;x++)for(let z=-3;z<=2;z++)box(S,.98,.5,.98,(x+z)&1?0x6d5bb5:0x7f6cc9,x,-.27,z);
 for(let x=-5;x<=5;x++)box(S,.9,.22,.12,x&1?G.a:G.b,x,-.24,2.56,.7);
 for(let i=0;i<15;i++)for(let j=0;j<12;j++){const b=box(S,.62,.62,.3,G.a,(i-7)*.66,.5+j*.66,-4);b.i=i;b.j=j;b.castShadow=false;wall.push(b)}
 for(const s of [-1,1]){for(let j=0;j<3;j++){box(S,1.1,1.1,1,0x2a2140,s*3.35,.55+j*1.12,-2.3);box(S,.62,.62,.1,0x57487d,s*3.35,.55+j*1.12,-1.78);box(S,.26,.26,.1,j&1?G.a:G.b,s*3.35,.55+j*1.12,-1.7,.8)}
  for(const x of [1.2,2.6]){const m=new T.Mesh(new T.ConeGeometry(1.1,9,4,1,true),new T.MeshBasicMaterial({color:s>0?G.a:G.b,transparent:true,opacity:.1,side:T.DoubleSide,depthWrite:false}));m.position.set(s*x,4.6,-2.6);m.s=s;beams.push(m);S.add(m)}}
 for(let r=0;r<2;r++)for(let i=0;i<9;i++){const g=grp(S,(i-4)*.92+(r?.46:0),-1.1-r*.42,4+r*.95);box(g,.6,.6,.6,[0x3b2a55,0x4a3568,0x2f2348][i%3]);box(g,.74,.7,.5,0x241a3a,0,-.62);
  const st=grp(g,.36,.1,.1);box(st,.09,.4,.09,0xffffff,0,.12);box(st,.24,.24,.24,i&1?G.a:G.b,0,.42,0,1);sticks.push([st,i+r*3])}
 for(let i=0;i<26;i++){const m=box(S,.16,.16,.16,[0xffe05c,0xffffff,G.a,G.b][i%4],0,0,0,.9);m.castShadow=false;const a=i*2.399,q=.6+.4*((i*7)%5)/5;m.d=[Math.cos(a)*q,Math.sin(a)*q,((i%5)-2)*.12];spark.push(m)}
 const A={top:0xff7fa8,trim:0xffffff,pants:0x4a3a78,boot:0xffffff,hair:0x6b3f2c,style:'twin'},B={top:0x62b8ff,trim:0xffe05c,pants:0x2f2a5c,boot:0xffe9a8,hair:0x2c2540,style:'long'},C={top:0x9b7bff,trim:0xffd24d,pants:0x35285f,boot:0xffffff,hair:0xf2b84b,style:'bun'};
 if(k=='hat'){O.a=idol({...A,top:0xe8475f,s:1.02});const h=O.hat=grp(S);box(h,1.75,.34,1.5,0xffffff);box(h,1.46,.4,1.22,0xe8374f,0,.36);box(h,1.05,.36,.9,0xe8374f,.08,.72);box(h,.62,.32,.6,0xe8374f,.28,1.04);box(h,.4,.4,.4,0xffffff,.62,1.2)}
 if(k=='mic'){O.a=idol({...B,s:1.15,x:.45});const m=O.mic=grp(S);box(m,.24,.8,.24,0x3a3358);box(m,.3,.1,.3,0xffd24d,0,.4);box(m,.46,.46,.46,0xd9deee,0,.66)}
 if(k=='five'){O.a=idol({...C,s:1.12});O.b=idol({...B,s:1.12})}
 if(k=='star'){O.a=idol({...C,s:.92});O.star=voxels(S,['....y....','...yyy...','yyyyyyyyy','.yywywyy.','..yyyyy..','.yyy.yyy.','.y.....y.'],.17,{y:0xffd93b,w:0x5a3a10});}
 if(k=='heart'){O.a=idol({...A,s:.95});O.b=idol({...B,s:.95});const p={p:0xff4f7e,w:0xffd3e0};
  O.l=voxels(S,['.ppp','pwpp','pwpp','pppp','.ppp','..pp','...p'],.25,p,1.6);O.r=voxels(S,['ppp.','pppp','pppp','pppp','ppp.','pp..','p...'],.25,p,1.6)}
};
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
// f=영상 프레임, rel=접촉까지 프레임(null=대기), q=대기 진행, sp=속도 배율, n=시도 번호
window.draw=(f,rel,sp,n,N)=>{const idle=rel===null,u=(idle?-99:rel)*sp,hit=rel===0,after=!idle&&rel>=0;const beat=Math.abs(Math.sin(f/30*Math.PI*2));
 wall.forEach(b=>{const v=Math.sin(b.i*.7+f*.13)+Math.cos(b.j*.8-f*.1);b.material.color.set(hit&&v>-.2?0xffe05c:v>.7?G.a:v>-.5?G.sky:G.b);b.material.emissive.copy(b.material.color);b.material.emissiveIntensity=hit?.55:.4});
 beams.forEach((m,i)=>m.rotation.z=Math.sin(f*.05+i)*.16);sticks.forEach(([s,i])=>{s.rotation.z=Math.sin(f*.2+i*.6)*.45;s.parent.position.y+=(0)});
 for(const g of [O.a,O.b])if(g){g.smile(after&&rel<=2);g.body.position.y=.8+beat*.04;g.head.rotation.z=Math.sin(f*.1)*.03;g.position.y=0;g.rotation.set(0,0,0);g.armL.rotation.set(0,0,-.25);g.armR.rotation.set(0,0,.25);g.legL.rotation.x=g.legR.rotation.x=0}
 let at=[0,4,1];
 if(key=='hat'){O.a.body.position.y=.8;O.a.head.rotation.z=0;const top=(.8+.9+1.55)*1.02;const y=idle?9:u<0?top-u*.17+u*u*.006:top+(rel==1?.1:rel==2?.14:0);O.hat.position.set(0,y,.02);O.hat.rotation.z=u<0?u*.045:0;O.a.armL.rotation.z=-.6;O.a.armR.rotation.z=.6;at=[0,top,1]}
 if(key=='mic'){O.a.body.position.y=.8;O.a.armL.rotation.z=-2.3;O.a.armR.rotation.z=.4;const hx=.45+(-.62-Math.sin(2.3)*.72)*1.15,hy=(1.6-Math.cos(2.3)*.72)*1.15;
  if(idle)O.mic.position.set(-9,0,0);else if(u<0)O.mic.position.set(hx+u*.24,hy+Math.sin(cl(-u/16)*Math.PI)*1.5-u*-.03,.35);else O.mic.position.set(hx,hy+.25*(rel>0),.35);O.mic.rotation.z=u<0?u*.42:0;at=[hx,hy+.3,1]}
 if(key=='five'){const d=1.38+Math.min(1.9,idle?1.9:Math.abs(u)*.15),hop=idle?0:Math.max(0,.75-Math.abs(u)*.09);O.a.position.set(-d,hop,0);O.b.position.set(d,hop,0);O.a.rotation.y=.35;O.b.rotation.y=-.35;O.a.armR.rotation.z=idle?.8:2.2-cl(Math.abs(u)/12)*.9;O.b.armL.rotation.z=-O.a.armR.rotation.z;
  if(!idle){O.a.legL.rotation.x=Math.sin(u)*.5;O.a.legR.rotation.x=-Math.sin(u)*.5;O.b.legL.rotation.x=-Math.sin(u)*.5;O.b.legR.rotation.x=Math.sin(u)*.5}at=[0,3+hop,1.2]}
 if(key=='star'){const top=.5,y=idle?0:Math.max(0,top+(u<0?u*.17:-rel*.15));O.a.position.y=y;O.a.armL.rotation.z=-2.75;O.a.armR.rotation.z=2.75;O.a.legL.rotation.x=y*.35;O.a.legR.rotation.x=-y*.35;const sy=top+3.5*.92+.5;O.star.position.set(0,sy+(idle?9:u<0?-u*.2:0)+(after?Math.max(0,.3-rel*.05)*(rel>0):0),0);O.star.scale.setScalar(hit?1.25:1);O.star.rotation.y=Math.sin(f*.08)*.25;at=[0,sy-.2,1]}
 if(key=='heart'){const d=idle?1.9:Math.min(1.9,Math.abs(u)*.15);O.l.position.set(-.5-d,3.75,.9);O.r.position.set(.5+d,3.75,.9);O.a.position.set(-1.45-d*.6,0,0);O.b.position.set(1.45+d*.6,0,0);for(const g of [O.a,O.b]){g.armL.rotation.z=-2.7;g.armR.rotation.z=2.7}const p=hit?1.12:1;O.l.scale.setScalar(p);O.r.scale.setScalar(p);at=[0,3.7,1.4]}
 spark.forEach(m=>{const on=after&&rel<=5;m.visible=on;if(on){const q=.9+rel*.42;m.position.set(at[0]+m.d[0]*q*1.7,at[1]+m.d[1]*q*1.7,at[2]+m.d[2]);m.scale.setScalar(1.3-rel*.18);m.rotation.set(rel*.4,rel*.5,0)}});
 const ms=idle?0:Math.round(rel*1000/30),a=Math.abs(rel||0),V=idle?['준비…','#8a7da8','','#fff']:a==0?['완벽!','#14a866','오늘의 센터 확정!','#5cf0a8']:a==1?['아깝다!','#e08a00','데뷔조 합격!','#ffe05c']:a<=4?[rel<0?'조금 빨라':'조금 느려','#e08a00','연습생','#ffd0a0']:[rel<0?'너무 빨라':'너무 느려','#e23d57','리허설 다시','#ffb3bf'];
 $('n').textContent=n+'/'+N+'번째';$('v').textContent=V[0];$('v').style.color=$('ms').style.color=V[1];$('ms').textContent=idle?'':(ms>0?'+':'')+ms+' ms';$('mk').style.left=(28+392+cl(ms/600,-1,1)*385)+'px';$('mk').style.display=idle?'none':'';$('r').textContent=V[2];$('r').style.background=V[3];$('r').style.visibility=idle?'hidden':'visible';
 R.render(S,cam)};
