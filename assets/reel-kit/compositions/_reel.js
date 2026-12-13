// shared helpers for reel scenes. Every scene: V = variables, theme class on #root, cinematic text, settle, and a paused timeline.
window.__timelines=window.__timelines||{};
var V=(window.__hyperframes&&window.__hyperframes.getVariables)?window.__hyperframes.getVariables():{};
function P(def){ try{ return Object.assign({},def,V.props?JSON.parse(V.props):{}); }catch(e){ return def; } }
var tl=gsap.timeline({paused:true});
var root=document.getElementById("root");
root.classList.add((V.theme||"dark")==="light"?"light":"dark");
if(V.accent) document.documentElement.style.setProperty("--accent",V.accent);
var INSTANT=false; try{ var _p=V.props?JSON.parse(V.props):{}; INSTANT=!!_p.instant; if(_p.capzone) root.classList.add("capzone"); }catch(e){}
// optional brand palette and accent glow: props.palette = {bg, surface, ink, muted, line}, props.glow = css colour
(function(){ try{ var pr=V.props?JSON.parse(V.props):{}; var pal=pr.palette||{};
  Object.keys(pal).forEach(function(k){ root.style.setProperty("--"+k,pal[k]); });
  if(pr.glow) document.documentElement.style.setProperty("--accent-glow",pr.glow);
  if(pr.overlay){ root.classList.add("overlay","scrim-"+(pr.scrim||"left")); root.classList.remove("light"); root.classList.add("dark"); }
}catch(e){} })();
function words(el,text,cls){ el.innerHTML=""; (text||"").split(/\s+/).filter(Boolean).forEach(function(w){var s=document.createElement("span");s.className="w "+(cls||"");s.textContent=w;el.appendChild(s);}); return Array.prototype.slice.call(el.children); }
function cinematic(lead,emph,at){
  var t=document.getElementById("text"); if(!t) return;
  var L=document.createElement("div"); L.className="lead"; var E=document.createElement("div"); E.className="emph";
  t.appendChild(L); t.appendChild(E);
  var ws=words(L,lead).concat(words(E,emph));
  var ul=document.createElement("div"); ul.className="ul"; E.appendChild(ul);
  // props.instant: the opening headline is complete on frame 1 (the feed shows that frame first), nothing animates in
  if(INSTANT) return;
  gsap.set(ul,{scaleX:0});
  gsap.set(ws,{opacity:0,y:24,filter:"blur(6px)"});
  ws.forEach(function(w,i){ tl.to(w,{opacity:1,y:0,filter:"blur(0px)",duration:.2,ease:"power3.out"},(at||0)+i*0.1); });
  tl.to(ul,{scaleX:1,duration:.33,ease:"power2.out"},(at||0)+ws.length*0.1+0.05);
}
function pop(el,at,d){ gsap.set(el,{opacity:0,scale:.6}); tl.to(el,{opacity:1,scale:1,duration:d||.35,ease:"back.out(1.7)"},at); }
function slideUp(el,at,dist){ gsap.set(el,{opacity:0,y:dist||120}); tl.to(el,{opacity:1,y:0,duration:.45,ease:"power3.out"},at); }
function draw(path,at,d){ var L=path.getTotalLength(); gsap.set(path,{strokeDasharray:L,strokeDashoffset:L}); tl.to(path,{strokeDashoffset:0,duration:d||.5,ease:"power2.out"},at); }
function settle(){ var s=document.getElementById("stage"); if(s){ gsap.set(s,{scale:1.05}); tl.to(s,{scale:1,duration:.2,ease:"power2.out"},0);} }
function done(id){ settle(); window.__timelines[id]=tl; tl.seek(0); }
