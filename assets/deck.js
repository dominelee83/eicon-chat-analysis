(function(){
  var slides=[].slice.call(document.querySelectorAll('.slide'));
  var N=slides.length, cur=0;
  var params=new URLSearchParams(location.search);
  var print=params.get('print')==='1';
  slides.forEach(function(s,i){
    var n=document.createElement('div');n.className='num';n.textContent=(i+1)+' / '+N;s.appendChild(n);
  });
  // charts
  document.querySelectorAll('[data-chart]').forEach(function(el){window.CHARTS[el.dataset.chart](el);});
  if(print){document.body.classList.add('print');slides.forEach(function(s){s.classList.add('active')});return;}
  document.body.classList.add('noanim');setTimeout(function(){document.body.classList.remove('noanim')},200);
  var deck=document.getElementById('deck'), bar=document.getElementById('progress');
  function fit(){var s=Math.min(window.innerWidth/1600,window.innerHeight/900);deck.style.transform='scale('+s+')';}
  window.addEventListener('resize',fit);fit();
  function show(i,push){
    i=Math.max(0,Math.min(N-1,i));
    slides[cur].classList.remove('active');cur=i;slides[cur].classList.add('active');
    bar.style.width=((cur+1)/N*100)+'%';
    var h='#'+(cur+1);if(location.hash!==h){history.replaceState(null,'',h);}
  }
  function fromHash(){var m=/^#(\d+)$/.exec(location.hash);return m?parseInt(m[1],10)-1:0;}
  slides.forEach(function(s){s.classList.remove('active')});
  cur=fromHash();slides[cur].classList.add('active');show(cur);
  window.addEventListener('hashchange',function(){show(fromHash())});
  document.addEventListener('keydown',function(e){
    var k=e.key;
    if(['ArrowRight','ArrowDown','PageDown',' ','Enter'].indexOf(k)>=0){e.preventDefault();show(cur+1);}
    else if(['ArrowLeft','ArrowUp','PageUp','Backspace'].indexOf(k)>=0){e.preventDefault();show(cur-1);}
    else if(k==='Home'){show(0);} else if(k==='End'){show(N-1);}
  });
  document.addEventListener('click',function(e){
    if(e.target.closest('a')) return;
    if(window.getSelection&&String(window.getSelection()).length) return;
    if(e.clientX<window.innerWidth*0.25) show(cur-1); else show(cur+1);
  });
  var tx=null;
  document.addEventListener('touchstart',function(e){tx=e.touches[0].clientX},{passive:true});
  document.addEventListener('touchend',function(e){if(tx===null)return;var dx=e.changedTouches[0].clientX-tx;if(Math.abs(dx)>50)show(cur+(dx<0?1:-1));tx=null;});
})();
