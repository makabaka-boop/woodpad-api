# 木版拓包领还与墨垫损耗管理系统

## 项目简介

本系统是一个纯后端API服务，用于管理体验馆中的木版拓包领还与墨垫损耗。系统支持JWT登录认证、管理员初始化，并提供完整的OpenAPI文档。

## 技术栈

- **框架**: FastAPI 0.115.0
- **数据库**: SQLite + SQLAlchemy 2.0
- **认证**: JWT (python-jose)
- **密码加密**: passlib[bcrypt]
- **测试**: pytest + httpx
- **服务器**: uvicorn

## 功能特性

### 管理员维护
- 木版主题管理
- 收纳柜位管理
- 责任讲解员管理
- 墨垫批次管理
- 拓包编号管理

### 现场操作
- 拓包领出登记
- 拓包归还登记
- 补墨登记
- 清洁登记
- 破损说明
- 复查结果登记

### 状态管理
- 待领出
- 使用中
- 待清洁
- 待复查
- 补墨中
- 恢复可用
- 停用留置

### 业务规则
- 同一拓包在活跃领用期间不可再次分配
- 自动识别同一主题高损耗（损耗次数≥3次）
- 自动识别归还超时（默认4小时）
- 自动识别补墨后未复查（默认24小时）
- 自动识别柜位冲突（同一柜位多个待领出拓包）

### 查询与统计
- 按主题、柜位、状态、讲解员、日期区间筛选
- 损耗高发主题统计
- 待清洁清单
- 领用时长分布统计
- 系统告警检测

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 启动服务

```bash
python main.py
```

或使用uvicorn：

```bash
uvicorn main:app --host 0.0.0.0 --port 8097 --reload
```

服务将在 `http://localhost:8097` 启动

### 3. 访问文档

- Swagger UI: `http://localhost:8097/docs`
- ReDoc: `http://localhost:8097/redoc`
- OpenAPI JSON: `http://localhost:8097/openapi.json`

### 4. 默认管理员账号

- 用户名: `admin`
- 密码: `admin123`

## API 接口说明

### 认证接口 (`/api/v1/auth`)

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/login` | 表单登录（OAuth2） |
| POST | `/login/json` | JSON登录 |
| GET | `/me` | 获取当前用户信息 |

### 管理员维护接口 (`/api/v1/admin`)

需要管理员权限

| 方法 | 路径 | 说明 |
|------|------|------|
| CRUD | `/themes` | 木版主题管理 |
| CRUD | `/cabinets` | 收纳柜位管理 |
| CRUD | `/guides` | 讲解员管理 |
| CRUD | `/ink-batches` | 墨垫批次管理 |
| CRUD | `/pads` | 拓包管理 |

### 现场操作接口 (`/api/v1/field`)

需要登录

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/borrow` | 领用拓包 |
| POST | `/return/{record_id}` | 归还拓包 |
| POST | `/ink-refill/{record_id}` | 登记补墨 |
| POST | `/ink-refill/{record_id}/finish` | 完成补墨 |
| POST | `/cleaning/{record_id}` | 登记清洁 |
| POST | `/recheck/{record_id}` | 登记复查 |
| GET | `/active-borrows` | 获取活跃领用列表 |
| GET | `/records` | 获取所有领用记录 |
| GET | `/records/{record_id}` | 获取领用记录详情 |

### 查询统计接口 (`/api/v1/query`)

需要登录

| 方法 | 路径 | 说明 |
|------|------|------|
| GET/POST | `/pads` | 筛选拓包 |
| GET/POST | `/records` | 筛选领用记录 |
| GET | `/statistics` | 获取统计数据 |
| GET | `/alerts` | 获取告警列表 |
| GET | `/summary` | 获取系统概览 |
| GET | `/pad-history/{pad_id}` | 拓包历史记录 |
| GET | `/guide-history/{guide_id}` | 讲解员历史记录 |

## 测试

### 运行测试

```bash
pytest
```

### 测试覆盖率

- 认证模块：登录、获取用户信息
- 管理员维护：主题、柜位、讲解员、墨垫批次、拓包的CRUD
- 现场操作：完整领用流程（领出→归还→清洁→复查）
- 补墨流程：补墨→完成补墨→复查
- 重复领用检测
- 查询筛选：多条件筛选拓包和记录
- 统计功能：损耗高发主题、待清洁清单、领用时长分布
- 告警检测：高损耗、超时、未复查、柜位冲突

## 配置说明

可通过修改 `app/core/config.py` 或创建 `.env` 文件调整配置：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `SERVER_PORT` | 服务端口 | 8097 |
| `SECRET_KEY` | JWT密钥 | 请修改 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token有效期 | 10080分钟(7天) |
| `DEFAULT_ADMIN_USERNAME` | 默认管理员用户名 | admin |
| `DEFAULT_ADMIN_PASSWORD` | 默认管理员密码 | admin123 |
| `RETURN_OVERDUE_HOURS` | 归还超时阈值(小时) | 4 |
| `HIGH_LOSS_THRESHOLD` | 高损耗阈值 | 3 |
| `INK_RECHECK_HOURS` | 补墨复查超时(小时) | 24 |

## 项目结构

```
.
├── main.py                    # 应用入口
├── requirements.txt           # 依赖列表
├── pytest.ini                 # pytest配置
├── app/
│   ├── __init__.py
│   ├── core/                  # 核心模块
│   │   ├── config.py          # 配置管理
│   │   ├── database.py        # 数据库连接
│   │   └── security.py        # 安全认证
│   ├── models/                # 数据模型
│   │   └── models.py          # SQLAlchemy模型
│   ├── schemas/               # 数据模式
│   │   └── schemas.py         # Pydantic模型
│   ├── crud/                  # 数据操作
│   │   ├── crud_admin.py      # 管理员维护CRUD
│   │   ├── crud_borrow.py     # 领用操作CRUD
│   │   └── crud_query.py      # 查询统计CRUD
│   └── api/                   # API路由
│       └── routers/
│           ├── auth.py        # 认证路由
│           ├── admin.py       # 管理员路由
│           ├── field.py       # 现场操作路由
│           └── query.py       # 查询统计路由
└── tests/                     # 测试
    ├── conftest.py            # 测试配置
    └── test_api.py            # API测试
```

## 业务流程示例

### 正常领用流程
1. 现场人员调用 `/api/v1/field/borrow` 登记领用
2. 使用完毕调用 `/api/v1/field/return/{id}` 登记归还
3. 清洁人员调用 `/api/v1/field/cleaning/{id}` 登记清洁
4. 管理员调用 `/api/v1/field/recheck/{id}` 登记复查结果
5. 复查合格后拓包状态恢复为"待领出"

### 补墨流程
1. 使用中发现墨水不足，调用 `/api/v1/field/ink-refill/{id}` 登记补墨
2. 补墨完成调用 `/api/v1/field/ink-refill/{id}/finish`
3. 状态变为"待复查"
4. 管理员复查合格后恢复可用

### 异常处理
- 复查"不合格"或"需维修"：拓包状态变为"停用留置"
- 归还时记录破损说明：损耗计数+1
- 超时未归还：系统自动标记并产生告警
