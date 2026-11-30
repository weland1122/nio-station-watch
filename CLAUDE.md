# NioStationWatch · 蔚来新站观察

## 是什么
给大家看的单页网页：实时看蔚来每天 / 每周 / 每月新上线的充换电站（几代站、建在哪）。
线上地址：https://weland1122.github.io/nio-station-watch/ （GitHub Pages，仓库 weland1122/nio-station-watch，公开）
基于 workbuddy 上的「NIO 换电数据观察」页面改版，原版备份在 ref/（不上传）。

## 关键文件
- index.html — 全部代码（样式 + 逻辑），线上版就是它，浏览器里直接请求官方接口，实时
- layers.json — 地图底层的全国站点（换电站 / 充电站 / 第三方桩，已换算成国测局坐标、第三方桩已抽样）
- layer_sources.json — layers.json 的官方原始文件地址
- build_snapshot.py — 重新生成 layers.json；同时生成 publish/ 快照版（claude.ai 链接用，不上传）
- ref/、publish/ — 不进 git

## 数据来源（官方接口，前缀 gateway-front-external.nio.com/moat/100119/pe/powermap/h5/charge-map/，允许跨域）
- v1/resource/new-station/detail（POST，time_dim_code=day|week|month）— 新站名录，代际取 tag「换电站N.0」，坐标是百度坐标，页面里换算
- v1/rgeo — 经纬度转省市区
- v1/indicator/basic/summary、v1/realtime-indicators — 全国统计 / 累计换电次数
- 底图图层：cdn-udp-public.nio.com/app-touchpoint/resources/...（官方配置加密，地址手工抓取，见 layer_sources.json 里的说明）

## 地图
- ECharts 5.4.3（cdnjs）+ echarts@4.9.0/map/js/china.js（jsDelivr）自绘，复刻官网加电地图配色
- 两层 geo：底层金色粗边只露出国界，上层盖住省界；georoam 事件同步两层
- 官网地图本身无法嵌入后叠加（跨域），只放链接

## 代际标志（index.html 里 BADGE_SPEC / buildBadges）
五代 = 深海军蓝实心圆 + 白色细体 5 + 青色能量环；四代 = 白底深蓝细圆 + 深蓝 4；未标注 = 灰圆 "–"；充电站 = 白底蓝圈闪电。
用画布绘制（要用页面字体 Outfit），等字体加载后再生成。

## 风格
参考 nio.cn 官方加电地图：白底、#040B29 深色文字、#686D82 次要文字、细字重大数字、浅蓝海面 #C3DAEF、金色国界、黑色胶囊按钮

## Do NOT
- 不要用模拟 / 随机生成的数据（原版趋势图就是模拟的，已删）
- 不要用 v2/power-swap/detail 的 image 当实拍图——所有站都是同一张通用图
- 不要加 NIO 官方 logo / 官方字体，页面必须标明「非官方」
- 不要显示「首次发现」：官方不给上线日期，浏览器本地记录对别人是误导
- 不要把 ref/ 推到 GitHub（别人的页面）
- 不要在 ECharts geo 上写 tooltip:{show:false}——会连带关掉新站标志的悬停详情（踩过两次）

## 更新上线
改完 index.html → git commit → git push，GitHub Pages 1～2 分钟后生效。
底图要更新：`C:\Python314\python.exe build_snapshot.py`，再提交 layers.json。

## 调试
本地起服务：py -m http.server 8765（python 命令是微软商店占位；跑脚本用 C:\Python314\python.exe）
