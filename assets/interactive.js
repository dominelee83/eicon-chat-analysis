/* Interactive views for the e-ICON deck. Plain JS + SVG, data from window.EICON_DATA (assets/data/data.js). */
(function(){
  var D=window.EICON_DATA; if(!D) return;
  var NS='http://www.w3.org/2000/svg';
  var FIN='#1d1d1f', OTH='#8a867e', ACC='#1d1d1f', MUTE='#6f6c66', LINE='#dcd8cf', INK='#1d1d1f', PAPER='#f8f7f4', STONE='#a8a49a', SOFT='#d6d2c9';
  var H=D.teams.order.filter(function(t){return t!=='M5'});
  var isFin=function(t){return D.teams.finalist[t]===1};
  var PRINT=new URLSearchParams(location.search).get('print')==='1';
  function el(tag,attrs,parent,text){var e=document.createElementNS(NS,tag);for(var k in attrs)e.setAttribute(k,attrs[k]);if(text!==undefined)e.textContent=text;if(parent)parent.appendChild(e);return e;}
  function h(tag,cls,parent,html){var e=document.createElement(tag);if(cls)e.className=cls;if(html!==undefined)e.innerHTML=html;if(parent)parent.appendChild(e);return e;}
  function svg(host,w,hh){var s=el('svg',{viewBox:'0 0 '+w+' '+hh,width:w,height:hh,'class':'chart'});host.appendChild(s);return s;}
  function f2(x,n){return x===null||x===undefined?'—':(+x).toFixed(n===undefined?2:n);}
  function fp(p){return p===null||p===undefined?'—':'.'+Math.round(p*1000).toString().padStart(3,'0');}
  function mean(a){a=a.filter(function(x){return x!==null&&x!==undefined});return a.length?Math.round(a.reduce(function(s,x){return s+x},0)/a.length*1000)/1000:null;}
  // tooltip
  var tip=h('div','tip',document.body);
  function showTip(e,html){if(PRINT)return;tip.innerHTML=html;tip.style.display='block';moveTip(e);}
  function moveTip(e){var x=e.clientX+16,y=e.clientY+16,r=tip.getBoundingClientRect();if(x+r.width>innerWidth-8)x=e.clientX-r.width-16;if(y+r.height>innerHeight-8)y=e.clientY-r.height-16;tip.style.left=x+'px';tip.style.top=y+'px';}
  function hideTip(){tip.style.display='none';}
  function hover(node,fn){node.addEventListener('mouseenter',function(e){showTip(e,fn())});node.addEventListener('mousemove',moveTip);node.addEventListener('mouseleave',hideTip);}
  window.EICON_hideTip=hideTip;
  // segmented control
  function seg(parent,opts,val,onChange,label){
    var wrap=h('div','seg',parent);wrap.setAttribute('role','group');if(label)wrap.setAttribute('aria-label',label);
    var btns=opts.map(function(o){var b=h('button','',wrap,o[1]);b.type='button';b.dataset.v=o[0];
      b.addEventListener('mousedown',function(e){e.preventDefault()});
      b.addEventListener('click',function(){set(o[0]);onChange(o[0]);});return b;});
    function set(v){btns.forEach(function(b){var on=b.dataset.v===String(v);b.classList.toggle('on',on);b.setAttribute('aria-pressed',on)});}
    set(val);wrap.set=set;return wrap;
  }
  function teamChips(parent,onToggle){
    var wrap=h('div','chips',parent),sel={};
    D.teams.order.forEach(function(t){var b=h('button','chip'+(t!=='M5'&&isFin(t)?' f':''),wrap,t);b.type='button';
      b.addEventListener('mousedown',function(e){e.preventDefault()});
      b.addEventListener('click',function(){sel[t]=!sel[t];b.classList.toggle('on',sel[t]);onToggle(sel);});});
    return wrap;
  }
  var R={};

  /* ---------- Slide 6: timeline overlay on Fig 1 ---------- */
  R.timeline=function(host){
    var W=1690,Hh=585,x0=246.5,pd=27.66; // calibrated on the red 7/7, 8/4, 8/8 lines of fig01
    var ph=[['P0','~7/6','자기소개 · 7/1부터 기록',83,x0],['P1','7/7–13','온라인 시작',x0,x0+7*pd],['P2','7/14–20','아이디어',x0+7*pd,x0+14*pd],
            ['P3','7/21–8/3','개발',x0+14*pd,1020.5],['P4','8/4–7','오프라인 캠프',1020.5,1131.5],['P5','8/8~','시상',1131.5,1352]];
    var ms=D.rq2.mentor_share, dr=D.drift.summary;
    var tl=host.querySelector('.timeline'), box=host.querySelector('.figbox'), ov=box.querySelector('.ov');
    var chips=[].slice.call(tl.children);
    function on(i){ov.style.display='block';ov.style.left=(ph[i][3]/W*100)+'%';ov.style.width=((ph[i][4]-ph[i][3])/W*100)+'%';ov.style.top=(50/Hh*100)+'%';ov.style.height=(455/Hh*100)+'%';chips.forEach(function(c,j){c.classList.toggle('on',j===i)});}
    function off(){ov.style.display='none';chips.forEach(function(c){c.classList.remove('on')});}
    chips.forEach(function(c,i){c.tabIndex=0;
      var m=mean(H.map(function(t){return ms[t][i]}));
      var nx=i<5?dr[i]:null;
      hover(c,function(){return '<b>'+ph[i][0]+' · '+ph[i][1]+'</b><br>'+ph[i][2]+'<br>고등부 평균 멘토 비중 '+f2(m)+(nx?'<br>다음 단계로의 평균 drift '+f2(nx.mean_drift)+' · z(a) '+f2(nx.mean_z_team):'');});
      c.addEventListener('mouseenter',function(){on(i)});c.addEventListener('mouseleave',off);
      c.addEventListener('focus',function(){on(i)});c.addEventListener('blur',off);});
  };

  /* ---------- Slide 8: pipeline steps ---------- */
  R.pipeline=function(host){
    var steps=[].slice.call(host.querySelectorAll('.step'));
    function open(i){steps.forEach(function(s,j){s.classList.toggle('open',j===i)});}
    steps.forEach(function(s,i){s.tabIndex=0;s.setAttribute('role','button');
      s.addEventListener('click',function(){open(s.classList.contains('open')?-1:i)});
      s.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();open(s.classList.contains('open')?-1:i);}});});
    if(PRINT) steps.forEach(function(s){s.classList.add('open')});
  };

  /* ---------- Slide 10: drift grid ---------- */
  R.drift=function(host){
    var mode='z_team',thr=2;
    var ctl=h('div','ctl',host);
    seg(ctl,[['z_team','(a) 팀 전체 섞기 z'],['z_pair','(b) 인접 두 단계 풀링 z'],['raw','원값 drift']],mode,function(v){mode=v;draw()},'기준선 선택');
    var sl=h('label','slider',ctl,'<span>z 기준</span><input type="range" min="0" max="6" step="0.5" value="2" aria-label="z 기준값"><b>2.0</b>');
    var inp=sl.querySelector('input'),lab=sl.querySelector('b');
    inp.addEventListener('input',function(){thr=+inp.value;lab.textContent=thr.toFixed(1);draw();});
    var area=h('div','ixrow',host), gw=h('div','',area), side=h('div','ixside',area);
    var T=D.drift.transitions, teams=D.teams.order, cw=150, ch=40, L=86, Tp=34, W=L+cw*5+10, Hh=Tp+ch*teams.length+ch+18;
    var s=svg(gw,W,Hh);
    T.forEach(function(t,j){el('text',{x:L+cw*j+cw/2,y:22,'text-anchor':'middle','font-size':18,'font-weight':t==='P3→P4'?700:500,fill:INK},s,t)});
    teams.forEach(function(t,i){el('text',{x:L-14,y:Tp+ch*i+ch/2+6,'text-anchor':'end','font-size':17,'font-weight':600,fill:t!=='M5'&&isFin(t)?FIN:INK},s,t+(t!=='M5'&&isFin(t)?' *':''))});
    var rects=[],texts=[],cnts=[];
    D.drift.cells.forEach(function(c){var i=teams.indexOf(c.team),j=T.indexOf(c.tr);
      var r=el('rect',{x:L+cw*j+2,y:Tp+ch*i+2,width:cw-4,height:ch-4,rx:6},s), tx=el('text',{x:L+cw*j+cw/2,y:Tp+ch*i+ch/2+6,'text-anchor':'middle','font-size':16},s);
      rects.push([r,c]);texts.push([tx,c]);
      hover(r,function(){return '<b>'+c.team+(c.team!=='M5'&&isFin(c.team)?' (결선)':'')+' · '+c.tr+'</b><br>원값 drift '+f2(c.raw,3)+'<br>z (a) 팀 전체 섞기 '+f2(c.z_team)+'<br>z (b) 인접 두 단계 풀링 '+f2(c.z_pair)+(c.n_a!==null?'<br>발화 단위 '+c.n_a+' → '+c.n_b:'<br>기준선 z 없음 (5단위 미만)');});});
    T.forEach(function(t,j){cnts.push(el('text',{x:L+cw*j+cw/2,y:Tp+ch*teams.length+28,'text-anchor':'middle','font-size':17,'font-weight':600,fill:ACC},s,''))});
    el('text',{x:L-14,y:Tp+ch*teams.length+28,'text-anchor':'end','font-size':15,fill:MUTE},s,'초과 팀');
    var big=h('div','big acc',side,''), bl=h('div','bigl',side,''), note=h('p','small',side,'');
    function col(v){ if(mode==='raw'){var a=Math.max(0,Math.min(1,(v-0.4)/0.95));return 'rgba(29,29,31,'+(0.08+0.8*a).toFixed(2)+')';}
      var a2=Math.max(0,Math.min(1,v/7));return v<0?PAPER:'rgba(29,29,31,'+(0.08+0.82*a2).toFixed(2)+')';}
    function draw(){
      sl.classList.toggle('dis',mode==='raw');inp.disabled=mode==='raw';
      var n=0,k=0,per=[0,0,0,0,0];
      rects.forEach(function(p,idx){var c=p[1],v=c[mode],tx=texts[idx][0],r=p[0];
        if(v===null){r.setAttribute('fill','none');r.setAttribute('stroke',LINE);r.setAttribute('stroke-width',1);tx.textContent='—';tx.setAttribute('fill',STONE);return;}
        var over=mode!=='raw'&&v>thr; if(mode!=='raw'){n++;if(over){k++;per[T.indexOf(c.tr)]++;}}
        r.setAttribute('fill',col(v));r.setAttribute('stroke',over?INK:(v<0?LINE:'none'));r.setAttribute('stroke-width',over?2.2:(v<0?1:0));
        tx.textContent=f2(v,mode==='raw'?2:1);var dark=mode==='raw'?v>0.96:v>4;tx.setAttribute('fill',dark?'#fff':INK);tx.setAttribute('font-weight',over?700:400);});
      cnts.forEach(function(t,j){t.textContent=mode==='raw'?'':per[j]});
      if(mode==='raw'){big.textContent='0.90';bl.innerHTML='평균 원값 drift가 가장 큰 전이: P1→P2와 P3→P4 (각 0.90)';note.textContent='원값은 발화 수·개인차가 섞여 기준선 없이 해석하기 어렵다. 3단위 이상 셀.';}
      else{big.textContent=Math.round(k/n*100)+'%';bl.innerHTML='z &gt; '+thr.toFixed(1)+'인 셀: <b>'+k+' / '+n+'</b>';
        note.innerHTML=(mode==='z_team'?'(a)는 "그 전이가 팀 안의 무작위 묶음 차이보다 큰가"를 묻는 엄격한 기준.':'(b)는 "두 단계가 조금이라도 다른가"를 묻는 느슨한 기준.')+' 굵은 테두리 = 기준 초과. 양쪽 단계 모두 5단위 이상인 49셀.';}
    }
    draw();
  };

  /* ---------- Slides 12-13: phase lines ---------- */
  function phaseLines(host,key,cfg){
    var mode='groups',sel={};
    var ctl=h('div','ctl',host);
    seg(ctl,[['all',cfg.allLabel],['groups','결선 대 비결선'],['none','팀만']],mode,function(v){mode=v;draw()},'평균 선택');
    var area=h('div','ixrow',host), cw=h('div','',area), side=h('div','ixside',area);
    h('p','small',side,'팀을 눌러 개별 선을 겹쳐 보세요.');
    teamChips(side,function(s){sel=s;draw()});
    var info=h('div','',side);
    var W=900,Hh=500,L=70,Rr=30,Tp=24,B=50,s=svg(cw,W,Hh),P=D.rq2.phases,tab=D.rq2[key];
    var x=function(i){return L+i*(W-L-Rr)/5},y=function(v){return Tp+(Hh-Tp-B)*(1-(v-cfg.min)/(cfg.max-cfg.min))};
    for(var g=cfg.min;g<=cfg.max+1e-9;g+=cfg.step){var yy=y(g);el('line',{x1:L,x2:W-Rr,y1:yy,y2:yy,stroke:LINE},s);el('text',{x:L-12,y:yy+6,'text-anchor':'end','font-size':16,fill:MUTE},s,g.toFixed(1));}
    P.forEach(function(p,i){el('text',{x:x(i),y:Hh-B+32,'text-anchor':'middle','font-size':20,'font-weight':600,fill:INK},s,p)});
    var layer=el('g',{},s);
    function series(teams){return P.map(function(_,i){return mean(teams.map(function(t){return tab[t][i]}))})}
    function path(vals,color,width,dash,label,isTeam,dirs){
      var d='',pts=[];vals.forEach(function(v,i){if(v===null)return;d+=(d&&vals[i-1]!==null&&vals[i-1]!==undefined?'L':'M')+x(i)+','+y(v);pts.push([i,v]);});
      el('path',{d:d,fill:'none',stroke:color,'stroke-width':width,'stroke-dasharray':dash||'','stroke-linejoin':'round',opacity:isTeam?0.9:1},layer);
      pts.forEach(function(p){var c=el('circle',{cx:x(p[0]),cy:y(p[1]),r:isTeam?5:7,fill:color,stroke:'#f0eee9','stroke-width':2},layer);
        if(!isTeam){var below=dirs?dirs[p[0]]>0:!!dash;el('text',{x:x(p[0])+(p[0]===0?10:0),y:y(p[1])+(below?28:-14),'text-anchor':p[0]===0?'start':'middle','paint-order':'stroke',stroke:'#f0eee9','stroke-width':4,'font-size':17,'font-weight':700,fill:color},layer,p[1].toFixed(2));}
        var hit=el('circle',{cx:x(p[0]),cy:y(p[1]),r:13,fill:'transparent'},layer);
        hover(hit,function(){return '<b>'+label+' · '+P[p[0]]+'</b><br>'+cfg.name+' '+p[1].toFixed(3)});});
    }
    function draw(){
      while(layer.firstChild)layer.removeChild(layer.firstChild);
      Object.keys(sel).forEach(function(t){if(sel[t])path(tab[t],t==='M5'?STONE:(isFin(t)?'#55524c':STONE),2,t==='M5'?'2 5':'',t,true);});
      if(mode==='all')path(series(cfg.allTeams),INK,4,'',cfg.allLabel);
      if(mode==='groups'){var sf=series(H.filter(isFin)),so=series(H.filter(function(t){return !isFin(t)})),df=sf.map(function(v,i){return v!==null&&so[i]!==null&&v<so[i]?1:-1});
        path(so,OTH,4,'7 6','비결선 6팀',false,df.map(function(d){return -d}));path(sf,FIN,4,'','결선 4팀',false,df);}
      info.innerHTML=mode==='groups'?'<p><b class="fin">결선 4팀</b> 실선 · <b class="oth">비결선 6팀</b> 점선</p>':mode==='all'?'<p><b>'+cfg.allLabel+'</b></p>':'';
    }
    draw();
  }
  R.mentor=function(host){phaseLines(host,'mentor_share',{name:'멘토 비중',min:0,max:1,step:0.2,allLabel:'고등부 평균',allTeams:H});};
  R.distance=function(host){phaseLines(host,'sm_distance',{name:'학생–멘토 거리',min:0.4,max:1.4,step:0.2,allLabel:'전체 평균 (11팀)',allTeams:D.teams.order});};

  /* ---------- strip plot (slides 15-16) ---------- */
  var MEAS={student_units_per_student:['학생 1인당 발화 단위',1],student_gini_raw:['학생 원 Gini',3],gini_excess:['소표본 보정 학생 Gini',3],mentor_share:['멘토 비중',3],
            drift_z:['drift z (팀 전체 섞기)',2],conv_z:['수렴 z',2],reciprocity:['상호성 (결과 공지 전)',3]};
  function strip(host,W,Hh,opt){
    var s=svg(host,W,Hh),L=74,Tp=28,B=46,cx={0:L+(W-L)*0.3,1:L+(W-L)*0.72};
    var axis=el('g',{},s),meanL=el('g',{},s),layer=el('g',{},s);
    el('text',{x:cx[0],y:Hh-12,'text-anchor':'middle','font-size':19,'font-weight':600,fill:OTH},s,'비결선 6팀');
    el('text',{x:cx[1],y:Hh-12,'text-anchor':'middle','font-size':19,'font-weight':600,fill:FIN},s,'결선 4팀');
    var dots={};
    H.forEach(function(t){var g=el('g',{},layer);var c=el('circle',isFin(t)?{r:11,fill:FIN,stroke:'#f0eee9','stroke-width':2}:{r:10,fill:PAPER,stroke:OTH,'stroke-width':2.5},g);var tx=el('text',{'font-size':15,fill:INK,'paint-order':'stroke',stroke:'#f0eee9','stroke-width':4},g,t);dots[t]=[g,c,tx];});
    var mF=el('line',{stroke:FIN,'stroke-width':2.5,'stroke-dasharray':'6 5',opacity:0.8},meanL),mO=el('line',{stroke:OTH,'stroke-width':2.5,'stroke-dasharray':'6 5',opacity:0.8},meanL);
    var mFt=el('text',{'font-size':15,'font-weight':700,fill:FIN},meanL),mOt=el('text',{'font-size':15,'font-weight':700,fill:OTH},meanL);
    var cur=null;
    H.forEach(function(t){hover(dots[t][0],function(){var m=MEAS[cur];return '<b>'+t+(isFin(t)?' (결선)':'')+'</b><br>'+m[0]+' '+f2(D.rq3.measures[cur].values[t],m[1]);});});
    function update(key,range){
      cur=key;var m=D.rq3.measures[key],vals=H.map(function(t){return m.values[t]}).filter(function(v){return v!==null});
      var lo=range?range[0]:Math.min.apply(null,vals),hi=range?range[1]:Math.max.apply(null,vals),pad=(hi-lo)*0.12||1;lo-=pad;hi+=pad;
      var y=function(v){return Tp+(Hh-Tp-B-10)*(1-(v-lo)/(hi-lo))};
      while(axis.firstChild)axis.removeChild(axis.firstChild);
      for(var k=0;k<=4;k++){var v=lo+(hi-lo)*k/4,yy=y(v);el('line',{x1:L,x2:W-10,y1:yy,y2:yy,stroke:LINE},axis);el('text',{x:L-10,y:yy+5,'text-anchor':'end','font-size':15,fill:MUTE},axis,v.toFixed(Math.abs(hi-lo)>10?0:2));}
      var occ={0:[],1:[]};
      H.slice().sort(function(a,b){return (m.values[a]||0)-(m.values[b]||0)}).forEach(function(t){var v=m.values[t],d=dots[t],grp=isFin(t)?1:0;
        if(v===null){d[0].setAttribute('opacity',0);return;} d[0].setAttribute('opacity',1);
        var yy=y(v),off=0;occ[grp].forEach(function(o){if(Math.abs(o[0]-yy)<24&&o[1]===off)off+=1;});occ[grp].push([yy,off]);
        var xx=cx[grp]-30+off*62; d[1].setAttribute('cx',xx);d[1].setAttribute('cy',yy);d[2].setAttribute('x',xx+16);d[2].setAttribute('y',yy+5);});
      [[mF,mFt,m.fin_mean,1],[mO,mOt,m.oth_mean,0]].forEach(function(a){var yy=y(a[2]),fin=a[3]===1;
        a[0].setAttribute('x1',fin?cx[1]-50:L+4);a[0].setAttribute('x2',fin?W-6:cx[0]+150);a[0].setAttribute('y1',yy);a[0].setAttribute('y2',yy);
        a[1].setAttribute('x',fin?W-6:L+6);a[1].setAttribute('y',yy-7);a[1].setAttribute('text-anchor',fin?'end':'start');a[1].textContent='평균 '+f2(a[2],MEAS[key][1]);});
    }
    return {update:update};
  }
  R.rq3=function(host){
    var rows=[].slice.call(host.querySelectorAll('tr[data-m]'));
    var area=host.querySelector('.stripbox'),st=strip(area,560,500),stats=host.querySelector('.stats');
    function pick(key){rows.forEach(function(r){r.classList.toggle('sel',r.dataset.m===key)});var m=D.rq3.measures[key];st.update(key);
      stats.innerHTML='<b>'+MEAS[key][0]+'</b> · g = '+f2(m.g)+' · 팀 p '+fp(m.p_team)+' · 블록 p '+fp(m.p_block)+' · BH q '+f2(m.q_team)+' / '+f2(m.q_block)+' · ρ '+f2(m.rho);}
    rows.forEach(function(r){r.tabIndex=0;r.addEventListener('click',function(){pick(r.dataset.m)});
      r.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();pick(r.dataset.m);}});});
    pick('student_units_per_student');
  };
  R.gini=function(host){
    var key='gini_excess';var ctl=h('div','ctl',host.querySelector('.ginictl'));
    var area=host.querySelector('.stripbox'),st=strip(area,620,520);
    var gr=host.querySelector('.gbig'),gp=host.querySelector('.gp'),bars=host.querySelector('.gbars');
    var raw=D.rq3.measures.student_gini_raw,cor=D.rq3.measures.gini_excess;
    bars.innerHTML='<div class="gb"><span>원 Gini</span><i style="width:'+(Math.abs(raw.g)/1.5*100)+'%"></i><b>'+f2(raw.g)+'</b></div><div class="gb c"><span>보정 Gini</span><i style="width:'+(Math.abs(cor.g)/1.5*100)+'%"></i><b>'+f2(cor.g)+'</b></div>';
    seg(ctl,[['student_gini_raw','원 Gini'],['gini_excess','소표본 보정 Gini']],key,function(v){key=v;draw()},'Gini 종류');
    function draw(){var m=D.rq3.measures[key];st.update(key,[-0.45,0.45]);gr.textContent=f2(m.g);gr.style.color=key==='gini_excess'?ACC:MUTE;gp.innerHTML='Hedges g · 팀 p '+fp(m.p_team)+' · 블록 p '+fp(m.p_block);
      [].forEach.call(bars.children,function(b,i){b.classList.toggle('on',(i===0)===(key==='student_gini_raw'))});}
    draw();
  };

  /* ---------- Slide 18: convergence ---------- */
  R.conv=function(host){
    var mode='null',team=null;
    var ctl=h('div','ctl',host);
    seg(ctl,[['null','화자 섞기 95% 구간'],['z','수렴 z']],mode,function(v){mode=v;draw()},'보기 선택');
    var area=h('div','ixrow',host),cw=h('div','',area),side=h('div','ixside',area);
    var big=h('div','big',side,''),bl=h('div','bigl',side,'');
    h('p','small',side,'팀을 누르면 그 팀의 셀만 강조합니다.');
    var chipWrap=h('div','chips',side),chips={};
    D.teams.order.forEach(function(t){var b=h('button','chip'+(t!=='M5'&&isFin(t)?' f':''),chipWrap,t);b.type='button';chips[t]=b;
      b.addEventListener('mousedown',function(e){e.preventDefault()});
      b.addEventListener('click',function(){team=team===t?null:t;Object.keys(chips).forEach(function(k){chips[k].classList.toggle('on',k===team)});draw();});});
    var note=h('p','small',side,'');
    var W=920,Hh=520,L=66,Tp=20,B=48,s=svg(cw,W,Hh),P=D.rq2.phases,gw=(W-L-10)/6;
    var axis=el('g',{},s),layer=el('g',{},s);
    P.forEach(function(p,i){el('text',{x:L+gw*i+gw/2,y:Hh-14,'text-anchor':'middle','font-size':20,'font-weight':600,fill:INK},s,p);if(i)el('line',{x1:L+gw*i,x2:L+gw*i,y1:Tp,y2:Hh-B,stroke:LINE,'stroke-opacity':0.6},s);});
    var zmap={};D.conv.z.forEach(function(c){zmap[c.team+'|'+c.phase]=c});
    function draw(){
      while(axis.firstChild)axis.removeChild(axis.firstChild);while(layer.firstChild)layer.removeChild(layer.firstChild);
      var cells=mode==='null'?D.conv.shuffle:D.conv.z, lo=mode==='null'?-0.6:-5.2, hi=mode==='null'?0.9:2.4;
      var y=function(v){return Tp+(Hh-Tp-B)*(1-(v-lo)/(hi-lo))};
      var ticks=mode==='null'?[-0.4,0,0.4,0.8]:[-4,-2,0,2];
      ticks.forEach(function(v){el('line',{x1:L,x2:W-10,y1:y(v),y2:y(v),stroke:(mode==='z'&&Math.abs(v)===2)?STONE:LINE,'stroke-dasharray':(mode==='z'&&Math.abs(v)===2)?'5 5':'','stroke-width':(mode==='z'&&Math.abs(v)===2)?1.5:1},axis);el('text',{x:L-10,y:y(v)+5,'text-anchor':'end','font-size':15,fill:MUTE},axis,mode==='null'?v.toFixed(1):v);});
      var byP={};cells.forEach(function(c){(byP[c.phase]=byP[c.phase]||[]).push(c)});
      var cnt=0,tot=0;
      P.forEach(function(p,i){var arr=(byP[p]||[]).slice().sort(function(a,b){return D.teams.order.indexOf(a.team)-D.teams.order.indexOf(b.team)});
        var step=Math.min(22,(gw-20)/Math.max(arr.length,1));
        arr.forEach(function(c,k){var xx=L+gw*i+gw/2+(k-(arr.length-1)/2)*step,dim=team&&c.team!==team;var g=el('g',{opacity:dim?0.12:1},layer);tot++;
          var low=mode==='null'?c.below:c.z<-2; if(low)cnt++;
          if(mode==='null'){el('line',{x1:xx,x2:xx,y1:y(c.lo),y2:y(c.hi),stroke:SOFT,'stroke-width':7,'stroke-linecap':'round'},g);
            el('line',{x1:xx-5,x2:xx+5,y1:y(c.null_mean),y2:y(c.null_mean),stroke:MUTE,'stroke-width':2},g);el('circle',{cx:xx,cy:y(c.obs),r:low?6.5:5.5,fill:low?INK:PAPER,stroke:INK,'stroke-width':low?0:2},g);}
          else{var fin=c.team!=='M5'&&isFin(c.team);el('circle',{cx:xx,cy:y(c.z),r:low?7.5:6.5,fill:low?INK:PAPER,stroke:low?INK:(fin?INK:STONE),'stroke-width':fin?3:2},g);}
          var hit=el('rect',{x:xx-step/2,y:Tp,width:step,height:Hh-Tp-B,fill:'transparent'},g);
          hover(hit,function(){var z=zmap[c.team+'|'+c.phase];return '<b>'+c.team+' · '+c.phase+'</b>'+(mode==='null'?'<br>관측 수렴도 '+f2(c.obs,3)+'<br>기준선 평균 '+f2(c.null_mean,3)+'<br>95% 구간 '+f2(c.lo,3)+' ~ '+f2(c.hi,3)+'<br>발화 단위 '+c.n+(z?'<br>수렴 z '+f2(z.z):''):'<br>수렴 z '+f2(c.z)+'<br>발화 단위 '+c.n);});});});
      big.textContent=cnt+' / '+tot;
      bl.innerHTML=mode==='null'?'칸이 기준선 95% 하한 아래 (상한 위 0칸)<br>평균 관측 0.214 · 기준선 0.278':'셀이 z &lt; −2 (z &gt; 2는 0셀)<br>P4에서 8셀 중 5셀이 기준선보다 낮음';
      note.textContent=mode==='null'?'회색 막대 = 학생 화자 레이블을 섞은 분포의 95% 구간, 점 = 관측값 (채운 점 = 하한 아래).':'그 단계에 3단위 이상 말한 학생이 2명 이상인 셀. 채운 점 = z < −2, 굵은 테 = 결선팀.';
    }
    draw();
  };

  /* ---------- Slide 19: sensitivity ---------- */
  R.sens=function(host){
    var CK=['기본','H1_S5 = 교사','붙여넣은 로그 포함','링크 전용 메시지 제외','인사·맞장구 제거','MiniLM 모델','영어 발화만'];
    var MK={student_units_per_student:'학생 1인당 발화',gini_excess:'소표본 보정 Gini',mentor_share:'멘토 비중',drift_z:'drift z',conv_z:'수렴 z',reciprocity:'상호성'};
    var ci=0,S=D.sens;
    var ctl=h('div','ctl',host);
    seg(ctl,CK.map(function(c,i){return [String(i),c]}),'0',function(v){ci=+v;draw()},'조건 선택');
    var W=1400,Hh=500,L=250,Rr=380,Tp=20,s=svg(h('div','',host),W,Hh),rowH=(Hh-Tp-40)/6;
    var x=function(g){return L+(W-L-Rr)*(g+1.5)/3.2};
    [-1.5,-1,-0.5,0,0.5,1,1.5].forEach(function(g){el('line',{x1:x(g),x2:x(g),y1:Tp,y2:Hh-36,stroke:g===0?STONE:LINE,'stroke-width':g===0?2:1},s);el('text',{x:x(g),y:Hh-12,'text-anchor':'middle','font-size':15,fill:MUTE},s,g)});
    el('text',{x:W-Rr+30,y:Tp+4,'font-size':15,fill:MUTE},s,'팀 p / 블록 p');
    var rows=S.measures.map(function(m,i){var yy=Tp+rowH*i+rowH/2+8;
      el('text',{x:L-20,y:yy+6,'text-anchor':'end','font-size':20,'font-weight':600,fill:INK},s,MK[m]);
      var ghost=el('line',{y1:yy-16,y2:yy+16,stroke:MUTE,'stroke-width':2,'stroke-dasharray':'3 3'},s);
      var bar=el('rect',{y:yy-13,height:26,rx:6},s), lab=el('text',{'font-size':18,'font-weight':700,fill:INK},s), pt=el('text',{x:W-Rr+30,y:yy+6,'font-size':18,fill:INK},s);
      hover(bar,function(){return '<b>'+MK[m]+'</b><br>'+CK[ci]+': g '+f2(S.g[m][ci])+'<br>기본: g '+f2(S.g[m][0])+'<br>팀 p '+fp(S.p_team[m][ci])+' · 블록 p '+fp(S.p_block[m][ci])});
      return {m:m,ghost:ghost,bar:bar,lab:lab,pt:pt,y:yy};});
    var note=h('p','small',host,'');
    function draw(){rows.forEach(function(r){var g=S.g[r.m][ci],g0=S.g[r.m][0];
      r.bar.setAttribute('x',Math.min(x(0),x(g)));r.bar.setAttribute('width',Math.abs(x(g)-x(0)));r.bar.setAttribute('fill',(r.m==='drift_z'||r.m==='conv_z')?STONE:ACC);
      r.ghost.setAttribute('x1',x(g0));r.ghost.setAttribute('x2',x(g0));
      r.lab.setAttribute('x',g>=0?x(g)+10:x(g)-10);r.lab.setAttribute('y',r.y+6);r.lab.setAttribute('text-anchor',g>=0?'start':'end');r.lab.textContent=f2(g);
      r.pt.textContent=fp(S.p_team[r.m][ci])+' / '+fp(S.p_block[r.m][ci]);});
      note.innerHTML='막대 = 선택한 조건의 Hedges g, 점선 = 기본 조건. 진한 막대 = 참여 구조 지표, 연한 막대 = 임베딩 지표. 순열 100회 (기본 조건 drift z g 0.49와 주분석 0.41의 차이는 순열 횟수 차이).';}
    draw();
  };

  window.EICON_INIT=function(){document.querySelectorAll('[data-ix]').forEach(function(n){var c=n.querySelector(':scope > .cite');if(R[n.dataset.ix])R[n.dataset.ix](n);var side=n.querySelector('.ixside');if(c&&side)side.appendChild(c);});};
})();
