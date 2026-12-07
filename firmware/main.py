from machine import Pin, I2C
import ssd1306
import time
from dht import DHT11
import ujson
from umqtt.simple import MQTTClient
import network

# ==================== 配置区 ====================
STUDENT_ID = "9006"                                    # 学号后4位
MQTT_CLIENT_ID = f"esp32-{STUDENT_ID}"                 # 客户端ID，带学号避免撞车
MQTT_BROKER    = "broker.emqx.io"
MQTT_USER      = ""
MQTT_PASSWORD  = ""
MQTT_TOPIC_PUB = f"sc104/{STUDENT_ID}/get_temperature"  # 发布：上报温湿度
MQTT_TOPIC_SUB = f"sc104/{STUDENT_ID}/set_temperature"  # 订阅：接收目标温度
WIFI_NAME      = "SUNQ_WIFI"
WIFI_PASSWORD  = "sc104SC#"

PUBLISH_INTERVAL = 10      # 上报周期（秒）
WIFI_TIMEOUT     = 100     # WiFi 连接超时（0.1s 为单位，即10秒）

# ==================== 全局变量 ====================
target_temperature = None  # 上次接收到的目标温度


# ==================== MQTT 订阅回调 ====================
def sub_callback(topic, msg):
    global target_temperature
    try:
        data = ujson.loads(msg.decode())
        if "target_temperature" in data:
            target_temperature = data["target_temperature"]
            print("topic:", topic.decode())
            print("receive target:", target_temperature)
    except Exception as e:
        print("parse error:", e)


# ==================== 连接 WiFi（带超时） ====================
print(f"Connecting to WiFi {WIFI_NAME}", end="")
sta_if = network.WLAN(network.STA_IF)
sta_if.active(True)
sta_if.connect(WIFI_NAME, WIFI_PASSWORD)
timeout = WIFI_TIMEOUT
while not sta_if.isconnected() and timeout > 0:
    print(".", end="")
    time.sleep(0.1)
    timeout -= 1
if sta_if.isconnected():
    print(" Connected!")
else:
    print(" WiFi connect timeout!")


# ==================== 连接 MQTT（带容错） ====================
def connect_mqtt():
    """创建并连接 MQTT 客户端，返回 client 对象；失败返回 None"""
    try:
        c = MQTTClient(MQTT_CLIENT_ID, MQTT_BROKER,
                       user=MQTT_USER, password=MQTT_PASSWORD)
        c.set_callback(sub_callback)
        c.connect()
        c.subscribe(MQTT_TOPIC_SUB)
        print("MQTT connected and subscribed:", MQTT_TOPIC_SUB)
        return c
    except Exception as e:
        print("MQTT connect failed:", e)
        return None


print("Connecting to MQTT server...")
client = connect_mqtt()


# ==================== 初始化 I2C 和 OLED ====================
i2c = I2C(0, scl=Pin(4), sda=Pin(5))
time.sleep(0.5)
devices = i2c.scan()
if not devices:
    raise Exception("OLED not found on I2C bus")
print("I2C devices found:", devices)

oled = ssd1306.SSD1306_I2C(128, 64, i2c, addr=devices[0])

# ==================== 初始化 DHT11 ====================
dht = DHT11(Pin(6))


# ==================== 主循环 ====================
while True:
    # 1. 处理 MQTT 订阅消息（断线不影响采集）
    if client is not None:
        try:
            client.check_msg()
        except Exception as e:
            print("MQTT check error:", e)
            client = connect_mqtt()   # 尝试重连

    # 2. 读取温湿度
    try:
        dht.measure()
        temp = dht.temperature()
        hum = dht.humidity()
    except Exception as e:
        print("读取传感器失败:", e)
        temp = hum = None

    # 3. 更新 OLED 显示
    oled.fill(0)
    if temp is not None and hum is not None:
        oled.text(f"Temp: {temp} C", 0, 0)
        oled.text(f"Humid: {hum}%", 0, 15)

        # 4. 发布数据（断线不影响显示）
        if client is not None:
            payload = ujson.dumps({
                "temperature": temp,
                "humidity": hum,
            })
            try:
                client.publish(MQTT_TOPIC_PUB, payload)
                print("publish succeeded:", payload)
            except Exception as e:
                print("publish failed:", e)
                client = connect_mqtt()
    else:
        oled.text("Sensor Error", 0, 0)

    # 5. 显示目标温度
    if target_temperature is not None:
        oled.text(f"Set: {target_temperature} C", 0, 30)
    else:
        oled.text("Set: None", 0, 30)

    oled.show()

    time.sleep(PUBLISH_INTERVAL)