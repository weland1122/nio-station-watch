"""拉取蔚来官方加电地图的新站数据，生成可发布的快照版页面 publish/index.html。

用法：py build_snapshot.py
发布版页面不能联网请求，所以把数据直接写进页面里。
"""
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent
API = "https://gateway-front-external.nio.com/moat/100119/pe/powermap/h5/charge-map/"
COMMON = "app_ver=5.2.0&client=pc&container=brower&lang=zh&region=CN&app_id=100119&channel=official&brand=nio&hash_type=sha256"
CN = timezone(timedelta(hours=8))


def api(path, params="", body=None):
    url = f"{API}{path}?{COMMON}&timestamp={int(time.time() * 1000)}" + (f"&{params}" if params else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method="POST" if body is not None else "GET",
                                 headers={"content-type": "application/json", "user-agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        j = json.load(r)
    if j.get("result_code") != "success":
        raise RuntimeError(f"{path}: {j.get('result_code')}")
    return j["data"]


def bd2gcj(lng, lat):
    """百度坐标 → 国测局坐标（页面里的中国地图用的是后者）"""
    import math
    x, y = lng - 0.0065, lat - 0.006
    z = math.sqrt(x * x + y * y) - 0.00002 * math.sin(y * math.pi * 3000 / 180)
    t = math.atan2(y, x) - 0.000003 * math.cos(x * math.pi * 3000 / 180)
    return z * math.cos(t), z * math.sin(t)


def build_layers():
    """下载官方加电地图的底图图层（全国换电站、充电站、第三方桩），压缩成 layers.json"""
    src = json.loads((ROOT / "layer_sources.json").read_text(encoding="utf-8"))

    def get(path):
        req = urllib.request.Request(src["base"] + path, headers={"user-agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))

    def flat(locs, grid=None):
        out, seen = [], set()
        for s in locs:
            try:
                lng, lat = (float(v) for v in s.split(","))
            except ValueError:
                continue
            lng, lat = bd2gcj(lng, lat)
            if grid:  # 第三方桩太多，按网格去重，只保留分布形状
                key = (round(lng / grid), round(lat / grid))
                if key in seen:
                    continue
                seen.add(key)
            out += [round(lng, 3), round(lat, 3)]
        return out

    swap = flat([s["location"] for s in get(src["swap"])])
    charge = flat([s["location"] for s in get(src["charge"])])
    third_raw = []
    with ThreadPoolExecutor(6) as ex:
        for part in ex.map(get, src["third"]):
            third_raw += part
    third = flat(third_raw, grid=0.04)
    layers = {"swap": swap, "charge": charge, "third": third,
              "counts": {"swap": len(swap) // 2, "charge": len(charge) // 2, "third": len(third_raw)}}
    print(f"底图：换电站 {len(swap)//2}，充电站 {len(charge)//2}，第三方桩 {len(third_raw)}（抽样后 {len(third)//2} 点）")
    return layers


def main():
    layers = build_layers()
    for p in (ROOT / "layers.json", ROOT / "publish" / "layers.json"):
        p.parent.mkdir(exist_ok=True)
        p.write_text(json.dumps(layers, separators=(",", ":")), encoding="utf-8")
    snap = {"api": {}, "geo": {}}
    stations = {}
    for rng in ("day", "week", "month"):
        d = api("v1/resource/new-station/detail", f"longitude=116.397&latitude=39.909&time_dim_code={rng}",
                {"filter_request": {"recharge|ps": None, "recharge|cs": None}})
        snap["api"][f"v1/resource/new-station/detail:{rng}"] = d
        for s in d.get("resources", []):
            stations[s["id"]] = s
        print(f"{rng}: {len(d.get('resources', []))} 座")

    def geo(s):
        lng, lat = s["location"].split(",")
        try:
            g = api("v1/rgeo", f"longitude={lng}&latitude={lat}&page_source=chargermap&tag=nsw")
            return s["id"], {"p": g.get("province", ""), "c": g.get("city", ""), "d": g.get("district", "")}
        except Exception as e:  # 单个站定位失败不影响整体
            print("定位失败", s["name"], e)
            return s["id"], None

    with ThreadPoolExecutor(6) as ex:
        for sid, g in ex.map(geo, stations.values()):
            if g:
                snap["geo"][sid] = g
    print(f"定位 {len(snap['geo'])}/{len(stations)}")

    snap["api"]["v1/indicator/basic/summary"] = api(
        "v1/indicator/basic/summary",
        "indicators=power_swap_charge_device_num_total,swap_station_num_for_com,intercity_swap_station_num,"
        "power_charge_station_device_num_total,power_charge_device_num_total,public_charger_num,"
        "charger_other_brand_energy_rate&dim_code=region_code&dim_value=000000")
    snap["api"]["v1/realtime-indicators"] = api(
        "v1/realtime-indicators", "area_code=000000&indicator_codes=realtime_swap_order_num,realtime_charge_order_num")
    snap["takenAt"] = datetime.now(CN).strftime("%Y-%m-%d %H:%M")

    html = (ROOT / "index.html").read_text(encoding="utf-8")
    title = re.search(r"<title>.*?</title>", html, re.S).group(0)
    style = re.search(r"<style>.*?</style>", html, re.S).group(0)
    font = re.search(r'<link rel="stylesheet" href="https://fonts.googleapis.com[^>]*>', html).group(0)
    body = re.search(r"<body>(.*)</body>", html, re.S).group(1)

    # 发布版不能嵌入其他网站，官方地图改成链接
    body = re.sub(
        r'<p class="note">下面直接嵌入.*?</iframe>',
        '<p class="note">发布版页面不能直接嵌入其他网站，点下面打开蔚来官方加电地图，可以拖动、搜索、点开任意站点。</p>\n'
        '    <div class="links"><a href="https://chargermap.nio.com/pe/h5/static/chargermap?channel=official" target="_blank" rel="noopener">'
        '打开官方加电地图 ↗<small>chargermap.nio.com · 蔚来官方</small></a>'
        '<a href="https://www.nio.cn/official-map" target="_blank" rel="noopener">在 nio.cn 上打开 ↗<small>官网「找到我们」页面</small></a></div>',
        body, flags=re.S)
    body = body.replace("均实时读取自", f"读取自").replace(
        "卡片上的\"首次发现\"是本浏览器第一次看到该站的日期，常开本页就能积累出每天的上线记录。",
        f"本页是 {snap['takenAt']}（北京时间）的数据快照，重新生成即可更新。")
    body = body.replace("数据直连蔚来加电地图", "数据来自蔚来加电地图")

    payload = json.dumps(snap, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    body = body.replace("<script>", f"<script>window.__SNAPSHOT__={payload};</script>\n<script>", 1)
    style = style.replace("</style>", "body::before{content:\"\";position:fixed;inset:0 0 auto;"
                                      "height:env(safe-area-inset-top,0px);z-index:11;background:var(--bg)}</style>")

    out = ROOT / "publish" / "index.html"
    out.parent.mkdir(exist_ok=True)
    meta = '<meta name="claude:viewport-fit-sides" content="cover">'
    out.write_text(f"{title}\n{meta}\n{font}\n{style}\n{body}", encoding="utf-8")
    print("已生成", out, f"{out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
