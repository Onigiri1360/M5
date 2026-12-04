import time
import unit
from m5stack import btnA, btnB, btnC, speaker
import config
from graphics import DisplayUI
from network_mgr import NetworkManager

MODE_SLEEP = 0
MODE_STUDY_WORK = 1
MODE_STUDY_BREAK = 2

class PomodoroApp:
    def __init__(self):
        self.ui = DisplayUI()
        self.net = NetworkManager()
        self.mode = MODE_SLEEP
        self.running = False
        self.seconds_counter = 0
        self.pomodoro_seconds = config.WORK_SECONDS
        self.completed_trees = 0
        self.partial_ms = 0
        self.last_tick = time.ticks_ms()
        self.btn_events = 0

        self.alarm_rem = 0
        self.alarm_next = 0
        self.alarm_freq = 880
        self.alarm_dur = 150

        self.rfid = None
        self.rfid_status = 'OFF'
        self._init_hardware()

    def _init_hardware(self):
        if config.USE_RFID:
            try:
                self.rfid = unit.get(unit.RFID, unit.PORTA)
                self.rfid_status = 'WAIT'
            except Exception:
                self.rfid_status = 'ERROR'
        btnA.wasPressed(lambda: self._on_btn(1))
        btnB.wasPressed(lambda: self._on_btn(2))
        btnC.wasPressed(lambda: self._on_btn(4))

    def _on_btn(self, mask):
        self.btn_events |= mask

    def _start_alarm(self, freq, dur, rep):
        self.alarm_freq, self.alarm_dur, self.alarm_rem = freq, dur, rep
        self.alarm_next = time.ticks_ms()

    def _poll_alarm(self, now):
        if self.alarm_rem and time.ticks_diff(now, self.alarm_next) >= 0:
            try:
                speaker.tone(self.alarm_freq, self.alarm_dur)
                self.alarm_rem -= 1
                self.alarm_next = time.ticks_add(time.ticks_ms(), self.alarm_dur + 100)
            except Exception:
                self.alarm_rem = 0

    def _set_running(self, val):
        self._advance_timer(time.ticks_ms())
        self.running = val
        self.last_tick = time.ticks_ms()

    def _advance_timer(self, now):
        elapsed = time.ticks_diff(now, self.last_tick)
        self.last_tick = now
        if not self.running:
            return
        self.partial_ms += elapsed
        count = self.partial_ms // 1000
        self.partial_ms %= 1000
        if self.mode == MODE_SLEEP:
            self.seconds_counter += count
            return
        while count > 0:
            if count < self.pomodoro_seconds:
                self.pomodoro_seconds -= count
                break
            count -= self.pomodoro_seconds
            if self.mode == MODE_STUDY_WORK:
                self.completed_trees += 1
                self.mode = MODE_STUDY_BREAK
                self.pomodoro_seconds = config.BREAK_SECONDS
                self._start_alarm(880, 150, 3)
            else:
                self.mode = MODE_STUDY_WORK
                self.pomodoro_seconds = config.WORK_SECONDS
                self._start_alarm(440, 200, 2)

    def _process_buttons(self):
        ev = self.btn_events
        self.btn_events = 0
        if ev & 1 and not self.running:
            if self.mode == MODE_SLEEP:
                self.mode = MODE_STUDY_WORK
                self.pomodoro_seconds = config.WORK_SECONDS
            else:
                self.mode = MODE_SLEEP
                self.seconds_counter = 0
            self.partial_ms = 0
        if ev & 2:
            self._set_running(not self.running)
        if ev & 4:
            self._set_running(False)
            if self.mode == MODE_SLEEP:
                self.seconds_counter = 0
            else:
                self.mode = MODE_STUDY_WORK
                self.pomodoro_seconds = config.WORK_SECONDS
            self.partial_ms = 0
            self.alarm_rem = 0

    def _poll_rfid(self):
        if not self.rfid:
            return
        try:
            self.rfid.init()
            card_on = bool(self.rfid.isCardOn())
            self.rfid_status = 'CARD' if card_on else 'NO CARD'
            labels = ('Sleep', 'Study', 'Pomodoro')
            if card_on and not self.running:
                self._set_running(True)
                self.net.post_status(labels[self.mode] + '-Started')
            elif not card_on and self.running:
                self._set_running(False)
                suffix = '-Ended' if self.mode == MODE_STUDY_BREAK else '-Stopped'
                self.net.post_status(labels[self.mode] + suffix)
        except Exception:
            self.rfid_status = 'ERROR'

    def _render(self):
        if self.mode == MODE_SLEEP:
            sprite = 6
            h = self.seconds_counter // 3600
            text = '{:02d}:{:02d}:{:02d}'.format(h, self.seconds_counter % 3600 // 60, self.seconds_counter % 60)
        else:
            text = '{:02d}:{:02d}'.format(self.pomodoro_seconds // 60, self.pomodoro_seconds % 60)
            sprite = 5 if self.mode == MODE_STUDY_BREAK else min(4, (config.WORK_SECONDS - self.pomodoro_seconds) * 5 // config.WORK_SECONDS)
        self.ui.update(self.mode, self.running, self.net.is_connected(), self.rfid_status, self.completed_trees, text, sprite)

    def run(self):
        self.net.connect()
        self.last_tick = time.ticks_ms()
        last_rfid = time.ticks_add(self.last_tick, -250)
        last_disp = time.ticks_add(self.last_tick, -100)
        self._render()

        while True:
            now = time.ticks_ms()
            self._advance_timer(now)
            if time.ticks_diff(now, last_rfid) >= 250:
                self._poll_rfid()
                last_rfid = time.ticks_ms()
            self._process_buttons()
            self._poll_alarm(time.ticks_ms())
            if time.ticks_diff(now, last_disp) >= 100:
                self._render()
                last_disp = now
            time.sleep(0.02)
