import time
import gc
import wifiCfg
import urequests
import ntptime
from m5ui import lcd
import config

class NetworkManager:
    def is_connected(self):
        try:
            return wifiCfg.wlan_sta.isconnected()
        except Exception:
            return False

    def connect(self):
        if not self.is_connected():
            try:
                wifiCfg.doConnect(config.WIFI_SSID, config.WIFI_PASSWORD)
            except Exception as e:
                print('Wi-Fi error:', e)
        if self.is_connected():
            try:
                ntptime.client(host='ntp.nict.jp', timezone=9)
            except Exception as e:
                print('NTP error:', e)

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
