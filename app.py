import random
import math
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

state = {
    "t": 0,
    "center_x": 116.405,
    "center_y": 39.904,
}

# ── Alert diagnostics ──────────────────────────────────────────────────
ALERT_DIAGNOSTICS = {
    "1号高压线塔结构感知正常，无外物侵入": {
        "confidence": 98.7, "detail": "多普勒频移与微动特征分析均无异常，塔体倾斜角 0.03°。",
        "action": "无需干预，系统持续监测中。",
    },
    "2号变压器红外热像感知正常，温度在阈值内": {
        "confidence": 97.2, "detail": "红外热像峰值 42.1°C（阈值 85°C），油位及绝缘状态良好。",
        "action": "无需干预，按周计划复检。",
    },
    "北区温室大棚作物长势及反射体感知状态良好": {
        "confidence": 95.8, "detail": "SAR 后向散射系数稳定，NDVI 指数 0.78，叶面积指数正常。",
        "action": "建议维持当前滴灌与补光策略。",
    },
    "5G基站天线倾角与覆盖感知数据无异常": {
        "confidence": 96.3, "detail": "天线水平/垂直波束指向偏差 < 0.2°，RSRP 覆盖达标。",
        "action": "无需调整，天线姿态正常。",
    },
    "3号灌溉水渠水位过高，存在溢出风险": {
        "confidence": 91.4, "detail": "InSAR 形变反演水位超警戒线 0.42 m，流速 3.1 m/s。",
        "action": "已自动联动下游闸门开启 30%，通知巡检员前往3号渠。",
    },
    "东区光伏板阵列发现局部热斑异常": {
        "confidence": 88.9, "detail": "长波红外感知第 12-15 组电池片温度较邻区高 18.6°C。",
        "action": "建议切断该组串逆变器，安排运维人员清洁或更换。",
    },
    "南侧农田土壤湿度感知偏低，建议启动滴灌": {
        "confidence": 93.2, "detail": "GNSS-R 土壤湿度反演值 18.4%，低于作物适宜下限 25%。",
        "action": "自动联动南区滴灌系统，预计补水时长 40 分钟。",
    },
    "无人机电池电量 72%，预计剩余巡检时间 18 分钟": {
        "confidence": 99.9, "detail": "当前功耗 380 W，剩余电量 72%，航线剩余里程 8.6 km。",
        "action": "建议在 10 分钟后启动自动返航，确保安全降落。",
    },
    "4号通信铁塔结构振动感知幅值正常": {
        "confidence": 96.1, "detail": "加速度传感器峰值 0.08 m/s²（阈值 0.50 m/s²），螺栓应力无异常。",
        "action": "无需干预，结构健康度 A 级。",
    },
    "西侧防护林带发现可疑移动目标侵入": {
        "confidence": 94.5, "detail": "微多普勒特征匹配人体步态，目标速度 4.2 m/s，方位 287°。",
        "action": "已自动联动临近广播进行驱离提示，同时推送给派出所值班室。",
    },
    "北斗/GPS 差分定位精度维持厘米级，RTK 链路稳定": {
        "confidence": 99.6, "detail": "RTK 固定解锁定卫星 18 颗，水平精度 0.8 cm，垂直精度 1.5 cm。",
        "action": "定位系统工作正常，无需干预。",
    },
    "粮仓温湿度通感数据正常，无霉变风险": {
        "confidence": 95.0, "detail": "仓内温度 22.4°C，相对湿度 58%，CO₂ 浓度 410 ppm。",
        "action": "维持当前通风策略，无霉变风险。",
    },
    "东侧鱼塘溶解氧感知偏低，存在缺氧风险": {
        "confidence": 89.7, "detail": "多光谱反演溶解氧 3.2 mg/L（阈值 5.0 mg/L），水体浊度偏高。",
        "action": "已联动增氧机自动开启，持续时间 30 分钟。",
    },
    "村道3号桥梁结构微形变感知异常": {
        "confidence": 85.3, "detail": "GB-InSAR 形变速率 0.8 mm/d，超过安全阈值 0.5 mm/d。",
        "action": "建议派遣工程师现场复核，暂时限制重型车辆通行。",
    },
    "南坡梯田水土流失感知预警": {
        "confidence": 87.6, "detail": "多时相 SAR 相干性下降 32%，植被覆盖率较上月降低 18%。",
        "action": "建议采取护坡措施并补种固土植被。",
    },
    "智慧路灯杆 #12 倾斜角感知超标": {
        "confidence": 92.1, "detail": "MEMS 倾角传感器读数 2.8°（阈值 2.0°），地基疑似沉降。",
        "action": "已标记维护工单，建议 48h 内现场加固处理。",
    },
    "分布式光伏逆变器 #7 效率感知下降": {
        "confidence": 90.4, "detail": "逆变器转换效率 91.2%（正常 > 96%），直流侧可能存在遮挡或老化。",
        "action": "建议检查该组串光伏板清洁度及接线状态。",
    },
}

# ── Village landmarks (fixed POIs) ────────────────────────────────────
LANDMARKS = [
    {"name": "高压线塔 #1", "x": 116.401, "y": 39.907, "icon": "tower"},
    {"name": "灌溉泵站", "x": 116.408, "y": 39.900, "icon": "pump"},
    {"name": "温室大棚区", "x": 116.411, "y": 39.906, "icon": "greenhouse"},
    {"name": "粮仓", "x": 116.403, "y": 39.902, "icon": "granary"},
    {"name": "光伏阵列", "x": 116.409, "y": 39.901, "icon": "solar"},
    {"name": "通信基站", "x": 116.399, "y": 39.905, "icon": "tower"},
    {"name": "鱼塘监测站", "x": 116.406, "y": 39.898, "icon": "pond"},
    {"name": "梯田观测点", "x": 116.397, "y": 39.903, "icon": "field"},
]


def generate_trajectory(t, mode="agriculture", emergency_return=False):
    points = []
    cx, cy = state["center_x"], state["center_y"]
    if emergency_return:
        progress = min(1.0, t * 0.04)
        sx, sy = cx + 0.006, cy + 0.004
        ex, ey = cx - 0.016, cy - 0.016
        for i in range(60):
            frac = i / 59
            x = sx + (ex - sx) * frac * progress + random.uniform(-0.0002, 0.0002)
            y = sy + (ey - sy) * frac * progress + random.uniform(-0.0002, 0.0002)
            points.append({"x": round(x, 6), "y": round(y, 6)})
    elif mode == "infrastructure":
        wpts = [
            (cx - 0.007, cy - 0.006), (cx, cy - 0.006), (cx + 0.007, cy - 0.004),
            (cx + 0.007, cy + 0.001), (cx, cy + 0.004), (cx - 0.007, cy + 0.002),
            (cx - 0.004, cy - 0.003), (cx + 0.004, cy + 0.005),
        ]
        for i in range(60):
            seg = (i * 0.08 + t * 0.025) % len(wpts)
            idx = int(seg) % len(wpts)
            frac = seg - int(seg)
            nxt = (idx + 1) % len(wpts)
            x = wpts[idx][0] + (wpts[nxt][0] - wpts[idx][0]) * frac + random.uniform(-0.0004, 0.0004)
            y = wpts[idx][1] + (wpts[nxt][1] - wpts[idx][1]) * frac + random.uniform(-0.0004, 0.0004)
            points.append({"x": round(x, 6), "y": round(y, 6)})
    else:
        for i in range(60):
            angle = (t * 0.02 + i * 0.1) % (2 * math.pi)
            r = 0.008
            x = cx + r * math.sin(angle) * 1.5 + random.uniform(-0.0003, 0.0003)
            y = cy + r * math.cos(angle) * 1.2 + random.uniform(-0.0003, 0.0003)
            points.append({"x": round(x, 6), "y": round(y, 6)})
    return points


def generate_isac_metrics(t, comm_weight=0.5, sensing_weight=0.5):
    total = comm_weight + sensing_weight
    cw = comm_weight / total if total > 0 else 0.5
    sw = sensing_weight / total if total > 0 else 0.5
    base_rate = 650 + 300 * cw + 100 * math.sin(t * 0.05)
    noise = random.uniform(-30, 30) * max(0.1, 1.0 / (1 + t * 0.03))
    comm_rate = round(base_rate + noise, 1)
    base_acc = (4.0 - 2.5 * sw) * math.exp(-t * 0.02) + (0.3 - 0.2 * sw)
    acc_noise = random.uniform(-0.1, 0.1) * max(0.1, 1.0 / (1 + t * 0.05))
    sensing_acc = round(max(0.03, base_acc + acc_noise), 3)
    return comm_rate, sensing_acc


def generate_telemetry(t, mode="agriculture", emergency_return=False):
    battery = round(max(5, 100 - t * 0.15 - random.uniform(-1, 1)), 1)
    if emergency_return:
        battery = round(battery - 0.3, 1)
    altitude = round(80 + 15 * math.sin(t * 0.04) + random.uniform(-2, 2), 1)
    speed = round(8 + 3 * math.sin(t * 0.06) + random.uniform(-0.5, 0.5), 1)
    if emergency_return:
        speed = round(12 + random.uniform(-1, 1), 1)
    wind = round(2.5 + 1.5 * math.sin(t * 0.03) + random.uniform(-0.8, 0.8), 1)
    temp = round(26.5 + 3 * math.sin(t * 0.015) + random.uniform(-0.5, 0.5), 1)
    humidity = round(58 + 10 * math.sin(t * 0.02) + random.uniform(-2, 2), 1)
    ndvi = round(0.72 + 0.08 * math.sin(t * 0.01) + random.uniform(-0.02, 0.02), 3)
    coverage = round(min(98, 30 + t * 0.25 + random.uniform(-1, 1)), 1)
    return {
        "battery": max(0, battery), "altitude": altitude, "speed": speed,
        "wind": wind, "temperature": temp, "humidity": humidity,
        "ndvi": ndvi, "coverage": min(100, coverage),
    }


def generate_soil_sensors(t):
    return {
        "北区麦田": {
            "moisture": round(28 + 8 * math.sin(t * 0.02) + random.uniform(-1.5, 1.5), 1),
            "ph": round(6.5 + 0.3 * math.sin(t * 0.01) + random.uniform(-0.05, 0.05), 1),
            "temp": round(22.5 + 2 * math.sin(t * 0.015) + random.uniform(-0.3, 0.3), 1),
        },
        "南区稻田": {
            "moisture": round(42 + 5 * math.sin(t * 0.018) + random.uniform(-1, 1), 1),
            "ph": round(6.2 + 0.2 * math.sin(t * 0.012) + random.uniform(-0.04, 0.04), 1),
            "temp": round(24.0 + 1.8 * math.sin(t * 0.014) + random.uniform(-0.3, 0.3), 1),
        },
        "东区菜地": {
            "moisture": round(32 + 6 * math.sin(t * 0.022) + random.uniform(-1.2, 1.2), 1),
            "ph": round(6.8 + 0.25 * math.sin(t * 0.011) + random.uniform(-0.05, 0.05), 1),
            "temp": round(23.2 + 2.2 * math.sin(t * 0.016) + random.uniform(-0.3, 0.3), 1),
        },
    }


def generate_facilities(t):
    pump_running = (t % 20) < 12
    return {
        "irrigation_pump": {
            "name": "灌溉泵站 #1",
            "status": "running" if pump_running else "standby",
            "flow_rate": round(3.2 + random.uniform(-0.2, 0.2), 1) if pump_running else 0,
            "pressure": round(0.35 + random.uniform(-0.02, 0.02), 2) if pump_running else 0,
        },
        "solar_plant": {
            "name": "分布式光伏电站",
            "power": round(85 + 35 * math.sin(t * 0.025) + random.uniform(-3, 3), 1),
            "efficiency": round(94.5 + 2 * math.sin(t * 0.02) + random.uniform(-0.5, 0.5), 1),
            "status": "normal",
        },
        "greenhouse": {
            "name": "智能温室大棚",
            "co2": round(420 + 30 * math.sin(t * 0.03) + random.uniform(-5, 5), 0),
            "light": round(28000 + 8000 * math.sin(t * 0.028) + random.uniform(-500, 500), 0),
            "ventilation": "auto",
        },
    }


def generate_alerts(t, mode="agriculture"):
    agriculture_alerts = [
        {"level": "safe", "msg": "北区温室大棚作物长势及反射体感知状态良好"},
        {"level": "safe", "msg": "粮仓温湿度通感数据正常，无霉变风险"},
        {"level": "info", "msg": "南侧农田土壤湿度感知偏低，建议启动滴灌"},
        {"level": "warning", "msg": "3号灌溉水渠水位过高，存在溢出风险"},
        {"level": "warning", "msg": "南坡梯田水土流失感知预警"},
        {"level": "warning", "msg": "东侧鱼塘溶解氧感知偏低，存在缺氧风险"},
    ]
    infrastructure_alerts = [
        {"level": "safe", "msg": "1号高压线塔结构感知正常，无外物侵入"},
        {"level": "safe", "msg": "2号变压器红外热像感知正常，温度在阈值内"},
        {"level": "safe", "msg": "4号通信铁塔结构振动感知幅值正常"},
        {"level": "warning", "msg": "东区光伏板阵列发现局部热斑异常"},
        {"level": "warning", "msg": "西侧防护林带发现可疑移动目标侵入"},
        {"level": "warning", "msg": "村道3号桥梁结构微形变感知异常"},
        {"level": "warning", "msg": "智慧路灯杆 #12 倾斜角感知超标"},
        {"level": "warning", "msg": "分布式光伏逆变器 #7 效率感知下降"},
    ]
    common_alerts = [
        {"level": "info", "msg": "北斗/GPS 差分定位精度维持厘米级，RTK 链路稳定"},
        {"level": "info", "msg": "无人机电池电量 72%，预计剩余巡检时间 18 分钟"},
        {"level": "safe", "msg": "5G基站天线倾角与覆盖感知数据无异常"},
        {"level": "safe", "msg": "北区温室大棚作物长势及反射体感知状态良好"},
    ]
    pool = agriculture_alerts if mode == "agriculture" else infrastructure_alerts
    rng = random.Random(t)
    rng.shuffle(pool)
    selected = pool[:4]
    rng2 = random.Random(t + 999)
    rng2.shuffle(common_alerts)
    for a in common_alerts:
        if len(selected) >= 6:
            break
        if a["msg"] not in [s["msg"] for s in selected]:
            selected.append(a)

    results = []
    for i, a in enumerate(selected):
        diag = ALERT_DIAGNOSTICS.get(a["msg"], {"confidence": 90.0, "detail": "暂无详细诊断数据。", "action": "请人工确认。"})
        results.append({
            "id": i + 1, "level": a["level"], "message": a["msg"],
            "time": f"{(t % 3600) // 60:02d}:{t % 60:02d}",
            "confidence": diag["confidence"], "detail": diag["detail"], "action": diag["action"],
        })
    return results


def get_season_info():
    # June = summer harvest + summer planting
    return {"name": "夏收夏种", "crop": "小麦/水稻", "phase": "收获期 & 插秧期", "icon": "harvest"}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/data")
def api_data():
    mode = request.args.get("mode", "agriculture")
    emergency_return = request.args.get("emergency_return", "0")
    try:
        comm_weight = float(request.args.get("comm_weight", "0.5"))
    except ValueError:
        comm_weight = 0.5
    try:
        sensing_weight = float(request.args.get("sensing_weight", "0.5"))
    except ValueError:
        sensing_weight = 0.5
    if mode not in ("agriculture", "infrastructure"):
        mode = "agriculture"
    emergency_flag = emergency_return == "1"

    state["t"] += 1
    t = state["t"]

    trajectory = generate_trajectory(t, mode, emergency_flag)
    comm_rate, sensing_acc = generate_isac_metrics(t, comm_weight, sensing_weight)
    telemetry = generate_telemetry(t, mode, emergency_flag)
    soil = generate_soil_sensors(t)
    facilities = generate_facilities(t)
    alerts = generate_alerts(t, mode)
    season = get_season_info()

    points_count = 40
    history = []
    for i in range(points_count):
        ht = max(0, t - points_count + 1 + i)
        cr, sa = generate_isac_metrics(ht, comm_weight, sensing_weight)
        history.append({"comm": cr, "sensing": sa, "t": ht})

    return jsonify({
        "timestamp": t,
        "trajectory": trajectory,
        "comm_rate": comm_rate,
        "sensing_acc": sensing_acc,
        "history": history,
        "alerts": alerts,
        "telemetry": telemetry,
        "soil_sensors": soil,
        "facilities": facilities,
        "landmarks": LANDMARKS,
        "season": season,
        "mode": mode,
        "emergency_return": emergency_flag,
        "comm_weight": comm_weight,
        "sensing_weight": sensing_weight,
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
