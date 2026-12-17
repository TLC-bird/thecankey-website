document.querySelectorAll('[data-copy]').forEach(function(b){
  b.addEventListener('click', async function(){
    var id=b.getAttribute('data-copy'), el=document.getElementById(id), ok=document.getElementById('ok-'+id), done=false;
    try{
      if(navigator.clipboard && window.ClipboardItem){
        await navigator.clipboard.write([new ClipboardItem({'text/html':new Blob([el.innerHTML],{type:'text/html'}),'text/plain':new Blob([el.innerText],{type:'text/plain'})})]);
        done=true;
      }
    }catch(e){}
    if(!done){
      try{var r=document.createRange();r.selectNodeContents(el);var s=getSelection();s.removeAllRanges();s.addRange(r);done=document.execCommand('copy');s.removeAllRanges();}catch(e){}
    }
    ok.textContent=done?'Copied. Now paste it into your email signature settings.':'Copying was blocked here: select the signature with your mouse, copy it, then paste it.';
  });
});
var dm=document.getElementById('dm');
dm.addEventListener('click',function(){var on=document.body.classList.toggle('dark');dm.setAttribute('aria-pressed',on?'true':'false');
  document.querySelectorAll('.sig').forEach(function(s){s.querySelectorAll('div,a').forEach(function(t){if(on){t.dataset.c=t.style.color;t.style.color=t.style.color==='rgb(255, 255, 255)'?t.style.color:'#E8E8E8';}else if(t.dataset.c!==undefined){t.style.color=t.dataset.c;}});});
  dm.textContent=on?'Back to a white background':'Preview on a dark background';});
