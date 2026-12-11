(function(){
  var slides=[].slice.call(document.querySelectorAll('.slide'));
  var N=slides.length, cur=0;
  var params=new URLSearchParams(location.search);
  var print=params.get('print')==='1';
  var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion:reduce)').matches;
  function h(tag,cls,parent,html){var e=document.createElement(tag);if(cls)e.className=cls;if(html!==undefined)e.innerHTML=html;if(parent)parent.appendChild(e);return e;}
  slides.forEach(function(s,i){
    var n=document.createElement('div');n.className='num';n.textContent=(i+1)+' / '+N;s.appendChild(n);
  });
  // charts
  document.querySelectorAll('[data-chart]').forEach(function(el){window.CHARTS[el.dataset.chart](el);});
  if(window.EICON_INIT){try{window.EICON_INIT();}catch(err){console.error(err);}}
  if(print){document.body.classList.add('print');slides.forEach(function(s){s.classList.add('active')});return;}
  if(window.EICON_GLOSSARY){try{window.EICON_GLOSSARY.init();}catch(err){console.error(err);}}
  document.body.classList.add('noanim');setTimeout(function(){document.body.classList.remove('noanim')},200);

  /* sections: a slide with data-sec starts a section */
  var secs=[];slides.forEach(function(s,i){if(s.dataset.sec)secs.push({name:s.dataset.sec,from:i});});
  function secOf(i){var k=0;secs.forEach(function(s,j){if(i>=s.from)k=j});return k;}

  /* chrome */
  var top=h('div','',document.body);top.id='topbar';
  h('div','brand',top,'e-ICON 팀 채팅 분석');
  var secWrap=h('nav','secs',top);secWrap.setAttribute('aria-label','섹션');
  var secBtns=secs.map(function(s){var b=h('button','',secWrap,s.name);b.type='button';b.addEventListener('click',function(){show(s.from)});return b;});
  var tools=h('div','tools',top);
  var bGl=h('button','ubtn',tools,'용어<kbd>G</kbd>');bGl.type='button';
  var bOv=h('button','ubtn',tools,'전체 보기<kbd>O</kbd>');bOv.type='button';
  var bot=h('div','',document.body);bot.id='botbar';
  var arrow=function(d){return '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="'+(d<0?'M10 3 5 8l5 5':'M6 3l5 5-5 5')+'"/></svg>';};
  var bPrev=h('button','nbtn',bot,arrow(-1));bPrev.type='button';bPrev.setAttribute('aria-label','이전 슬라이드');
  var st=h('div','',bot);st.id='slidetitle';
  var bar=h('div','',bot);bar.id='progress';var fill=h('i','',bar);
  var counter=h('div','',bot);counter.id='counter';
  var bNext=h('button','nbtn',bot,arrow(1));bNext.type='button';bNext.setAttribute('aria-label','다음 슬라이드');
  bPrev.addEventListener('click',function(){show(cur-1)});bNext.addEventListener('click',function(){show(cur+1)});

  /* overview */
  var ov=h('div','',document.body);ov.id='overview';ov.setAttribute('aria-hidden','true');
  var ovCards=[];
  secs.forEach(function(s,j){
    h('h4','',ov,s.name);var g=h('div','ovgrid',ov),to=j+1<secs.length?secs[j+1].from:N;
    for(var i=s.from;i<to;i++)(function(i){
      var hd=slides[i].querySelector('h1,h2'),t=hd?hd.textContent.replace(/\s+/g,' ').trim():slides[i].dataset.title;
      var c=h('button','ovcard',g,'<i>'+(i+1)+' · '+slides[i].dataset.title+'</i><b></b>');c.type='button';c.querySelector('b').textContent=t;
      c.addEventListener('click',function(){toggleOv(false);show(i)});ovCards[i]=c;})(i);
  });
  function toggleOv(on){on=on===undefined?!ov.classList.contains('open'):on;ov.classList.toggle('open',on);ov.setAttribute('aria-hidden',!on);
    if(on){closeAll('ov');ovCards.forEach(function(c,i){c.classList.toggle('cur',i===cur)});ovCards[cur].scrollIntoView({block:'center'});}}
  bOv.addEventListener('click',function(){toggleOv()});
  bGl.addEventListener('click',function(){if(window.EICON_GLOSSARY)window.EICON_GLOSSARY.sheet();});

  /* figure zoom */
  var zoom=h('div','',document.body);zoom.id='zoom';var zimg=h('img','',zoom);
  document.querySelectorAll('.fig>img').forEach(function(im){im.classList.add('ixc');im.addEventListener('click',function(){zimg.src=im.src;zimg.alt=im.alt;zoom.classList.add('open');});});
  zoom.addEventListener('click',function(){zoom.classList.remove('open')});
  function closeAll(except){
    if(except!=='ov')toggleOvOff();zoom.classList.remove('open');
    if(window.EICON_GLOSSARY)window.EICON_GLOSSARY.close();
  }
  function toggleOvOff(){ov.classList.remove('open');ov.setAttribute('aria-hidden','true');}
  function anyOpen(){return ov.classList.contains('open')||zoom.classList.contains('open')||(window.EICON_GLOSSARY&&window.EICON_GLOSSARY.isOpen());}

  /* count-up for static headline numbers */
  var counters=[];
  slides.forEach(function(s,i){[].forEach.call(s.querySelectorAll('.big'),function(b){
    if(b.closest('.ixwrap,.ixside')||b.classList.contains('gbig'))return;
    var m=/^([\d,]+(?:\.\d+)?)([%×]?)$/.exec(b.textContent.trim());if(!m)return;
    var raw=m[1],dec=(raw.split('.')[1]||'').length,val=parseFloat(raw.replace(/,/g,''));
    counters.push({slide:i,el:b,text:b.textContent,val:val,dec:dec,comma:raw.indexOf(',')>=0,suf:m[2],raf:0});
  });});
  function fmt(c,v){var s=v.toFixed(c.dec);if(c.comma)s=s.replace(/\B(?=(\d{3})+(?!\d))/g,',');return s+c.suf;}
  function runCounters(i){counters.forEach(function(c){cancelAnimationFrame(c.raf);c.el.textContent=c.text;
    if(c.slide!==i||reduce)return;var t0=null,dur=900;
    (function step(t){if(t0===null)t0=t||performance.now();var k=Math.min(1,((t||t0)-t0)/dur),e=1-Math.pow(1-k,4);
      c.el.textContent=k<1?fmt(c,c.val*e):c.text;if(k<1)c.raf=requestAnimationFrame(step);})();
  });}

  var deck=document.getElementById('deck'), vp=document.getElementById('viewport');
  function fit(){var s=Math.min(vp.clientWidth/1600,vp.clientHeight/900);deck.style.transform='scale('+s+')';}
  window.addEventListener('resize',fit);fit();
  function show(i){
    i=Math.max(0,Math.min(N-1,i));
    if(window.EICON_hideTip)window.EICON_hideTip();if(window.EICON_GLOSSARY)window.EICON_GLOSSARY.closePop();
    if(document.activeElement&&slides[cur].contains(document.activeElement))document.activeElement.blur();
    var moved=i!==cur||!slides[i].classList.contains('active');
    slides[cur].classList.remove('active');cur=i;slides[cur].classList.add('active');
    fill.style.width=((cur+1)/N*100)+'%';counter.textContent=(cur+1)+' / '+N;st.textContent=slides[cur].dataset.title||'';
    bPrev.disabled=cur===0;bNext.disabled=cur===N-1;
    var k=secOf(cur);secBtns.forEach(function(b,j){b.classList.toggle('on',j===k);if(j===k&&b.scrollIntoView)b.scrollIntoView({block:'nearest',inline:'nearest'});});
    if(moved)runCounters(cur);
    var hh='#'+(cur+1);if(location.hash!==hh){history.replaceState(null,'',hh);}
  }
  function fromHash(){var m=/^#(\d+)$/.exec(location.hash);return m?Math.max(0,Math.min(N-1,parseInt(m[1],10)-1)):0;}
  slides.forEach(function(s){s.classList.remove('active')});
  cur=fromHash();show(cur);
  window.addEventListener('hashchange',function(){show(fromHash())});
  function isControl(n){return n&&n.closest&&n.closest('input,select,textarea,button,summary,[contenteditable],[role="button"],[role="slider"],[tabindex]:not(.slide)');}
  document.addEventListener('keydown',function(e){
    var k=e.key;
    if(k==='Escape'){if(anyOpen()){closeAll();return;}if(document.activeElement&&document.activeElement!==document.body)document.activeElement.blur();return;}
    if(e.altKey||e.ctrlKey||e.metaKey) return;
    if(e.target.closest&&e.target.closest('input,textarea,[contenteditable]')) return;
    if(k==='o'||k==='O'||k==='ㅐ'){e.preventDefault();toggleOv();return;}
    if(k==='g'||k==='G'||k==='ㅎ'){e.preventDefault();if(window.EICON_GLOSSARY){toggleOvOff();window.EICON_GLOSSARY.sheet();}return;}
    if(anyOpen()||isControl(e.target)) return;
    if(['ArrowRight','ArrowDown','PageDown',' ','Enter'].indexOf(k)>=0){e.preventDefault();show(cur+1);}
    else if(['ArrowLeft','ArrowUp','PageUp','Backspace'].indexOf(k)>=0){e.preventDefault();show(cur-1);}
    else if(k==='Home'){show(0);} else if(k==='End'){show(N-1);}
  });
  document.addEventListener('click',function(e){
    if(e.target.closest('a,button,input,select,label,summary,.ixc,[data-ix] svg,#topbar,#botbar,#overview,#sheet,#zoom,.pop,.term')) return;
    if(window.EICON_GLOSSARY&&window.EICON_GLOSSARY.justClosed()) return;
    if(window.getSelection&&String(window.getSelection()).length) return;
    if(e.clientX<window.innerWidth*0.25) show(cur-1); else show(cur+1);
  });
  document.addEventListener('mousedown',function(e){if(e.target.closest&&e.target.closest('[tabindex]:not(.slide)'))e.preventDefault();});
  var tx=null;
  vp.addEventListener('touchstart',function(e){tx=e.touches[0].clientX},{passive:true});
  vp.addEventListener('touchend',function(e){if(tx===null)return;var dx=e.changedTouches[0].clientX-tx;if(Math.abs(dx)>50)show(cur+(dx<0?1:-1));tx=null;});
})();
