# BTC 网格交易系统

日内BTC网格交易系统 - 基于Python后端和React前端的自动化网格交易解决方案。

## 功能特性

- **网格交易引擎**: 动态网格间距计算，自动买卖挂单
- **风险控制**: 最大层数限制(12层)、BTC仓位上限(60%)、资金保留机制
- **实时监控**: WebSocket实时推送价格、订单、仓位更新
- **断线恢复**: 自动状态恢复和订单对齐
- **盈亏统计**: 已实现/未实现盈亏、手续费分析

## 核心参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| 每格金额 | 25 USDT | 每个网格层级的买入金额 |
| 网格间距 | 0.30% | 价格间距百分比 |
| 最大层数 | 12层 | 最大网格层数 |
| BTC仓位上限 | 60% | BTC占总资产比例上限 |

## 技术栈

**后端:**
- Python 3.11+
- FastAPI
- ccxt (交易所API)
- SQLite
- WebSocket

**前端:**
- React 18
- TypeScript
- Vite
- TailwindCSS

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+
- Binance API Key

### 安装步骤

1. **运行安装脚本**
```batch
setup.bat
```

2. **配置API密钥**

编辑 `backend/.env` 文件，填入你的Binance API密钥：
```
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
```

3. **启动后端服务**
```batch
start-backend.bat
```

4. **启动前端服务**（新开一个终端）
```batch
start-frontend.bat
```

5. **访问系统**
- 前端界面: http://localhost:5173
- API文档: http://localhost:8000/docs

## 项目结构

```
日内BTC网格交易/
├── backend/                 # 后端服务
│   ├── app/
│   │   ├── api/            # API路由
│   │   ├── core/           # 核心业务逻辑
│   │   ├── exchange/       # 交易所接口
│   │   ├── models/         # 数据模型
│   │   ├── services/       # 业务服务
│   │   └── utils/          # 工具函数
│   ├── data/               # SQLite数据库
│   ├── logs/               # 日志文件
│   ├── requirements.txt
│   └── run.py              # 启动脚本
├── frontend/               # 前端应用
│   ├── src/
│   │   ├── components/     # React组件
│   │   ├── hooks/          # 自定义Hooks
│   │   ├── services/       # API服务
│   │   └── types/          # TypeScript类型
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml
├── setup.bat               # 安装脚本
├── start-backend.bat       # 启动后端
├── start-frontend.bat      # 启动前端
└── README.md
```

## API接口

### 交易控制
- `POST /api/trading/start` - 启动交易
- `POST /api/trading/stop` - 停止交易
- `POST /api/trading/pause` - 暂停交易
- `POST /api/trading/resume` - 恢复交易
- `GET /api/trading/status` - 获取状态
- `GET /api/trading/grid-levels` - 获取网格层级

### 订单管理
- `GET /api/orders/open` - 获取挂单
- `DELETE /api/orders/{order_id}` - 撤销订单
- `DELETE /api/orders` - 撤销所有订单

### 仓位查询
- `GET /api/positions` - 获取仓位信息
- `GET /api/positions/holdings` - 获取持仓明细

### 统计数据
- `GET /api/statistics/summary` - 盈亏汇总
- `GET /api/statistics/performance` - 绩效统计

## Docker部署

```bash
# 创建.env文件
cp backend/.env.example .env
# 编辑.env填入API密钥

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f
```

## 风险提示

⚠️ **重要提示**:
- 本系统仅供学习和研究使用
- 加密货币交易存在高风险，可能导致本金损失
- 请在充分了解风险后谨慎使用
- 建议先用小额资金测试

## 许可证

MIT License
