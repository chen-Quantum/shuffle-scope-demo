(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const base = [...'ABCDE'];
  const start = [250,184];
  const anchors = {A:[250,28],B:[427,132],C:[356,318],D:[144,318],E:[73,132]};
  const peach = '#ffc19a', mint = '#99eed4', ink = '#0a292c';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const initial = [...'ACEDB'];
  let order = initial.slice(), selected = null, animation;

  function svg(parent, tag, attrs) {
    const node = document.createElementNS('http://www.w3.org/2000/svg',tag);
    for (const [key,value] of Object.entries(attrs)) node.setAttribute(key,value);
    parent.append(node);
    return node;
  }

  const buttons = base.map((letter,i) => {
    const [x,y] = anchors[letter];
    svg(byId('targets'),'circle',{cx:x,cy:y,r:21,fill:ink,stroke:'#6d928f','stroke-width':1.4});
    svg(byId('targets'),'text',{x,y:y+7,fill:'#faf8ef','font-size':21,'font-family':'monospace','text-anchor':'middle'}).textContent=letter;
    const button=document.createElement('button');
    button.type='button';
    button.addEventListener('click',()=>{
      if(selected===null) {
        selected=i;
        labels();
        byId('status').textContent=order[i]+' selected. Pick a second target.';
      } else {
        [order[i],order[selected]]=[order[selected],order[i]];
        draw(true);
      }
    });
    byId('order').append(button);
    return button;
  });

  function labels(){
    buttons.forEach((b,i)=>{
      b.textContent=order[i];
      b.setAttribute('aria-label','Position '+(i+1)+', target '+order[i]);
      b.setAttribute('aria-pressed',i===selected);
    });
    byId('prompt').textContent=selected===null?'Pick two letters to swap':'Swap '+order[selected]+' with another letter';
    byId('current').textContent=order.join('');
  }

  function route(letters,pull) {
    const points=[start];
    for(const letter of letters) {
      const target=anchors[letter];
      points.push(points.at(-1).map((v,i)=>v+(target[i]-v)*pull));
    }
    return points;
  }

  function paint(points,progress,color,dashed) {
    const group=byId('routes');
    const step=Math.min(4,Math.floor(progress));
    const tip=points[step].map((v,i)=>v+(points[step+1][i]-v)*(progress-step));
    const trail=[...points.slice(0,step+1),tip];
    svg(group,'polyline',{
      points:trail.map(p=>p.join(',')).join(' '),fill:'none',stroke:color,
      'stroke-width':dashed?3.3:3,'stroke-linejoin':'round','stroke-linecap':'round',
      'stroke-dasharray':dashed?'5 7':'none'
    });
    for(const [x,y] of trail.slice(1,-1)) {
      svg(group,'circle',{cx:x,cy:y,r:4,fill:ink,stroke:color,'stroke-width':2});
    }
    const [cx,cy]=tip;
    svg(group,'circle',{cx,cy,r:dashed?16:12,fill:color,opacity:.14});
    svg(group,'circle',{cx,cy,r:dashed?10:6,fill:color,stroke:ink,'stroke-width':2});
  }

  function draw(animate) {
    cancelAnimationFrame(animation);
    selected=null;
    labels();
    const pull=Number(byId('pull').value)/100;
    byId('amount').value=byId('pull').value+'%';
    const fixed=route(base,pull), custom=route(order,pull);
    const distance=Math.hypot(...fixed[5].map((v,i)=>v-custom[5][i]));
    const units=distance>0 && distance<.1?'<0.1':distance.toFixed(1);
    byId('gap').textContent='Finish gap · '+units+' toy units';
    byId('fill').style.width=Math.min(100,100*distance/354)+'%';
    byId('status').textContent='Your order is '+order.join(', ')+'. '+byId('gap').textContent;
    const begin=performance.now();
    function frame(t){
      const progress=animate&&!reduced.matches?Math.min(5,Math.max(0,(t-begin)/270)):5;
      byId('routes').replaceChildren();
      paint(fixed,progress,peach,true);
      paint(custom,progress,mint,false);
      svg(byId('routes'),'circle',{cx:start[0],cy:start[1],r:5,fill:'#faf8ef',stroke:ink,'stroke-width':1.5});
      if(progress<5) animation=requestAnimationFrame(frame);
    }
    frame(begin);
  }

  byId('pull').addEventListener('input',()=>draw(false));
  byId('shuffle').onclick=()=>{
    const previous=order.join('');
    do {
      for(let i=order.length-1;i>0;i--){
        const j=Math.floor(Math.random()*(i+1));
        [order[i],order[j]]=[order[j],order[i]];
      }
    } while(previous===order.join(''));
    draw(true);
  };
  byId('reset').onclick=()=>{
    order=initial.slice();
    byId('pull').value=45;
    draw(true);
  };
  byId('replay').onclick=()=>draw(true);
  draw(true);
})();
