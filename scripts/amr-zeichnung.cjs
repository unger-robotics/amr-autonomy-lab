// Eine Vektorgrafik für GitHub, das Titelblatt und die Ansicht ohne JavaScript.
const {writeFileSync,readFileSync}=require('node:fs');
const {join}=require('node:path');
const draw=require('../docs/assets/amr.js');
function svg(angle=0,small=false){
  const round=x=>Math.round(x*10)/10;
  const defs=[],body=[];
  function color(tag,attrs,children){
    const id='paint'+defs.length;
    defs.push('<'+tag+' id="'+id+'" gradientUnits="userSpaceOnUse" '+attrs+'>'+children+'</'+tag+'>');
    return 'url(#'+id+')';
  }
  function paint(fill,stroke,w){
    return ' fill="'+(fill||'none')+'"'+(stroke?' stroke="'+stroke+'" stroke-width="'+w+'"':'')+'/>';
  }
  draw({
    shape(pts,fill,stroke,w){
      const p=pts.map(([x,y])=>round(x)+' '+round(y)).join(' ');
      body.push('<path d="M'+p+(fill?'Z':'')+'"'+paint(fill,stroke,w));
    },
    oval(x,y,rx,ry,fill,stroke,w) {
      body.push('<ellipse cx="'+round(x)+'" cy="'+round(y)+'" rx="'+round(rx)+'" ry="'+round(ry)+'"'+paint(fill,stroke,w));
    },
    gradient([x,y],[u,v],colors){
      return color('linearGradient','x1="'+round(x)+'" y1="'+round(y)+'" x2="'+round(u)+'" y2="'+round(v)+'"',
        colors.map((v,i)=>'<stop offset="'+round(100*i/(colors.length-1))+'%" stop-color="'+v+'"/>').join(''));
    },
    glow(x,y,r,col,opacity=.56) {
      return color('radialGradient','cx="'+round(x)+'" cy="'+round(y)+'" r="'+round(r)+'"',
        '<stop stop-color="'+col+'" stop-opacity="'+opacity+'"/><stop offset="1" stop-color="'+col+'" stop-opacity="0"/>');
    },
    label(text,x,y,left,size){
      body.push('<text x="'+x+'" y="'+y+'" font-size="'+size+'" text-anchor="'+(left?'start':'end')+'" fill="#b3eef8" stroke="#0b1926" stroke-width="4" paint-order="stroke">'+text+'</text>');
    }
  },angle,small);
  // Der Hintergrund gehört zur Grafik, damit die Konturen auch auf Papier
  // und im hellen GitHub-Design denselben Kontrast wie im Messlabor haben.
  defs.push('<linearGradient id="grund" x2="0" y2="1"><stop stop-color="#0b1825"/><stop offset="1" stop-color="#08131f"/></linearGradient>',
    '<pattern id="raster" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="14" cy="12" r="1" fill="#233e50"/></pattern>');
  return '<svg xmlns="http://www.w3.org/2000/svg" width="700" height="566" viewBox="-12 -8 724 585.4" stroke-linecap="round" stroke-linejoin="round" font-family="Menlo,monospace" font-weight="bold">\n'+
    '<title>AMR mit LiDAR, Schwenkkamera, Ultraschall, Kantensensor und zwei Antriebsrädern</title>\n'+
    '<defs>'+defs.join('')+'</defs>\n'+
    '<rect x="-12" y="-8" width="724" height="585.4" rx="12" fill="url(#grund)"/>\n'+
    '<rect x="-12" y="-8" width="724" height="585.4" rx="12" fill="url(#raster)"/>\n'+
    body.join('\n')+'\n</svg>\n';
}
if(require.main===module){
  const file=join(__dirname,'../docs/assets/amr-schema.svg');
  if(process.argv[2]==='--check'){
    const assert=require('node:assert/strict');
    assert.ok(readFileSync(file,'utf8')===svg(),'Die SVG-Datei muss neu erzeugt werden.');
    const config=readFileSync(join(__dirname,'../amr/mcu_firmware/sensor_node/include/config_sensors.h'),'utf8');
    const firmware=name=>{
      const m=config.match(new RegExp('\\b'+name+'\\s*=\\s*([\\d.]+)f?\\s*;'));
      assert.ok(m,'Firmwarewert fehlt: '+name);
      return Number(m[1]);
    };
    const limits=axis=>['min','max'].map(key=>firmware(axis+'_limit_'+key+'_deg'));
    assert.deepEqual(draw.servo,{
      pan:limits('pan'),tilt:limits('tilt'),period:firmware('servo_period_ms'),
      step:firmware('ramp_deg_per_step'),accel:firmware('ramp_accel_deg')
    },'Zeichnung und Sensor-Firmware weichen ab.');
    const motor=draw.drive();
    for(const [pan,tilt] of [[-1,-1],[181,181],[90,90],[120,85],[60,120]]){
      motor.set('pan',pan);motor.set('tilt',tilt);
      assert.equal(motor.pan.goal,Math.max(60,Math.min(pan,120)));
      assert.equal(motor.tilt.goal,Math.max(85,Math.min(tilt,120)));
      for(let ticks=0;motor.busy();ticks++){
        assert.ok(ticks<100,'Ziel nicht erreicht');
        const [p,t]=[motor.pan.pos,motor.tilt.pos];
        const old=[motor.pan.vel,motor.tilt.vel];
        motor.tick();
        assert.ok(p===motor.pan.pos||t===motor.tilt.pos,'Beide Achsen bewegen sich');
        if(p!==motor.pan.goal)assert.equal(t,motor.tilt.pos);
        for(const [i,axis] of ['pan','tilt'].entries()){
          const {pos,vel}=motor[axis];
          const [lo,hi]=draw.servo[axis];
          assert.ok(pos>=lo&&pos<=hi&&Math.abs(vel)<=draw.servo.step);
          assert.ok(Math.abs(vel-old[i])<=draw.servo.accel+1e-8);
        }
      }
    }
    console.log('Firmware, Endanschläge, Einzelachsen und Rampe OK');
    const point=([x,y])=>assert.ok(x>=0&&x<=700&&y>=0&&y<=566,'Punkt außerhalb der Ansicht: '+x+','+y);
    for(const [pan,tilt] of [[90,90],[60,85],[120,85],[60,120],[120,120]])for(let i=0;i<360;i++){
      const labels=[];
      const scene=draw({
        shape:pts=>pts.forEach(point),
        oval(x,y,rx,ry){point([x-rx,y-ry]);point([x+rx,y+ry])},
        gradient(a,b){point(a);point(b)},
        glow(){},
        label(name,x,y){labels.push(name);point([x,y])}
      },i,true,{pan,tilt,scan:null});
      scene.rotor(i*7,true);
      const [x,y,z]=scene.lensTip;
      assert.ok(Math.abs(Math.hypot(x-141,y-8,z-120)-117)<1e-6);
      assert.equal(Math.sign(8-y),Math.sign(pan-90));
      assert.equal(Math.sign(z-120),Math.sign(tilt-90));
      assert.ok(labels.includes('LiDAR')&&labels.includes('ANTRIEB'));
      if(i===0)assert.ok(labels.includes('KAMERA'));
    }
    console.log('360 Drehwinkel, LiDAR, fünf Kamerastellungen und SVG-Ausgangsansicht OK');
  }else writeFileSync(file,svg());
}
module.exports=svg;
