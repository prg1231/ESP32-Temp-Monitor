import paho.mqtt.client as mqtt
import json
import random

# ==================== MQTT 参数 ====================
STUDENT_ID      = "9006"
MQTT_BROKER     = "broker.emqx.io"
MQTT_PORT       = 1883
MQTT_TOPIC      = f"sc104/{STUDENT_ID}/get_temperature"
MQTT_SET_TOPIC  = f"sc104/{STUDENT_ID}/set_temperature"

# ==================== 全局变量 ====================
latest_temperature = None
latest_humidity = None

def on_connect(client, userdata, flags, reason_code, properties):
    print("已连接到 MQTT Broker，状态码：" + str(reason_code))
    client.subscribe(MQTT_TOPIC)
    print(f"已订阅主题：{MQTT_TOPIC}")

def on_message(client, userdata, msg):
    global latest_temperature, latest_humidity
    try:
        payload = msg.payload.decode("utf-8")
        data = json.loads(payload)
        latest_temperature = data.get("temperature")
        latest_humidity = data.get("humidity")
        print(f"收到消息 -> 温度: {latest_temperature}, 湿度: {latest_humidity}")
    except Exception as e:
        print("解析错误:", e)

def get_latest_data():
    return latest_temperature, latest_humidity

def publish_set_temperature(temp):
    if not client.is_connected():
        print("MQTT 未连接")
        return
    payload_json = json.dumps({"target_temperature": temp})
    client.publish(MQTT_SET_TOPIC, payload_json)
    print(f"已发送设定温度: {payload_json}")

# ==================== 创建并启动 ====================
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"pc-{STUDENT_ID}-{random.randint(1000, 9999)}")
client.on_connect = on_connect
client.on_message = on_message

try:
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
except Exception as e:
    print("MQTT 连接失败:", e)

client.loop_start()
print(f"MQTT 客户端已启动，等待数据...")