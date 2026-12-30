// Die Bedienung aus dem Messlabor verwendet die Servos und Grenzen aus amr.js.
// Bei MkDocs-Seitenwechseln erst nach dem Modell initialisieren.
(function(){
  'use strict';
  let disconnect;
  function kameraBedienen(){
    disconnect?.();
    disconnect=null;
    const amr=document.getElementById('amr');
    const panel=amr?.querySelector('.amr-tools');
    const template=amr?.querySelector('#amr-bedienfeld');
    if(!panel||!template)return;
    const [pan,tilt]=panel.querySelectorAll('[role="group"]');
    const center=panel.querySelector('.amr-center');
    if(!pan||!tilt||!center)return;
    const [left,right]=pan.querySelectorAll('button');
    const [down,up]=tilt.querySelectorAll('button');
    const values=[pan.querySelector('output'),tilt.querySelector('output')];
    if(!left||!right||!up||!down||values.some(v=>!v))return;

    // Bei erneutem Initialisieren desselben Modells ist die Gruppe noch da.
    const group=amr.querySelector('.amr-steuerung')||document.createElement('div');
    group.className='amr-steuerung';
    if(!group.isConnected)panel.before(group);
    group.append(panel);
    amr.classList.add('mit-kamera');
    const ui=template.content.cloneNode(true);
    const pad=ui.querySelector('.kamera-kreuz');
    const help=ui.querySelector('.kamera-hilfe');
    const tips=ui.querySelector('#kamera-tipps');
    const status=ui.querySelector('.kamera-status');
    const fine=ui.querySelector('input[value="1"]');
    const buttons={ArrowUp:up,ArrowLeft:left,Home:center,ArrowRight:right,ArrowDown:down};
    const names={ArrowUp:'Oben',ArrowLeft:'Links',Home:'Zentrieren',ArrowRight:'Rechts',ArrowDown:'Unten'};
    for(const [key,button] of Object.entries(buttons)){
      button.dataset.key=key;
      button.setAttribute('aria-keyshortcuts',key);
      if(button===center)button.replaceChildren();
      button.append(names[key]);
      pad.append(button);
    }
    // Ohne fertiges Stylesheet bleiben auch die Richtungssymbole lesbar.
    for(const svg of [...pad.querySelectorAll('svg'), ...amr.querySelectorAll('.amr-scan svg')]){
      for(const [attr,value] of Object.entries({width:'20',height:'20',fill:'none',stroke:'currentColor','stroke-width':'2'}))
        svg.setAttribute(attr,value);
    }
    const lines=ui.querySelectorAll('.kamera-wert');
    values.forEach((v,i)=>{
      v.setAttribute('aria-live','off');
      lines[i].append(v);
    });
    panel.replaceChildren(ui);
    panel.classList.add('kamera');
    help.addEventListener('click',()=>{
      tips.hidden=!tips.hidden;
      help.setAttribute('aria-expanded',String(!tips.hidden));
    });
    panel.addEventListener('keydown',e=>{
      if(e.key==='Escape'&&!tips.hidden){
        help.click();
        help.focus();
      }
    });

    // Den Zielwinkel und erreichte Grenzen gemeinsam ansagen, auch nach Ziehen.
    const limited=b=>b.getAttribute('aria-disabled')==='true';
    let timer;
    function announce(){
      clearTimeout(timer);
      timer=setTimeout(()=>{
        const pos=values.map(el=>parseInt(el.value,10));
        const limits=[left,right,up,down].filter(limited).map(b=>names[b.dataset.key].toLowerCase());
        status.textContent=(pos.every(n=>n===90)?'Kamera zentriert. ':'')+
          'Schwenken '+pos[0]+' Grad. Neigung '+pos[1]+' Grad.'+
          (limits.length?' Grenze '+limits.join(' und ')+' erreicht.':'');
      },180);
    }
    const observer=new MutationObserver(announce);
    for(const value of values)observer.observe(value,{childList:true,characterData:true,subtree:true});

    // Klick, Touch, Eingabetaste und die lokalen Pfeiltasten nutzen dieselbe
    // Bewegung. Das Modell verarbeitet Umschalt als Feinschritt von einem Grad.
    function press(button,small){
      button.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,shiftKey:small}));
    }
    pad.addEventListener('click',event=>{
      const button=event.target.closest('button');
      if(!button||button===center)return;
      if(limited(button)){
        event.stopPropagation();
        announce();
      }else if(fine.checked&&!event.shiftKey){
        event.stopPropagation();
        press(button,true);
      }
    },true);
    pad.addEventListener('keydown',event=>{
      if(event.altKey||event.ctrlKey||event.metaKey||!Object.hasOwn(buttons,event.key))return;
      event.preventDefault();
      press(buttons[event.key],event.shiftKey||fine.checked);
    });
    disconnect=()=>{
      observer.disconnect();
      clearTimeout(timer);
    };
  }
  if(typeof document$!=='undefined')document$.subscribe(kameraBedienen);
  else kameraBedienen();
})();
