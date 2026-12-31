/* ANJI ZHUOFAN — shared interactions */
(function(){
  // mobile menu
  var btn = document.getElementById('menuBtn'), nav = document.getElementById('nav');
  if(btn && nav) btn.addEventListener('click', function(){ nav.classList.toggle('open'); });
  if(nav) nav.querySelectorAll('a').forEach(function(a){
    a.addEventListener('click', function(){ nav.classList.remove('open'); });
  });

  // spec tabs
  var tabs = document.getElementById('specTabs');
  if(tabs) tabs.querySelectorAll('.tab').forEach(function(t){
    t.addEventListener('click', function(){
      tabs.querySelectorAll('.tab').forEach(function(x){ x.classList.remove('active'); });
      document.querySelectorAll('.spec-panel').forEach(function(x){ x.classList.remove('active'); });
      t.classList.add('active');
      var p = document.getElementById(t.dataset.panel);
      if(p) p.classList.add('active');
    });
  });

  // product filters
  var filters = document.getElementById('filters');
  if(filters) filters.querySelectorAll('.filter').forEach(function(f){
    f.addEventListener('click', function(){
      filters.querySelectorAll('.filter').forEach(function(x){ x.classList.remove('active'); });
      f.classList.add('active');
      var cat = f.dataset.cat;
      document.querySelectorAll('.pcard[data-cat]').forEach(function(c){
        c.hidden = (cat !== 'all' && c.dataset.cat !== cat);
      });
      var n = document.querySelectorAll('.pcard[data-cat]:not([hidden])').length;
      var out = document.getElementById('filterCount');
      if(out) out.textContent = n + ' product' + (n === 1 ? '' : 's') + ' shown';
    });
  });

  // enquiry form: prefill from URL (product / size / qty / print) + attribution
  var form = document.getElementById('quoteForm');
  if(form){
    var params = new URLSearchParams(location.search);
    // Link text uses short names; map them to the exact option labels in the form.
    var productAliases = {
      'Direct thermal label': 'Direct thermal / self-adhesive label',
      'Self-adhesive label': 'Direct thermal / self-adhesive label',
      'Wax ribbon': 'Wax / wax-resin ribbon',
      'Carbonless paper': 'Carbonless or bond paper',
      'Custom printed thermal roll': 'Custom printed product',
      'Custom printed label': 'Custom printed product',
      'Custom product': 'Custom printed product'
    };
    var pre = params.get('product');
    if(pre){
      var want = productAliases[pre] || pre;
      var sel = form.querySelector('[name="product"]');
      if(sel){
        var matched = false;
        for(var i=0;i<sel.options.length;i++){
          if(sel.options[i].text === want || sel.options[i].value === want){ sel.selectedIndex = i; matched = true; break; }
        }
        if(!matched){
          var opt = document.createElement('option');
          opt.text = pre; opt.value = pre; opt.selected = true;
          sel.appendChild(opt);
        }
      }
      var sub = document.getElementById('quoteSubject');
      if(sub) sub.textContent = 'Re: ' + pre + ' — quote request';
      var brief = form.querySelector('[name="brief"]');
      if(brief && !brief.value) brief.value = 'Product enquiry: ' + pre + '. ';
    }
    ['size','gsm','core','qty','port'].forEach(function(k){
      var v = params.get(k), el = form.querySelector('[name="' + k + '"]');
      if(v && el && !el.value) el.value = v;
    });
    var pr = params.get('print'), prEl = form.querySelector('[name="print"]');
    if(pr && prEl){ for(var j=0;j<prEl.options.length;j++){ if(prEl.options[j].text === pr){ prEl.selectedIndex = j; break; } } }
    // Attribution helpers: tell Lynn which page / campaign produced each enquiry.
    var attrib = {
      landing_page: location.href,
      referrer: document.referrer || 'direct',
      utm_source: params.get('utm_source') || '',
      utm_medium: params.get('utm_medium') || '',
      utm_campaign: params.get('utm_campaign') || ''
    };
    Object.keys(attrib).forEach(function(k){
      var inp = document.createElement('input');
      inp.type = 'hidden'; inp.name = k; inp.value = attrib[k];
      form.appendChild(inp);
    });
    // Quick-start presets: one click fills the common spec so buyers only add contact details.
    var presets = {
      '80x80': {product:'Thermal paper roll', size:'80×80mm', qty:'10,000 rolls', brief:''},
      '57x50': {product:'Thermal paper roll', size:'57×50mm', qty:'10,000 rolls', brief:''},
      'label': {product:'Direct thermal / self-adhesive label', size:'', qty:'2,000 rolls', brief:''},
      'sample': {product:'Thermal paper roll', size:'', qty:'Sample request', brief:'Requesting free blank samples — please advise DHL / FedEx courier cost to my address. '}
    };
    form.querySelectorAll('.quick-picks button[data-preset]').forEach(function(b){
      b.addEventListener('click', function(){
        var p = presets[b.dataset.preset];
        if(!p) return;
        Object.keys(p).forEach(function(k){
          var el = form.querySelector('[name="' + k + '"]');
          if(el && p[k]) el.value = p[k];
        });
        form.querySelectorAll('.quick-picks button').forEach(function(x){ x.classList.remove('active'); });
        b.classList.add('active');
        var firstEmpty = form.querySelector('[name="name"]');
        if(firstEmpty && !firstEmpty.value) firstEmpty.focus();
      });
    });
    // Real delivery via FormSubmit.co — posts straight to the inbox, no backend needed.
    // Honeypot + hidden routing fields are injected so the HTML stays clean.
    var honey = document.createElement('input');
    honey.type = 'text'; honey.name = '_honey'; honey.tabIndex = -1;
    honey.style.cssText = 'position:absolute;left:-9999px;opacity:0';
    form.appendChild(honey);
    var caps = document.createElement('input');
    caps.type = 'hidden'; caps.name = '_captcha'; caps.value = 'false';
    form.appendChild(caps);
    var subject = document.createElement('input');
    subject.type = 'hidden'; subject.name = '_subject';
    form.appendChild(subject);
    var replyTo = document.createElement('input');
    replyTo.type = 'hidden'; replyTo.name = '_replyto';
    form.appendChild(replyTo);
    var next = document.createElement('input');
    next.type = 'hidden'; next.name = '_next'; next.value = 'thanks.html';
    form.appendChild(next);

    var submitBtn = form.querySelector('button[type="submit"]');
    var msg = document.getElementById('formMsg');
    function showMsg(text, ok){
      if(!msg) return;
      msg.textContent = text;
      msg.className = 'form-msg' + (ok ? ' ok' : ' err');
      msg.style.display = 'block';
      msg.scrollIntoView({block:'nearest', behavior:'smooth'});
    }
    function mailtoFallback(){
      var f = new FormData(form);
      var lines = [];
      f.forEach(function(v,k){
        if(k.charAt(0) === '_' || !v || k === 'honey') return;
        lines.push(k.replace(/_/g,' ') + ': ' + v);
      });
      var body = 'Hello Lynn,\n\nNew enquiry from ' + (f.get('name')||'') + ' (' + (f.get('company')||'') + '):\n\n' + lines.join('\n') + '\n\nBest regards,\n' + (f.get('name')||'');
      var href = 'mailto:lynn.lee@zfanpaper.com?subject=' + encodeURIComponent(subject.value || 'Website enquiry') + '&body=' + encodeURIComponent(body);
      window.location.href = href;
    }
    form.addEventListener('submit', function(e){
      e.preventDefault();
      if(!form.checkValidity()){ form.reportValidity(); return; }
      if(honey.value){ return; } // bots
      var f = new FormData(form);
      var nm = f.get('name') || 'Enquiry';
      var co = f.get('company') || '';
      var prod = f.get('product') || 'General';
      subject.value = 'Quote request — ' + prod + ' — ' + co + ' / ' + nm;
      replyTo.value = f.get('email') || '';
      f.set('_subject', subject.value);
      f.set('_replyto', replyTo.value);
      var oldLabel = submitBtn ? submitBtn.textContent : '';
      if(submitBtn){ submitBtn.disabled = true; submitBtn.textContent = 'Sending…'; }
      showMsg('Sending your enquiry…', true);
      fetch('https://formsubmit.co/ajax/lynn.lee@zfanpaper.com', {
        method:'POST', body:f, headers:{'Accept':'application/json'}
      }).then(function(r){ if(!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
        .then(function(){
          showMsg('Thank you — your enquiry is on its way. I will reply to ' + (f.get('email')||'your email') + ' shortly. For anything urgent, WhatsApp +86 157 0572 2931.', true);
          form.reset();
          if(submitBtn){ submitBtn.disabled = false; submitBtn.textContent = oldLabel; }
        })
        .catch(function(){
          if(submitBtn){ submitBtn.disabled = false; submitBtn.textContent = oldLabel; }
          showMsg('Could not send automatically. Opening your email app with the details filled in — please press Send. Or message WhatsApp +86 157 0572 2931.', false);
          setTimeout(mailtoFallback, 700);
        });
    });
  }

  // current year
  var y = document.getElementById('year'); if(y) y.textContent = new Date().getFullYear();

  // active nav highlight
  var here = location.pathname.split('/').pop() || 'index.html';
  if(nav) nav.querySelectorAll('a').forEach(function(a){
    if(a.getAttribute('href') === here) a.classList.add('active');
  });
})();
