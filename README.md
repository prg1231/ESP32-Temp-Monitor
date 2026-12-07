基于 ESP32 的温湿度实时监控与远程控制系统
1. 项目简介
本项目是一个完整的物联网（IoT）闭环系统。系统以 ESP32-S3 为主控芯片，使用 DHT11 传感器实时采集环境温湿度，通过 SSD1306 OLED 屏幕进行本地显示。数据通过 MQTT 协议上传至云端，并同步在本地电脑上的 Web 网页看板进行可视化展示。用户可通过 Web 网页下发“目标温度”指令，终端设备接收后实时更新屏幕显示，实现了“感知 - 传输 - 监控 - 控制”的完整链路。

2. 系统架构
感知层（客户端）：ESP32-S3 + DHT11 温湿度传感器。

显示与执行层：SSD1306 OLED 屏幕。

网络层：Wi-Fi + MQTT 协议（EMQX 公共服务器）。

应用层（服务端）：Python Flask Web 框架 + HTML/JS 网页看板。

3. 硬件接线说明
硬件模块	引脚连接	备注
OLED (I2C)	SCL -> IO9, SDA -> IO8, VCC -> 3.3V, GND -> GND	注意供电必须接 3.3V
DHT11 传感器	DATA -> IO15, VCC -> 3.3V, GND -> GND	需接上拉电阻（模块自带可忽略）
4. MQTT 通信协议
Broker 服务器: broker.emqx.io (端口: 1883)

上行数据（设备发布 / 网页订阅）:

Topic: sc104/9006/get_temperature (注：请将9006替换为你的学号)

Payload: {"temperature": 26, "humidity": 60}

下行指令（网页发布 / 设备订阅）:

Topic: sc104/9006/set_temperature

Payload: {"target_temperature": 25.0}

5. 代码目录结构
text
ESP32_Temp_Monitor/
│
├── README.md                <-- 本说明文档
│
├── firmware/                <-- 硬件客户端（ESP32端）代码
│   ├── main.py              <-- ESP32主控程序（采集、显示、联网、收发）
│   ├── boot.py              <-- MicroPython启动脚本（保持默认）
│   └── ssd1306.py           <-- OLED驱动库（第三方）
│
└── server_dashboard/        <-- 服务端（电脑端）代码
    ├── app.py               <-- Flask Web 服务主程序
    ├── mqtt_client.py       <-- 处理 MQTT 通信逻辑的模块
    ├── requirements.txt     <-- 依赖库列表
    └── templates/           <-- Web 前端页面文件夹
6. 运行与部署说明
6.1 客户端部署 (ESP32)
使用 USB 线将 ESP32 开发板连接至电脑。

打开 Thonny 或 VS Code (PyMakr)，将 firmware 目录下的 main.py 和 ssd1306.py 上传至开发板。

修改 main.py 中的 WIFI_NAME 和 WIFI_PASSWORD 为你实际使用的 2.4G 频段 Wi-Fi 账号密码。

重启设备，即可看到屏幕亮起并开始联网上报数据。

6.2 服务端部署 (Web 看板)
确保电脑已安装 Python 环境。

进入 server_dashboard 目录，打开终端。

安装所需依赖：

bash
pip install -r requirements.txt
启动 Flask 服务器：

bash
python app.py
打开电脑浏览器，访问 http://127.0.0.1:5000 即可查看实时看板并进行远程控制。

7. 项目亮点
双向数据链路：不仅实现了硬件环境数据的云端上报，还实现了云端指令反向下发至硬件。

软硬结合可视化：同时包含了硬件端 OLED 本地显示与 PC 端 Web 网页远程数据大屏展示。

异常容错机制：硬件端加入了断网重连与传感器读取容错逻辑，服务端使用非阻塞线程监听 MQTT，保证系统稳定性。

