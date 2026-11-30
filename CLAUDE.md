# NioStationWatch · 蔚来新站观察

## 是什么
单页网页：实时看蔚来每天 / 每周 / 每月新上线的充换电站（几代站、建在哪），数据全部直连蔚来官方加电地图公开接口。
基于 workbuddy 上的「NIO 换电数据观察」页面改版，原版备份在 ref/。

## 关键文件
- index.html — 全部代码（样式 + 逻辑），双击即可打开
- ref/ — 原版页面备份，仅供参考，不要改

## 数据来源（官方接口，前缀 gateway-front-external.nio.com/moat/100119/pe/powermap/h5/charge-map/）
- v1/resource/new-station/detail（POST，time_dim_code=day|week|month）— 新站名录，代际取 tag「换电站N.0」
- v1/rgeo — 经纬度转省市区
- v1/indicator/basic/summary、v1/realtime-indicators — 全国统计 / 累计换电次数
- 新站地图：ECharts 5.4.3（cdnjs）+ echarts@4.9.0/map/js/china.js（jsDelivr）自绘；官方地图无法叠加标记，只放链接
- 代际小标志：五代 = 青色六边形、四代 = 蓝色菱形、未标注 = 灰六边形、仅充电 = 琥珀闪电（index.html 里的 BADGE）

## 两个版本
- index.html：本地版，实时请求官方接口
- publish/index.html：发布版（claude.ai 链接），由 `C:\Python314\python.exe build_snapshot.py` 生成，数据写死在页面里（发布页面不允许联网请求、不允许嵌入其他网站）

## 风格
参考 nio.cn 官方加电地图：白底、#040B29 深色文字、#686D82 次要文字、细字重大数字、浅蓝海面地图、黑色胶囊按钮

## Do NOT
- 不要用模拟 / 随机生成的数据（原版趋势图就是模拟的，已删）
- 不要用 v2/power-swap/detail 的 image 当实拍图——所有站都是同一张通用图
- 不要加 NIO 官方 logo，页面必须标明「非官方」
- 官方接口不给精确上线日期；「首次发现」只是本机首次看到的日期

## 调试
本地起服务：py -m http.server 8765（python 命令是微软商店占位；跑脚本用 C:\Python314\python.exe）
