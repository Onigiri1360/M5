import time
import gc
import wifiCfg
import urequests
import usocket
import ustruct
from machine import RTC
from m5ui import lcd
import config

class NetworkManager:
    def is_connected(self):
        try:
            return wifiCfg.wlan_sta.isconnected()
        except Exception:
            return False

    def get_ntp_time(self, ntp_server='ntp.nict.jp'):
        """NTPサーバーからJST時刻タプルを取得する（MicroPython/M5Stack対応）"""
        NTP_DELTA = 2208988800  # 1900年と1970年の秒数差
        try:
            ntp_query = bytearray(48)
            ntp_query[0] = 0x1B
            addr = usocket.getaddrinfo(ntp_server, 123)[0][-1]
            s = usocket.socket(usocket.AF_INET, usocket.SOCK_DGRAM)
            s.settimeout(5)
            s.sendto(ntp_query, addr)
            msg = s.recv(48)
            s.close()

            val = ustruct.unpack('!I', msg[40:44])[0]
            # UTCエポック秒にJST(+9時間 = 32400秒)を加算
            jst_timestamp = (val - NTP_DELTA) + 9 * 3600
            return time.localtime(jst_timestamp)
        except Exception as e:
            print('NTPサーバーへの接続に失敗しました:', e)
            return None

    def sync_rtc(self, ntp_server='ntp.nict.jp'):
        """取得したNTP時刻をM5Stack本体のRTCに反映する"""
        dt_jst = self.get_ntp_time(ntp_server)
        if dt_jst:
            # RTC.datetime形式: (year, month, day, weekday, hour, minute, second, subseconds)
            RTC().datetime((dt_jst[0], dt_jst[1], dt_jst[2], dt_jst[6], dt_jst[3], dt_jst[4], dt_jst[5], 0))
            formatted = '{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}'.format(
                dt_jst[0], dt_jst[1], dt_jst[2], dt_jst[3], dt_jst[4], dt_jst[5]
            )
            print('NTP時刻同期完了 (JST):', formatted)
            return dt_jst
        return None

    def connect(self):
        if not self.is_connected():
            try:
                wifiCfg.doConnect(config.WIFI_SSID, config.WIFI_PASSWORD)
            except Exception as e:
                print('Wi-Fi error:', e)
        if self.is_connected():
            self.sync_rtc('ntp.nict.jp')

    def post_status(self, status):
        if not self.is_connected():
            return
        req = None
        now = time.localtime()
        payload = {
            'url': config.GAS_URL,
            'year': now[0], 'month': now[1], 'day': now[2],
            'hour': now[3], 'minute': now[4], 'second': now[5],
            'status': status
        }
        try:
            req = urequests.request(method='POST', url=config.API_URL, json=payload)
            if req.status_code == 200:
                lcd.print(req.text, 132, 19, 0x7CD77A)
        except Exception as e:
            print('POST error:', e)
        finally:
            if req:
                req.close()
            gc.collect()
