"""Bubble Surf story mode. All effects stay inside this drawing area."""
from pathlib import Path
from math import sin
from time import monotonic
from functools import lru_cache
import cairo
import gi
gi.require_version("Gst","1.0")
from applecy_ui import Gtk, icon_pixels, animations_enabled
from gi.repository import Gdk, GdkPixbuf, GLib, Gst
from applecy_state import load, save
from averon_coast import shore, corridor
from averon_story import Hall, DAYS, NAMES, RULES, Shift, RESULTS
from averon_islands import Coast, DIRS, PLACES, PORTS, SCRAPS, district
from averon_village import draw_world

ROOT = Path('/usr/share/applecy/bay')
SAVE = 'bay-postcards.json'
INK, CREAM, MINT, HONEY = '122348','fff4ce','81f1dc','ffcb58'
FLAVORS = ('ff7790','6ddbbb','f9c447','a489ff')
LABELS = ('Ягода','Мята','Манго','Слива')
Gst.init(None)


class Audio:
    def __init__(self):
        self.handlers = {}
        self.layers = {}
        self.muted = False
        self.paused = False

    def change(self,slot,path=None,volume=.25,loop=True):
        if slot in self.layers:
            old,player = self.layers[slot]
            if old==path and loop:
                return
            player.set_state(Gst.State.NULL)
            bus=player.get_bus()
            bus.disconnect(self.handlers.pop(slot))
            bus.remove_signal_watch()
            del self.layers[slot]
        if not path:
            return
        player=Gst.ElementFactory.make("playbin")
        if not player:
            return
        player.props.uri = path.as_uri()
        player.props.volume = volume
        player.props.mute = self.muted
        bus = player.get_bus()
        bus.add_signal_watch()
        def message(_,msg):
            if msg.type==Gst.MessageType.EOS and loop:
                player.seek_simple(Gst.Format.TIME,Gst.SeekFlags.FLUSH,0)
            elif msg.type in (Gst.MessageType.ERROR,Gst.MessageType.EOS):
                if self.layers.get(slot)==(path,player):
                    self.change(slot)
        self.handlers[slot]=bus.connect("message",message)
        self.layers[slot]=(path,player)
        player.set_state(Gst.State.PAUSED if self.paused else Gst.State.PLAYING)

    def sync(self):
        for _,player in self.layers.values():
            player.props.mute=self.muted
            player.set_state(Gst.State.PAUSED if self.paused else Gst.State.PLAYING)

    def clear(self):
        for slot in list(self.layers):
            self.change(slot)


@lru_cache(None)
def rgb(code):
    return tuple(i/255 for i in bytes.fromhex(code))


def paint(c,code,alpha=1):
    c.set_source_rgba(*rgb(code),alpha)


def rect(c,x,y,w,h,code,alpha=1):
    paint(c,code,alpha)
    c.rectangle(x,y,w,h)
    c.fill()


def panel(c,x,y,w,h,fill=INK,border=CREAM):
    for d,col in ((3,'07102b'),(0,border),(-3,fill)):
        rect(c,x-d,y+4-d,w+2*d,h-8+2*d,col)
        rect(c,x+4-d,y-d,w-8+2*d,h+2*d,col)


def text(c,s,x,y,n=19,tint=CREAM,center=False,width=900):
    c.select_font_face('DejaVu Sans',0,cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(n)
    size=c.text_extents(s).x_advance
    if size>width:
        c.set_font_size(n*width/size)
        size=width
    paint(c,tint)
    c.move_to(round(x-size/2 if center else x),y)
    c.show_text(s)


def lines(c,s,x,y,width,n=20):
    c.set_font_size(n)
    line=''
    for word in s.split():
        if line and c.text_extents(line+' '+word).x_advance>width:
            text(c,line,x,y,n)
            line=''
            y+=n+7
        line=(line+' '+word).strip()
    text(c,line,x,y,n)


@lru_cache(None)
def asset(name):
    return cairo.ImageSurface.create_from_png(str(ROOT/name))


def stamp(c,im,x,y,w,h,source=None):
    a,b,u,v = source or (0,0,im.get_width(),im.get_height())
    c.save()
    c.rectangle(x,y,w,h)
    c.clip()
    c.translate(x,y)
    c.scale(w/u,h/v)
    c.set_source_surface(im,-a,-b)
    c.get_source().set_filter(cairo.FILTER_BILINEAR)
    c.paint()
    c.restore()


@lru_cache(None)
def portrait(i,broken):
    # Rasterize once at cartridge resolution, then upscale with nearest-neighbour sampling.
    out=cairo.ImageSurface(cairo.FORMAT_ARGB32,96,96)
    source=[(0,0,625,607),(635,0,626,607),(0,624,626,623),(635,610,626,637)][i]
    if broken:
        source=(i%2*627,i//2*625,625,620)
    stamp(cairo.Context(out),asset('masks.png' if broken else 'friends.png'),0,0,96,96,source)
    return out


def pixel(c,im,x,y,w,h):
    c.save()
    c.translate(int(x),int(y))
    c.scale(w/im.get_width(),h/im.get_height())
    c.set_source_surface(im)
    c.get_source().set_filter(cairo.FILTER_NEAREST)
    c.paint()
    c.restore()


def friend(c,i,x,y,size,broken=False):
    pixel(c,portrait(i,broken),x,y,size,size)


def bubble(c,x,y,size,mood='idle'):
    stamp(c,asset('../mascot/'+mood+'.png'),x,y,size,size)


class Bay:
    def __init__(self,arcade,arc_title):
        self.arc_title=arc_title
        self.arcade=arcade
        self.pause_count=0
        self.photo=None
        self.event=None
        self.blip=None
        self.revealed=False
        self.audio=Audio()
        self.window=Gtk.Window(title='Bubble Surf  ·  H-main')
        self.window.set_default_size(960,540)
        self.window.set_size_request(640,360)
        self.window.set_icon(icon_pixels('surf',48))
        self.view=Gtk.DrawingArea()
        self.window.add(self.view)
        self.view.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.POINTER_MOTION_MASK)
        self.view.connect("draw",self.draw)
        self.view.connect("button-press-event",self.click)
        self.view.connect("motion-notify-event",self.motion)
        self.window.connect('key-press-event',self.key)
        self.window.connect('key-release-event',self.release)
        self.window.connect('focus-out-event',self.blur)
        self.window.connect('destroy',self.close)
        self.fast=animations_enabled()
        self.time=self.elapsed=self.direction=self.cursor=self.idle=0
        self.last=monotonic()
        self.controls=[]
        self.paused=self.failed=self.closed=False
        self.dialog_time=0
        self.pending=None
        self.mode='home'
        self.finished=False
        self.slot=0
        self.album=[]
        self.stars=[]
        data=load(SAVE,{})
        marks=data.get('scraps',[])
        self.scraps={i for i in marks if type(i)==int and 0<=i<12} if isinstance(marks,list) else set()
        slot=data.get('slot',0)
        choices=data.get('album',[])
        scores=data.get('stars',[])
        if (type(slot)==int and 0<=slot<=36 and isinstance(choices,list)
                and isinstance(scores,list) and len(choices)==slot//3 and len(scores)==slot
                and all(type(i)==int and i in (0,1) for i in choices)
                and all(type(i)==int and 0<=i<=3 for i in scores)):
            self.slot,self.album,self.stars=slot,choices,scores
            self.finished=slot==36 and data.get('finished') is True
        self.soft=data.get('soft') is True or not self.fast
        self.audio.muted=data.get('muted') is True
        self.mix()
        self.window.show_all()
        GLib.timeout_add(33,self.tick)

    @property
    def day(self):
        return min(11,self.slot//3)

    @property
    def task(self):
        return DAYS[self.day][2+self.slot%3]

    def store(self):
        self.failed=not save(SAVE,dict(slot=self.slot,album=self.album,stars=self.stars,
                                       scraps=sorted(self.scraps),finished=self.finished,soft=self.soft,muted=self.audio.muted))

    def mix(self):
        a=self.audio
        if self.mode=='fault':
            a.clear()
            if self.soft:
                return
            a.change('voice',ROOT/'side-b.ogg',.72,False)
            return
        if self.mode in ('restart','interlude'):
            a.clear()
            return
        music=ROOT.parent/'music'
        track=ROOT/'bossa.ogg'
        if self.mode not in ('home','confirm','credits','album','tape'):
            if self.mode=='end':
                track=music/'floating-cities.ogg'
            elif self.task[0]=='echo' and self.mode=='game':
                track=None
            elif self.day>=10:
                track=None
            elif self.day>=8:
                track=music/'dreams-become-real.ogg'
            elif self.day in (3,6):
                track=music/'dream-culture.ogg'
            elif (self.task[0],self.mode) in (('pairs','game'),('route','coast')):
                track=ROOT/'waves.ogg'
        a.change('music',track,.19)
        a.change('sea',ROOT/'shore.ogg',.13 if track else .26)

    def enter(self,mode,returning=False):
        self.dialog_time=0
        self.event=None
        self.blip=None
        self.revealed=False
        self.audio.change('chatter')
        self.audio.change('air')
        if mode=='coast' and not returning:
            self.coast=Coast(self.slot,self.album,self.scraps,self.soft)
        self.mode=mode
        self.controls=[]
        self.elapsed=self.idle=self.direction=self.cursor=0
        self.last=monotonic()
        self.mix()
        self.view.queue_draw()

    def resume(self):
        if self.finished:
            self.enter('end')
        elif self.slot==36:
            self.hall=Hall(self.album)
            self.enter('hall')
        else:
            self.enter('intro' if self.slot%3==0 else 'coast')

    def next(self):
        if self.mode=='home':
            self.resume()
        elif self.mode in ('intro','brief','reply') and not self.revealed and self.elapsed<self.dialog_time:
            self.revealed=True
            self.audio.change('chatter')
        elif self.mode=='intro':
            self.enter('coast')
        elif self.mode=='coast':
            if not self.coast.cut:
                self.arrive(self.coast.use())
        elif self.mode=='brief':
            if self.task[0]=='route':
                self.coast.stop()
                self.enter('coast',returning=True)
            else:
                self.round=Shift(self.task[0],self.day)
                self.enter('game')
        elif self.mode=='result':
            if self.slot%3==2:
                self.enter('choice')
            else:
                self.commit()
        elif self.mode=='reply':
            self.commit()
        elif self.mode=='tape':
            self.enter('album')
        elif self.mode in ('end','credits','confirm'):
            self.enter('home')

    def choose(self,i):
        self.pending=i
        self.enter('reply')

    def commit(self):
        self.stars.append(self.rating)
        if self.slot%3==2:
            self.album.append(self.pending)
        self.slot+=1
        self.store()
        self.resume()

    def reset(self):
        self.pause_count=0
        self.photo=None
        self.scraps.clear()
        self.album,self.stars,self.slot,self.finished=[],[],0,False
        self.store()
        self.resume()

    def close(self,*_):
        self.closed=True
        self.audio.clear()
        Gtk.main_quit()

    def surf(self):
        self.closed=True
        self.audio.clear()
        self.window.hide()
        self.runner=self.arcade()

    def pause(self):
        self.paused=not self.paused
        if self.mode=='coast':
            self.coast.stop()
        if self.paused and self.mode in ('coast','game'):
            self.pause_count+=1
        self.direction=self.idle=0
        self.audio.paused=self.paused
        self.audio.sync()
        self.controls=[]
        self.last=monotonic()
        self.view.queue_draw()

    def menu(self):
        if self.paused:
            self.pause()
        self.audio.clear()
        self.enter('home')

    def mute(self):
        self.audio.muted=not self.audio.muted
        self.audio.sync()
        self.store()

    def blur(self,*_):
        self.direction=0
        if not self.paused and self.mode in ('coast','game','hall','interlude','fault'):
            self.pause()
        return False

    def tick(self):
        if self.closed:
            return False
        now=monotonic()
        dt=min(.12,now-self.last)
        self.last=now
        if self.paused:
            return True
        self.time+=dt
        self.elapsed+=dt
        if self.mode=='interlude':
            if not self.sounded and self.elapsed>=1.15:
                self.sounded=True
                if not self.soft:
                    self.audio.change('effect',ROOT/(self.event[1]+'.ogg'),.25,False)
            if self.elapsed>=4.8:
                self.audio.clear()
                self.enter('result')
        elif self.mode=='coast':
            w=self.coast
            was=w.cut
            veiled=w.veil
            event=w.step(dt)
            if veiled!=w.veil:
                if w.veil:
                    self.audio.clear()
                    self.audio.change('air',ROOT/'wind.ogg',.22)
                else:
                    self.audio.change('air')
                    self.mix()
            if was and not w.cut:
                self.audio.change('effect')
                self.mix()
            self.arrive(event)
        elif self.mode=='game':
            self.idle+=dt
            if self.idle>=15:
                self.pause()
                return True
            r=self.round
            r.step(dt,self.direction)
            note=r.flash()
            if note!=r.note and note>=0:
                self.tone(note)
            r.note=note
            if r.score>=r.goal:
                self.rating=3 if r.errors<=1 else 2 if r.errors<=5 else 1
                self.aftermath()
        elif self.mode=='fault' and self.elapsed>=20:
            self.enter('restart')
        elif self.mode=='restart' and self.elapsed>=3:
            self.finished=True
            self.store()
            self.enter('end')
        self.view.queue_draw()
        return True

    def tone(self,i):
        self.audio.change('fx',ROOT/f'note-{i}.ogg',.32,False)

    def hit(self,i):
        r=self.round
        self.idle=0
        old=r.score
        if r.kind in ('cone','echo') and not r.playing() and not r.cool:
            self.tone(i)
        r.hit(i)
        if r.score>old:
            self.tone(3)

    def point(self,e):
        w,h=self.view.get_allocated_width(),self.view.get_allocated_height()
        s=min(w/960,h/540)
        return (e.x-w/2)/s+480,(e.y-h/2)/s+270

    def motion(self,_,e):
        if self.mode=='game' and not self.paused and self.round.kind=='signal':
            x,y=self.point(e)
            if 150<y<380:
                self.round.needle=min(1,max(0,(x-170)/620))
                self.idle=0

    def click(self,_,e):
        if e.button!=1 or e.type!=Gdk.EventType.BUTTON_PRESS:
            return
        x,y=self.point(e)
        for left,top,w,h,action in reversed(self.controls):
            if left<=x<=left+w and top<=y<=top+h:
                action()
                return
        if not self.paused and self.mode=='coast' and not self.coast.cut and 0<=x<960 and 0<=y<540:
            _,_,left,top=self.coast.camera()
            self.coast.click((int((left+x/3)//16),int((top+y/3)//16)))
        if not self.paused and self.mode=='game' and self.round.kind=='fish':
            self.hit(0)

    @staticmethod
    def key_name(e):
        k=Gdk.keyval_name(e.keyval) or ''
        return dict(w='Up',a='Left',s='Down',d='Right',cyrillic_tse='Up',
                    cyrillic_ef='Left',cyrillic_yeru='Down',cyrillic_ve='Right').get(k.lower(),k)

    def release(self,_,e):
        k=self.key_name(e)
        if self.mode=='coast' and k in self.coast.keys:
            self.coast.keys.remove(k)
        if k in ('Left','Right'):
            self.direction=0

    def key(self,_,e):
        k=self.key_name(e)
        if k=='F11':
            if self.window.get_window().get_state() & Gdk.WindowState.FULLSCREEN:
                self.window.unfullscreen()
            else:
                self.window.fullscreen()
        elif k in ('m','M','Cyrillic_softsign'):
            self.mute()
        elif k=='Escape':
            if self.mode=='home':
                self.window.destroy()
            elif self.mode in ('credits','confirm','album'):
                self.menu()
            else:
                self.pause()
        elif self.paused:
            if k in ('Return','space'):
                self.pause()
        elif self.mode=='coast' and k in DIRS:
            self.coast.press(k)
        elif self.mode=='hall' and k in ('Left','Up','Right','Down'):
            self.walk(('Left','Up','Right','Down').index(k))
        elif self.mode=='choice' and k in ('1','2'):
            self.choose(int(k)-1)
        elif self.mode=='game':
            r=self.round
            self.idle=0
            if k in ('1','2','3','4') and r.kind in ('cone','echo'):
                self.hit(int(k)-1)
            if k in ('Return','space') and r.kind in ('fish','pairs'):
                self.hit(self.cursor)
            if k in ('Left','Right','Up','Down'):
                stride=4
                delta=dict(Left=-1,Right=1,Up=-stride,Down=stride)[k]
                if r.kind=='pairs':
                    self.cursor=(self.cursor+delta)%12
                elif r.kind=='signal' and abs(delta)==1:
                    self.direction=delta
        elif k in ('Return','space'):
            self.next()
        return True

    def draw(self,area,c):
        w,h=area.get_allocated_width(),area.get_allocated_height()
        s=min(w/960,h/540)
        paint(c,'050c23')
        c.paint()
        c.translate((w-960*s)/2,(h-540*s)/2)
        c.scale(s,s)
        c.rectangle(0,0,960,540)
        c.clip()
        self.controls=[]
        self.c=c
        day=DAYS[self.day]
        mode=self.mode
        t=self.time if self.fast else 0
        bob=sin(t*2.6)*4
        room=RULES[self.task[0]][0]
        if mode in ('home','credits','confirm','end'):
            room=0 if mode!='end' or self.album[-1]==1 else 3
        elif mode in ('choice','reply','fault','restart'):
            room=3
        altered=self.day>=10 and mode in ('game','brief','reply','choice','result') and not self.soft
        if mode not in ('coast','fault','hall','restart'):
            pixel(c,shore(room,altered,int(t*2)%4),0,0,960,540)
        if mode not in ('coast','hall') and room in (0,3):
            for i in range(30):
                rect(c,210+(i*53+t*8)%337,300+(i*17)%90,9+i%9,2,'fffac3',.24+.19*sin(i+t*2))
        if mode=='home':
            rect(c,0,0,960,540,INK,.12)
            friend(c,0,8,232+bob,194)
            friend(c,1,160,262-bob,170)
            friend(c,2,736,216+bob,217)
            friend(c,3,621,285-bob,146)
            rect(c,326,389+bob,305,11,'cb4c37')
            rect(c,319,382+bob,319,9,HONEY)
            bubble(c,375,195+bob,204,'blink' if t%4>3.85 else 'idle')
            self.arc_title(c,'H-main',474,41,25,MINT,True)
            self.arc_title(c,'BUBBLE SURF',479,109,77,'ffad31',True)
            self.arc_title(c,'ЛЕТО НА СТОРОНЕ Б',479,168,34,'6bffe2',True)
            rect(c,0,417,960,123,INK,.91)
            self.btn(19,17,144,44,'Альбом',lambda:self.enter('album'))
            self.btn(576,17,143,44,'Мягкий  ✓' if self.soft else 'Эффекты  ✓',self.toggle)
            self.btn(29,438,283,48,('Эпилог' if self.finished else f'Продолжить   •   {self.day+1}/12' if self.slot else 'Начать лето'),self.next,HONEY)
            self.btn(329,438,190,48,'Аркада',self.surf)
            self.btn(536,438,190,48,'Авторы',lambda:self.enter('credits'))
            self.btn(743,438,185,48,'Заново',lambda:self.enter('confirm'))
            text(c,'Enter   Старт     •     Esc   Пауза     •     F11   Экран     •     M   Звук',480,519,16,MINT,True)
        elif mode in ('credits','confirm','end'):
            panel(c,100,64,760,403)
            if mode=='credits':
                text(c,'Бухта «Мандарин»   /   H-main',480,119,29,HONEY,True)
                for i,line in enumerate(('Музыка   •   Kevin MacLeod и Chance de la Soul',
                    'Ветер   •   Sharm     /     Прибой   •   jasinski',
                    'Голос   •   Piper, Денис     /     Иллюстрации   •   ИИ',
                    'CC BY 4.0 и CC0   •   Ссылки в bay/CREDITS.txt',
                    '16+   •   Тревожные темы, искажения звука и видео')):
                    text(c,line,480,172+i*42,18,CREAM,True)
                self.btn(362,382,236,48,'На причал',self.menu)
            elif mode=='confirm':
                text(c,'Начать новое лето?',480,173,32,HONEY,True)
                text(c,'Сохранение этой истории будет заменено.',480,240,20,CREAM,True)
                self.btn(178,336,267,51,'Отмена',self.menu)
                self.btn(512,336,267,51,'Начать заново',self.reset,HONEY)
            else:
                release=not self.album[-1]
                secret=release and not any(self.album[9:11]) and sum(self.album[:9])<=4
                text(c,'Комнатный тон' if secret else 'Свободный эфир' if release else 'Первый паром  •  Дубль 43',480,121,31,HONEY,True)
                friend(c,3 if release else 0,134,170,182)
                kept=sum(1-x for x in self.album[:-1])
                ending=('Мира молчала почти минуту. Потом попросила выключить запись и открыла окно. «Хочу, чтобы это было только моё».'
                        if release else '«Пузырёк, лови! Это твой летний билет». На причале лежит знакомая коробка. На ней свежим карандашом выведено твоё имя.')
                echo=('На плёнке остался смех.' if not self.album[1] else 'На плёнке три коротких гудка.')
                if secret:
                    ending='За стеной щёлкнул чайник. Мама постарела. Она выключила магнитофон сама. «Я не забыла тебя, Мира. Я просто не помню, как ты молчала».'
                lines(c,ending+' '+echo,340,185,475,18)
                text(c,f'Сохранено воспоминаний   {kept}/11    •    ★ {sum(self.stars)}/108',480,364,18,MINT,True)
                self.btn(356,388,248,48,'Конец',self.menu)
        elif mode=='coast':
            self.village(c,t)
        elif mode=='interlude':
            self.interlude(c)
        elif mode=='tape':
            panel(c,95,141,770,265)
            text(c,f'Катушка {self.reading+1:02}   •   Расшифровка',480,188,23,HONEY,True)
            lines(c,SCRAPS[self.reading],136,246,682,21)
            self.btn(371,326,218,49,'К альбому',lambda:self.enter('album'))
        elif mode=='album':
            self.pages(c)
        elif mode=='hall':
            self.maze(c)
        elif mode in ('fault','restart'):
            self.fault(c)
        else:
            if mode=='game':
                self.board(c)
            else:
                kind,who,brief=self.task
                speaker=who if mode in ('brief','result') else 3
                if mode=='intro':
                    speaker=(0,3,1,3,3,3,0,2,1,3,3,3)[self.day]
                if mode=='choice':
                    speaker=(3,3,1,0,3,3,0,3,3,2,3,3)[self.day]
                friend(c,speaker,43,86+bob,300,altered and self.slot in (30,32,34))
                bubble(c,676,149-bob,211,'sad' if self.day>=10 else 'blink' if t%4>3.8 else 'idle')
                panel(c,36,329,888,183)
                header=NAMES[speaker]
                if mode=='intro':
                    message=day[1]
                    if self.day==1 and not self.album[0]:
                        message='Я та, что рядом с тобой на обложке. '+message
                    if self.day==6:
                        message+=(' На борту уже нарисован змей с друзьями.' if not self.album[4] else ' Помнишь змея из кино? Он всё-таки добрался домой.')
                    if self.day==8:
                        message+=' Последний рейс парома «'+('Мира' if not self.album[6] else 'Суббота')+'» в девять.'
                    if self.day==9 and self.album[7]:
                        message+=' Я попробую восстановить то, что ты вырезал в эфире.'
                    if self.day==10 and self.album[8]:
                        message+=' Узнаёшь зимнее окно с твоего снимка?'
                elif mode=='brief':
                    header+='   /   '+RULES[kind][1]
                    message=brief+'  '+RULES[kind][2]
                elif mode=='result':
                    header=RULES[kind][1]+'    '+'★'*self.rating
                    message=RESULTS[self.slot]
                elif mode=='choice':
                    header='Оборот открытки'
                    message=day[5]
                else:
                    message=day[8+self.pending]
                    if self.day==10:
                        message+=' На заднем плане — '+('смех Миры.' if not self.album[1] else 'три гудка парома.')
                text(c,header,59,363,21,HONEY)
                if mode in ('intro','brief','reply'):
                    self.dialog_time=len(message)/41
                    if not self.revealed and self.elapsed<self.dialog_time:
                        if self.blip is None:
                            self.blip=speaker
                            self.audio.change('chatter',ROOT/f'voice-{speaker}.ogg',.085,False)
                        message=message[:int(self.elapsed*41)]
                    elif self.blip is not None:
                        self.audio.change('chatter')
                        self.blip=None
                lines(c,message,59,395,842,18)
                if mode=='choice':
                    for i in range(2):
                        self.btn(59+425*i,451,414,45,f'{i+1}   {day[6+i]}',lambda i=i:self.choose(i),HONEY if i==0 else MINT)
                else:
                    self.btn(673,450,225,45,'Играть   ▶' if mode=='brief' else 'Дальше   ▶',self.next,HONEY)
            panel(c,19,17,495,44)
            text(c,f'{self.day+1:02} / 12    {day[0]}    •    {self.slot%3+1}/3',36,46,19,CREAM,False,460)
            self.btn(872,17,68,44,'II',self.pause)
        if not self.soft and self.day>=9 and mode in ('brief','reply','game') and self.fast:
            for i in range(0,540,5):
                rect(c,0,i,960,1,'190a31',.2)
            rect(c,0,(t*47)%550,960,3,CREAM,.12)
        if self.failed:
            text(c,'Не удалось сохранить игру',480,535,15,HONEY,True)
        if not self.paused:
            if mode not in ('interlude','fault','restart','coast','hall'):
                self.btn(738,17,120,44,'Тихо' if self.audio.muted else 'Звук  ♫',self.mute)
        else:
            self.controls=[]
            rect(c,0,0,960,540,'050b24',.72)
            panel(c,233,122,494,300)
            text(c,'Пауза',480,176,32,HONEY,True)
            self.btn(282,201,396,47,'Продолжить',self.pause,HONEY)
            self.btn(282,266,396,47,'Включить звук' if self.audio.muted else 'Выключить звук',self.mute)
            self.btn(282,332,396,47,'В меню  •  с начала смены',self.menu)
        self.c=None

    def btn(self,x,y,w,h,caption,fn,tint=MINT):
        panel(self.c,x,y,w,h,tint,CREAM)
        text(self.c,caption,x+w/2,y+h/2+6,18,INK,True,w-18)
        self.controls.append((x,y,w,h,fn))

    def arrive(self,event):
        w=self.coast
        if event=='piece':
            self.tone(len(w.picked))
        elif event=='lost':
            self.tone(0)
        elif event=='echo':
            if w.cut:
                self.audio.clear()
            self.audio.change('effect',ROOT/('snow.ogg' if w.cut else 'wind.ogg'),.14,False)
        elif event=='scrap':
            self.scraps.add(self.day)
            self.store()
            self.tone(2)
        elif event=='stamp':
            self.tone(1)
            if self.task[0]=='route' and w.stage==1:
                self.enter('brief')
        elif event=='ready':
            self.tone(3)
            if self.task[0]=='route':
                self.rating=3 if w.misses==0 else 2 if w.misses<3 else 1
                self.aftermath()
            else:
                self.enter('brief')

    def village(self,c,t):
        w=self.coast
        if w.cut:
            self.tape(c,{19:0,22:1,25:0,29:2,32:1,34:3,35:0}[self.slot],1.35-w.cut)
            return
        def peer(i):
            person=self.task[1] if w.target==PORTS[i] and self.task[0]!='route' else (0,1,2,3,3,2)[i]
            return portrait(person,w.broken and w.fade>0)
        pixel(c,draw_world(w,t,peer),0,0,960,540)
        if w.veil:
            cue=f'Не дай ему забрать плёнку.    {len(w.picked)} / 3'
            text(c,w.message if w.message_time else cue,480,516,19,CREAM,True)
            return
        destination,objective=w.trip[w.stage]
        collecting=w.pieces and district(w.pos)==destination
        if collecting:
            objective=f'{w.hint}  {len(w.picked)}/3'
        panel(c,16,15,356,47)
        text(c,f'{self.day+1:02}   {objective}',34,45,18,CREAM,False,323)
        self.btn(888,15,54,46,'II',self.pause)
        # A tiny chart is also a mouse navigation aid. Interrupted spans follow the tide.
        panel(c,744,15,130,86)
        for i,(a,z) in enumerate(PORTS):
            x,y=766+i%3*43,39+i//3*38
            if i<3 and (a,13) not in w.closed:
                rect(c,x-2,y,4,38,'7d97ac')
            if i%3!=2:
                rect(c,x,y-2,43,4,'7d97ac')
        for i,(a,z) in enumerate(PORTS):
            x,y=766+i%3*43,39+i//3*38
            panel(c,x-8,y-7,17,15,HONEY if i==destination else '587391',HONEY if i==destination else '7d97ac')
            if i==destination:
                text(c,'!',x,y+5,15,INK,True)
            self.controls.append((x-17,y-15,34,30,lambda i=i:w.click(PORTS[i])))
        x,y,_,_=w.camera()
        u,v=766+(x-120)*43/256,39+(y-136)*38/208
        rect(c,u-5,v-5,10,10,INK)
        rect(c,u-3,v-3,6,6,MINT)
        if w.message_time:
            panel(c,55,449,850,73)
            lines(c,w.message,78,479,802,17)
        elif w.near(w.scrap) or (not w.pieces and w.near(w.target)):
            label='Прочесть расшифровку' if w.near(w.scrap) else objective
            self.btn(251,462,458,53,'Пробел    '+label,self.next,HONEY)
        else:
            hint='Стрелки / WASD   •   Нажми на место на карте' if not self.slot else PLACES[district(w.pos)]
            if collecting:
                hint='Обойди сторожа и собери катушки' if w.guard() else 'Пройди по предметам или нажми на них'
            rect(c,0,493,960,47,INK,.89)
            text(c,hint,23,523,17,CREAM,False,485)
            text(c,f'{PLACES[destination]}    {w.stage+1}/{len(w.trip)}',731,523,18,HONEY,True,405)

    def tape(self,c,i,t):
        # Horizontal tape tracking varies independently of the picture. No flash frames.
        im=asset('tape.png')
        u,v=im.get_width()//2,im.get_height()//2
        a,b=i%2*u+4,i//2*v+4
        rect(c,0,0,960,540,'06040a')
        phase=int(t*13) if self.fast else 0
        slip=int(t*109+83*i)%604-42 if self.fast else -70
        for y,h,dx in ((0,slip,0),(slip,9,13),(slip+9,4,-6),(slip+13,527-slip,0)):
            if h<=0:
                continue
            stamp(c,im,dx,y,960,h,(a,b+y*(v-8)/540,u-8,h*(v-8)/540))
        for j in range(0,540,4):
            rect(c,0,j,960,1,'0e0010',.26)
        for j in range(52):
            rect(c,(j*237+phase*91)%960,(j*41+phase*81)%540,3+j%19,1,CREAM,.16)
        rect(c,0,slip,960,3,CREAM,.12)

    def board(self,c):
        r=self.round
        kind=r.kind
        t=r.time if self.fast else 0
        panel(c,529,17,193,44)
        text(c,f'★   {r.score} / {r.goal}',625,46,19,HONEY,True)
        rect(c,0,471,960,69,INK,.94)
        text(c,RULES[kind][2],480,513,18,CREAM,True,889)
        if kind=='pairs':
            # Printed contact sheet. No font-dependent suit glyphs on the cards.
            for i in range(12):
                x,y=196+i%4*144,81+i//4*127
                flipped=i in r.face or i in r.found
                border=HONEY if i==self.cursor else MINT if i in r.found else CREAM
                panel(c,x,y,130,114,'e8c89c' if flipped else '4a448a',border)
                if flipped:
                    ident=r.cards[i]
                    if ident<4:
                        friend(c,ident,x+22,y+7,85,self.day>=10 and not self.soft and ident==3)
                    else:
                        pixel(c,shore(ident-4,False,0),x+11,y+12,108,76)
                    rect(c,x+39,y+99,52,4,'925768')
                else:
                    for j in range(4):
                        rect(c,x+11,y+15+j*25,108,3,'7166ac')
                    for j,col in enumerate((INK,CREAM,'db5460',CREAM,INK)):
                        c.arc(x+65,y+57,37-6*j,0,6.284)
                        paint(c,col)
                        c.fill()
                self.controls.append((x,y,130,114,lambda i=i:self.hit(i)))
            return
        if kind in ('echo','cone'):
            ice=kind=='cone'
            friend(c,self.task[1],32,115,209)
            panel(c,251,96,460,189,'593247' if ice else '132737')
            caption='Заказ   •   снизу вверх' if ice else 'Слушай…' if r.playing() else 'Твоя очередь'
            text(c,caption,480,143,23,HONEY,True)
            for i,num in enumerate(r.recipe):
                known=ice or i<r.entered
                x=480+(i-(len(r.recipe)-1)/2)*67
                panel(c,x-27,175,54,60,FLAVORS[num] if known else '334469',MINT if i<r.entered else CREAM)
                text(c,'✓' if i<r.entered else str(num+1) if known else '·',x,216,25,INK if known else CREAM,True)
            if ice:
                for j in range(21):
                    rect(c,803-j*2,298-j*4,4+j*4,5,'cf773b' if j%3 else HONEY)
                for i,num in enumerate(r.recipe[:r.entered]):
                    for rad,tint in ((39,INK),(35,FLAVORS[num])):
                        paint(c,tint)
                        c.arc(805,205-i*23,rad,0,6.284)
                        c.fill()
                    rect(c,787,185-i*23,15,6,CREAM)
            else:
                for i in range(8):
                    h=12+int((1+sin(i+t*13))*(47 if r.playing() else 8))
                    rect(c,755+i*19,263-h,13,h,MINT if i<6 else HONEY)
            for i,col in enumerate(FLAVORS):
                active=r.flash()==i
                x=63+i*215
                base=325+int(active)*13
                panel(c,x,base,188,109-int(active)*13,CREAM if active else col)
                rect(c,x+7,base+6,173,9,CREAM,.52)
                text(c,str(i+1),x+94,base+46,27,INK,True)
                text(c,LABELS[i] if ice else ['До','Ми','Соль','Ля'][i],x+94,base+77,20,INK,True)
                self.controls.append((x,315,188,135,lambda i=i:self.hit(i)))
            return
        if kind=='fish':
            rect(c,0,291,960,180,'13508b')
            for j in range(7):
                rect(c,0,292+j*24,960,22,'1976a4',.94-j*.12)
                for k in range(10):
                    rect(c,(k*131+j*47+t*22)%968-15,294+j*24+k%3*5,18,3,'65d5d5',.65)
            x=170+620*r.pointer()
            z=170+620*r.zone
            rect(c,z-62,302,124,159,MINT,.24)
            for j in range(21):
                h=round((100-(10-j)**2)**.5*1.6)
                rect(c,z+j*3-30,399-h,3,2*h,HONEY)
                if j<7:
                    rect(c,z-50+j*3,381+j*2,4,36-4*j,'ef7748')
            rect(c,z+12,392,6,6,INK)
            rect(c,x-2,86,4,250,CREAM)
            rect(c,x-11,277,22,37,INK)
            rect(c,x-8,280,16,18,'ff5143')
            rect(c,x-8,298,16,13,CREAM)
            rect(c,x-2,338,18,4,CREAM)
            rect(c,x+13,326,4,14,CREAM)
            if r.cool:
                panel(c,372,136,216,49)
                text(c,'Поймал!' if r.chain else 'Мимо…',480,169,21,HONEY,True)
            return
        panel(c,94,105,772,319,'492f45','d78553')
        panel(c,135,145,690,226,'102633','f0bb70')
        text(c,f'МАНДАРИН     •     {88+19*r.needle:.1f} МГц',480,188,22,HONEY,True)
        band=r.band()
        rect(c,170+620*(band-.1),216,124,98,'2abb93',.6)
        for i in range(124):
            h=int(5+32*(1-min(1,abs(band-i/124)*6))*sin(i+t*12))
            rect(c,170+i*5,252-abs(h),3,abs(h)*2,MINT)
            if i%4==0:
                rect(c,170+i*5,309,2,12 if i%20 else 23,CREAM)
        rect(c,166+620*r.needle,205,8,125,'ff7353')
        rect(c,170,345,620*r.charge,8,MINT)
        for i in range(r.goal):
            rect(c,164+i*63,389,45,13,HONEY if i<r.score else INK)

    def fault(self,c):
        rect(c,0,0,960,540,'080d20',.95)
        t=self.elapsed
        if self.mode=='restart':
            bubble(c,408,125,144,'asleep' if t<1 else 'blink' if t<1.6 else 'idle')
            text(c,'Пузырёк   /   Перезапуск',480,323,24,MINT,True)
            rect(c,320,364,320*min(1,t/3),5,HONEY)
            return
        if not self.soft:
            # Switch cameras on the voice's breaths. The last choice determines
            # who is in the studio when playback stops.
            for end,i in ((4.1,0),(7.7,1),(11.8,2),(15.8,0),(19.45,3 if not self.album[-1] else 2)):
                if t<end:
                    self.tape(c,i,t)
                    break
            rect(c,0,428,960,112,'050207',.65)
        else:
            bubble(c,352,110,256,'sad')
        subtitles=['Ты опять нажал запись. Я помню, как мы смеялись.',
                   'Потом ты стёр мой голос. Потом моё имя.',
                   'Слышишь, как я дышу? У меня нет лёгких. Это она.',
                   'Она всё ещё там, за стенкой. Мира, я слышу тебя.',
                   'Не выключай. Не выключай. Не выключай меня.']
        text(c,subtitles[min(4,int(t/4))],480,474,22,CREAM,True)


    def toggle(self):
        self.soft=not self.soft
        self.store()

    def pages(self,c):
        panel(c,45,75,870,393)
        text(c,f'Открытки  {len(self.album)}/12      ♫  Записи  {len(self.scraps)}/12',73,115,23,HONEY)
        for i,day in enumerate(DAYS):
            x=73+(i//6)*327
            y=164+i%6*52
            recorded=i<len(self.album)
            text(c,f'{i+1:02}   '+(day[0] if recorded else '• • •'),x,y,16,CREAM,False,310)
            if recorded:
                text(c,day[6+self.album[i]],x+33,y+19,13,MINT)
            if i in self.scraps:
                self.btn(x+264,y-19,47,32,'♫',lambda i=i:self.read_scrap(i))
        panel(c,734,122,147,154,CREAM)
        if self.photo:
            stamp(c,self.photo,742,130,131,131)
        else:
            bubble(c,743,135,128)
        self.btn(713,300,182,45,'Убрать фото' if self.photo else 'Моё фото',self.attach)
        self.btn(713,381,182,45,'В меню',self.menu,HONEY)

    def read_scrap(self,i):
        self.reading=i
        self.enter('tape')

    def attach(self):
        if self.photo:
            self.photo=None
            return
        dialog=Gtk.FileChooserDialog(title='Album',transient_for=self.window,modal=True,
                                     action=Gtk.FileChooserAction.OPEN)
        dialog.set_local_only(True)
        dialog.add_buttons('Отмена',Gtk.ResponseType.CANCEL,'Выбрать',Gtk.ResponseType.OK)
        note=Gtk.Label(label='Снимок может появиться в страшной сцене. Только для этой игры.\nФайл не меняется и никуда не отправляется. PNG или JPEG до 10 МБ.')
        note.show()
        dialog.set_extra_widget(note)
        filt=Gtk.FileFilter()
        filt.set_name('PNG / JPEG')
        for mime in ('image/jpeg','image/png'):
            filt.add_mime_type(mime)
        dialog.add_filter(filt)
        reply=dialog.run()
        path=dialog.get_filename()
        dialog.destroy()
        if reply!=Gtk.ResponseType.OK or not path:
            return
        try:
            if not Path(path).is_file() or Path(path).stat().st_size>10*1024*1024:
                raise ValueError()
            pix=GdkPixbuf.Pixbuf.new_from_file_at_scale(path,320,320,True).apply_embedded_orientation()
            dim=min(pix.get_width(),pix.get_height())
            self.photo=cairo.ImageSurface(cairo.FORMAT_RGB24,dim,dim)
            ctx=cairo.Context(self.photo)
            Gdk.cairo_set_source_pixbuf(ctx,pix,(dim-pix.get_width())/2,(dim-pix.get_height())/2)
            ctx.paint()
        except (ValueError,OSError,GLib.Error):
            d=Gtk.MessageDialog(transient_for=self.window,modal=True,buttons=Gtk.ButtonsType.OK,
                                text='Не удалось открыть снимок. Выбери PNG или JPEG до 10 МБ.')
            d.run()
            d.destroy()

    def aftermath(self):
        # A few isolated tape intrusions. Story choices change what was recorded.
        cues={8:(1,'wind','Кто оставил здесь второй рожок?'),
              15:(2,'giggle','В наушниках смеётся тот, кто держит мышку.'),
              23:(3,'snow','За стеклом ещё одно лицо. Ты тоже его видишь?'),
              27:(0,'laugh','Федя доставил письмо на эту сторону экрана.'),
              31:(0,'rip','Я вижу, когда ты ставишь меня на паузу.')}
        if self.slot not in cues or self.soft:
            self.enter('result')
            return
        who,sound,caption=cues[self.slot]
        if self.slot==8 and self.album[0]:
            caption='Сколько нас было на причале? Посчитай ещё раз.'
        if self.slot==15 and self.album[1]:
            sound,caption='wind','Третий гудок прозвучал в твоей комнате.'
        if self.slot==31:
            who=1 if self.album[2] else 2
            if self.pause_count:
                caption=f'Сколько раз ты останавливал время? Я считал.  {self.pause_count:02}.'
            else:
                caption='За всё это время ты ни разу не дал мне передохнуть.'
        self.enter('interlude')
        self.sounded=False
        self.event=(who,sound,caption)

    def interlude(self,c):
        who,sound,caption=self.event
        t=self.elapsed
        if t<1.15:
            rect(c,0,0,960,540,'0c0c19',.77)
            text(c,'II   ПАУЗА' if self.slot==31 else '■   STOP',36,54,23)
            return
        if self.slot==23 and self.photo and t<3.6:
            rect(c,0,0,960,540,'0b0b11')
            stamp(c,self.photo,255,0,450,450)
        elif self.slot==8:
            # The first intrusion is just a missing actor in a familiar place.
            pixel(c,shore(1,False,0),0,0,960,540)
            rect(c,0,0,960,540,'190d33',.53)
        else:
            frame={15:0,23:2,27:1,31:3}[self.slot]
            self.tape(c,frame,t)
        if t>=2.1:
            rect(c,0,452,960,88,'07050b',.85)
            text(c,caption,480,500,22,CREAM,True)

    def walk(self,i):
        if self.hall.move(i):
            self.enter('fault')
        else:
            self.tone(i)

    def maze(self,c):
        h=self.hall
        pixel(c,corridor(h.walls,h.x,h.y,h.facing,not h.beacons),0,0,960,540)
        panel(c,23,22,208,182)
        for y,row in enumerate(h.walls):
            for x,ch in enumerate(row):
                xx,yy=39+16*x,40+16*y
                if ch=='#':
                    rect(c,xx,yy,15,15,'70617a')
                if (x,y) in h.beacons:
                    rect(c,xx+3,yy+3,9,9,HONEY)
                if (x,y)==h.end:
                    rect(c,xx,yy,15,15,'ec5357' if h.beacons else MINT)
        text(c,('▶','▼','◀','▲')[h.facing],46+h.x*16,53+h.y*16,14,MINT,True)
        dx,dy=h.directions[h.facing]
        for distance in range(1,9):
            pt=(h.x+distance*dx,h.y+distance*dy)
            if h.walls[pt[1]][pt[0]]=='#':
                break
            if pt in h.beacons or pt==h.end:
                size=175//distance
                panel(c,480-size/2,270-size/2,size,size,INK,HONEY)
                text(c,'♫' if pt in h.beacons else '↗',480,270+size*.2,size*.57,HONEY,True)
                break
        panel(c,98,377,764,137)
        title='Собери жёлтые ноты на карте, затем иди к выходу.' if h.beacons else 'Зелёный выход открыт. Иди к нему.'
        text(c,title,480,413,19,CREAM,True)
        for i,caption in enumerate(('← Поворот','↑ Вперёд','Поворот →','↓ Назад')):
            self.btn(124+i*181,439,168,48,caption,lambda i=i:self.walk(i))
