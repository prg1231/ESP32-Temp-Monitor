from machine import Pin, I2C
import ssd1306
import time
from dht import DHT11
import ujson
from umqtt.simple import MQTTClient
import network
import random

# ==================== 配置区 ====================
STUDENT_ID = "9006"
# 给板子的ID加上随机数，防止和网页端冲突互踢
MQTT_CLIENT_ID = f"esp32-{STUDENT_ID}-{random.randint(1000, 9999)}" 
MQTT_BROKER    = "broker.emqx.io"
MQTT_TOPIC_PUB = f"sc104/{STUDENT_ID}/get_temperature"
MQTT_TOPIC_SUB = f"sc104/{STUDENT_ID}/set_temperature"
WIFI_NAME      = "vivo S17t"
WIFI_PASSWORD  = "88888888"

PUBLISH_INTERVAL = 3      # 3秒发一次，更新更快
target_temperature = None

def sub_callback(topic, msg):
    global target_temperature
    try:
        data = ujson.loads(msg.decode())
        if "target_temperature" in data:
            target_temperature = data["target_temperature"]
            print("收到云端指令:", target_temperature)
    except Exception as e:
        print("解析错误:", e)

# 连WiFi
print(f"Connecting to WiFi {WIFI_NAME}", end="")
sta_if = network.WLAN(network.STA_IF)
sta_if.active(True)
sta_if.connect(WIFI_NAME, WIFI_PASSWORD)
timeout = 100
while not sta_if.isconnected() and timeout > 0:
    print(".", end="")
    time.sleep(0.1)
    timeout -= 1
print(" Connected!" if sta_if.isconnected() else " Failed!")

# 防死机重连函数
def connect_mqtt():
    try:
        c = MQTTClient(MQTT_CLIENT_ID, MQTT_BROKER)
        c.set_callback(sub_callback)
        c.connect()
        c.subscribe(MQTT_TOPIC_SUB)
        print("MQTT Connected!")
        return c
    except Exception as e:
        print("MQTT connect fail:", e)
        return None

client = connect_mqtt()

# 初始化硬件
i2c = I2C(0, scl=Pin(9), sda=Pin(8))
devices = i2c.scan()
oled = ssd1306.SSD1306_I2C(128, 64, i2c, addr=devices[0]) if devices else None
dht = DHT11(Pin(15)) 

# ==================== 主循环 ====================
while True:
    if client is None:
        client = connect_mqtt()
        time.sleep(1)
        continue

    try:
        client.check_msg()
    except Exception as e:
        print("网络断开，尝试重连...")
        client = connect_mqtt()

    temp = hum = None
    try:
        dht.measure()
        temp = dht.temperature()
        hum = dht.humidity()
    except Exception as e:
        print("传感器读取失败")

    if oled and temp is not None:
        oled.fill(0)
        oled.text(f"Temp: {temp} C", 0, 0)
        oled.text(f"Humid: {hum}%", 0, 15)
        oled.text(f"Set: {target_temperature} C", 0, 30) if target_temperature is not None else oled.text("Set: None", 0, 30)
        oled.show()

        if client is not None:
            payload = ujson.dumps({"temperature": temp, "humidity": hum})
            try:
                client.publish(MQTT_TOPIC_PUB, payload)
                print("publish succeeded:", payload)
            except Exception as e:
                print("发送失败，重连网络")
                client = connect_mqtt()

    time.sleep(PUBLISH_INTERVAL)