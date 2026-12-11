const config = window.PRESENTATION;
document.querySelectorAll('[data-work-link]').forEach(a => { a.href = config.workUrl; });
document.querySelectorAll('[data-asset]').forEach(frame => {
  const asset = config.assets[frame.dataset.asset];
  if (!asset) return;
  const img = document.createElement('img');
  img.src = asset.src; img.alt = asset.alt; img.loading = 'eager';
  img.addEventListener('error', () => { img.hidden = true; const note = document.createElement('p'); note.className = 'asset-error'; note.textContent = '이미지를 불러오지 못했습니다. 작품 웹 링크에서 확인해주세요.'; frame.append(note); });
  frame.replaceChildren(img);
});
if (config.annotations && config.assets.mapAnnotated) {
  document.getElementById('annotations').hidden = false;
  Object.entries(config.annotations).forEach(([key,point])=>{
    const button = document.querySelector('.annotation[data-focus="'+key+'"]');
    if (button) {button.style.left=point.x+'%';button.style.top=point.y+'%';}
  });
}
document.querySelectorAll('[data-focus]').forEach(button => button.addEventListener('click',()=>{
  const key = button.dataset.focus;
  document.querySelectorAll('[data-focus]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.focus===key)));
}));
const progress = document.querySelector('.reading-progress span');
let scheduled = false;
function updateProgress(){const max=document.documentElement.scrollHeight-window.innerHeight;progress.style.transform='scaleX('+(max>0?Math.min(1,window.scrollY/max):1)+')';scheduled=false;}
window.addEventListener('scroll',()=>{if(!scheduled){scheduled=true;requestAnimationFrame(updateProgress);}},{passive:true});
window.addEventListener('resize',updateProgress);updateProgress();
const navLinks=[...document.querySelectorAll('nav a')];
if ('IntersectionObserver' in window) {
 const observer=new IntersectionObserver(entries=>{entries.forEach(entry=>{if(entry.isIntersecting){navLinks.forEach(a=>{if(a.hash==='#'+entry.target.id)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');});}});},{rootMargin:'-15% 0px -55% 0px'});
 navLinks.forEach(a=>observer.observe(document.querySelector(a.hash)));
}
