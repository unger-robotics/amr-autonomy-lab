// AMR im Messlabor und auf GitHub Pages. Werkstattstand 28.12.2026.
// Schaubild in mm (x nach vorn, y zur rechten Fahrzeugseite, z nach oben).
// Die Maße orientieren sich an der A3-Zeichnung. Verkabelung und kleine Teile
// sind aus Front-, Seiten- und Draufsicht vereinfacht, keine Fertigungsdaten.
(function () {
  'use strict';
  // Logische Sollwerte aus config_sensors.h. Die PWM-Offsets gehören nur
  // zur Hardware. scripts/amr-zeichnung.cjs --check vergleicht die Werte.
  const servo={pan:[60,120], tilt:[85,120], period:20, step:2, accel:.2};
  const clamp=(n,min,max)=>Math.min(max,Math.max(min,n));
  function drive(){
    const axis=()=>({pos:90,vel:0,goal:90});
    const pan=axis(),tilt=axis();
    const moving=a=>a.vel!==0||a.pos!==a.goal;
    function set(name,degrees,instant=false){
      if(!Number.isFinite(degrees))return;
      const a=name==='pan'?pan:tilt;
      a.goal=clamp(Math.round(degrees),...servo[name]);
      if(instant){a.pos=a.goal;a.vel=0}
    }
    // SensorBus::applyServo und Ramp::next, eine Achse je Servotakt.
    function tick(){
      const a=!tilt.vel&&moving(pan)?pan:tilt;
      const d=a.goal-a.pos, acc=servo.accel;
      const brake=Math.sqrt(acc*acc/4+2*acc*Math.abs(d))-acc/2;
      const want=Math.abs(d)<=acc?d:Math.sign(d)*Math.min(brake,servo.step);
      a.vel=clamp(want,a.vel-acc,a.vel+acc);
      a.pos=clamp(a.pos+a.vel,...(a===pan?servo.pan:servo.tilt));
      if(Math.abs(a.pos-a.goal)<1e-8)a.pos=a.goal;
      if(Math.abs(a.vel)<1e-8)a.vel=0;
    }
    return {pan,tilt,set,tick,busy:()=>moving(pan)||moving(tilt)};
  }
  function draw(g, angle, small, {pan=90,tilt=90,scan=0}={}) {
    const {sin, cos, PI, atan2} = Math, deg = PI / 180;
    const a = (34 - angle) * deg, c = cos(a), s = sin(a);
    const near = c >= 0 ? 1 : -1, front = s >= 0;
    const k = .335, h = Math.sqrt(1-k*k), scale = 1.61;
    const arr = (n, fn) => Array.from({length:n}, (_,i) => fn(i));
    const ink='#96e8fb', hi='#24edff', rim='#5599b3', dim='#37677f', night='#061321', black='#030d17';
    const brass='#edbf75', blue='#26adff', green='#4ef7a2';
    // Zwei echte Gelenke um die Achse des Kamerabügels. Die Sichtbarkeit
    // der Flächen folgt dem Blickvektor im Koordinatensystem des Bauteils.
    const world={point:p=>p,vx:h*s,vy:h*c,vz:k};
    const yaw=(90-clamp(pan,...servo.pan))*deg;
    function joint(pitch){
      const cp=cos(pitch),sp=sin(pitch),cy=cos(yaw),sy=sin(yaw);
      function vector([x,y,z]){
        const u=x*cp-z*sp;
        return [u*cy-y*sy,u*sy+y*cy,x*sp+z*cp];
      }
      function point([x,y,z]){
        const [u,v,w]=vector([x-141,y-8,z-120]);
        return [141+u,8+v,120+w];
      }
      const vx=h*sin(a+yaw);
      return {point,vector,vx:vx*cp+k*sp,vy:h*cos(a+yaw),vz:k*cp-vx*sp};
    }
    const pivot=joint(0), head=joint((clamp(tilt,...servo.tilt)-90)*deg);
    let view=world;
    const xy = p => {
      const [x,y,z]=view.point(p);
      return [350+scale*(c*(x-72)-s*y),455+scale*(k*(s*(x-72)+c*y)-h*z)];
    };
    const path = (pts, stroke=ink, width=1.1, fill=null) => g.shape(pts.map(xy),fill,stroke,width);
    const line = (p,q,color,w) => path([p,q],color,w);
    const flat = (poly,z) => poly.map(([x,y])=>[x,y,z]);
    const grad = (p,q,colors) => g.gradient(xy(p),xy(q),colors);
    const dot = (p,r,color,edge,w=.9) => g.oval(...xy(p),r,r,color,edge,w);
    function light(p,col,size=2.3) {
      const [x,y]=xy(p);
      g.oval(x,y,size*5,size*5,g.glow(x,y,size*5,col),null);
      dot(p,size,col,'#dcfff7',.7);
      dot(p,size*.42,'#fff');
    }
    function disk(x,y,z,r,fill,edge=ink,w=1) {
      g.oval(...xy([x,y,z]),r*scale,r*k*scale,fill,edge,w);
    }
    function screw(x,y,z,r=2.2) {
      disk(x,y,z,r,night,ink,.8);
      disk(x,y,z+.1,r*.4,hi,null);
    }
    // Sichtseiten eines Strangprofils. Das obere Polygon läuft im Uhrzeigersinn.
    function plate(poly,z,t,top,edge=ink,w=1.1,side=null) {
      const base=flat(poly,z), cap=flat(poly,z+t);
      for(let i=0;i<poly.length;i++) {
        const j=(i+1)%poly.length, dx=base[j][0]-base[i][0],dy=base[j][1]-base[i][1];
        if(dy*view.vx>dx*view.vy) path([base[i],base[j],cap[j],cap[i]],edge,w,side||(Math.abs(dx)>Math.abs(dy)?'#102b42':'#091d30'));
      }
      path(view.vz>=0?cap:base,edge,w,top);
    }
    function rect(x,y,l,b,f=0) {
      return f ? [[x+f,y],[x+l-f,y],[x+l,y+f],[x+l,y+b-f],[x+l-f,y+b],[x+f,y+b],[x,y+b-f],[x,y+f]] :
        [[x,y],[x+l,y],[x+l,y+b],[x,y+b]];
    }
    function box(x,y,z,l,b,t,top='#17384e',edge=rim,w=.94,f=0,side=null) {
      plate(rect(x,y,l,b,f),z,t,top,edge,w,side);
    }
    function shaft(x,y,z,r,t,edge=ink,metal=null,w=.95) {
      const [u,v]=xy([x,y,z]),R=scale*r;
      const paint=metal||g.gradient([u-R,v],[u+R,v],['#0b2132','#2b5266','#142c41','#051325']);
      const half=arr(25,i=>[u+R*cos(i*PI/24),v+k*R*sin(i*PI/24)]);
      g.shape([...half,[u-R,v-h*scale*t],[u+R,v-h*scale*t]],paint,edge,w);
      disk(x,y,z+t,r,metal||'#15354a',edge,w);
    }
    function post(x,y,z,top,r=2.75) {
      const [u,v]=xy([x,y,z]),R=r*scale;
      const metal=g.gradient([u-R,v],[u+R,v],['#342b29','#987446','#4d3e2e','#172334']);
      shaft(x,y,z,r,top-z,brass,metal,.82);
      shaft(x,y,z,r+.8,2,rim,night,.77);
      shaft(x,y,top-2,r+.8,2,rim,night,.77);
    }
    // Punkt auf einem waagerechten Zylinder, wahlweise entlang der x- oder y-Achse.
    function barrel(alongX,x,y,z,lo,up,r,edge=ink,body=null,w=1) {
      const facing = (alongX?view.vx:view.vy)>=0, close=facing?up:lo, far=facing?lo:up;
      const p=alongX ? (u,b,R=r)=>[x+u,y+R*cos(b),z+R*sin(b)] :
                           (u,b,R=r)=>[x+R*cos(b),y+u,z+R*sin(b)];
      const start=atan2(view.vz,alongX?view.vy:view.vx)-PI/2;
      const ring=(u,R,fill,stroke=edge,width=w,n=48)=>path(arr(n+1,i=>p(u,2*PI*i/n,R)),stroke,width,fill);
      const half=arr(27,i=>start+PI*i/26);
      const paint=body||grad(p(close,start),p(close,start+PI),['#081824','#25485d','#12293c','#050e1d']);
      ring(far,r,night);
      path([...half.map(b=>p(far,b)),...half.slice().reverse().map(b=>p(close,b))],edge,w,paint);
      ring(close,r,night);
      return {p,ring,close,far,start};
    }
    function curve(points,n=24) {
      const [a,b,c,d]=points;
      return arr(n+1,i=>{const t=i/n,u=1-t;return a.map((v,j)=>u*u*u*v+3*u*u*t*b[j]+3*u*t*t*c[j]+t*t*t*d[j])});
    }
    function wire(pts,color,w=1.5) {
      const q=curve(pts);
      path(q,black,w+2.2);
      path(q,color,w);
    }
    function ribbon(points,q,width,colors,strips,end=q) {
      const mid=curve(points,32);
      const lane=i=>mid.map((p,n)=>p.map((v,j)=>v+(q[j]+(end[j]-q[j])*n/32)*width*(i/strips-.5)));
      path([...lane(0),...lane(strips).reverse()],colors[1],1.2,colors[0]);
      for(let i=1;i<strips;i++) path(lane(i),colors[2],.54);
    }
    function base() {
      const R=306, y=455;
      g.oval(350,y-20,326,126,g.glow(350,y-20,317,'#047baf',.23),null);
      for(let i=-6;i<=6;i++) {
        const n=i*26, v=Math.sqrt(181*181-n*n);
        line([72+n,-v,0],[72+n,v,0],'#193d50',.58);
        line([72-v,n,0],[72+v,n,0],'#193d50',.58);
      }
      for(const r of [122,159,181,190]) disk(72,0,0,r,null,r===181?'#235c72':'#194253',.85);
      for(let i=0;i<120;i++) {
        const t=i*PI/60-a, u=cos(t), v=sin(t), r=i%5?R-10:R-17;
        g.shape([[350+u*r,y+v*r*k],[350+u*R,y+v*R*k]],null,i%5?dim:hi,i%5?.7:1.35);
      }
      for(const [x,y] of [[85,135],[575,55],[628,397],[345,529],[55,271]]) {
        g.shape([[x-5,y],[x+5,y]],null,rim,1);
        g.shape([[x,y-5],[x,y+5]],null,rim,1);
      }
    }
    function wheel(side) {
      const y=side*89,r=32.835;
      const {p,ring,close,far,start}=barrel(false,0,y,r,-13,13,r,ink,'#0e2235',1.22);
      // Versetzte Profilblöcke und die blau eloxierte, gekröpfte Speichenfelge.
      for(let i=0;i<36;i++) {
        const b=i*PI/18;
        if(sin(b-start)<0) continue;
        const pad=[[0,0],[2,.22],[.2,.46],[4,.54],[2,.8],[4,1],[9,1],[7,.8],[9,.54],[5,.46],[7,.22],[5,0]];
        path(pad.map(([u,t])=>p(close+(far-close)*t,b+u*deg,r+.55)), '#6898b1',.73,'#19364b');
      }
      ring(close,r,night,ink,1.3);
      ring(close,29.9,'#0c2032',dim,.78);
      for(let i=0;i<48;i++) line(p(close,i*PI/24,29.3),p(close,i*PI/24+.046,27.7),dim,.72);
      ring(close,25.15,'#06386a',blue,1.5);
      ring(close,23.1,black,'#78d8ff',1.04);
      for(let i=0;i<12;i++){
        const b=i*PI/6;
        const spoke=[[0,6],[9,13],[10,22],[16,23],[16,13],[10,6]];
        path(spoke.map(([u,v])=>p(close,b+u*deg,v)),'#409fdc',.85,'#0a4e91');
        line(p(close,b+10*deg,13),p(close,b+11*deg,22),'#80dcff',.76);
      }
      ring(close,8.5,'#0e456e',blue);
      for(let i=0;i<6;i++)dot(p(close,i*PI/3,6.6),.96,ink);
      ring(close,4.7,'#6c8493',ink);
      ring(close,2.7,'#041522',ink,.85,6);
    }
    function caster() {
      dot([128,0,7.9],12.6,grad([119,0,14],[136,0,1],['#defaff','#4c7a92','#081727']),ink);
      shaft(128,0,15.8,14,3.7);
      box(118,-24,19.5,20,48,1.5,'#18394e',ink,1,1.8);
      for(const y of [-19.5,19.5])post(128,y,21,54);
    }
    function underbody() {
      const motors=()=>{
        for(const y of [-near,near]) {
          barrel(false,0,y*43,32.835,-30,30,12.5,rim);
          barrel(false,0,y*72,32.835,-15,15,2,rim);
          box(-14,y*57-17,45,28,34,9,night,rim);
        }
      };
      if(!front)caster();
      motors();
      for(const y of [-near,near]) {
        if(y===1) for(const offset of [26.5,45,63.5])barrel(true,80,offset,44.75,-32.6,32.6,9.25,rim,'#132f3d',.88);
        else box(48,-69.5,40,46,27,14,'#09313d',rim);
      }
      if(front)caster();
    }
    function deck(z,short) {
      const back=short?-52:-60, end=short?57:168;
      const poly=[[back,-54],[back+14,-74],...(short?[[end,-74],[end,74]]:
        [[138,-74],[end,-31.15],[end,31.15],[138,74]]),[back+14,74],[back,54]];
      const top=grad([back,-74,z],[end,74,z],['#204c61','#103347','#173b4c','#0c1f33']);
      plate(poly,z,2,top,ink,1.26);
      const slot=(x,y,l,b,across=false)=>{
        const p=across?[0,l/2]:[l/2,0];
        const pts=[[x-p[0],y-p[1],z+2],[x+p[0],y+p[1],z+2]];
        path(pts,'#4e8397',b+.84);path(pts,black,b);
      };
      for(const sign of [-1,1]){
        for(const t of [15,29,43,57])for(const x of [25,53,83,111]){
          if(short&&x>100) continue;
          slot(back+x,sign*t,14,3.3);
        }
        for(const x of [39,97])for(const y of [12,38])slot(back+x,y*sign,11,2.8,true);
        slot(back+68,sign*62,7.5,3,true);
        disk(back+12,sign*36,z+2,1.6,black,rim,.8);
        if(!short) {
          for(const y of [36,61])slot(116,sign*y,y===36?40:30,3.2);
          for(const x of [103,129,148])disk(x,sign*24,z+2,1,black,rim,.7);
        }
      }
      slot(back+7,0,59,3.3,true);
      path(flat(rect(back+47,-7.8,40,15.6,1),z+2),rim,.88,black);
      for(const x of [-41,52])for(const y of [-53,53])screw(x,y,z+2,2.65);
    }
    function board(x,y,z,l,b,color='#0b434b') {
      box(x,y,z,l,b,1.8,color,'#53d4d7',.96,2);
      for(const i of [x+3,x+l-3])for(const j of [y+3,y+b-3])screw(i,j,z+1.8,1.7);
      box(x+l*.26,y+b*.31,z+1.8,l*.34,b*.39,3,night,'#7baec3',.9);
      for(let j=0;j<10;j++)disk(x+6+(l-12)*j/9,y+5,z+2,1.02,brass,null);
      for(let j=0;j<5;j++)path([[x+l*.62+j*2,y+7,z+2],[x+l*.77+j*1.6,y+b*.44,z+2],[x+l-4,y+b*.44+j*2,z+2]],'#3f93a0',.7);
    }
    function lidar() {
      const z=224;
      const shape=[[-55,-9],[-46,-20],[-36,-25],[30,-34],[39,-27],[39,27],[30,34],[-36,25],[-46,20],[-55,9]];
      plate(shape,z,5.5,'#122c43',ink,1.15);
      for(const x of [-37,34])for(const j of [-1,1])screw(x,j*(x>0?28:20),229.5,2.4);
      shaft(6,0,229.5,20,3.5,rim,black);
      shaft(6,0,233,35.15,2,hi,'#00cbeb',1);
      shaft(6,0,235,35.15,20,ink,null,1.3);
      disk(6,0,255,35.15,grad([-29,-25,255],[41,25,255],['#1b4e66','#112d42','#081827']),ink,1.32);
      for(const r of [33.3,15.2,14.1])disk(6,0,255,r,null,r>15?dim:rim,.9);
      disk(6,0,255,5.7,night,hi,.98);
      disk(6,0,255,2.1,hi,null);
    }
    // RPLIDAR A1 im Uhrzeigersinn von oben. Markierung und Scanbogen
    // veranschaulichen die Drehung, die Montageplatte bleibt fest.
    function rotor(degrees,showArc){
      const t=degrees*deg;
      const p=(r,b,z=255)=>[6+r*cos(t+b),r*sin(t+b),z];
      const arc=(r,from,to,z=255)=>arr(19,i=>p(r,from+(to-from)*i/18,z));
      path(arc(29,-.88,0),rim,2.4);
      path(arc(29,-.35,0),hi,2.4);
      line(p(17,0),p(31,0),hi,1.8);
      light(p(29,0),hi,2.3);
      if(sin(a+t)>.26){
        path([...arc(35.3,-.24,.24,239),...arc(35.3,.24,-.24,250)],rim,1,black);
        light(p(35.5,0,244.5),hi,2.4);
      }
      if(!showArc)return;
      // Kurze, auslaufende Spur in der Scanebene, keine Messpunkte.
      for(let i=0;i<9;i++){
        const b=-i*.10;
        path([...arc(91,b-.1,b,234),...arc(78,b,b-.1,234)],null,0,
          'rgba(36,237,255,'+(.34-i*.037)+')');
      }
      path(arc(91,-.9,0,234),hi,1.04);
      line(p(sin(a+t)>0?36:78,0,234),p(92,0,234),hi,1.2);
      light(p(91,0,234),hi,2.1);
    }
    function piStack() {
      for(const x of [-23,26])for(const y of [-45,13])post(x,y,160,170,2);
      board(-26.5,-48.5,170,56,85);
      for(const x of [-23,26])for(const y of [-45,13])post(x,y,172,189,2);
      box(-18,-34,172,40,44,8,'#346378',rim);
      for(let i=0;i<9;i++)box(-16+4.25*i,-32,180,1.2,40,3,'#41778d','#74acc1',.58);
      function ports() {
        for(const x of (s<0?[20,1,-17]:[-17,1,20])) {
          box(x-7.5,20,172,15,18.5,14.7,'#38627a',ink,.87);
          if(c>=0) {
            for(const z of [174,180]) {
              path([[x-6,38.6,z],[x+6,38.6,z],[x+6,38.6,z+4],[x-6,38.6,z+4]],rim,.82,black);
              line([x-4,38.7,z+1],[x+4,38.7,z+1],ink,.77);
            }
          }
        }
        for(const x of [-17,1])box(x-5.8,38.6,176,11.6,15,8.8,'#18394f',rim,.78,1);
      }
      if(c<0)ports();
      board(-26.5,-48.5,189,56,65,'#103a49');
      box(-14,-17,200,46,34,24,'#0e2e43',rim,.93,2);
      shaft(-41.65,0,202,12,22,rim);
      if(c>=0)ports();
      light([25,-10,192],green,1.86);
    }
    function rack() {
      const posts=(y,z,top)=>{
        for(const x of [-41,52])post(x,y,z,top);
      };
      posts(-53*near,56,96);
      board(-42,-30,66,80,60,'#193d4e');
      for(const x of [-25,3])box(x,-21,68,19,43,9,'#133548',rim,.85);
      for(let i=0;i<9;i++)box(-27+7*i,20,68,4,8,7,'#15615f',rim,.7);
      for(let i=0;i<3;i++)wire([[9+i*5,25,74],[43,41+i,94],[62,43-i*3,51],[76+i*2,-51,67]],['#ef636d',brass,'#48a8c6'][i],1.2);
      for(let i=0;i<3;i++)wire([[-24+i*4,-21,76],[-47,-67,96+i*6],[26,-93,60],[55,-64,58+i]],['#349e91','#eb5c55',brass][i],1.3);
      box(-29,-42,70,19,12,10,'#216364',rim,.77);
      for(let i=0;i<3;i++)screw(-25+i*5,-36,80,1.8);
      light([-31,9,71],green,1.4);
      posts(53*near,56,96);
      deck(96,true);
      posts(-53*near,98,158);
      shaft(-4,0,104,35,2,'#70cede','#0c4851',.96);
      for(const y of [-15,15])for(const x of [-21,13])disk(x,y,106,4,night,rim,.8);
      for(let i=0;i<6;i++)wire([[-21+i*6,7,153],[-9+i*8,21,111],[25+i*3,-5,114],[46,12+i*2,101]],['#528b9c','#7a91b5','#bd7261'][i%3],1.1);
      box(-32,-32,145,67,62,7,'#092335',rim,.79);
      for(let i=0;i<13;i++)line([-24+i*4.4,29,145],[-24+i*4.4,29,136],brass,.92);
      wire([[-15,-32,147],[-24,-75,123],[32,-67,109],[34,-20,98]],'#4aa5a9');
      for(let i=0;i<4;i++)wire([[-20+i*4,24,144],[-30+i*2,56,123],[23,46,99+i*3],[32,20+i*3,98]],['#32789b','#bb644e','#daaa5b','#4da0ae'][i],1.16);
      posts(53*near,98,158);
      deck(158,true);
      function supports(sign) {
        for(const [x,y] of [[-37,21],[34,29]])post(x,y*sign,160,224);
      }
      supports(-near);
      piStack();
      supports(near);
      lidar();
    }
    function usbCables() {
      for(let i=0;i<2;i++) {
        const x=i?1:-17;
        const q=curve([[x,53,180],[x+6,158+i*16,177-i*12],[-91,127-i*24,119],[-53,53+i*12,140-i*21]],36);
        path(q,black,7);path(q,'#3b627b',5.2);path(q,'#081622',3.3);
        for(let j=0;j<q.length-1;j+=2)path([q[j],q[j+1]],'#558096',1.04);
        wire([q[q.length-1],[-28,23,126-i*26],[-16,34,132-i*51],[8,27,150-i*74]],'#466e80',3.5);
      }
    }
    function servoDriver() {
      for(const x of [76,130])for(const y of [-65,-49])post(x,y,56,62,1.6);
      board(71.75,-69.7,62,62.5,25.4,'#0c3656');
      for(let i=0;i<12;i++){
        const x=79+i*4;
        box(x,-68,64,2.7,5,4,'#192e42',rim,.6);
        line([x+1,-66,68],[x+1,-66,72],brass,.94);
      }
      light([115,-53,67],'#ff4458');
      for(let i=0;i<3;i++)wire([[123+i*2,-62,68],[147,-93,99+i*4],[94,-38,87+i*3],[129,-11,75]],['#f5c576','#d55e4d','#408999'][i],1.3);
    }
    function sensor() {
      box(166,-32,56,15,64,1.5,'#123b4d',rim,.9);
      function boardFront() {
        box(181,-32,40,1.5,64,17.5,night,ink);
        box(184,-22.5,40,1.6,45,20,'#144964','#76c9ea',.97,0,'#0b4261');
        for(let i=0;i<4;i++)line([186,3*i-4,41],[186,3*i-4,36],brass,1);
        wire([[184,0,38],[183,1,18],[171,34,21],[163,33,50]],'#e56b61',1.45);
      }
      function capsules() {
        for(const y of [-near*13,near*13]){
          const {ring}=barrel(true,0,y,50,185.6,198,8,ink);
          if(front) {
            ring(198,6.65,black,ink,1.15);
            for(let j=-2;j<=2;j++) {
              const d=j*1.95,t=Math.sqrt(35-d*d);
              line([198,y-t,50+d],[198,y+t,50+d],dim,.62);
              line([198,y+d,50-t],[198,y+d,50+t],dim,.62);
            }
            ring(198,5.9,null,'#67acbd',.65);
          }
        }
      }
      function cliff() {
        const plane=(u,v)=>[188,29+u+(v-43)*.19,v];
        const edge=[plane(-6,27),plane(6,27),plane(6,59),plane(-6,59)];
        const rear=edge.map(([,y,z])=>[184,y,z]);
        const j=c>0?1:0;
        path([edge[j],rear[j],rear[3-j],edge[3-j]],rim,.9,'#0e293d');
        path(front?edge:rear,'#7ec7e8',.97,'#103d59');
        if(front) {
          path([plane(-4,39),plane(4,39),plane(4,46),plane(-4,46)],rim,.76,'#1464af');
          dot(plane(0,42),2.2,brass);
          light(plane(0,51),green,2);
          light(plane(3.5,51),green,1.3);
        }
        for(const j of [-1,1]) {
          const p=plane(j*3,27);
          shaft(186,p[1],20,2.1,7,rim,j>0?black:'#7ac0da',.76);
        }
      }
      if(!front)cliff();
      if(front){boardFront();capsules()}else{capsules();boardFront()}
      if(front)cliff();
    }
    function lens() {
      const front=head.vx>=0;
      const cyl=(l,r,R)=>barrel(true,0,8,120,l,r,R,ink);
      const mount=()=>cyl(214.6,224,18);
      const glass=()=>{
        const {p,ring,start}=cyl(224,258,15);
        for(const x of [227,230,242,252,255])path(arr(26,i=>p(x,start+PI*i/25,15.14)),x===252?ink:rim,.92);
        for(let i=0;i<=24;i++)line(p(241,start+i*PI/24),p(251,start+i*PI/24),rim,.78);
        if(front) {
          ring(258,13,'#133f55',hi,1.03);
          ring(258,10.8,black,ink,.88);
          ring(258,8.1,'#0b304c',rim,.96);
          ring(258,5.6,'#031427','#1397bf',.96);
          dot([258,6.5,123.5],2.65,'#76eeff');
          dot([258,10.5,116],1.14,blue);
        }
      };
      if(front){mount();glass()}else{glass();mount()}
    }
    function cameraHead() {
      const front=head.vx>=0;
      const bracket=()=>{
        box(198,-17,107.5,2,50,25,'#14354a',rim);
        box(200,-17,95,1.6,50,50,'#503a24',brass,1.02,0,'#463821');
        for(const y of [-7,23])for(const z of [105,135])barrel(true,0,y,z,201.6,213,2,brass);
        if(front) {
          for(const y of [-14,30])for(let i=0;i<11;i++)dot([201.6,y,100+i*4],.94,brass);
          for(const z of [98,142])for(let i=0;i<10;i++)dot([201.6,-10+i*4,z],.94,brass);
        }
        box(213,-11,101,1.6,38,38,'#0b5047','#5cdbb4',.98,0,'#0b403f');
        for(const y of [-7,23])for(const z of [105,135])dot([215,y,z],2.35,night,brass);
        box(207,1,139,8,14,7,night,rim);
      };
      if(front){bracket();lens()}else{lens();bracket()}
    }
    function camera() {
      box(130,-7,56,24,30,2,night,ink);
      box(131,-14.35,58,20,40.7,43,'#0c2135',ink,1.02,2);
      for(const z of [64,92])box(129,-16,z,24,44,2.3,'#204155',rim,.84);
      shaft(141,8,101,10.5,4);
      const near=head.vy>=0?1:-1, front=head.vx>=0;
      function arm(i) {
        const y=8+i*24;
        box(105,y-1,107.5,93,2,25,'#2a5363',ink,1.1,0,'#102941');
        for(const x of [110,118,126,141,161,182]){
          const z=x<140?[114,122]:[120];
          for(const level of z){
            const p=b=>[x+1.85*cos(b),y+near,level+1.85*sin(b)];
            path(arr(12,j=>p(j*PI/6)),rim,.82,black);
          }
        }
        const {ring,close}=barrel(false,141,y,120,-2,2,5.6,ink);
        ring(close,4,'#12273a',brass,.9,6);ring(close,1.7,'#caeaff',rim,.7);
      }
      view=head;
      if(!front)cameraHead();
      arm(-near);
      view=pivot;
      box(112.65,-6,105,40.7,32,20,'#193a50',rim,1,2);
      view=head;
      arm(near);
      if(front)cameraHead();
      view=world;
    }
    function nose() {
      function toggle() {
        shaft(135,45,56,5.2,4.2,ink);
        line([135,45,60],[131,45,73],ink,3.2);
      }
      if(!front)sensor();
      if(c>=0)servoDriver();else toggle();
      camera();
      if(c<0)servoDriver();else toggle();
      if(front)sensor();
    }
    function loom() {
      ribbon([[25,-8,191],[104,-8,213],[108,-8,100],[36,-8,121]],[0,1,0],33,['#0d2132','#6794ab','#34556c'],14);
      for(let i=0;i<3;i++) {
        wire([[21,33+i*2,172],[66,95,198-i*3],[92,73,86-i*4],[132,20+i*2,68]],['#c15d5d','#caa675','#479bba'][i],1.26);
        wire([[20,-38,190],[-15,-92,230+i*5],[-42,-81,122],[-19,-62,98]],['#bf839c','#46a9bd','#ded0a0'][i],1.27);
        wire([[46,16,77],[96-i*2,-17,132],[80,-39,64],[105,-59,68+i*4]],['#de6055','#e3b257','#639cb2'][i],1.55);
      }
    }
    function csi() {
      // Der Anschluss folgt der Kamera, das andere Ende bleibt am Rechner.
      const socket=head.point([211,8,145]);
      ribbon([socket,[socket[0]-12,socket[1]+6,socket[2]+80],[79,62,87],[26,33,172]],
        head.vector([0,1,0]),14,['#955326','#ffc983','#e9a364'],6,[0,1,0]);
    }
    function lead(target,left,y,label) {
      const [x0,y0]=xy(target), x=left?20:680, end=left?26:674, size=small?20:16;
      const bend=left?Math.min(x0-8,Math.max(30+label.length*size*.61,(x0+end)*.5)):
        Math.max(x0+8,Math.min(670-label.length*size*.61,(x0+end)*.5));
      g.shape([[x0,y0],[bend,y],[end,y]],null,hi,1.22);
      dot(target,5,night,hi,1.24);dot(target,1.95,hi);
      g.label(label,x,y-9,left,size);
    }
    base();
    wheel(-near);
    underbody();
    deck(54,false);
    if(c<0)usbCables();
    if(front){rack();loom();nose();csi()}
    else {nose();loom();csi();rack()}
    if(c>=0)usbCables();
    wheel(near);
    lead([6,0,255],c>=0,65,'LiDAR');
    // Bei direkter Rückansicht liegt der Kamerakopf hinter den Platinen.
    const lensTip=head.point([258,8,120]);
    const cameraTarget=head.vx>.18?lensTip:head.point([211,8,144]);
    const cameraVisible=s>-.918||Math.abs(xy(lensTip)[0]-350)>120;
    if(cameraVisible)lead(cameraTarget,xy(cameraTarget)[0]<350,front?205:171,'KAMERA');
    const axle=[0,near*102,32.835];
    lead(Math.abs(c)>.34?axle:[28*Math.sign(s),near*89,47],xy(axle)[0]<350,495,'ANTRIEB');
    if(scan!==null)rotor(scan,false);
    return {rotor,lidar:xy([6,0,245]),camera:cameraVisible?xy(head.point([232,8,120])):null,lensTip};
  }
  if(typeof module==='object' && module.exports){module.exports=Object.assign(draw,{servo,drive});return}
  function painter(ctx) {
    const paint=(fill,stroke,width)=>{
      if(fill){ctx.fillStyle=fill;ctx.fill()}
      if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke()}
    };
    return {
      shape(pts,fill,stroke,width) {
        ctx.beginPath();
        for(const [x,y] of pts)ctx.lineTo(x,y);
        if(fill)ctx.closePath();
        paint(fill,stroke,width);
      },
      oval(x,y,rx,ry,fill,stroke,width) {
        ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,Math.PI*2);
        paint(fill,stroke,width);
      },
      gradient(p,q,colors){
        const gradient=ctx.createLinearGradient(...p,...q);
        colors.forEach((v,i)=>gradient.addColorStop(i/(colors.length-1),v));
        return gradient;
      },
      glow(x,y,r,col,opacity=.56){
        const glow=ctx.createRadialGradient(x,y,0,x,y,r);
        glow.addColorStop(0,col+Math.round(opacity*255).toString(16).padStart(2,'0'));
        glow.addColorStop(1,col+'00');
        return glow;
      },
      label(label,x,y,left,size){
        ctx.textAlign=left?'left':'right';
        ctx.fillStyle='#b3eef8';
        ctx.font='bold '+size+'px Menlo,monospace';
        ctx.lineWidth=4;ctx.strokeStyle='#0b1926';
        ctx.strokeText(label,x,y);ctx.fillText(label,x,y);
      }
    };
  }
  let dispose;
  function mount(){
    if(dispose)dispose();
    const figure=document.getElementById('amr');
    if(!figure||!window.PointerEvent)return;
    const canvas=figure.querySelector('canvas'),box=canvas?.parentElement,ctx=canvas?.getContext('2d');
    if(!ctx)return;
    const controls=figure.querySelector('.amr-controls');
    const value=controls.querySelector('[data-turn="0"] span');
    const g=painter(ctx);
    const wrap=a=>((a%360)+360)%360;
    const motion=window.matchMedia('(prefers-reduced-motion: reduce)');
    const motor=drive();
    // Bei laufendem LiDAR nur den Rotor neu zeichnen.
    const still=document.createElement('canvas'),cache=still.getContext('2d');
    const events=new AbortController();
    const on=(item,key,fn)=>item.addEventListener(key,fn,{signal:events.signal});
    let angle=0,frame=0,drag=null,scene=null,dirty=true;
    let spin=0,scanning=!motion.matches,visible=true,last=0,remaining=0;
    const tools=document.createElement('div');
    tools.className='amr-tools';
    tools.setAttribute('role','group');
    tools.setAttribute('aria-label','Kamera im Modell ausrichten, aus Sicht des Roboters');
    controls.after(tools);
    // Nur direkt auf dem Objektiv gehört vertikales Wischen der Kamera.
    // Über dem restlichen Modell kann die Seite weiter gescrollt werden.
    function grip(name,title){
      const el=document.createElement('span');
      el.className='amr-grip amr-'+name;
      el.title=title;
      el.setAttribute('aria-hidden','true');
      box.append(el);
      return el;
    }
    const camera=grip('lens','Kamera schwenken und neigen');
    const lidar=grip('rotor','LiDAR von Hand drehen');
    function place(el,p){
      el.hidden=!p;
      if(p){el.style.left=p[0]/7+'%';el.style.top=p[1]*100/566+'%'}
    }
    function button(parent,icon,text,title,action){
      const b=document.createElement('button');
      b.type='button';
      b.title=title;
      b.setAttribute('aria-label',title);
      const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
      const path=document.createElementNS(svg.namespaceURI,'path');
      svg.setAttribute('viewBox','0 0 24 24');
      svg.setAttribute('aria-hidden','true');
      path.setAttribute('d',icon);
      svg.append(path);
      b.append(svg);
      if(text)b.append(text);
      on(b,'click',action);
      parent.append(b);
      return b;
    }
    const play='M6 4l13 8-13 8Z',pause='M8 5v14M16 5v14';
    const laser=button(controls,play,'LiDAR','LiDAR in Zeitlupe',()=>scan(!scanning));
    laser.className='amr-scan';
    function scan(on){
      scanning=on;
      laser.setAttribute('aria-pressed',String(on));
      laser.title=on?'LiDAR anhalten':'LiDAR in Zeitlupe starten';
      laser.querySelector('path').setAttribute('d',on?pause:play);
      invalidate();
    }
    function aim(pan,tilt){
      motor.set('pan',pan,motion.matches);
      motor.set('tilt',tilt,motion.matches);
      for(const row of rows){
        const {goal}=motor[row.name];
        row.output.value=goal+'°';
        for(const [b,step] of row.keys){
          const limit=servo[row.name][step>0?1:0];
          b.setAttribute('aria-disabled',String(goal===limit));
        }
      }
      invalidate();
    }
    const center=button(tools,'M3 9V4h5 M3 9a9 9 0 1 1 0 6','Kamera',
      'Kamera zentrieren, beide Achsen auf 90 Grad',()=>aim(90,90));
    center.className='amr-center';
    function axis(name,label,first,second){
      const row=document.createElement('div');
      row.setAttribute('role','group');
      row.setAttribute('aria-label',label);
      tools.append(row);
      const keys=[];
      function arrow([step,path,title]){
        const b=button(row,path,'',title,e=>{
          const change=step*(e.shiftKey?1:5);
          const target=motor[name].goal+change;
          if(name==='pan')aim(target,motor.tilt.goal);
          else aim(motor.pan.goal,target);
        });
        keys.push([b,step]);
      }
      arrow(first);
      const output=document.createElement('output');
      output.setAttribute('aria-label',label);
      row.append(output);
      arrow(second);
      return {name,output,keys};
    }
    const rows=[
      axis('pan','Schwenkwinkel',
        [1,'M20 12H4m7-7-7 7 7 7','Kamera nach links'],
        [-1,'M4 12h16m-7-7 7 7-7 7','Kamera nach rechts']),
      axis('tilt','Neigung',
        [-1,'M12 4v16m-7-7 7 7 7-7','Kamera nach unten'],
        [1,'M12 20V4m-7 7 7-7 7 7','Kamera nach oben'])
    ];
    function background(){
      dirty=false;
      const scale=Math.min(2.5,Math.max(1,box.clientWidth*Math.max(1.7,window.devicePixelRatio||1)/700));
      const w=Math.round(700*scale),height=Math.round(566*scale);
      if(canvas.width!==w||canvas.height!==height){
        canvas.width=still.width=w;
        canvas.height=still.height=height;
      }
      ctx.setTransform(w/700,0,0,height/566,0,0);
      ctx.lineCap=ctx.lineJoin='round';
      ctx.clearRect(0,0,700,566);
      scene=draw(g,angle,box.clientWidth<460,{pan:motor.pan.pos,tilt:motor.tilt.pos,scan:null});
      place(camera,scene.camera);
      place(lidar,scene.lidar);
      cache.clearRect(0,0,w,height);
      cache.drawImage(canvas,0,0);
      const n=wrap(Math.round(angle));
      if(value.textContent!==n+'°')value.textContent=n+'°';
      canvas.setAttribute('aria-valuenow',String(n));
      canvas.setAttribute('aria-valuetext',n+' Grad');
    }
    function render(time){
      frame=0;
      const elapsed=last?Math.min(time-last,100):0;
      last=time;
      if(scanning)spin=wrap(spin+elapsed*.09); // vier Sekunden je Umlauf
      if(motor.busy()){
        remaining+=elapsed;
        while(remaining>=servo.period){
          motor.tick();
          remaining-=servo.period;
          dirty=true;
        }
      }else remaining=0;
      if(dirty)background();
      else {
        ctx.clearRect(0,0,700,566);
        ctx.drawImage(still,0,0,700,566);
      }
      scene.rotor(spin,scanning);
      if(scanning||motor.busy())schedule();
      else last=0;
    }
    function schedule(){
      if(!frame&&visible&&!document.hidden)frame=requestAnimationFrame(render);
    }
    function invalidate(){dirty=true;schedule()}
    function turn(a){angle=wrap(a);invalidate()}
    on(motion,'change',()=>{
      if(motion.matches){
        scan(false);
        aim(motor.pan.goal,motor.tilt.goal);
      }
    });
    function visibility(inView){
      visible=inView;
      last=0;
      cancelAnimationFrame(frame);
      frame=0;
      schedule();
    }
    const inView=window.IntersectionObserver?new IntersectionObserver(entries=>{
      visibility(entries[entries.length-1].isIntersecting);
    }):null;
    inView?.observe(canvas);
    on(document,'visibilitychange',()=>visibility(visible));
    on(box,'pointerdown',e=>{
      if(drag||!e.isPrimary||e.button!==0)return;
      const part=e.target===lidar?'lidar':e.target===camera?'camera':'body';
      if(part==='lidar')scan(false);
      canvas.setPointerCapture(e.pointerId);
      drag={part,id:e.pointerId,x:e.clientX,y:e.clientY,angle,spin,
        pan:motor.pan.goal,tilt:motor.tilt.goal,width:canvas.getBoundingClientRect().width};
      canvas.classList.add('dragging');
    });
    function move(e){
      if(!drag||drag.id!==e.pointerId)return;
      const dx=(e.clientX-drag.x)/drag.width,dy=(e.clientY-drag.y)/drag.width;
      if(drag.part==='lidar'){spin=wrap(drag.spin+dx*720);schedule()}
      else if(drag.part==='camera')aim(drag.pan-dx*150,drag.tilt-dy*150);
      else turn(drag.angle+dx*270);
    }
    function end(e){
      if(drag&&drag.id===e.pointerId){
        drag=null;canvas.classList.remove('dragging');
      }
    }
    on(canvas,'pointermove',move);
    on(canvas,'pointerup',e=>{move(e);end(e)});
    on(canvas,'pointercancel',end);
    on(canvas,'lostpointercapture',end);
    on(canvas,'keydown',e=>{
      const step=e.shiftKey?1:15;
      const keys={ArrowLeft:angle-step,ArrowRight:angle+step,ArrowDown:angle-step,ArrowUp:angle+step,
        PageDown:angle-45,PageUp:angle+45,Home:0,End:359};
      if(Object.hasOwn(keys,e.key)){e.preventDefault();turn(keys[e.key])}
    });
    for(const button of controls.querySelectorAll('[data-turn]'))on(button,'click',()=>{
      const step=Number(button.dataset.turn);
      turn(step?angle+step:0);
    });
    aim(90,90);
    scan(scanning);
    background();
    const observer=window.ResizeObserver?new ResizeObserver(invalidate):null;
    observer?.observe(box);
    on(window,'resize',invalidate);
    box.classList.add('active');
    canvas.hidden=controls.hidden=false;
    dispose=()=>{
      observer?.disconnect();inView?.disconnect();events.abort();cancelAnimationFrame(frame);
      laser.remove();tools.remove();lidar.remove();camera.remove();dispose=null;
    };
  }
  if(typeof document$!=='undefined')document$.subscribe(mount);
  else mount();
})();
