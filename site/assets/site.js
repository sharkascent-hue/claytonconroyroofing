(function(){
  var d=document,$=function(s,c){return (c||d).querySelector(s)},$$=function(s,c){return [].slice.call((c||d).querySelectorAll(s))};

  // Google Ads / Analytics events (only fire once the IDs are set in data.py)
  function track(kind){
    if(typeof window.gtag!=='function')return;
    var c=window.CCR||{},names={form:'generate_lead',call:'phone_call_click',wa:'whatsapp_click'};
    gtag('event',names[kind],{page_path:location.pathname});
    if(c.ads&&c[kind])gtag('event','conversion',{send_to:c.ads+'/'+c[kind]});
  }
  d.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('a[href]'); if(!a)return;
    var h=a.getAttribute('href');
    if(h.indexOf('tel:')===0)track('call'); else if(h.indexOf('wa.me/')>-1)track('wa');
  });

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
    // phone: exactly 9 digits after +353 (a leading 0 or 353 is dropped)
    function digits(){var p=g('phone').replace(/\D/g,'');p=p.replace(/^00353/,'').replace(/^353(?=\d{9}$)/,'').replace(/^0/,'');return p}
    function phone(){var p=digits();return p?'+353 '+p.slice(0,2)+' '+p.slice(2,5)+' '+p.slice(5):''}
    function msg(){
      return 'Quote request from the website\n\nName: '+g('name')+'\nPhone: '+phone()+(g('email')?'\nEmail: '+g('email'):'')+'\nTown / area: '+(g('area')||'-')+'\nJob: '+(g('service')||'Not sure yet')+(g('message')?'\n\n'+g('message'):'')+'\n\nSent from: '+location.href;
    }
    var err=$('.err',f),tel=f.elements.phone;
    tel&&tel.addEventListener('input',function(){var v=tel.value.replace(/[^\d ]/g,'');if(v!==tel.value)tel.value=v;if(f.classList.contains('invalid'))ok(true)});
    function ok(quiet){
      var n=digits().length,noName=!g('name'),badTel=n!==9,em=g('email'),badEm=em&&!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(em),bad=noName||badTel||badEm;
      f.classList.toggle('invalid',!!bad);
      tel&&tel.parentNode.classList.toggle('bad',badTel);
      if(bad&&err){err.textContent=noName?'Please add your name.':badTel?(n?'That phone number has '+n+' digit'+(n===1?'':'s')+'. It needs exactly 9 after +353, for example 85 123 4567.':'Please add your phone number: 9 digits after +353, for example 85 123 4567.'):'Please check the email address, or leave it empty.'}
      if(bad&&!quiet){var e=f.elements[noName?'name':badTel?'phone':'email'];e&&e.focus()}
      return !bad;
    }
    var wa=$('[data-send=wa]',f),key=f.getAttribute('data-key');
    wa&&wa.addEventListener('click',function(){ if(!ok())return; window.open('https://wa.me/'+f.getAttribute('data-wa')+'?text='+encodeURIComponent(msg()),'_blank','noopener'); f.classList.add('sent'); track('wa') });
    f.addEventListener('submit',function(e){
      e.preventDefault(); if(!ok())return;
      if(f.elements.botcheck&&f.elements.botcheck.checked)return;
      if(!key){ location.href='mailto:'+f.getAttribute('data-email')+'?subject='+encodeURIComponent('Roofing quote request - '+g('name'))+'&body='+encodeURIComponent(msg()); f.classList.add('sent'); return }
      var fd=new FormData(f); fd.set('access_key',key); fd.set('subject','New quote request - Clayton Conroy website'); fd.set('from_name','Clayton Conroy website'); fd.set('phone',phone()); fd.set('page',location.href);
      var b=$('[type=submit]',f); b.disabled=true;
      fetch('https://api.web3forms.com/submit',{method:'POST',body:fd}).then(function(r){return r.json()}).then(function(j){ if(j.success){f.classList.add('sent');f.reset();track('form')} else throw 0 }).catch(function(){ alert('Sorry, that did not send. Please call or WhatsApp us instead.') }).then(function(){b.disabled=false});
    });
  });

  // prefill the service on the quote form from ?job=
  var q=new URLSearchParams(location.search).get('job'); if(q){$$('select[name=service]').forEach(function(sel){[].forEach.call(sel.options,function(o){if(o.value===q)sel.value=q})})}

  // hero slideshow: later frames load after the page, then crossfade
  var hb=$('.hero-bg');
  if(hb&&!(window.matchMedia&&matchMedia('(prefers-reduced-motion:reduce)').matches)){
    var fr=$$('img',hb),cur=0;
    if(fr.length>1){
      var start=function(){
        fr.slice(1).forEach(function(i){i.srcset=i.getAttribute('data-srcset');i.src=i.getAttribute('data-src')});
        setInterval(function(){
          if(d.hidden)return;
          var n=(cur+1)%fr.length;
          if(!fr[n].complete||!fr[n].naturalWidth)return;
          fr[n].classList.add('on');
          var old=fr[cur];setTimeout(function(){old.classList.remove('on')},1700);
          cur=n;
        },5500);
      };
      if(d.readyState==='complete')setTimeout(start,1200);else window.addEventListener('load',function(){setTimeout(start,1200)});
    }
  }

  $$('[data-year]').forEach(function(e){e.textContent=new Date().getFullYear()});
})();
