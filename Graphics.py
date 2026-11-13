from m5ui import lcd

BG = 0x101E28
WHITE = 0xEDF6EB
MUTED = 0x92A7AD
GREEN = 0x7CD77A
YELLOW = 0xFFD675

PALETTE = {
    '.': BG, 'g': 0x459C59, 'G': GREEN, 'd': 0x2B663F,
    'b': 0x8E6040, 'B': 0xC58B50, 'w': WHITE, 'k': 0x203443,
    'p': 0xFFACAB, 'y': YELLOW
}

SPRITES = (
    # 0: SPROUT
    ('................', '................', '................', '................',
     '................', '....GG....GG....', '....gGG..GGg....', '.....gGGGGg.....',
     '.......gg.......', '.......gg.......', '.......gg.......', '.......bb.......',
     '......bBBb......', '.....bBBBBb.....', '................', '................'),
    # 1: PLANT
    ('................', '................', '.......GG.......', '......GGGg......',
     '.......gg.......', '...GG..gg..GG...', '...gGG.gg.GGg...', '....gGGggGGg....',
     '.....gggggg.....', '.......gg.......', '.......bb.......', '.......bb.......',
     '......bBBb......', '.....bBBBBb.....', '................', '................'),
    # 2: TREE_SMALL
    ('................', '.......GG.......', '......GGGg......', '.....GGGGgg.....',
     '....GGGGGGgg....', '.....GGGGgg.....', '....GGGGGGgg....', '...GGGGGGGGgg...',
     '....dddddddd....', '.......bB.......', '.......bB.......', '.......bB.......',
     '......bbBB......', '.....bBBBBb.....', '................', '................'),
    # 3: TREE_MEDIUM
    ('......GGGG......', '....GGGGGGgg....', '...GGGGGGGGgg...', '..GGGGGGGGGGgg..',
     '..GGGGGGGGGGgg..', '.GGGGGGGGGGGGgg.', '.gGGGGGGGGGGggg.', '..ggGGGGGGgggg..',
     '...ddddddddd....', '......bBBb......', '......bBBb......', '......bBBb......',
     '.....bbBBbb.....', '....bbBBBBbb....', '................', '................'),
    # 4: TREE_BIG
    ('.....GGGGGG.....', '...GGGGGGGGgg...', '..GGGGGGGGGGgg..', '.GGGGGGGGGGGGgg.',
     'GGGGGGGGGGGGGGgg', 'GGGGGGGGGGGGGGgg', 'gGGGGGGGGGGGGggg', '.gGGGGGGGGGGggg.',
     '..ggGGGGGGgggg..', '....dddddddd....', '......bBBb......', '......bBBb......',
     '.....bbBBbb.....', '....bbBBBBbb....', '...gggggggggg...', '................'),
    # 5: BUNNY
    ('...ww.....ww....', '...wpw...wpw....', '...wpw...wpw....', '...www...www....',
     '....wwwwwww.....', '...wwwwwwwww....', '..wwwkwwwkwww...', '..wwwwwwwwwww...',
     '..wwwpwpwpwww...', '...wwwwwwwww....', '....wwwwwww.....', '...wwwwwwwww....',
     '..wwwwwwwwwww...', '..www.....www...', '................', '................'),
    # 6: MOON
    ('................', '......yyyy......', '....yyyyy.......', '...yyyyy........',
     '..yyyyy.........', '..yyyy..........', '.yyyyy..........', '.yyyyy..........',
     '.yyyyyy.........', '..yyyyyy........', '..yyyyyyyy......', '...yyyyyyyyyy...',
     '....yyyyyyyy....', '......yyyy......', '................', '................')
)

DIGITS = {
    '0': ('111','101','101','101','111'), '1': ('010','110','010','010','111'),
    '2': ('111','001','111','100','111'), '3': ('111','001','111','001','111'),
    '4': ('101','101','111','001','001'), '5': ('111','100','111','001','111'),
    '6': ('111','100','111','101','111'), '7': ('111','001','010','010','010'),
    '8': ('111','101','111','101','111'), '9': ('111','101','111','001','111'),
    ':': ('0','1','0','1','0')
}

class DisplayUI:
    def __init__(self):
        self.cache = {}

    def _draw_sprite(self, index):
        prev = self.cache.get('sprite')
        if prev == index:
            return
        old = SPRITES[prev] if prev is not None else None
        new = SPRITES[index]
        for r in range(16):
            for c in range(16):
                px = new[r][c]
                if px != (old[r][c] if old else '.'):
                    lcd.fillRect(112 + c * 6, 44 + r * 6, 6, 6, PALETTE[px])
        self.cache['sprite'] = index

    def _draw_clock(self, text):
        old = self.cache.get('clock')
        if old == text:
            return
        scale = 5
        width = sum((len(DIGITS[ch][0]) + 1) * scale for ch in text) - scale
        if old is None or len(old) != len(text):
            lcd.fillRect(0, 152, 320, 30, BG)
            old = None
        x = (320 - width) // 2
        for i, ch in enumerate(text):
            glyph = DIGITS[ch]
            if old is None or old[i] != ch:
                lcd.fillRect(x, 152, len(glyph[0]) * scale, 5 * scale, BG)
                for r, line in enumerate(glyph):
                    for c, bit in enumerate(line):
                        if bit == '1':
                            lcd.fillRect(x + c * scale, 152 + r * scale, scale - 1, scale - 1, WHITE)
            x += (len(glyph[0]) + 1) * scale
        self.cache['clock'] = text

    def _cached_text(self, key, text, color, x, y, w, h, size=1):
        val = (text, color)
        if self.cache.get(key) != val:
            lcd.fillRect(x, y, w, h, BG)
            lcd.fontSize(size)
            lcd.print(text, x, y, color)
            self.cache[key] = val

    def update(self, mode, running, wifi_on, rfid_status, trees, time_text, sprite_idx):
        if not self.cache.get('ready'):
            lcd.clear(BG)
            self.cache.clear()
            self.cache['ready'] = True
            lcd.fontSize(1)
            lcd.print('A:MODE   B:START/PAUSE   C:RESET', 16, 225, MUTED)

        titles = ('SLEEP', 'STUDY', 'BREAK')
        self._cached_text('title', titles[mode], WHITE, 18, 12, 160, 24, 2)
        self._cached_text('wifi', 'WiFi ON' if wifi_on else 'WiFi OFF', GREEN if wifi_on else MUTED, 230, 16, 90, 16)
        self._draw_sprite(sprite_idx)
        self._draw_clock(time_text)
        self._cached_text('status', 'RUNNING' if running else 'PAUSED', GREEN if running else YELLOW, 105, 186, 200, 22, 2)
        self._cached_text('rfid', 'RFID:' + rfid_status, MUTED, 16, 210, 170, 12)
        self._cached_text('trees', 'TREES:' + str(trees), GREEN, 220, 210, 100, 12)