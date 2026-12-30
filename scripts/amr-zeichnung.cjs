// Erzeugt die vektorielle Ausgangsansicht aus demselben Modell wie das Canvas.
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
  return '<svg xmlns="http://www.w3.org/2000/svg" width="700" height="566" viewBox="0 0 700 566" stroke-linecap="round" stroke-linejoin="round" font-family="Menlo,monospace" font-weight="bold">\n'+
    '<title>AMR mit LiDAR, Schwenkkamera, Ultraschall, Kantensensor und zwei Antriebsrädern</title>\n'+
    '<defs>'+defs.join('')+'</defs>\n'+body.join('\n')+'\n</svg>\n';
}
if(require.main===module){
  const file=join(__dirname,'../docs/assets/amr-schema.svg');
  if(process.argv[2]==='--check'){
    const assert=require('node:assert/strict');
    assert.ok(readFileSync(file,'utf8')===svg(),'Die SVG-Datei muss neu erzeugt werden.');
    const point=([x,y])=>assert.ok(x>=0&&x<=700&&y>=0&&y<=566,'Punkt außerhalb der Ansicht: '+x+','+y);
    for(let i=0;i<360;i++){
      const labels=[];
      draw({
        shape:pts=>pts.forEach(point),
        oval(x,y,rx,ry){point([x-rx,y-ry]);point([x+rx,y+ry])},
        gradient(a,b){point(a);point(b)},
        glow(){},
        label(name,x,y){labels.push(name);point([x,y])}
      },i,true);
      assert.ok(labels.includes('LiDAR')&&labels.includes('ANTRIEB'));
      if(i===0)assert.ok(labels.includes('KAMERA'));
    }
    console.log('360 Drehwinkel und SVG-Ausgangsansicht OK');
  }else writeFileSync(file,svg());
}
module.exports=svg;
