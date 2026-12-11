window.CHARTS={};
(function(){
  var NS='http://www.w3.org/2000/svg';
  function el(tag,attrs,parent,text){var e=document.createElementNS(NS,tag);for(var k in attrs)e.setAttribute(k,attrs[k]);if(text!==undefined)e.textContent=text;if(parent)parent.appendChild(e);return e;}
  function svg(host,w,h){var s=el('svg',{viewBox:'0 0 '+w+' '+h,width:w,height:h,'class':'chart'});host.appendChild(s);return s;}
  // RQ2: mentor share by phase (report section 3.2 / Fig 7c)
  CHARTS.mentor=function(host){
    var d=[['P0',0.38,'7팀'],['P1',0.48],['P2',0.55],['P3',0.55],['P4',0.49],['P5',0.50]];
    var W=900,H=520,L=70,B=70,T=30,bw=96,gap=(W-L-20-bw*6)/5,s=svg(host,W,H),ch=H-B-T;
    [0,0.2,0.4,0.6].forEach(function(v){var y=T+ch*(1-v/0.6);el('line',{x1:L,x2:W-10,y1:y,y2:y,stroke:'#dcd8cf'},s);el('text',{x:L-14,y:y+6,'text-anchor':'end','font-size':18,fill:'#6f6c66'},s,v.toFixed(1));});
    d.forEach(function(r,i){var x=L+10+i*(bw+gap),h=ch*r[1]/0.6,y=T+ch-h;
      var peak=(r[0]==='P2'||r[0]==='P3');
      el('rect',{x:x,y:y,width:bw,height:h,rx:10,fill:peak?'#1d1d1f':'#a8a49a'},s);
      el('text',{x:x+bw/2,y:y-12,'text-anchor':'middle','font-size':28,'font-weight':700,fill:'#1d1d1f'},s,r[1].toFixed(2));
      el('text',{x:x+bw/2,y:H-B+34,'text-anchor':'middle','font-size':24,'font-weight':600,fill:'#1d1d1f'},s,r[0]);
      if(r[2])el('text',{x:x+bw/2,y:H-B+60,'text-anchor':'middle','font-size':17,fill:'#6f6c66'},s,'('+r[2]+')');
    });
  };
  // RQ1: teams with drift z > 2 under two baselines (report section 3.4 table)
  CHARTS.drift=function(host){
    var d=[['P0→P1',7,0,6],['P1→P2',11,3,8],['P2→P3',11,3,8],['P3→P4',11,8,11],['P4→P5',9,1,5]];
    var W=900,H=520,L=60,B=64,T=40,s=svg(host,W,H),ch=H-B-T,gw=(W-L-10)/5,bw=58;
    [0,4,8,12].forEach(function(v){var y=T+ch*(1-v/12);el('line',{x1:L,x2:W-10,y1:y,y2:y,stroke:'#dcd8cf'},s);el('text',{x:L-12,y:y+6,'text-anchor':'end','font-size':17,fill:'#6f6c66'},s,v);});
    d.forEach(function(r,i){var cx=L+gw*i+gw/2;
      var hc=ch*r[1]/12;el('rect',{x:cx-bw-12,y:T+ch-hc,width:2*bw+24,height:hc,rx:10,fill:'#e6e3dc'},s);
      el('text',{x:cx,y:T+ch-hc-8,'text-anchor':'middle','font-size':16,fill:'#6f6c66'},s,'셀 '+r[1]);
      [[r[2],'#1d1d1f',-bw-4],[r[3],'#a8a49a',4]].forEach(function(b){var h=ch*b[0]/12;
        el('rect',{x:cx+b[2],y:T+ch-h,width:bw,height:Math.max(h,0.001),rx:7,fill:b[1]},s);
        el('text',{x:cx+b[2]+bw/2,y:T+ch-h-(h<30?8:-28),'text-anchor':'middle','font-size':22,'font-weight':700,fill:(h<30||b[1]!=='#1d1d1f')?'#1d1d1f':'#f0eee9'},s,b[0]);});
      el('text',{x:cx,y:H-B+34,'text-anchor':'middle','font-size':22,'font-weight':r[0]==='P3→P4'?700:500,fill:'#1d1d1f'},s,r[0]);
    });
  };
})();
