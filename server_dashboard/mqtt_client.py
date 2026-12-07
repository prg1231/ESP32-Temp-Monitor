import paho.mqtt.client as mqtt
import json

# ==================== MQTT 参数 ====================
STUDENT_ID      = "9006"
MQTT_BROKER     = "broker.emqx.io"
MQTT_PORT       = 1883
MQTT_TOPIC      = f"sc104/{STUDENT_ID}/get_temperature"   # 订阅：温湿度上报
MQTT_SET_TOPIC  = f"sc104/{STUDENT_ID}/set_temperature"   # 发布：目标温度下发

# ==================== 全局变量 ====================
latest_temperature = None
latest_humidity = None


def on_connect(client, userdata, flags, rc):
    print("已连接到 MQTT Broker，返回码：" + str(rc))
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
        print("消息内容:", msg.payload)


def get_latest_data():
    """Flask 可调用的接口：获取最新温湿度"""
    return latest_temperature, latest_humidity


def publish_set_temperature(temp):
    """向 ESP32 下发目标温度"""
    if not client.is_connected():
        print("MQTT 未连接，无法发布设定温度")
        return
    if temp is None:
        print("目标温度为空，取消发布")
        return
    payload_json = json.dumps({"target_temperature": temp})
    client.publish(MQTT_SET_TOPIC, payload_json)
    print(f"已发送设定温度: {payload_json} 到主题: {MQTT_SET_TOPIC}")


# ==================== 创建并启动 MQTT 客户端 ====================
client = mqtt.Client(client_id=f"pc-{STUDENT_ID}")
client.on_connect = on_connect
client.on_message = on_message

try:
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
except Exception as e:
    print("MQTT 连接失败:", e)

client.loop_start()
print(f"MQTT 客户端已启动，等待来自 {MQTT_TOPIC} 的消息...")