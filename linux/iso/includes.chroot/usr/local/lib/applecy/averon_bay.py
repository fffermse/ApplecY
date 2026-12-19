"""Bubble Surf story mode. All effects stay inside this drawing area."""
from pathlib import Path
from math import sin, pi
from time import monotonic
from functools import lru_cache
import cairo
import gi
gi.require_version("Gst","1.0")
from applecy_ui import Gtk, icon_pixels, animations_enabled
from gi.repository import Gdk, GdkPixbuf, GLib, Gst
from applecy_state import load, save
from averon_coast import shore, corridor
from averon_story import Hall, DAYS, NAMES, RULES, GOALS, SHIFT, Shift

ROOT = Path('/usr/share/applecy/bay')
SAVE = 'bay-postcards.json'
INK, CREAM, MINT, HONEY = '122348','fff4ce','81f1dc','ffcb58'
FLAVORS = ('ff7790','6ddbbb','f9c447','a489ff')
LABELS = ('Ягода','Мята','Манго','Слива')
SYMBOLS = ('★','♥','◆','☀','☂','♫')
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
                                       finished=self.finished,soft=self.soft,muted=self.audio.muted))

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
        if self.mode not in ('home','confirm','credits','album'):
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
            elif self.task[0] in ('route','pairs') and self.mode=='game':
                track=ROOT/'waves.ogg'
        a.change('music',track,.19)
        a.change('sea',ROOT/'shore.ogg',.13 if track else .26)

    def enter(self,mode):
        self.dialog_time=0
        self.event=None
        self.blip=None
        self.revealed=False
        self.audio.change('chatter')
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
            self.enter('intro' if self.slot%3==0 else 'brief')

    def next(self):
        if self.mode=='home':
            self.resume()
        elif self.mode in ('intro','brief','reply') and not self.revealed and self.elapsed<self.dialog_time:
            self.revealed=True
            self.audio.change('chatter')
        elif self.mode=='intro':
            self.enter('brief')
        elif self.mode=='brief':
            self.round=Shift(self.task[0],self.day)
            if self.round.kind=='route' and len(self.album)>3 and self.album[3]==0:
                self.round.blocks.discard(min(self.round.blocks))
            self.enter('game')
        elif self.mode=='result':
            if self.slot%3==2:
                self.enter('choice')
            else:
                self.commit()
        elif self.mode=='reply':
            self.commit()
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
        if self.paused and self.mode=='game':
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
        if not self.paused and self.mode in ('game','hall','interlude','fault'):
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
            if r.time>=SHIFT and r.score>=GOALS[r.kind]:
                self.rating=min(3,r.score//GOALS[r.kind])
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
        if not self.paused and self.mode=='game' and self.round.kind=='fish':
            self.hit(0)

    def release(self,_,e):
        if Gdk.keyval_name(e.keyval) in ('Left','Right'):
            self.direction=0

    def key(self,_,e):
        k=Gdk.keyval_name(e.keyval)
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
                stride=6 if r.kind=='route' else 4
                delta=dict(Left=-1,Right=1,Up=-stride,Down=stride)[k]
                if r.kind=='route':
                    self.hit(r.pos+delta)
                elif r.kind=='pairs':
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
        pixel(c,shore(room,altered,int(t*2)%4),0,0,960,540)
        if room in (0,3):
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
        elif mode=='interlude':
            self.interlude(c)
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
                    message=f'За смену набрано {self.round.score}.  '+(
                        'Открытку положили в альбом.' if self.slot%3==2 else 'Дальше — '+RULES[day[3+self.slot%3][0]][1].lower()+'.')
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

    def board(self,c):
        r=self.round
        kind=r.kind
        goal=GOALS[kind]
        panel(c,529,17,193,44)
        text(c,f'★ {r.score}/{goal}   {max(0,int(SHIFT-r.time+.99)):02} с',625,46,18,HONEY,True,174)
        panel(c,48,446,864,76)
        if r.time>=SHIFT:
            caption=f'Ещё {goal-r.score} до конца смены. '+RULES[kind][2]
        else:
            caption=RULES[kind][2]
        lines(c,caption,73,477,815,16)
        rect(c,57,434,846,5,INK)
        rect(c,57,434,846*min(1,r.time/SHIFT),5,MINT)
        if kind in ('route','pairs'):
            route=kind=='route'
            cols=6 if route else 4
            w,h=(96,83) if route else (127,110)
            for i in range(cols*(4 if route else 3)):
                x,y=480-cols*w/2+i%cols*w,89+i//cols*h
                edge=HONEY if not route and i==self.cursor else CREAM
                panel(c,x,y,w-9,h-9,'246493' if route else '4a448a',edge)
                if route:
                    if i==r.pos:
                        bubble(c,x+10,y+3,68)
                    elif i==r.target:
                        text(c,'✉',x+43,y+51,43,HONEY,True)
                    elif i in r.blocks:
                        rect(c,x+14,y+10,58,54,'a35339')
                        text(c,'×',x+43,y+54,52,'f9b062',True)
                    else:
                        rect(c,x+22,y+34,43,5,'53a9b0')
                elif i in r.face or i in r.found:
                    text(c,SYMBOLS[r.cards[i]],x+58,y+67,49,MINT if i in r.found else HONEY,True)
                else:
                    text(c,'?',x+58,y+66,38,'bcaff4',True)
                self.controls.append((x,y,w-9,h-9,lambda i=i:self.hit(i)))
            friend(c, self.task[1],5,287,145)
            return
        if kind in ('echo','cone'):
            friend(c,self.task[1],32,102,220)
            panel(c,260,116,663,157)
            caption='Слушай…' if r.playing() else 'Твоя очередь' if kind=='echo' else 'Заказ   •   снизу вверх'
            text(c,caption,590,158,24,HONEY,True)
            for i,num in enumerate(r.recipe):
                known=kind=='cone' or i<r.entered
                x=590+(i-(len(r.recipe)-1)/2)*93
                panel(c,x-36,183,72,61,FLAVORS[num] if known else '334469',MINT if i<r.entered else CREAM)
                text(c,'✓' if i<r.entered else str(num+1) if known else '?',x,224,28,INK if known else CREAM,True)
            for i,col in enumerate(FLAVORS):
                active=r.flash()==i
                self.btn(63+i*215,319-16*active,188,77,str(i+1)+'   '+(LABELS[i] if kind=='cone' else ['До','Ми','Соль','Ля'][i]),lambda i=i:self.hit(i),'ffffff' if active else col)
            return
        panel(c,92,138,776,223)
        fish=kind=='fish'
        text(c,'Лови момент!' if fish else 'Частота   •   '+str(round(880+190*r.needle)/10)+' МГц',480,189,25,HONEY,True)
        band=r.zone if fish else r.band()
        needle=r.pointer() if fish else r.needle
        size=.13 if fish else .1
        rect(c,170,242,620,48,'334369')
        rect(c,170+620*(band-size),242,1240*size,48,'2abb93')
        for i in range(31):
            rect(c,170+i*620/30,242,2,12 if i%5 else 23,CREAM,.75)
        x=170+620*needle
        rect(c,x-4,222,8,84,HONEY)
        bubble(c,x-26,204,52)
        if fish:
            text(c,'•  •  •' if r.cool else 'ПРОБЕЛ',480,339,20,MINT,True)
        else:
            rect(c,170,323,620,10,'455285')
            rect(c,170,323,620*r.charge,10,MINT)

    def fault(self,c):
        rect(c,0,0,960,540,'080d20',.95)
        t=self.elapsed
        if self.mode=='restart':
            bubble(c,408,125,144,'asleep' if t<1 else 'blink' if t<1.6 else 'idle')
            text(c,'Пузырёк   /   Перезапуск',480,323,24,MINT,True)
            rect(c,320,364,320*min(1,t/3),5,HONEY)
            return
        # Simulated tape dropout. Never touch the actual mascot, save or OS.
        im=asset('../mascot/'+('sad-open' if int(t*6)%3 else 'talk-blink')+'.png')
        for i in range(22):
            drift=sin(i*11+int(t*9))*min(30,t*2) if self.fast and not self.soft else 0
            stamp(c,im,304+drift,74+i*16,352,16,(0,i*8,176,8))
        for i in range(0,540,4):
            rect(c,0,i,960,1,'120020',.58)
        if self.fast and not self.soft:
            text(c,'BUBBLE.EXE   /   '+('NO SIGNAL' if t%2<1 else 'PLAY  ►'),480,65,16,'ff8474',True)
            for i in range(32):
                u=(i*41+int(t*11)*73)%340
                rect(c,u+291,93+(i*91+int(t*9)*33)%302,7+i%31,2,CREAM,.23)
            rect(c,0,(t*83)%540,960,9,'b23b6b',.34)
        text(c,'BUBBLE.SAV    /    CRC  00:00:'+str(int(t)).zfill(2),31,42,18,'f68b8a')
        subtitles=['Ты опять нажал запись. Я помню, как мы смеялись.',
                   'Потом ты стёр мой голос. Потом моё имя.',
                   'Слышишь, как я дышу? У меня нет лёгких. Это она.',
                   'Она всё ещё там, за стенкой. Мира, я слышу тебя.',
                   'Не выключай. Не выключай. Не выключай меня.']
        text(c,subtitles[min(4,int(t/4))],480,474,22,CREAM,True)
        text(c,'SIDE B     ■     ESC  /  II',480,516,14,'da6b84',True)

    def toggle(self):
        self.soft=not self.soft
        self.store()

    def pages(self,c):
        panel(c,45,75,870,393)
        text(c,'Альбом   /   '+str(len(self.album))+' из 12',73,115,23,HONEY)
        for i,day in enumerate(DAYS):
            x=73+(i//6)*327
            y=164+i%6*52
            recorded=i<len(self.album)
            text(c,f'{i+1:02}   '+(day[0] if recorded else '• • •'),x,y,16,CREAM,False,310)
            if recorded:
                text(c,day[6+self.album[i]],x+33,y+19,13,MINT)
        panel(c,734,122,147,154,CREAM)
        if self.photo:
            stamp(c,self.photo,742,130,131,131)
        else:
            bubble(c,743,135,128)
        self.btn(713,300,182,45,'Убрать фото' if self.photo else 'Моё фото',self.attach)
        self.btn(713,381,182,45,'В меню',self.menu,HONEY)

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
        severe=self.slot>=27
        room=RULES[self.task[0]][0]
        if self.slot>=23:
            pixel(c,shore(room,True,int(t*2)%4),0,0,960,540)
        rect(c,0,0,960,540,'100617',.48)
        if self.slot==23 and self.photo:
            stamp(c,self.photo,290,45,380,380)
        elif self.slot!=8:
            size=506 if severe else 350
            if sound=='rip' and self.fast:
                size+=int(max(0,1.58-t)*515)
            x,y=480-size//2,248-size//2
            friend(c,who,x,y,size,severe)
            if severe:
                eyes=(((284,166),(372,136)),((254,169),(399,143)),
                      ((293,144),(390,124)),((273,285),(405,240)))[who]
                for a,b in eyes:
                    ex,ey=x+a*size/625,y+b*size/620
                    for j in range(3):
                        rect(c,ex-9+j*6,ey,3,min(94,15+(t-1)*(24-j*6)),'8b0d1e')
                    for rad,col in [(17,'400917'),(14,'e9d4b8'),(9,'62221c'),(6,'120916')]:
                        paint(c,col)
                        c.arc(ex,ey,rad,0,pi*2)
                        c.fill()
                    rect(c,ex-4,ey-4,4,4,'ffffff')
        if self.fast and sound=='rip':
            # Small rolling bands of interference, never a full-screen flash.
            offset=int(145*t)%590-45
            for j in range(0,40,2):
                start=(j*31+int(74*t)*71)%230
                rect(c,start,offset+j,570+(j*39)%170,2,'be3045' if j%4 else CREAM,.22)
        if self.fast:
            for j in range(64):
                rect(c,(j*237+int(t*19)*91)%960,(j*41+int(t*8)*11)%540,
                     13+j%101,1+j%3,CREAM,.16)
        rect(c,0,452,960,88,INK,.95)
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
