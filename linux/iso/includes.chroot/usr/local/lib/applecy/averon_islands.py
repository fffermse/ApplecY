"""The six islands. Positions are tile centres, drawing uses a separate 16 px grid."""
from collections import deque
from math import hypot

DIRS = {'Left':(-1,0),'Right':(1,0),'Up':(0,-1),'Down':(0,1)}
PORTS = ((7,8),(23,8),(39,8),(7,21),(23,21),(39,21))
PLACES = ('Почта','Кафе «Два шарика»','Радио','Причал','Летнее кино','Маяк')
# A destination and a verb for each stage. The last stop opens the actual instrument.
TRIPS = (
    ((0,'Забери сумку у Феди'),(1,'Отнеси письмо Ириске'),(4,'Оставь письмо в кино'),(3,'Вручи билет Мире')),
    ((1,'Помоги Ириске открыть кафе'),),
    ((5,'Включи антенну маяка'),(2,'Выходи в эфир с Яковом')),
    ((3,'Найди Миру у воды'),),
    ((1,'Одолжи у Ириски бутылки'),(2,'Запиши позывные')),
    ((0,'Забери билеты'),(4,'Разложи билеты в кино')),
    ((3,'Забери корзину лимонов'),(1,'Приготовь лимонный лёд')),
    ((1,'Возьми коробки со льдом'),(0,'Отдай лёд Феде'),(2,'Оставь порцию Якову'),(5,'Отнеси остаток на маяк')),
    ((4,'Вклей фантики в альбом'),),
    ((0,'Примерь фуражку Феди'),(3,'Пересчитай рыбок')),
    ((5,'Разверни антенну'),(2,'Поймай голос Миры')),
    ((0,'Возьми открытку'),(3,'Ищи капитана у парома'),(5,'Догони его на маяке')),
    ((4,'Собери плёнку с Мирой'),),
    ((1,'Забери чашки'),(2,'Озвучь морского змея')),
    ((4,'Спроси зрителей о заказе'),(1,'Сделай добавку')),
    ((5,'Проверь праздничные огни'),(2,'Поздравь маяк в эфире')),
    ((3,'Собери цветные стёкла'),),
    ((5,'Сложи витраж'),(2,'Сыграй песню Миры')),
    ((1,'Старт у вафельницы'),(5,'Отметься на маяке'),(3,'Отметься у парома'),(0,'Финиш у Феди')),
    ((1,'Накорми почтальонов'),),
    ((3,'Достань медали из воды'),),
    ((0,'Забери письма в студию'),(2,'Сыграй заставку эфира')),
    ((4,'Разбери билеты слушателей'),),
    ((5,'Подними антенну'),(2,'Дождись сигнала Миры')),
    ((3,'Узнай время отплытия'),(1,'Открой последнее ведёрко')),
    ((0,'Забери промокшую почту'),(4,'Найди стёртый адрес'),(2,'Прочти письмо в эфире'),(5,'Верни конверт Мире')),
    ((4,'Прояви общий снимок'),),
    ((3,'Вытащи плёнку'),),
    ((0,'Найди коробку № 41'),(2,'Восстанови запись')),
    ((5,'Отключи передатчик'),(2,'Послушай тишину')),
    ((4,'Найди разницу в снимках'),),
    ((0,'Забери возвраты'),(3,'Проверь список пассажиров'),(1,'Спроси о девочке'),(0,'Верни письмо отправителю')),
    ((1,'Вспомни вкус лета'),),
    ((5,'Включи свет в пустой комнате'),(2,'Найди частоту кухни')),
    ((3,'Возьми обратный билет'),(4,'Сравни два места')),
    ((2,'Сними катушку'),(5,'Ответь на стук')),
)
# The bell tower's clock is a day ahead. Optional tape scraps reconstruct a conversation.
SCRAPS = (
    'Мира, не дуй в микрофон. Слышно же море!',
    'А если я уйду, море тоже останется?',
    'Останется. Вот, я перематываю. Слушай.',
    'Можно я тогда скажу кое-что себе большой?',
    'Привет! Ты всё ещё боишься глубины?',
    '…мам, ты забыла нажать красную кнопку.',
    'Я нажала, солнышко. Просто скажи ещё раз.',
    'Здесь надпись «лето». Под ней ещё одна. «Зима».',
    'Давайте оставим только чистый голос. Без больничного шума.',
    'Она просила сохранить море. Вы его вырезали.',
    'Не могу найти, где у неё кончается смех и начинается кашель.',
    'Мам, я отплываю. Ты можешь помахать мне обеими руками?',
)

# Physical puzzles share the terrain with the errands. Each opens one destination.
# Letters are loose, lamps need an exact order, film reels respond to a shadow.
FIELDS = {
    0:('letter','Подбери письма у кафе'), 2:('lamp','Зажги лампы по порядку'),
    3:('shell','Собери пробки на берегу'), 5:('letter','Собери билеты у кино'),
    6:('shell','Подбери лимоны'), 7:('lamp','Включи холод на маяке'),
    9:('shell','Найди три монетки'), 11:('letter','Найди открытки у маяка'),
    12:('reel','Собери кадры у экрана'), 14:('shell','Собери жетоны зрителей'),
    15:('lamp','Зажги огни студии'), 16:('shell','Собери стёкла'),
    18:('letter','Собери письма у финиша'), 20:('shell','Найди медали на пристани'),
    21:('lamp','Включи микрофоны'), 22:('reel','Верни плёнки в кино'),
    24:('shell','Собери последние монеты'), 25:('letter','Найди адрес на маяке'),
    26:('reel','Достань три негатива'), 28:('lamp','Включи три дорожки'),
    30:('reel','Унеси снимки от тени'), 31:('letter','Подбери возвраты'),
    33:('lamp','Включи дорожки в студии'), 34:('reel','Унеси билеты от тени'),
    35:('lamp','Ответь тремя ударами'),
}

def district(p):
    x,y=p
    return min(x//16,2)+3*(y>=14)

def ground(x,y):
    # Narrow channels separate the islands. A few tiles are cut off each corner.
    a,b=PORTS[district((x,y))]
    dx,dy=abs(x-a),abs(y-b+1)
    if dx<=6 and -5<=y-b+1<=4 and dx+dy<=9:
        return 'land'
    if (y in (8,9,21,22) and 7<=x<=39 or x in (7,8,23,24,39,40) and 8<=y<=21):
        return 'bridge'
    return 'water'

TREES=set()
WALK=set()
for y in range(27):
    for x in range(47):
        a,b=PORTS[district((x,y))]
        if ground(x,y)=='water':
            continue
        if (x-a,y-b) in ((-5,-3),(-4,-4),(5,-4),(4,-3),(-5,2),(5,2)):
            TREES.add((x,y))
        elif not (abs(x-a)<=2 and b-5<=y<=b-2):
            WALK.add((x,y))

class Coast:
    def __init__(self,slot,album,found,soft):
        self.slot=slot
        self.trip=TRIPS[slot]
        self.stage=0
        self.day=slot//3
        self.broken=self.day>=9 and not soft
        self.soft=soft
        self.pos=PORTS[TRIPS[slot-1][-1][0]] if slot else (4,9)
        self.dest=self.pos
        self.facing=(0,1)
        self.keys=[]
        self.path=deque()
        self.use_on_arrival=False
        self.walked=self.progress=self.age=self.cut=self.message_time=0
        self.message=''
        self.scrap=None if self.day in found else (
            (11,10),(19,6),(26,23),(42,7),(4,20),(35,22),
            (20,9),(43,23),(11,6),(35,9),(26,6),(4,23))[self.day]
        # At high tide one bridge is gone. Earlier decisions keep a shortcut open.
        self.closed=set()
        if self.day>=3 and (self.day==3 or album[3]):
            self.closed={(7+16*(self.day%3)+i,13) for i in (0,1)}
        self.trail=deque(maxlen=13)
        self.seen=False
        self.fade=0
        self.veil=False
        self.misses=0
        self.picked=[]
        self.pieces=[]
        self.puzzle,self.hint=FIELDS.get(slot,(None,None))
        self.puzzle_stage=1 if slot==0 else len(self.trip)-1
        self.start_puzzle()

    def start_puzzle(self):
        if not self.puzzle or self.stage!=self.puzzle_stage:
            return
        a,b=self.target
        sites=((-4,1),(4,-2),(3,2),(-3,-2),(-2,2),(4,1))
        for i in range(3):
            u,v=sites[(self.slot+2*i)%6]
            self.pieces.append((a+u,b+v))

    def guard(self):
        if not self.pieces or self.puzzle!='reel' or self.soft:
            return None
        a,b=self.target
        return (a+abs(int(self.age*3)%16-8)-4,b+1)

    def collect(self):
        if self.pos==self.guard() and self.picked:
            self.pieces.append(self.picked.pop())
            self.misses+=1
            self.say('Тень забрала одну катушку. Обойди её по траве.')
            return 'lost'
        if self.pos not in self.pieces:
            return
        if self.puzzle=='lamp' and self.pos!=self.pieces[0]:
            self.misses+=1
            self.say('Сначала зажги фонарь с цифрой '+str(len(self.picked)+1)+'.',1.7)
            return 'lost'
        self.pieces.remove(self.pos)
        if not self.pieces:
            self.veil=False
        self.picked.append(self.pos)
        self.message_time=0
        return 'piece'

    @property
    def target(self):
        return PORTS[self.trip[self.stage][0]]

    def near(self,p):
        return p and hypot(self.pos[0]-p[0],self.pos[1]-p[1])<1.6

    def accessible(self,p):
        if self.veil and district(p)!=self.trip[self.stage][0]:
            return False
        return p in WALK and p not in self.closed

    def route(self,point):
        parents={self.dest:None}
        q=deque([self.dest])
        while q:
            p=q.popleft()
            if p==point:
                result=[]
                while parents[p]:
                    result.append(p)
                    p=parents[p]
                return result[::-1]
            for dx,dy in DIRS.values():
                n=p[0]+dx,p[1]+dy
                if n not in parents and self.accessible(n):
                    parents[n]=p
                    q.append(n)
        return None

    def click(self,p):
        self.keys.clear()
        self.path.clear()
        self.use_on_arrival=False
        # Objects are drawn slightly above the player's feet.
        for point in self.pieces:
            if p==(point[0],point[1]-1):
                p=point
                break
        for anchor in (() if p in self.pieces else (self.scrap,self.target)):
            if anchor and abs(p[0]-anchor[0])<=1 and -2<=p[1]-anchor[1]<=0:
                p=anchor
                self.use_on_arrival=True
                break
        path=self.route(p)
        if path is not None:
            self.path.extend(path)
        else:
            self.use_on_arrival=False

    def press(self,k):
        self.path.clear()
        self.use_on_arrival=False
        if k not in self.keys:
            self.keys.append(k)
            # Even a key press shorter than one redraw advances a single tile.
            if self.pos==self.dest and not self.cut:
                self.step(0)

    def stop(self):
        self.path.clear()
        self.keys.clear()
        self.use_on_arrival=False

    def say(self,line,seconds=3):
        self.message=line
        self.message_time=seconds

    def use(self):
        if not self.veil and self.near(self.scrap):
            self.scrap=None
            self.say(SCRAPS[self.day],5)
            return 'scrap'
        if self.near(self.target):
            if self.pieces:
                self.say(self.hint+'. Пройди по отмеченным предметам.',2.6)
                return
            if self.stage==len(self.trip)-1:
                return 'ready'
            self.stage+=1
            self.start_puzzle()
            self.message_time=0
            return 'stamp'
        for i,p in enumerate(PORTS):
            if self.near(p):
                self.say(('Все письма сегодня пахнут солью.','Ложечки лежат под кассой.',
                          'На волне 104,1 передают погоду.','Вода тёплая. Ещё успеем искупаться.',
                          'Сегодня два сеанса. Второй по просьбе Миры.','На двери шесть зарубок.')[i]
                         if not self.broken else 'Изнутри кто-то дважды дёрнул ручку.')
                break

    def step(self,dt):
        self.age+=dt
        self.message_time=max(0,self.message_time-dt)
        self.fade=max(0,self.fade-dt)
        if self.cut>0:
            self.cut=max(0,self.cut-dt)
            return
        if self.pos==self.dest:
            if self.path:
                step=self.path.popleft()
                if not self.accessible(step):
                    self.stop()
                    return
                self.dest=step
            elif self.use_on_arrival:
                self.use_on_arrival=False
                return self.use()
            else:
                for k in reversed(self.keys):
                    dx,dy=DIRS[k]
                    p=self.pos[0]+dx,self.pos[1]+dy
                    self.facing=dx,dy
                    if self.accessible(p):
                        self.dest=p
                        break
            if self.pos==self.dest:
                return
            self.facing=self.dest[0]-self.pos[0],self.dest[1]-self.pos[1]
        self.progress+=dt*6.2
        if self.progress>=1:
            self.progress=0
            self.walked+=1
            self.trail.append(self.pos)
            self.pos=self.dest
            if self.slot in (22,30,34) and not self.soft and self.pieces and not self.veil and self.near(self.target):
                self.veil=True
            result=self.collect()
            if result:
                return result
            if not self.soft and not self.veil and not self.seen and self.walked>=8 and self.slot in (4,10,14,19,22,25,29,32,34,35):
                self.seen=True
                self.fade=2.8
                if self.slot>=19:
                    self.cut=1.35
                return 'echo'

    def camera(self):
        dx,dy=self.facing
        x=round((self.pos[0]+dx*self.progress)*16+8)
        y=round((self.pos[1]+dy*self.progress)*16+8)
        return x,y,x-160,y-96
