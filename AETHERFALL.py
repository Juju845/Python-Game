# -*- coding: utf-8 -*-
"""AETHERFALL: THE LAST SIGNAL — Reforged 2D (pygame-ce)."""
from __future__ import annotations
import json, math, random
from pathlib import Path
import pygame

TITLE="AETHERFALL: THE LAST SIGNAL"
VERSION="3.0.0"
W,H=1280,720
WORLD=(3200,2300)
ROOT=Path(__file__).resolve().parent
AUDIO=ROOT/"assets"/"audio"
SAVE=Path.home()/".aetherfall_reforged.json"
C={"bg":(5,11,23),"panel":(9,23,39),"panel2":(13,36,55),"white":(225,241,249),
"muted":(115,150,169),"cyan":(75,218,255),"mint":(105,246,194),"gold":(255,197,104),
"pink":(220,125,190),"line":(42,91,116)}
ZONES=[
 {"name":"LEUCHTWÄLDER","x":0,"w":1080,"floor":(17,48,57),"accent":(80,240,205)},
 {"name":"VERSUNKENE STADT","x":1080,"w":1060,"floor":(23,39,65),"accent":(104,190,255)},
 {"name":"ASCHEEBENE","x":2140,"w":1060,"floor":(62,43,43),"accent":(255,187,115)}
]
def clamp(v,a,b): return max(a,min(b,v))
def dist(a,b): return math.hypot(a[0]-b[0],a[1]-b[1])

class Audio:
 def __init__(self):
  self.ok=False; self.muted=False; self.volume=.55; self.sounds={}
  try:
   pygame.mixer.init(frequency=44100,size=-16,channels=2,buffer=512); self.ok=True
   for name in ("button1","on","complete","beep_02","terminal_se","mission_clear_se","shield_regen_se","footstep00","footstep02","footstep06","footstep09"):
    for ext in (".ogg",".wav"):
     p=(AUDIO/"footsteps"/(name+".ogg")) if name.startswith("footstep") else (AUDIO/"sfx"/(name+ext))
     if p.exists():
      try: self.sounds[name]=pygame.mixer.Sound(str(p)); break
      except pygame.error: pass
   p=AUDIO/"music"/"sector.mp3"
   if p.exists():
    try: pygame.mixer.music.load(str(p)); pygame.mixer.music.set_volume(.22); pygame.mixer.music.play(-1)
    except pygame.error: pass
  except pygame.error: pass
 def play(self,n):
  if self.ok and not self.muted and n in self.sounds:
   try: self.sounds[n].set_volume(self.volume); self.sounds[n].play()
   except pygame.error: pass
 def set_volume(self,v):
  self.volume=clamp(v,0,1)
  if self.ok:
   try: pygame.mixer.music.set_volume(self.volume*.42)
   except pygame.error: pass
 def toggle(self):
  self.muted=not self.muted
  if self.ok: pygame.mixer.music.set_volume(0 if self.muted else self.volume*.42)

class Particle:
 def __init__(self,x,y,col):
  self.x=x; self.y=y; self.vx=random.uniform(-65,65); self.vy=random.uniform(-90,25)
  self.life=random.uniform(.5,1.1); self.total=self.life; self.r=random.randint(2,5); self.col=col
 def update(self,dt): self.x+=self.vx*dt; self.y+=self.vy*dt; self.life-=dt
 def draw(self,s,cam):
  if self.life>0: pygame.draw.circle(s,self.col,(int(self.x-cam[0]),int(self.y-cam[1])),max(1,int(self.r*self.life/self.total)))

class Game:
 def __init__(self):
  pygame.init(); self.screen=pygame.display.set_mode((W,H),pygame.RESIZABLE)
  pygame.display.set_caption(TITLE+" | v"+VERSION); self.clock=pygame.time.Clock(); self.audio=Audio()
  self.fonts={}; self.running=True; self.state="intro"; self.timer=0; self.camera=[0.,0.]
  self.keys=set(); self.mouse=(0,0); self.stars=[(random.randrange(W),random.randrange(H),random.choice((1,1,2))) for _ in range(150)]
  self.player={"x":500.,"y":1150.,"stamina":100.,"speed":245.,"walk":0.,"face":(1,0)}
  self.beacons=[
   {"id":0,"name":"Wurzelkern","pos":(440,430),"zone":0},
   {"id":1,"name":"Mooswarte","pos":(820,1770),"zone":0},
   {"id":2,"name":"Tiefenarchiv","pos":(1510,580),"zone":1},
   {"id":3,"name":"Himmelsantenne","pos":(1960,1770),"zone":1},
   {"id":4,"name":"Sonnenreaktor","pos":(2600,620),"zone":2},
   {"id":5,"name":"Echo-Turm","pos":(2860,1780),"zone":2}]
  self.memories=[
   {"id":0,"pos":(210,850),"title":"Der erste Morgen","text":"Als die Sterne näher kamen, verstummten die Maschinen."},
   {"id":1,"pos":(760,970),"title":"Eine leere Stadt","text":"Niemand ging fort. Die Stadt vergaß nur, wie man aufwacht."},
   {"id":2,"pos":(1240,1260),"title":"Das Archiv","text":"Die Erinnerung wurde in Licht gespeichert, damit sie nicht vergeht."},
   {"id":3,"pos":(1850,350),"title":"Die letzte Karte","text":"Jenseits der Asche liegt kein Ende. Nur eine Entscheidung."},
   {"id":4,"pos":(2320,1120),"title":"Wärme","text":"Ein kleines Licht kann eine ganze Welt verändern."},
   {"id":5,"pos":(3020,1020),"title":"Die Stimme","text":"Wenn du das hörst, ist das Signal bei dir angekommen."},
   {"id":6,"pos":(1130,1960),"title":"Der Hüter","text":"Wir haben nicht auf Rettung gewartet. Wir haben sie vorbereitet."},
   {"id":7,"pos":(2710,2030),"title":"Morgen","text":"Manchmal beginnt ein neuer Anfang mit einem einzigen Schritt."}]
  self.npcs=[{"pos":(590,1290),"name":"ECHO","line":"Ich habe auf jemanden gewartet, der das Licht zurückbringt."},
   {"pos":(1710,1060),"name":"ARCHIVIST","line":"Jede Erinnerung ist ein Teil des Weges."},
   {"pos":(2440,1440),"name":"WÄCHTER","line":"Das letzte Tor öffnet sich nur mit allen sechs Signalen."}]
  self.activated=set(); self.collected=set(); self.read=set(); self.obstacles=[]; self.decor=[]
  self.particles=[]; self.scan_t=0; self.banner=""; self.banner_t=0; self.tutorial_step=0
  self.tutorial_done=False; self.tutorial=True; self.show_fps=False; self.play_time=0; self.distance=0; self.footstep_t=0
  self.make_world(); self.load(quiet=True); self.load_settings()
 def font(self,n,b=False):
  k=(n,b)
  if k not in self.fonts:self.fonts[k]=pygame.font.SysFont("dejavusans",n,bold=b)
  return self.fonts[k]
 def text(self,s,t,p,n=18,col=None,anchor="topleft",bold=False):
  im=self.font(n,bold).render(str(t),True,col or C["white"]); r=im.get_rect(); setattr(r,anchor,p); s.blit(im,r); return r
 def panel(self,r,alpha=225):
  x,y,w,h=r; q=pygame.Surface((w,h),pygame.SRCALPHA); q.fill((*C["panel"],alpha)); self.screen.blit(q,(x,y))
  pygame.draw.rect(self.screen,C["line"],r,1,border_radius=9)
 def make_world(self):
  rng=random.Random(44); safe=[((500,1150),150)]+[(b["pos"],105) for b in self.beacons]+[(m["pos"],65) for m in self.memories]+[(n["pos"],75) for n in self.npcs]
  for _ in range(245):
   x=rng.randrange(70,WORLD[0]-70); y=rng.randrange(70,WORLD[1]-70)
   if any(dist((x,y),p)<r for p,r in safe):continue
   size=rng.randrange(16,50); self.obstacles.append({"rect":pygame.Rect(x-size,y-size,size*2,size*2),"kind":rng.choice(("rock","tree","crystal","ruin")),"size":size})
  for _ in range(1600):self.decor.append((rng.randrange(WORLD[0]),rng.randrange(WORLD[1]),rng.randrange(1,4),rng.randrange(3)))
 def notice(self,t,d=3):self.banner=t;self.banner_t=d
 def save_settings(self):
  data={"volume":self.audio.volume,"muted":self.audio.muted,"tutorial":self.tutorial,"show_fps":self.show_fps}
  try:
   p=Path.home()/".aetherfall_settings.json";tmp=p.with_suffix(".tmp");tmp.write_text(json.dumps(data,indent=2),encoding="utf-8");tmp.replace(p)
  except OSError:pass
 def load_settings(self):
  try:
   d=json.loads((Path.home()/".aetherfall_settings.json").read_text(encoding="utf-8"))
   self.audio.set_volume(float(clamp(float(d.get("volume",.55)),0,1)));self.audio.muted=bool(d.get("muted",False))
   self.tutorial=bool(d.get("tutorial",True));self.show_fps=bool(d.get("show_fps",False))
   if self.audio.ok:pygame.mixer.music.set_volume(0 if self.audio.muted else self.audio.volume*.42)
  except (OSError,ValueError,TypeError,json.JSONDecodeError):pass
 def save(self,quiet=False):
  data={"version":3,"player":{"x":self.player["x"],"y":self.player["y"]},"beacons":sorted(self.activated),
   "memories":sorted(self.collected),"read":sorted(self.read),"play_time":self.play_time,"tutorial_done":self.tutorial_done}
  try:
   tmp=SAVE.with_suffix(".tmp");tmp.write_text(json.dumps(data,indent=2),encoding="utf-8");tmp.replace(SAVE)
   if not quiet:self.notice("SPIELSTAND GESPEICHERT.");self.audio.play("on")
  except OSError:
   if not quiet:self.notice("SPEICHERN FEHLGESCHLAGEN.")
 def load(self,quiet=False):
  if not SAVE.exists():return
  try:
   d=json.loads(SAVE.read_text(encoding="utf-8"));p=d.get("player",{})
   self.player["x"]=clamp(float(p.get("x",500)),25,WORLD[0]-25);self.player["y"]=clamp(float(p.get("y",1150)),25,WORLD[1]-25)
   self.activated={int(i) for i in d.get("beacons",[]) if 0<=int(i)<6}
   self.collected={int(i) for i in d.get("memories",[]) if 0<=int(i)<8}
   self.read={int(i) for i in d.get("read",[]) if str(i).isdigit() and 0<=int(i)<8};self.play_time=max(0.0,float(d.get("play_time",0)));self.tutorial_done=bool(d.get("tutorial_done",False))
   if not quiet:self.notice("SPIELSTAND GELADEN.")
  except (OSError,ValueError,TypeError,json.JSONDecodeError):
   if not quiet:self.notice("Spielstand konnte nicht gelesen werden.")
 def nearest(self):
  p=(self.player["x"],self.player["y"]); a=[]
  a += [(dist(p,b["pos"]),"beacon",b) for b in self.beacons if b["id"] not in self.activated]
  a += [(dist(p,m["pos"]),"memory",m) for m in self.memories if m["id"] not in self.collected]
  a += [(dist(p,n["pos"]),"npc",n) for n in self.npcs]
  if len(self.activated)==6 and len(self.collected)==8:a.append((dist(p,(3100,1150)),"portal",{"name":"LETZTES TOR","pos":(3100,1150)}))
  return min(a,key=lambda z:z[0]) if a else None
 def interact(self):
  t=self.nearest()
  if not t or t[0]>92:self.notice("Kein Signal in Reichweite.");return
  _,kind,o=t
  if kind=="beacon":
   self.activated.add(o["id"]);self.audio.play("complete");self.notice("ENERGIEPUNKT AKTIVIERT  •  "+str(len(self.activated))+"/6")
   for _ in range(35):self.particles.append(Particle(*o["pos"],ZONES[o["zone"]]["accent"]))
   self.save(True)
  elif kind=="memory":
   self.collected.add(o["id"]);self.active_memory=o;self.state="memory";self.audio.play("terminal_se");self.save(True)
  elif kind=="npc":self.notice(o["name"]+": "+o["line"],5);self.audio.play("beep_02")
  elif kind=="portal":self.state="victory";self.audio.play("mission_clear_se");self.save(True)
 def scan(self):
  if self.scan_t>0:return
  self.scan_t=4.2;self.audio.play("beep_02");self.notice("PULSSCANNER AKTIV  •  Offene Signale markiert.")
 def move(self,dt):
  dx=int(pygame.K_d in self.keys or pygame.K_RIGHT in self.keys)-int(pygame.K_a in self.keys or pygame.K_LEFT in self.keys)
  dy=int(pygame.K_s in self.keys or pygame.K_DOWN in self.keys)-int(pygame.K_w in self.keys or pygame.K_UP in self.keys)
  if not(dx or dy):self.player["stamina"]=min(100,self.player["stamina"]+23*dt);return
  mag=math.hypot(dx,dy);dx/=mag;dy/=mag;p=self.player
  sprint=(pygame.K_LSHIFT in self.keys or pygame.K_RSHIFT in self.keys) and p["stamina"]>2
  speed=p["speed"]*(1.55 if sprint else 1)
  p["stamina"]=max(0,p["stamina"]-(27 if sprint else -16)*dt)
  ox,oy=p["x"],p["y"];nx=clamp(ox+dx*speed*dt,24,WORLD[0]-24);ny=clamp(oy+dy*speed*dt,24,WORLD[1]-24)
  box=pygame.Rect(nx-14,ny-12,28,24)
  if not any(o["rect"].colliderect(box) for o in self.obstacles):p["x"],p["y"]=nx,ny
  else:
   bx=pygame.Rect(nx-14,oy-12,28,24);by=pygame.Rect(ox-14,ny-12,28,24)
   if not any(o["rect"].colliderect(bx) for o in self.obstacles):p["x"]=nx
   if not any(o["rect"].colliderect(by) for o in self.obstacles):p["y"]=ny
  p["face"]=(dx,dy);p["walk"]+=dt*(12 if sprint else 8);self.distance+=speed*dt
  self.footstep_t-=dt
  if self.footstep_t<=0:
   self.audio.play(random.choice(("footstep00","footstep02","footstep06","footstep09")))
   self.footstep_t=.36 if sprint else .48
 def update(self,dt):
  self.timer+=dt
  if self.state=="intro" and self.timer>7:self.state="menu";self.timer=0
  if self.state!="playing":return
  self.play_time+=dt;self.move(dt);self.scan_t=max(0,self.scan_t-dt);self.banner_t=max(0,self.banner_t-dt)
  self.camera[0]=clamp(self.player["x"]-self.screen.get_width()/2,0,WORLD[0]-self.screen.get_width())
  self.camera[1]=clamp(self.player["y"]-self.screen.get_height()/2,0,WORLD[1]-self.screen.get_height())
  for p in self.particles:p.update(dt)
  self.particles=[p for p in self.particles if p.life>0]
  if self.play_time%45<dt:self.save(True)
  if self.tutorial and not self.tutorial_done:
   if self.tutorial_step==0 and self.distance>80:self.tutorial_step=1
   elif self.tutorial_step==1 and self.scan_t>0:self.tutorial_step=2
   elif self.tutorial_step==2 and self.activated:self.tutorial_step=3
   elif self.tutorial_step==3 and self.collected:self.tutorial_step=4
  if self.tutorial_step>=4:self.tutorial_done=True
 def draw_world(self):
  s=self.screen;w,h=s.get_size();cx,cy=self.camera;s.fill(C["bg"])
  for z in ZONES:
   r=pygame.Rect(z["x"]-cx,0,z["w"],WORLD[1]);pygame.draw.rect(s,z["floor"],r)
  for x,y,size,k in self.decor:
   sx,sy=int(x-cx),int(y-cy)
   if -6<sx<w+6 and -6<sy<h+6:
    col=((39,102,93),(46,87,117),(118,87,69))[k];pygame.draw.circle(s,col,(sx,sy),size)
  for x in (1080,2140):pygame.draw.line(s,(85,132,151),(x-cx,0),(x-cx,h),2)
  for o in self.obstacles:
   r=o["rect"].move(-cx,-cy)
   if not r.colliderect(s.get_rect()):continue
   x,y=r.center;z=o["size"];k=o["kind"];pygame.draw.ellipse(s,(4,14,24),(r.x+4,r.y+z*.55,r.w-4,z*.65))
   if k=="rock":
    pygame.draw.polygon(s,(57,78,91),[(x-z,y+z//2),(x-z//2,y-z//2),(x+z//3,y-z),(x+z,y+z//3),(x,y+z)])
    pygame.draw.line(s,(106,140,151),(x-z//2,y-z//2),(x+z//3,y-z),2)
   elif k=="tree":
    pygame.draw.line(s,(31,63,61),(x,y+z),(x,y-z),max(5,z//3));pygame.draw.circle(s,(26,88,78),(x,y-z),z);pygame.draw.circle(s,(55,137,119),(x-z//3,y-z-z//4),z//2)
   elif k=="crystal":
    pygame.draw.polygon(s,(39,126,139),[(x-z//2,y+z//2),(x-z//3,y-z),(x,y-z*1.3),(x+z//2,y+z//2)]);pygame.draw.line(s,(117,233,238),(x,y-z),(x,y+z//3),2)
   else:
    pygame.draw.rect(s,(53,74,89),r,border_radius=4);pygame.draw.rect(s,(95,135,150),r,2,border_radius=4)
  for m in self.memories:
   x,y=m["pos"];sx,sy=int(x-cx),int(y-cy)
   if -25<sx<w+25 and -25<sy<h+25:
    col=(65,100,111) if m["id"] in self.collected else (176,130,255)
    pygame.draw.circle(s,col,(sx,sy),13+int(2*math.sin(pygame.time.get_ticks()/260)),1)
    pygame.draw.polygon(s,col,[(sx,sy-9),(sx+7,sy),(sx,sy+9),(sx-7,sy)])
  for b in self.beacons:
   x,y=b["pos"];sx,sy=int(x-cx),int(y-cy);col=(82,230,190) if b["id"] in self.activated else ZONES[b["zone"]]["accent"]
   pygame.draw.circle(s,(10,30,43),(sx,sy+13),27);pygame.draw.circle(s,col,(sx,sy),19,2);pygame.draw.circle(s,col,(sx,sy),6)
   pygame.draw.line(s,col,(sx,sy-33),(sx,sy-17),3)
  for n in self.npcs:
   x,y=n["pos"];sx,sy=int(x-cx),int(y-cy)
   pygame.draw.ellipse(s,(4,12,22),(sx-14,sy+12,28,10));pygame.draw.circle(s,(225,191,148),(sx,sy-7),10)
   pygame.draw.rect(s,(55,133,156),(sx-10,sy+2,20,20),border_radius=6);pygame.draw.circle(s,C["cyan"],(sx,sy-8),3)
  px,py=int(self.player["x"]-cx),int(self.player["y"]-cy);bob=math.sin(self.player["walk"])*2 if self.player["walk"] else 0
  pygame.draw.ellipse(s,(3,10,19),(px-18,py+13,36,13));pygame.draw.rect(s,(26,59,82),(px-12,py-5+bob,24,27),border_radius=8)
  pygame.draw.circle(s,(220,202,177),(px,py-13+bob),10);pygame.draw.rect(s,(83,224,234),(px-7,py-18+bob,14,5),border_radius=2)
  fx,fy=self.player["face"];pygame.draw.line(s,C["cyan"],(px+fx*7,py-13+fy*5+bob),(px+fx*14,py-13+fy*8+bob),3)
  for p in self.particles:p.draw(s,self.camera)
  if self.scan_t>0:
   pygame.draw.circle(s,C["cyan"],(px,py),int(460*(1-self.scan_t/4.2)),2)
   for b in self.beacons:
    if b["id"] not in self.activated:pygame.draw.circle(s,C["gold"],(int(b["pos"][0]-cx),int(b["pos"][1]-cy)),24,2)
   for m in self.memories:
    if m["id"] not in self.collected:pygame.draw.circle(s,C["pink"],(int(m["pos"][0]-cx),int(m["pos"][1]-cy)),18,2)
  x,y=3100-cx,1150-cy;portal_col=C["cyan"] if len(self.activated)==6 and len(self.collected)==8 else (76,105,120)
  pygame.draw.ellipse(s,(28,75,94),(x-40,y-68,80,136),4);pygame.draw.ellipse(s,portal_col,(x-30,y-58,60,116),2)
 def draw_hud(self):
  s=self.screen;w,h=s.get_size();self.panel((18,18,310,100),210)
  self.text(s,"EXPEDITION  /  AETHERFALL",(34,30),13,C["cyan"],bold=True)
  self.text(s,f"Signale  {len(self.activated)}/6",(34,56),17)
  self.text(s,f"Erinnerungen  {len(self.collected)}/8",(34,80),15,C["muted"])
  self.panel((w-250,18,232,70),210);self.text(s,"ENERGIE",(w-232,30),12,C["muted"])
  pygame.draw.rect(s,(28,52,67),(w-232,54,190,10),border_radius=5)
  pygame.draw.rect(s,C["mint"],(w-232,54,190*self.player["stamina"]/100,10),border_radius=5)
  zone=next((z["name"] for z in ZONES if z["x"]<=self.player["x"]<z["x"]+z["w"]),"RAND")
  self.text(s,zone,(w//2,20),13,C["white"],"midtop",True)
  t=self.nearest()
  if t and t[0]<170:
   self.panel((w//2-180,h-94,360,62),220);self.text(s,"E  UNTERSUCHEN" if t[0]<92 else "SIGNAL IN DER NÄHE",(w//2,h-83),13,C["cyan"],"midtop",True)
   self.text(s,t[2].get("name",t[2].get("title","")),(w//2,h-59),17,C["white"],"midtop")
  if self.banner_t>0:
   self.panel((w//2-300,90,600,42),230);self.text(s,self.banner,(w//2,111),15,C["white"],"center")
  if self.tutorial and not self.tutorial_done and self.tutorial_step<4:
   tips=["Bewege dich mit WASD oder den Pfeiltasten.","Drücke Q, um den Puls-Scanner zu verwenden.","Finde einen Energiepunkt und drücke E.","Sammle eine Erinnerung, um mehr zu erfahren."]
   self.panel((18,h-94,420,70),225);self.text(s,"ERSTE SCHRITTE",(34,h-80),12,C["gold"],bold=True);self.text(s,tips[self.tutorial_step],(34,h-55),15)
  if self.show_fps:self.text(s,f"{self.clock.get_fps():.0f} FPS",(w-12,h-12),12,C["mint"],"bottomright")
 def menu(self):
  s=self.screen;w,h=s.get_size();s.fill(C["bg"])
  for x,y,z in self.stars:pygame.draw.circle(s,(35,83,111),(x%w,y%h),z)
  for r in range(3):pygame.draw.circle(s,(20,73,96),(w//2,h//2-100),100+r*46,1)
  self.text(s,"AETHERFALL",(w//2,h*.20),54,C["white"],"midtop",True)
  self.text(s,"THE LAST SIGNAL",(w//2,h*.20+66),17,C["cyan"],"midtop",True)
  self.text(s,"EINE WELT. SECHS SIGNALE. DEINE ENTSCHEIDUNG.",(w//2,h*.20+105),13,C["muted"],"midtop")
  for i,label in enumerate(("NEUE EXPEDITION","FORTSETZEN","EINSTELLUNGEN","STEUERUNG","CREDITS","BEENDEN")):
   yy=int(h*.48+i*47);r=pygame.Rect(w//2-150,yy,300,38);hover=r.collidepoint(self.mouse)
   pygame.draw.rect(s,C["panel2"] if hover else C["panel"],r,border_radius=7);pygame.draw.rect(s,C["cyan"] if hover else C["line"],r,1,border_radius=7)
   self.text(s,label,(w//2,yy+19),15,C["white"] if hover else C["muted"],"center",True)
  self.text(s,"VERSION "+VERSION+"  •  NORTHSTAR INTERACTIVE",(w//2,h-25),11,C["muted"],"midbottom")
 def overlay(self,title,lines):
  w,h=self.screen.get_size();self.panel((w//2-310,h//2-220,620,440),245)
  self.text(self.screen,title,(w//2,h//2-185),28,C["cyan"],"midtop",True)
  for i,line in enumerate(lines):self.text(self.screen,line,(w//2,h//2-125+i*30),16,C["white"],"midtop")
  self.text(self.screen,"ESC  ZURÜCK",(w//2,h//2+175),13,C["muted"],"midtop")
 def draw(self):
  if self.state in ("menu","intro","settings","controls","credits"):self.menu()
  else:self.draw_world();self.draw_hud()
  if self.state=="intro":
   s=self.screen;w,h=s.get_size();s.fill(C["bg"])
   for x,y,z in self.stars:pygame.draw.circle(s,(45,103,133),(x%w,y%h),z)
   self.text(s,"NORTHSTAR INTERACTIVE",(w//2,h*.39),14,C["muted"],"midtop")
   self.text(s,"AETHERFALL",(w//2,h*.45),58,C["white"],"midtop",True)
   self.text(s,"THE LAST SIGNAL",(w//2,h*.45+70),18,C["cyan"],"midtop",True)
   self.text(s,"DAS SIGNAL IST NICHT ERLOSCHEN.",(w//2,h*.45+125),14,C["muted"],"midtop")
   self.text(s,"LEERTASTE  •  ÜBERSPRINGEN",(w//2,h*.86),12,C["muted"],"midtop")
  elif self.state=="settings":self.overlay("EINSTELLUNGEN",[f"Lautstärke: {int(self.audio.volume*100)}%  (Pfeiltasten)",f"Musik & Sounds: {'AN' if not self.audio.muted else 'AUS'}  (M)",f"Tutorial: {'AN' if self.tutorial else 'AUS'}  (T)","F11: Vollbild"])
  elif self.state=="controls":self.overlay("STEUERUNG",["WASD / Pfeile — Bewegen","SHIFT — Sprinten","E — Interagieren","Q — Puls-Scanner","TAB — Expeditionslog","M — Karte","J — Archiv","F5 — Speichern","F3 — FPS","ESC — Pause"])
  elif self.state=="credits":self.overlay("CREDITS",["Konzept, Code und prozedurale Grafik: Northstar Interactive","Musik und Soundeffekte: AUDIO_CREDITS.md","Engine: Python + pygame-ce","Danke fürs Spielen."])
  elif self.state=="paused":self.overlay("PAUSE",["Deine Expedition ist angehalten.","ENTER — Weiter","F5 — Speichern","H — Hauptmenü"])
  elif self.state=="memory":self.overlay(self.active_memory["title"],[self.active_memory["text"],"","ENTER oder ESC — Schließen"])
  elif self.state=="inventory":self.overlay("EXPEDITIONSLOG",[f"Energiepunkte: {len(self.activated)}/6",f"Erinnerungen: {len(self.collected)}/8","Ziel 1: Alle sechs Signalpunkte aktivieren.","Ziel 2: Alle acht Erinnerungen finden.","Ziel 3: Das Tor im Osten erreichen.",f"Erkundete Strecke: {self.distance/1000:.1f} km",f"Expeditionszeit: {int(self.play_time//60):02d}:{int(self.play_time%60):02d}","Fortschritt wird automatisch gespeichert."])
  elif self.state=="archive":
   lines=[f"{m['id']+1}. {m['title']}: {m['text']}" for m in self.memories if m["id"] in self.collected]
   self.overlay("ERINNERUNGSARCHIV",lines or ["Noch keine Erinnerungen geborgen.","Suche nach violett leuchtenden Fragmenten."])
  elif self.state=="map":self.overlay("KARTENÜBERSICHT",[f"Position: {int(self.player['x'])}, {int(self.player['y'])}","LEUCHTWÄLDER — Westen (0–1080)","VERSUNKENE STADT — Zentrum (1080–2140)","ASCHEEBENE — Osten (2140–3200)","Gelb = Signalpunkte, Violett = Erinnerungen.","Q startet den Puls-Scanner."])
  elif self.state=="victory":self.overlay("DAS SIGNAL LEBT",["Du hast alle sechs Energiepunkte reaktiviert.",f"Erinnerungen geborgen: {len(self.collected)}/8","Die Welt beginnt sich zu erinnern.","Danke, dass du AETHERFALL gespielt hast.","ENTER — Neue Expedition"])
 def start_new(self):
  self.player.update({"x":500.,"y":1150.,"stamina":100.,"walk":0.});self.activated=set();self.collected=set();self.read=set();self.play_time=0;self.distance=0
  self.tutorial_step=0;self.tutorial_done=False;self.state="playing";self.notice("WILLKOMMEN AUF AETHERFALL. Folge den Signalen.",5);self.save(True)
 def click_menu(self,pos):
  w,h=self.screen.get_size()
  for i,key in enumerate(("new","continue","settings","controls","credits","quit")):
   if pygame.Rect(w//2-150,int(h*.48+i*47),300,38).collidepoint(pos):
    self.audio.play("button1")
    if key=="new":self.start_new()
    elif key=="continue":self.load();self.state="playing"
    elif key in ("settings","controls","credits"):self.state=key
    else:self.running=False
    return
 def event(self,e):
  if e.type==pygame.QUIT:self.running=False
  elif e.type==pygame.MOUSEMOTION:self.mouse=e.pos
  elif e.type==pygame.VIDEORESIZE:self.screen=pygame.display.set_mode(e.size,pygame.RESIZABLE)
  elif e.type==pygame.MOUSEBUTTONDOWN and e.button==1 and self.state=="menu":self.click_menu(e.pos)
  elif e.type==pygame.KEYDOWN:
   self.keys.add(e.key)
   if self.state=="intro" and e.key in (pygame.K_SPACE,pygame.K_RETURN):self.state="menu";self.timer=0
   elif e.key==pygame.K_F11:pygame.display.toggle_fullscreen()
   elif self.state=="menu":
    if e.key==pygame.K_RETURN:self.start_new()
    elif e.key==pygame.K_ESCAPE:self.running=False
   elif self.state=="playing":
    if e.key==pygame.K_ESCAPE:self.state="paused"
    elif e.key==pygame.K_e:self.interact()
    elif e.key==pygame.K_q:self.scan()
    elif e.key==pygame.K_F5:self.save()
    elif e.key==pygame.K_F3:self.show_fps=not self.show_fps;self.save_settings()
    elif e.key==pygame.K_TAB:self.state="inventory"
    elif e.key==pygame.K_m:self.state="map"
    elif e.key==pygame.K_j:self.state="archive"
    elif e.key==pygame.K_t:self.tutorial=not self.tutorial;self.save_settings()
    elif e.key==pygame.K_h:self.state="menu"
   elif self.state in ("paused","inventory","archive","map","memory"):
    if self.state=="paused" and e.key==pygame.K_F5:self.save()
    elif self.state=="paused" and e.key==pygame.K_h:self.state="menu";self.save(True)
    elif e.key in (pygame.K_ESCAPE,pygame.K_RETURN,pygame.K_TAB,pygame.K_m,pygame.K_j):
     was_memory=self.state=="memory";self.state="playing"
     if was_memory:self.read.add(self.active_memory["id"]);self.save(True)
   elif self.state in ("settings","controls","credits"):
    if e.key==pygame.K_ESCAPE:self.state="menu"
    elif self.state=="settings":
     if e.key in (pygame.K_LEFT,pygame.K_DOWN):self.audio.set_volume(self.audio.volume-.05);self.save_settings()
     elif e.key in (pygame.K_RIGHT,pygame.K_UP):self.audio.set_volume(self.audio.volume+.05);self.save_settings()
     elif e.key==pygame.K_m:self.audio.toggle();self.save_settings()
     elif e.key==pygame.K_t:self.tutorial=not self.tutorial;self.save_settings()
   elif self.state=="victory" and e.key==pygame.K_RETURN:self.start_new()
  elif e.type==pygame.KEYUP:self.keys.discard(e.key)
 def run(self):
  while self.running:
   dt=min(self.clock.tick(60)/1000,.04)
   for e in pygame.event.get():self.event(e)
   self.update(dt)
   if self.state=="playing" and len(self.activated)==6 and dist((self.player["x"],self.player["y"]),(3100,1150))<85:
    self.state="victory";self.audio.play("mission_clear_se")
   self.draw();pygame.display.flip()
  self.save(True);pygame.quit()

if __name__=="__main__":
 try:Game().run()
 except Exception:
  import traceback;traceback.print_exc()
  try:pygame.quit()
  except Exception:pass
  input("AETHERFALL wurde beendet. Enter zum Schließen...")
