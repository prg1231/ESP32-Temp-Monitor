from flask import Flask, render_template, request, redirect
import os
import time
from mqtt_client import get_latest_data, publish_set_temperature

app = Flask(__name__)
target_temperature = None

@app.route('/')
def index():
    global target_temperature
    # 等待最多2秒获取最新数据，防止网页显示 None
    wait_count = 0
    while get_latest_data() == (None, None) and wait_count < 20:
        time.sleep(0.1)
        wait_count += 1
        
    temperature, humidity = get_latest_data()
    return render_template(
        'index.html',
        temperature=temperature,
        humidity=humidity,
        target_temperature=target_temperature
    )

@app.route('/set-temperature', methods=['POST'])
def set_temperature():
    global target_temperature
    target_temp = request.form.get('target_temperature')
    if target_temp:
        try:
            target_temperature = float(target_temp)
            publish_set_temperature(target_temperature) 
        except ValueError:
            print("无效温度输入")
    return redirect('/')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)