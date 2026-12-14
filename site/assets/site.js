(function(){
  var d=document,$=function(s,c){return (c||d).querySelector(s)},$$=function(s,c){return [].slice.call((c||d).querySelectorAll(s))};

  // mobile nav
  var mn=$('.mnav'),bg=$('.burger');
  function nav(o){ if(!mn)return; mn.classList.toggle('open',o); bg.setAttribute('aria-expanded',o); d.body.style.overflow=o?'hidden':''; if(o){var c=$('.mnav .close'); c&&c.focus();} }
  bg&&bg.addEventListener('click',function(){nav(true)});
  $$('.mnav .close, .mnav a').forEach(function(e){e.addEventListener('click',function(){nav(false)})});
  d.addEventListener('keydown',function(e){ if(e.key==='Escape'){nav(false);lbClose();$$('.dd.open').forEach(function(x){x.classList.remove('open')})} });

  // services dropdown (click for touch / keyboard)
  $$('.dd>button').forEach(function(b){b.addEventListener('click',function(){var p=b.parentNode,o=!p.classList.contains('open');p.classList.toggle('open',o);b.setAttribute('aria-expanded',o)})});

  // reveal
  var rv=$$('.rv');
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{rootMargin:'0px 0px -8% 0px'});
    rv.forEach(function(e){io.observe(e)});
  } else rv.forEach(function(e){e.classList.add('in')});

  // roof diagram: link svg parts and the list both ways
  $$('.roof-svg .part').forEach(function(p){
    var k=p.getAttribute('data-k'),li=$('.parts a[data-k="'+k+'"]');
    function on(v){p.classList.toggle('on',v);li&&li.classList.toggle('on',v)}
    p.addEventListener('mouseenter',function(){on(true)});p.addEventListener('mouseleave',function(){on(false)});
    p.addEventListener('focus',function(){on(true)});p.addEventListener('blur',function(){on(false)});
    function go(){ if(li) location.href=li.getAttribute('href') }
    p.addEventListener('click',go);p.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();go()}});
    if(li){li.addEventListener('mouseenter',function(){on(true)});li.addEventListener('mouseleave',function(){on(false)});li.addEventListener('focus',function(){on(true)});li.addEventListener('blur',function(){on(false)})}
  });

  // gallery filter
  $$('.filters button').forEach(function(b){b.addEventListener('click',function(){
    var f=b.getAttribute('data-f');
    $$('.filters button').forEach(function(x){x.setAttribute('aria-pressed',x===b)});
    $$('.mason a').forEach(function(a){a.hidden=!(f==='all'||(' '+a.getAttribute('data-c')+' ').indexOf(' '+f+' ')>-1)});
  })});

  // lightbox
  var lb,lbi,lbp,items=[],cur=0;
  function lbShow(i){ var v=items.filter(function(a){return !a.hidden}); if(!v.length)return; cur=(i+v.length)%v.length; var a=v[cur]; lbi.src=a.getAttribute('href'); lbi.alt=$('img',a).alt; lbp.textContent=a.getAttribute('data-cap')||''; }
  function lbClose(){ if(lb){lb.classList.remove('open')} }
  items=$$('a[data-lb]');
  if(items.length){
    lb=d.createElement('div');lb.className='lb';lb.setAttribute('role','dialog');lb.setAttribute('aria-label','Photo viewer');
    lb.innerHTML='<button class="x" aria-label="Close">×</button><button class="pv" aria-label="Previous photo">‹</button><img alt=""><p></p><button class="nx" aria-label="Next photo">›</button>';
    d.body.appendChild(lb);lbi=$('img',lb);lbp=$('p',lb);
    items.forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();var v=items.filter(function(x){return !x.hidden});lb.classList.add('open');lbShow(v.indexOf(a));$('.x',lb).focus()})});
    $('.x',lb).onclick=lbClose;$('.pv',lb).onclick=function(){lbShow(cur-1)};$('.nx',lb).onclick=function(){lbShow(cur+1)};
    lb.addEventListener('click',function(e){if(e.target===lb)lbClose()});
    d.addEventListener('keydown',function(e){if(!lb.classList.contains('open'))return;if(e.key==='ArrowLeft')lbShow(cur-1);if(e.key==='ArrowRight')lbShow(cur+1)});
  }

  // quote form
  $$('form.form').forEach(function(f){
    var g=function(n){var e=f.elements[n];return e?(e.value||'').trim():''};
    function phone(){var p=g('phone').replace(/[^\d+]/g,'');if(!p)return '';if(p[0]==='+')return p;return '+353 '+p.replace(/^0/,'')}
    function msg(){
      return 'Quote request from the website\n\nName: '+g('name')+'\nPhone: '+phone()+(g('email')?'\nEmail: '+g('email'):'')+'\nTown / area: '+(g('area')||'-')+'\nJob: '+(g('service')||'Not sure yet')+(g('message')?'\n\n'+g('message'):'')+'\n\nSent from: '+location.href;
    }
    function ok(){
      var bad=!g('name')||g('phone').replace(/\D/g,'').length<7;
      f.classList.toggle('invalid',bad);
      if(bad){var e=f.elements[g('name')?'phone':'name'];e&&e.focus()}
      return !bad;
    }
    var wa=$('[data-send=wa]',f),key=f.getAttribute('data-key');
    wa&&wa.addEventListener('click',function(){ if(!ok())return; window.open('https://wa.me/'+f.getAttribute('data-wa')+'?text='+encodeURIComponent(msg()),'_blank','noopener'); f.classList.add('sent') });
    f.addEventListener('submit',function(e){
      e.preventDefault(); if(!ok())return;
      if(f.elements.botcheck&&f.elements.botcheck.checked)return;
      if(!key){ location.href='mailto:'+f.getAttribute('data-email')+'?subject='+encodeURIComponent('Roofing quote request - '+g('name'))+'&body='+encodeURIComponent(msg()); f.classList.add('sent'); return }
      var fd=new FormData(f); fd.set('access_key',key); fd.set('subject','New quote request - Clayton Conroy website'); fd.set('from_name','Clayton Conroy website'); fd.set('phone',phone()); fd.set('page',location.href);
      var b=$('[type=submit]',f); b.disabled=true;
      fetch('https://api.web3forms.com/submit',{method:'POST',body:fd}).then(function(r){return r.json()}).then(function(j){ if(j.success){f.classList.add('sent');f.reset()} else throw 0 }).catch(function(){ alert('Sorry, that did not send. Please call or WhatsApp us instead.') }).then(function(){b.disabled=false});
    });
  });

  // prefill the service on the quote form from ?job=
  var q=new URLSearchParams(location.search).get('job'); if(q){$$('select[name=service]').forEach(function(sel){[].forEach.call(sel.options,function(o){if(o.value===q)sel.value=q})})}

  $$('[data-year]').forEach(function(e){e.textContent=new Date().getFullYear()});
})();
