// 크리스마스 솔로탈출 타이밍 게임 — 창작 클레이 캐릭터/무대. rel=0 프레임에서만 점선 윤곽과 정확히 맞는다.
const T=THREE,W=1080,H=1920,$=q=>document.querySelector(q),PI=Math.PI,V=(x,y,z=0)=>new T.Vector3(x,y,z);
let S,cam,R,G,A,B,Q={},snow=[],bulbs=[],bits=[];const C=V(0,3.42,1.1);
const M=(c,o={})=>new T.MeshStandardMaterial({color:c,roughness:.62,metalness:0,...o}),glow=(c,k=1.3)=>M(c,{emissive:c,emissiveIntensity:k});
const add=(p,g,m,x=0,y=0,z=0,sx=1,sy=sx,sz=sx)=>{const o=new T.Mesh(g,m.isMaterial?m:M(m));o.position.set(x,y,z);o.scale.set(sx,sy,sz);o.castShadow=o.receiveShadow=true;p.add(o);return o};
const grp=(p=S,x=0,y=0,z=0)=>{const g=new T.Group();g.position.set(x,y,z);p.add(g);return g};
const SP=new T.SphereGeometry(1,40,28),ball=(p,m,x,y,z,sx,sy,sz)=>add(p,SP,m,x,y,z,sx,sy,sz);
const cap=(r,l)=>new T.CapsuleGeometry(r,l,8,20),tor=(r,t,a=PI*2)=>new T.TorusGeometry(r,t,12,48,a);
function rr(w,h,r){const s=new T.Shape(),x=-w/2,y=-h/2;s.moveTo(x+r,y);s.lineTo(x+w-r,y);s.quadraticCurveTo(x+w,y,x+w,y+r);s.lineTo(x+w,y+h-r);s.quadraticCurveTo(x+w,y+h,x+w-r,y+h);s.lineTo(x+r,y+h);s.quadraticCurveTo(x,y+h,x,y+h-r);s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y);return s}
const ext=(s,d,b=.06)=>{const g=new T.ExtrudeGeometry(s,{depth:d,bevelEnabled:true,bevelSize:b,bevelThickness:b,bevelSegments:5,curveSegments:28});g.translate(0,0,-d/2);return g};
const rbox=(p,m,w,h,d,x,y,z,r=.1)=>add(p,ext(rr(w-.08,h-.08,r),d-.08,.04),m,x,y,z);
const hp=n=>[...Array(n)].map((_,i)=>{const t=i/n*PI*2;return new T.Vector2(16*Math.sin(t)**3/16,(13*Math.cos(t)-5*Math.cos(2*t)-2*Math.cos(3*t)-Math.cos(4*t)+2.4)/16)});
const heartS=k=>new T.Shape(hp(64).map(v=>v.multiplyScalar(k)));
const halfS=(k,s)=>{const a=hp(64).map(v=>v.multiplyScalar(k));return new T.Shape(s>0?a.slice(0,33):[...a.slice(32),a[0]])};
const starP=(R1,r)=>[...Array(10)].map((_,i)=>{const a=PI/2+i*PI/5,q=i%2?r:R1;return new T.Vector2(Math.cos(a)*q,Math.sin(a)*q)});
const circP=r=>[...Array(48)].map((_,i)=>new T.Vector2(Math.cos(i/24*PI)*r,Math.sin(i/24*PI)*r));
function dash(p,pts,z=0,n=0){const c=new T.CurvePath(),q=pts.map(v=>V(v.x,v.y));q.forEach((v,i)=>c.add(new T.LineCurve3(v,q[(i+1)%q.length])));const L=c.getLength();n=n||Math.round(L/.24);const g=grp(p,0,0,z);
 for(let i=0;i<n;i++){const a=c.getPointAt(i/n),b=c.getPointAt(Math.min(1,(i+.55)/n)),m=add(g,cap(.032,a.distanceTo(b)),new T.MeshBasicMaterial({color:0xfff3c4}));m.position.copy(a).lerp(b,.5);m.quaternion.setFromUnitVectors(V(0,1),b.clone().sub(a).normalize());m.castShadow=false}return g}
function kid(o){const g=grp(S,o.x,0,.2),sk=0xffd9c2;g.s=o.x<0?1:-1;g.rotation.y=g.s*.5;g.b=grp(g);g.b.scale.setScalar(.9);
 for(const s of [-1,1]){add(g.b,cap(.15,.3),o.pants,s*.24,.38);ball(g.b,o.boot,s*.24,.15,.09,.23,.17,.31)}
 add(g.b,new T.LatheGeometry([[0,.42],[.62,.42],[.7,.5],[.66,.8],[.54,1.2],[.4,1.5],[0,1.56]].map(a=>new T.Vector2(...a)),40),o.coat);
 add(g.b,tor(.66,.09),o.trim,0,.48,0).rotation.x=PI/2;for(const y of [.8,1.08])ball(g.b,o.trim,0,y,.62-(y-.8)*.34,.06);
 const sc=add(g.b,tor(.36,.14),o.scarf,0,1.5,.02);sc.rotation.x=PI/2;add(g.b,cap(.12,.34),o.scarf,.2,1.22,.55).rotation.z=.15;
 const h=g.h=grp(g.b,0,2.2,.02);ball(h,sk,0,0,0,.82,.76,.76);for(const s of [-1,1]){ball(h,sk,s*.8,-.06,0,.13,.17,.12);ball(h,0xff9aa8,s*.44,-.22,.6,.15,.09,.06)}ball(h,0xf7bfa6,0,-.14,.77,.06,.05,.05);
 g.e=[-1,1].map(s=>{const e=grp(h,s*.29,-.02,.69);ball(e,M(0x2b1d33,{roughness:.2}),0,0,0,.085,.12,.06);ball(e,glow(0xffffff,.6),.03,.05,.05,.028);return e});
 g.hy=[-1,1].map(s=>{const e=add(h,tor(.1,.026,PI),M(0x2b1d33),s*.29,-.05,.74);return e});g.m=add(h,tor(.09,.022,PI),M(0xb8475c),0,-.3,.71);g.m.rotation.z=PI;g.o=ball(h,0xb8475c,0,-.33,.69,.11,.12,.05);
 if(o.girl){ball(h,o.hair,0,.12,-.14,.9,.84,.8);for(const s of [-1,1])ball(h,o.hair,s*.72,-.2,.02,.24,.56,.4);for(const [x,y,q] of [[-.5,.42,.4],[-.18,.5,.36],[.16,.5,.36],[.48,.42,.4]])ball(h,o.hair,x,y,.48,q*.72,q*.6,.32);
  const b=add(h,tor(.93,.05,PI),o.acc,0,.1,.02);for(const s of [-1,1])ball(h,M(o.acc,{roughness:1}),s*.95,.02,.04,.16,.27,.27);ball(h,o.trim,.42,.78,.3,.13,.1,.1)}
 else{ball(h,o.hair,0,.08,-.16,.88,.8,.78);for(const x of [-.5,-.2,.12,.42])ball(h,o.hair,x,.34,.54,.22,.16,.2);const k=add(h,new T.SphereGeometry(.9,40,20,0,PI*2,0,PI*.44),M(o.acc,{side:2,roughness:.95}),0,.16,-.04);k.rotation.x=-.12;const rim=add(h,tor(.84,.13),M(o.acc2,{roughness:1}),0,.38,-.02);rim.rotation.x=PI/2-.12;ball(h,M(0xfff6ea,{roughness:1}),0,1.12,-.12,.23)}
 g.arm=[-1,1].map(s=>{const a=grp(g.b,s*.46,1.32,.1);a.t=add(a,cap(.17,.5),o.coat);a.f=ball(a,o.mit,0,0,0,.2);return a});
 g.reach=(i,w)=>{g.updateWorldMatrix(true,true);const a=g.arm[i],t=a.worldToLocal(w.clone()),L=t.length();t.multiplyScalar(Math.min(1,1.35/L));a.f.position.copy(t);a.t.position.copy(t).multiplyScalar(.46);a.t.scale.y=Math.max(.5,t.length()/.95);a.t.quaternion.setFromUnitVectors(V(0,1),t.clone().normalize())};
 g.mood=v=>{g.e.forEach(e=>e.visible=!v);g.hy.forEach(e=>e.visible=!!v);g.m.visible=!v;g.o.visible=!!v};return g}
function tree(x,z,k,top=true){const g=grp(S,x,0,z);g.scale.setScalar(k);add(g,new T.CylinderGeometry(.24,.3,.5,20),0x7a4a32,0,.25);[[1.25,1.3,.95],[1.02,1.2,1.65],[.76,1.05,2.3]].forEach(([r,h,y],j)=>{add(g,new T.ConeGeometry(r,h,36),M(0x2f8f63,{roughness:.85}),0,y);ball(g,M(0x2f8f63,{roughness:.85}),0,y-h/2+.05,0,r,.17,r);
  for(let i=0;i<7;i++){const a=i/7*PI*2+j,b=ball(g,i%2?glow([0xffd76b,0xff7f8f,0x8fd3ff][(i+j)%3]):M([0xe94b5f,0xf6c445,0xffffff][(i+j)%3],{roughness:.25}),Math.cos(a)*r*.93,y-h/2+.12,Math.sin(a)*r*.93,.1);if(i%2)bulbs.push([b,i+j])}});if(top)add(g,ext(new T.Shape(starP(.3,.15)),.1,.03),glow(0xffd95e,.7),0,3.05);return g}
const gift=(x,z,w,h,c,r)=>{const g=grp(S,x,0,z);rbox(g,c,w,h,w,0,h/2,0);rbox(g,r,w*.18,h+.03,w+.03,0,h/2,0,.02);for(const s of [-1,1]){const l=add(g,tor(.13,.045),r,s*.12,h+.12);l.rotation.y=.4*s}return g};
function room(o){add(S,new T.PlaneGeometry(16,14),M(o.wall,{roughness:.95}),0,5,-2.6).castShadow=false;rbox(S,o.wall2,16,1.5,.12,0,.75,-2.5);rbox(S,0xf3dfc6,16,.12,.2,0,1.52,-2.45,.03);
 for(let i=-6;i<7;i++)rbox(S,i&1?0x9b5f47:0xa66a50,1.02,.12,16,i*1.03,-.07,4,.03);const rug=add(S,new T.CylinderGeometry(2.7,2.7,.06,64),M(o.rug,{roughness:1}),0,.03,.5);const rt=add(S,tor(2.5,.05),0xfff0dc,0,.07,.5);rt.rotation.x=PI/2;
 const w=grp(S,o.wx,3.5,-2.5);rbox(w,0xf3dfc6,1.9,2.4,.16,0,0,0,.06);add(w,new T.PlaneGeometry(1.6,2.1),new T.MeshBasicMaterial({color:0x2d5bb0}),0,0,.13);ball(w,new T.MeshBasicMaterial({color:0xfff2c2}),.42,.62,.14,.2,.2,.01);
 for(const x of [-.5,.05,.55]){add(w,new T.ConeGeometry(.3,.9,20),new T.MeshBasicMaterial({color:0xbcd6ff}),x,-.68,.16,1,1,.05)}rbox(w,0xf3dfc6,.09,2.2,.08,0,0,.2,.02);rbox(w,0xf3dfc6,1.7,.09,.08,0,0,.2,.02);
 for(let i=0;i<16;i++){const s=ball(w,new T.MeshBasicMaterial({color:0xffffff}),((i*37)%100)/66-.75,0,.18,.025,.025,.01);s.y0=((i*61)%100)/50;s.k='w';snow.push(s)}lights(-2.3)}
function lights(z){for(let i=0;i<17;i++){const x=(i-8)*.42,y=6.35-.28*Math.sin((i%8)/8*PI);const b=ball(S,glow([0xffd98a,0xff8f9f,0x9fdcff][i%3],1.6),x,y,z+.9,.075,.1,.075);b.castShadow=false;bulbs.push([b,i])}
 const c=new T.CatmullRomCurve3([...Array(17)].map((_,i)=>V((i-8)*.42,6.46-.28*Math.sin((i%8)/8*PI),z+.88)));add(S,new T.TubeGeometry(c,80,.03,8),0x2f7d57).castShadow=false}
function street(o){add(S,new T.PlaneGeometry(20,16),new T.MeshBasicMaterial({color:o.wall}),0,5,-5);ball(S,new T.MeshBasicMaterial({color:0xfff2c2}),1.7,5.7,-4.6,.42,.42,.02);
 add(S,new T.CylinderGeometry(9,9,.4,64),M(0xf2f6ff,{roughness:1}),0,-.2,-1);for(const [x,z,k] of [[-3,-3,1.5],[2.8,-3.2,1.3],[.2,-4,1.8]])ball(S,M(0xe3ebff,{roughness:1}),x,-.1,z,1.7*k,.6*k,1);
 [[-2.4,-3.4,0xe58a7b,0x8c3f4a],[2.4,-3.4,0x7fb7d9,0x35517f],[0,-4.2,0xf0c27a,0x7a4a5c]].forEach(([x,z,c,r])=>{const g=grp(S,x,0,z);rbox(g,c,1.5,1.7,1,0,.95,0);add(g,new T.ConeGeometry(1.25,.9,4),r,0,2.2).rotation.y=PI/4;ball(g,M(0xffffff,{roughness:1}),0,2.5,.1,.5,.24,.5);for(const s of [-.36,.36])rbox(g,glow(0xffdf8c,1.1),.36,.44,.06,s,1.1,.55,.05)});
 for(const s of [-1,1]){const g=grp(S,s*2.5,0,-1.5);add(g,new T.CylinderGeometry(.06,.09,3.2,16),0x3a3f63,0,1.6);ball(g,glow(0xffe3a0,1.7),0,3.35,0,.25,.3,.25);ball(g,M(0xffffff,{roughness:1}),0,3.62,0,.24,.1,.24)}
 for(let i=0;i<60;i++){const s=ball(S,new T.MeshBasicMaterial({color:0xffffff}),((i*37)%100)/14-3.6,0,((i*17)%10)/3-2.4,.035);s.y0=((i*61)%100)/14;s.k='s';snow.push(s)}lights(-2.3)}
const TH={navy:{wall:0x24408a,wall2:0x1b2f6b,rug:0xb8456b,wx:-1.75},rose:{wall:0xb8557a,wall2:0x8d3a60,rug:0xf2c1a8,wx:1.75},green:{wall:0x2d6d68,wall2:0x1f514f,rug:0xd9574f,wx:-1.75},plum:{wall:0x5b3f8f,wall2:0x432c70,rug:0xe08aa8,wx:1.75}};
const lerp=(a,b,t)=>a+(b-a)*t,tw=(p,q,t)=>V(lerp(p.x,q.x,t),lerp(p.y,q.y,t),lerp(p.z,q.z,t));
const halfMug=(c)=>{const g=grp();add(g,new T.CylinderGeometry(.34,.3,.62,32),c);const h=add(g,tor(.17,.055),c,0,0,0);g.hd=h;add(g,new T.CylinderGeometry(.29,.29,.04,32),0x6b3a2a,0,.31);for(const [x,z] of [[.1,.05],[-.1,-.06]])ball(g,0xfff3ea,x,.37,z,.1,.08,.1);return g};
const tube=(o,pts,m)=>{if(o.t){o.t.geometry.dispose();o.t.geometry=new T.TubeGeometry(new T.CatmullRomCurve3(pts),40,.045,8)}else o.t=add(S,new T.TubeGeometry(new T.CatmullRomCurve3(pts),40,.045,8),m)};
// p: 1(시작)→0(접촉)→음수(지나침). 모든 물체는 접촉 뒤에도 지나가므로 +33ms 도 어긋나 보인다.
const GAMES={
heart:{t:['두 하트가 만날 때','화면을 <b>멈춰봐!</b>'],th:'navy',tr:1,s(){Q.o=dash(S,hp(64).map(v=>v.multiplyScalar(.92)),C.z);Q.o.position.set(C.x,C.y,C.z);Q.l=add(S,ext(halfS(.86,-1),.3),M(0xf0405f,{roughness:.25}));Q.r=add(S,ext(halfS(.86,1),.3),M(0xff86ad,{roughness:.25}))},
 u(p){const q=Math.abs(p);Q.l.position.set(-q*1.75,C.y-q*1.75,C.z);Q.r.position.set(q*1.75,C.y-q*1.75,C.z);Q.l.rotation.z=q*.5;Q.r.rotation.z=-q*.5;A.reach(1,V(-q*1.75-.4,C.y-q*1.75-.2,C.z));B.reach(0,V(q*1.75+.4,C.y-q*1.75-.2,C.z))}},
arrow:{t:['큐피드 화살이','하트에 <b>꽂히는 순간!</b>'],th:'rose',tr:1,s(){Q.h=add(S,ext(heartS(.8),.34),M(0xf0405f,{roughness:.25}),0,C.y,C.z);const g=Q.a=grp();const m=add(g,new T.CylinderGeometry(.05,.05,1.7,14),0xf6c445);m.rotation.z=PI/2;add(g,ext(heartS(.2),.1,.03),glow(0xffe08a,.5),.95,0).rotation.z=-PI/2;for(const s of [-1,1])for(const x of [-.86,-.7])add(g,cap(.05,.26),0xffffff,x,s*.13).rotation.z=s*.9;
  const o=Q.o=grp(S,-.62,C.y,C.z+.36);dash(o,[[-1,-.14],[.72,-.14],[.86,-.3],[1.2,0],[.86,.3],[.72,.14],[-1,.14]].map(a=>new T.Vector2(...a)))},
 u(p,hit){Q.a.position.set(-.62-p*4.6,C.y+p*p*.5,C.z+.36);Q.a.rotation.z=-p*.25;Q.h.scale.setScalar(hit?1.16:1)}},
star:{t:['별이 트리 꼭대기에','<b>딱! 꽂히는 순간</b>'],th:'green',s(){Q.tr=tree(0,.2,1.02,false);const P=starP(.52,.25);Q.o=dash(S,P);Q.o.position.set(0,3.55,1.1);Q.st=add(S,ext(new T.Shape(starP(.46,.22)),.16),glow(0xffd447,.55),0,3.55,1.1)},
 u(p){Q.st.position.set(p*2.6,3.55+(p>0?p*3.1:p*2.6),1.1);Q.st.rotation.z=p*4}},
bubble:{t:['내 고백 톡이','폰에 <b>도착하는 순간!</b>'],th:'plum',tr:1,s(){const sh=rr(1.25,.86,.3);const g=Q.b=grp();add(g,ext(sh,.18),M(0xffe14d,{roughness:.3}));add(g,ext(heartS(.24),.08,.03),M(0xf0405f,{roughness:.3}),0,0,.2);Q.o=grp(S,1.2,C.y,C.z);dash(Q.o,sh.getPoints(6).map(v=>v.multiplyScalar(1.13)));
  Q.f=[A,B].map(k=>{const f=grp();rbox(f,0x2b2b45,.46,.8,.1,0,0,0,.1);rbox(f,glow(0x9fd8ff,.7),.38,.68,.05,0,0,.05,.06);return f})},
 u(p){Q.b.position.set(1.2-p*2.7,C.y-p*1.1+Math.sin(Math.max(0,p)*PI)*.9,C.z);Q.b.rotation.z=p*.5;Q.f[0].position.set(-1.05,1.75,1.1);Q.f[1].position.set(1.05,1.75,1.1);Q.f[0].rotation.y=.3;Q.f[1].rotation.y=-.3;A.reach(1,V(-1.1,1.55,1.05));B.reach(0,V(1.1,1.55,1.05))}},
mug:{t:['핫초코 두 잔이','<b>짠! 닿는 순간</b>'],th:'rose',tr:1,s(){Q.l=halfMug(0xe94b5f);Q.r=halfMug(0x4aa3df);Q.l.hd.position.x=-.36;Q.r.hd.position.x=.36;Q.o=grp(S,0,3.1,1.3);for(const s of [-1,1]){const d=dash(Q.o,rr(.8,.84,.16).getPoints(5));d.position.x=s*.39}},
 u(p){const q=Math.abs(p);for(const [m,s] of [[Q.l,-1],[Q.r,1]]){m.position.set(s*(.36+q*1.7),3.1-q*1.5,1.3);m.rotation.z=s*(-.06-q*.25)}A.reach(1,V(-.75-q*1.7,3-q*1.5,1.3));B.reach(0,V(.75+q*1.7,3-q*1.5,1.3))}},
hands:{t:['두 사람 손끝이','<b>스치는 순간!</b>'],th:'street',s(){Q.o=dash(S,hp(64).map(v=>v.multiplyScalar(.62)));Q.o.position.set(0,1.62,1.9);Q.o.children.forEach(m=>m.material.color.set(0xff5f8a))},
 u(p,hit,f){const q=Math.abs(p);A.position.x=-1.3-q*2.3;B.position.x=1.3+q*2.3;A.position.y=B.position.y=Math.abs(Math.sin(p*9))*.12;A.updateWorldMatrix(true,true);A.reach(1,V(-.13-q*2.3,1.62,1.2));B.reach(0,V(.13+q*2.3,1.62,1.2))}},
snowman:{t:['눈사람 머리가','<b>쏙! 얹히는 순간</b>'],th:'street',s(){const w=M(0xffffff,{roughness:.95});ball(S,w,0,.8,.5,.98,.86,.9);for(const y of [.75,1.15])ball(S,0x3a3350,0,y,1.38-(y-.75)*.25,.07);const g=Q.hd=grp();ball(g,w,0,0,0,.66);for(const s of [-1,1]){ball(g,0x2b1d33,s*.22,.1,.6,.07);ball(g,0xffa3b0,s*.36,-.1,.55,.1,.06,.04)}const n=add(g,new T.ConeGeometry(.08,.42,16),0xff8a3d,0,-.02,.8);n.rotation.x=PI/2;add(g,new T.CylinderGeometry(.36,.36,.36,28),0xd9435a,0,.72);add(g,new T.CylinderGeometry(.56,.56,.07,32),0xd9435a,0,.54);Q.o=dash(S,circP(.74));Q.o.position.set(0,2.1,1.25)},
 u(p){Q.hd.position.set(-p*2.3,2.1+(p>0?p*3:p*1.8),.5);Q.hd.rotation.z=p*2.6}},
thread:{t:['인연의 빨간 실이','<b>이어지는 순간!</b>'],th:'plum',tr:1,s(){const m=Q.m=M(0xf23d55,{roughness:.4});Q.L={};Q.R={};Q.b=[-1,1].map(s=>{const g=grp();const l=add(g,tor(.27,.075),m,s*.3,.05);l.scale.set(1.15,.8,1);add(g,cap(.06,.42),m,s*.2,-.36).rotation.z=s*.5;ball(g,m,0,0,.02,.13);return g});Q.o=grp(S,0,C.y,C.z);dash(Q.o,rr(1.6,1.2,.36).getPoints(6))},
 u(p){const q=Math.abs(p);const l=V(-q*2,C.y-q*1.5,C.z),r=V(q*2,C.y-q*1.5,C.z);Q.b[0].position.copy(l);Q.b[1].position.copy(r);const a=V(-1.25,1.7,1.05),b=V(1.25,1.7,1.05);A.reach(1,a);B.reach(0,b);tube(Q.L,[a,V(-1.5-q*.4,2.4-q*.5,1.2),V(l.x-.5,l.y-.35,1.1),l],Q.m);tube(Q.R,[b,V(1.5+q*.4,2.4-q*.5,1.2),V(r.x+.5,r.y-.35,1.1),r],Q.m)}},
type:{t:['멈추면 나오는','<b>크리스마스 내 애인</b>'],th:'green',tr:1,draw:['크리스마스에 생길 내 애인은',['먼저 연락하는\n직진형','목도리 둘러주는\n다정형','맛집 지도 들고 오는\n먹짱형','사진 100장 찍어주는\n인생샷형','아재개그\n장인형','집에서 귤 까주는\n온돌형','강아지처럼 달려오는\n댕댕이형','말없이 챙겨주는\n츤데레형','플레이리스트 만들어주는\n감성형','올해는…\n내가 내 애인']]},
when:{t:['멈추면 나오는','<b>내 솔로 탈출 날짜</b>'],th:'navy',tr:1,draw:['내가 솔로 탈출하는 날',['오늘 밤\n11시','크리스마스\n이브','크리스마스\n당일','12월 31일\n카운트다운 순간','새해 첫\n출근길','밸런타인데이','벚꽃 필 때','내년\n크리스마스','2077년','이 영상\n공유한 사람이 그 사람']]}};
window.info=k=>({draw:GAMES[k].draw?GAMES[k].draw[1].length:0});
window.init=k=>{G=GAMES[k];$('#t1').innerHTML=G.t[0];$('#t2').innerHTML=G.t[1];S=new T.Scene();R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});R.setSize(W,H);R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;R.toneMapping=T.ACESFilmicToneMapping;R.toneMappingExposure=1.42;document.body.prepend(R.domElement);
 cam=new T.PerspectiveCamera(31,W/H,.1,60);cam.position.set(0,3.5,16.6);cam.lookAt(0,2.42,0);S.background=new T.Color(0x141a3a);
 S.add(new T.HemisphereLight(0xdfe6ff,0x8a5a5a,1.5));const L=new T.DirectionalLight(0xffe8cc,2.6);L.position.set(-3.5,8,7);L.castShadow=true;L.shadow.mapSize.set(2048,2048);Object.assign(L.shadow.camera,{left:-5,right:5,top:7,bottom:-3});L.shadow.bias=-.0006;L.shadow.normalBias=.03;L.shadow.radius=6;S.add(L);const k2=new T.DirectionalLight(0x9fb8ff,1.2);k2.position.set(5,4,-2);S.add(k2);
 G.th=='street'?street({wall:0x26357c}):room(TH[G.th]);if(G.tr)tree(0,-1.25,.86,false);gift(-2.05,-1.2,.62,.6,0xf6c445,0xe94b5f);gift(2.05,-1.2,.7,.5,0x5cc2b0,0xffffff);
 A=kid({x:-1.55,girl:1,coat:0xfff1df,trim:0xf59ab0,pants:0x7a5a8f,boot:0xb5655a,scarf:0xf0607f,hair:0x5a3426,acc:0xff9ab5,mit:0xf0607f});B=kid({x:1.55,coat:0x3f8f7c,trim:0xf6d27a,pants:0x3a4470,boot:0x6b4636,scarf:0xf6c445,hair:0x2c2230,acc:0xf0a93c,acc2:0xfff0d8,mit:0xf6c445});
 if(G.s)G.s();else{Q.gb=grp(S,0,0,1.3);rbox(Q.gb,0xe94b5f,1.5,1.05,1.3,0,.53,0);rbox(Q.gb,0xffe08a,.26,1.08,1.34,0,.53,0,.02);Q.lid=grp(Q.gb,0,1.12,0);rbox(Q.lid,0xf26a7b,1.66,.26,1.44,0,0,0);for(const s of [-1,1])add(Q.lid,tor(.24,.07),0xffe08a,s*.22,.28).rotation.y=s*.4}
 for(let i=0;i<34;i++){const m=i%3?add(S,ext(heartS(.1),.05,.02),glow([0xff3f6e,0xff7fa6,0xffc93c][(i>>1)%3],.12)):add(S,new T.SphereGeometry(.05,12,10),glow(0xfff0b0,1));m.a=i*2.399;m.q=.7+((i*7)%10)/18;m.castShadow=false;bits.push(m)}};
const TIER=[[0,'100%','크리스마스에 애인 생김!','#ff8fb0'],[1,'97%','썸 시작… 거의 다 왔다','#ffd76b'],[2,'81%','연락처 교환 성공','#ffe9b0'],[4,'48%','읽씹 당함','#d8dcf5'],[7,'19%','좋은 친구로 남기로 함','#d8dcf5'],[99,'2%','올해도 솔크 확정','#c3c8e6']];
window.draw=(f,rel,pre,n,N)=>{const d=G.draw,idle=rel===null,hit=!d&&rel===0;bulbs.forEach(([b,i])=>b.material.emissiveIntensity=((f>>3)+i)%2?1.7:.5);
 snow.forEach(s=>{if(s.k=='w'){s.position.y=1-((s.y0+f*.012)%2)}else{s.position.y=7.1-((s.y0+f*.035)%7.1)}});
 for(const [g,k] of [[A,0],[B,2]]){g.b.position.y=Math.abs(Math.sin(f*.2+k))*.05;g.h.rotation.z=Math.sin(f*.12+k)*.05;g.h.rotation.x=d?-.05:-.12;g.mood(hit||(d?((f>>4)&1):!idle&&rel>0&&rel<4));g.reach(0,V(g.position.x-.75,.95,.6));g.reach(1,V(g.position.x+.75,.95,.6))}
 let at=V(C.x,C.y,C.z+.4),on=-1;
 if(d){const i=rel;$('#p').style.display=$('#r').style.display='none';$('#card').style.display='block';$('#card small').textContent=d[0];$('#card div').textContent=d[1][i];$('#card').style.transform=`translateY(${-Math.abs(Math.sin(f*.35))*14}px) rotate(${Math.sin(f*.35)*1.6}deg)`;
  Q.lid.position.y=1.45+Math.abs(Math.sin(f*.35))*.22;Q.lid.rotation.z=.28+Math.sin(f*.35)*.1;Q.gb.scale.set(1,1+Math.sin(f*.7)*.03,1);for(const [g,s] of [[A,-1],[B,1]]){g.reach(0,V(g.position.x-.7,2.4,.9));g.reach(1,V(g.position.x+.7,2.4,.9))}at=V(0,2.2,1.2);on=f%26}
 else{const p=idle?1.6:-rel/13*(13/pre);G.u(p,hit,f);if(G===GAMES.hands)at=V(0,1.8,2);if(G===GAMES.snowman)at=V(0,2.2,1.6);if(!idle&&rel>=0&&rel<6)on=rel;const a=Math.abs(rel??99),t=TIER.find(x=>a<=x[0]);
  $('#p span').innerHTML=idle?`<span style="padding:0;color:#8d86a8">${n}/${N}번째 도전 준비</span>`:`솔로탈출 확률<i style="color:${a<2?'#e8447a':'#33284d'}">${t[1]}</i>`;$('#r').style.visibility=idle?'hidden':'visible';$('#r span').textContent=t[2];$('#r span').style.background=t[3]}
 $('#c').textContent=d?'멈춘 화면 캡처해서 댓글로 인증!':'몇 % 나왔어? 솔로 친구 태그 👉'.replace(' 👉','');
 bits.forEach(m=>{m.visible=on>=0;const q=m.q*(.75+on*(d?.09:.34));m.position.set(at.x+Math.cos(m.a)*q*1.5,at.y+Math.sin(m.a)*q*1.35,at.z);m.scale.setScalar(Math.max(.01,1.5-on*(d?.055:.2)));m.rotation.z=m.a+on*.2});R.render(S,cam)};
