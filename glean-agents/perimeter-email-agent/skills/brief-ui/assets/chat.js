(function(){
  var $=function(s,r){return (r||document).querySelector(s);},$$=function(s,r){return [].slice.call((r||document).querySelectorAll(s));};
  var b=window.GleanBridge,bridge=!!(b&&typeof b.postMessage==='function');
  var tb=$('#toolbar'),all=$('#all'),go=$('#go'),cnt=$('#cnt'),picks=$$('.pick');
  function refresh(){
    var n=0;picks.forEach(function(p){var c=p.closest('.card');c.classList.toggle('sel',p.checked);if(p.checked)n++;});
    if(cnt)cnt.textContent=n;
    if(go){go.disabled=n===0||!bridge;go.textContent=n>0?'Ignore '+n+' selected':'Ignore selected';}
    if(tb)tb.classList.toggle('has',n>0);
    if(all){all.checked=picks.length>0&&n===picks.length;all.indeterminate=n>0&&n<picks.length;}
  }
  function lock(){$$('[data-act]').forEach(function(x){x.disabled=true;});if(go)go.disabled=true;if(all)all.disabled=true;picks.forEach(function(p){p.disabled=true;});}
  function send(ctx,label){b.postMessage({actionId:'act-'+ctx,type:'glean-send-message',metadata:{displayLabel:label,context:ctx}});lock();}
  picks.forEach(function(p){p.addEventListener('change',refresh);});
  if(all)all.addEventListener('change',function(){picks.forEach(function(p){p.checked=all.checked;});refresh();});
  $$('[data-selsec]').forEach(function(x){x.addEventListener('click',function(){picks.forEach(function(p){if(p.closest('.card').dataset.sec===x.dataset.selsec)p.checked=true;});refresh();});});
  $$('[data-act]').forEach(function(x){x.addEventListener('click',function(){
    if(!bridge)return;var ig=x.dataset.act==='ignore';
    send((ig?'Ignore ':'Undo ')+x.dataset.n,(ig?'Ignore ':'Restore ')+'“'+x.dataset.subject+'”');});});
  if(go)go.addEventListener('click',function(){
    if(!bridge)return;var ns=picks.filter(function(p){return p.checked;}).map(function(p){return p.closest('.card').dataset.n;});
    if(ns.length)send('Ignore '+ns.join(','),'Ignore '+ns.length+' selected');});
  var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  $$('[data-jump]').forEach(function(a){a.addEventListener('click',function(e){
    var t=document.getElementById(a.dataset.jump);e.preventDefault();if(!t)return;
    t.scrollIntoView({behavior:reduce?'auto':'smooth',block:'start'});t.classList.remove('flash');void t.offsetWidth;t.classList.add('flash');});});
  if(!bridge){lock();var nb=$('#nobridge');if(nb)nb.hidden=false;}
  refresh();
})();
