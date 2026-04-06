# ChartLines

加密货币技术分析自动画线系统。自动检测并绘制 K 线图上的支撑/阻力线、趋势线、通道、斐波那契回撤及经典形态，支持多币扫描和通知推送。

![ChartLines](https://img.shields.io/badge/stack-FastAPI%20%2B%20Next.js-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## 功能

- **自动画线**：支撑/阻力、上升/下降趋势线、通道线、斐波那契回撤与扩展
- **形态识别**：头肩顶/底、双顶/双底、三角形、楔形、旗形
- **多币扫描**：批量扫描关注列表，定时检测新形态
- **通知推送**：支持 Bark（iOS）和 Webhook
- **K 线缓存**：本地 SQLite 缓存，减少 Binance API 请求

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.12, FastAPI, SQLAlchemy 2.0 (async), APScheduler |
| 前端 | Next.js 15, React, TypeScript, Tailwind CSS, lightweight-charts |
| 数据库 | SQLite (WAL 模式) |
| 数据源 | Binance API |

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 18+

### 安装

```bash
# 安装依赖
make install
```

### 启动开发服务

```bash
# 同时启动后端（18001）和前端（13001）
make dev

# 或分别启动
make dev-backend
make dev-frontend
```

### 生产部署

```bash
# 构建前端
make build

# 启动生产服务
make start
```

访问 http://localhost:13001

## 项目结构

```
chartlines/
├── backend/
│   ├── app/
│   │   ├── engine/          # 检测算法
│   │   │   ├── lines/       # 支撑/阻力、趋势线、通道、斐波那契、形态
│   │   │   ├── detector.py  # 检测调度
│   │   │   └── scanner.py   # 多币扫描器
│   │   ├── routers/         # API 路由
│   │   ├── services/        # Binance 数据、通知服务
│   │   ├── models.py        # 数据库模型
│   │   └── main.py
│   └── requirements.txt
└── frontend/
    └── src/
        ├── app/             # 页面（首页、扫描、设置）
        ├── components/      # K线图、结果列表、UI 组件
        └── lib/             # API 客户端、工具函数
```

## API 文档

后端启动后访问 http://localhost:18001/docs 查看完整 API 文档。

主要接口：

```
POST /api/analyze          # 分析单个交易对
GET  /api/lines/{symbol}   # 获取检测到的线形
GET  /api/patterns/{symbol}# 获取检测到的形态
GET  /api/watchlist        # 关注列表
POST /api/scanner/run      # 手动触发扫描
GET  /api/settings         # 全局设置
```

## 使用说明

1. 在首页输入交易对（如 `BTCUSDT`），选择时间周期，点击**分析**
2. K 线图自动叠加检测到的线形和形态
3. 右侧列表可按类型切换显示/隐藏各条线
4. 在**多币扫描**页添加关注列表，点击立即扫描或等待定时任务
5. 在**设置**页配置 Bark/Webhook 通知渠道

## License

MIT
