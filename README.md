# 基于华为云码道（CodeArts）代码智能体的上海药品监管信息平台

## 一、概述

### 1.1 案例介绍

药品流通业务涉及供应商、药店、物流企业与监管机构。传统表格式管理难以将药品批号、库存数量、订单履约、运输状态与企业资质建立稳定关联，出现异常时也难以快速定位责任节点。

本项目以“上海药品监管信息平台”为实践对象，采用 Vue 3 + Vite 前端、Flask 后端与 SQLite 数据库实现 B/S 架构。系统围绕用户认证、企业认证、库存管理、B2B 供需、订单流转、物流上报、批次追溯、监管分析与操作审计建立数据闭环。

### 1.2 适用对象

- 需要学习 Vue 3 + Flask 前后端分离项目落地流程的开发者；
- 希望了解 RBAC、JWT 与多租户数据隔离设计的学习者；
- 需要构建库存预警、供应链协同、订单状态机或流通追溯系统的开发者；
- 希望将项目过程整理为社区技术帖、课程设计或实训案例的同学。

### 1.3 案例目标

| 目标 | 说明 |
| --- | --- |
| 真实场景建模 | 按企业、药品、批次、订单和运单梳理药品流通数据 |
| 多角色协同 | 为药店、供应商、物流、监管及管理员提供不同工作台 |
| 全流程追溯 | 将订单、批次、流通记录和物流节点关联起来 |
| 风险前置 | 对低库存、近效期、过期及运输异常提供预警基础 |
| 文档可复现 | 给出技术选型、核心代码、流程图与真实页面截图 |

### 1.4 案例时间与资源

| 资源 | 用途 | 成本 |
| --- | --- | --- |
| Vue 3 + Vite | 前端页面与构建工具 | 免费 |
| Flask + SQLAlchemy | REST API 与业务逻辑 | 免费 |
| SQLite | 开发环境业务数据 | 免费 |
| Element Plus + ECharts | 表单、表格与监管可视化 | 免费 |
| 高德地图 API / WebSocket | 地图定位、路径与位置推送扩展 | 按服务配置 |

### 1.5 案例总流程

系统业务从供应发布开始，经采购、履约、运输和收货后沉淀为库存与监管数据。下图为项目的总流程图。

![药品监管平台总流程图](docs/post-assets/flowcharts/overall-workflow.png)

*图 1：药品监管业务总流程。*

### 1.6 功能需求对应关系

| 需求方向 | 项目对应能力 |
| --- | --- |
| 账户与权限 | 注册、登录、密码重置、JWT 会话、RBAC 角色控制 |
| 企业资质 | 药店/供应商/物流企业认证与管理员审核 |
| 库存管理 | 药品批次、库存项、库存流水、效期与低库存预警 |
| 供需协作 | 供应信息发布、药店采购、订单确认与取消 |
| 流通监管 | 运单关联、物流节点上报、批次追溯与监管查询 |
| 审计分析 | 监管工作台、合规分析、操作日志 |

---

## 二、环境和资源准备

### 2.1 项目资源

项目采用前后端分离结构：`frontend` 目录保存 Vue 3 前端，`backend` 目录保存 Flask API、模型和业务模块，`data` 目录保存示例数据，`docs` 目录保存项目文档和本文所引用的截图、流程图。

### 2.2 本地开发环境

| 工具 | 推荐版本 | 用途 |
| --- | --- | --- |
| Node.js | 20+ | 前端依赖安装与 Vite 开发服务 |
| Python | 3.8+ | Flask 后端运行环境 |
| npm | 与 Node.js 配套 | 前端依赖管理 |
| Edge / Chrome | 现代版本 | 页面访问与功能验证 |

### 2.3 技术选型

| 层级 | 技术 | 选型说明 |
| --- | --- | --- |
| 前端框架 | Vue 3 + Vite | 组件化开发与快速热更新 |
| UI 与图表 | Element Plus + ECharts | 管理端表格、表单、通知和统计图表 |
| 后端框架 | Flask | 轻量 REST API 与模块化蓝图 |
| 数据访问 | SQLAlchemy | 实体关系与事务管理 |
| 身份授权 | Flask-JWT-Extended + RBAC | 保护 API 与限制角色功能范围 |
| 数据库 | SQLite / PostgreSQL | 开发轻量化，生产可平滑扩展 |

---

## 三、码道搭台：需求分析与系统设计

### 3.1 向开发助手描述初始需求

项目的初始需求可以概括为：

> 构建一个服务于药店、供应商、物流企业和监管机构的药品监管平台。系统需要支持用户与企业认证、药品和批次库存、B2B 供需、采购订单、运输状态、药品流通追溯、库存预警、监管看板和操作审计；所有企业业务数据必须遵守租户隔离。

该描述进一步拆分为用户权限、企业认证、库存、供需订单、流通物流、监管审计六类模块。

### 3.2 功能模块划分

| 模块 | 核心功能 | 主要页面 / API |
| --- | --- | --- |
| 账户信息管理 | 注册、登录、找回密码、角色权限 | `Login.vue`、`Register.vue`、`/api/auth/*` |
| 企业库存管理 | 批次库存、入出库、库存预警 | `Inventory.vue`、`/api/v1/inventory/*` |
| B2B 供求平台 | 供应发布、采购下单、订单处理 | `B2B.vue`、`/api/supply/*`、`/api/orders/*` |
| 流通监管 | 运单上报、物流状态、批次追溯 | `Circulation*.vue`、`/api/circulation/*` |
| 监管分析 | 风险概览、企业监控、合规报告 | `Analysis.vue`、`/api/regulator/*` |
| 系统管理 | 企业审核、用户管理、审计日志 | `Admin*.vue`、`/api/admin/*` |

### 3.3 系统架构设计

前端通过 JWT 保存登录会话；后端按接口执行 RBAC 和租户边界校验；业务数据按药品库存、供给订单、流通物流和审计日志分类保存。高德地图与 WebSocket 作为定位和实时状态能力的扩展服务。

![系统技术架构图](docs/post-assets/flowcharts/system-architecture.png)

*图 2：药品监管平台技术架构。*

### 3.4 数据模型设计

系统的核心实体包括：

| 领域 | 关键实体 | 作用 |
| --- | --- | --- |
| 权限 | users、roles、permissions、user_roles | 账户、角色和细粒度权限 |
| 企业 | tenants、enterprise_certifications | 企业资料与认证审核流程 |
| 药品库存 | drugs、inventory_items、inventory_transactions | 药品主数据、批次余额与流水 |
| 交易 | supply_info、orders、order_items | 供给信息与采购履约 |
| 追溯 | circulation_records、logistics_records | 运单、节点状态与坐标 |
| 审计 | operation_logs、password_reset_tokens | 关键操作留痕与密码安全 |

库存项使用“企业 + 药品 + 批号”作为唯一维度；任何数量变化都单独记录为库存流水，不将来源企业或订单信息混入库存余额表。

### 3.5 接口设计

| 模块 | 接口示例 | 方法 | 说明 |
| --- | --- | --- | --- |
| 登录 | `/api/auth/login` | POST | 校验账户，签发 JWT |
| 库存 | `/api/v1/inventory/items` | GET / POST | 查询或新建企业库存批次 |
| 库存预警 | `/api/v1/inventory/warnings` | GET | 查询低库存、临期等风险项 |
| 供应信息 | `/api/supply/info` | GET / POST | 查询或发布供给 |
| 订单 | `/api/orders` | GET / POST | 查询或创建采购订单 |
| 流通记录 | `/api/circulation/*` | POST / GET | 上报或查询追溯节点 |
| 管理审计 | `/api/admin/audit-logs` | GET | 按条件查询审计日志 |

---

## 四、码道领航：功能实现与界面落地

### 4.1 账户、认证与角色会话

注册成功后账号默认处于未认证状态，用户可提交企业认证；审核通过后获得对应业务角色。前端对 token 与用户信息做统一会话封装：

```js
// frontend/src/utils/authSession.js
export const AUTH_TOKEN_KEY = 'access_token'
export const AUTH_USER_KEY = 'current_user'

export function setAuth(token, user) {
  if (token) localStorage.setItem(AUTH_TOKEN_KEY, token)
  if (user) localStorage.setItem(AUTH_USER_KEY, JSON.stringify(user))
}

export function isAuthenticated() {
  return !!getToken() && !!getCurrentUser()
}
```

![用户注册页真实截图](docs/post-assets/real-screenshots/register.png)

*图 3：账号注册页。*

![用户登录页真实截图](docs/post-assets/real-screenshots/login.png)

*图 4：登录页。*

### 4.2 批次库存、流水与租户隔离

库存读写必须首先确认用户是否有当前企业的访问权。监管员和管理员具有额外查看范围，其余角色只能访问自身 `tenant_id` 对应的数据。

```python
# backend/inventory_warning.py
def _ensure_tenant_access(user: User, tenant_id: int):
    if user.role in {'admin', 'regulator'}:
        return
    if not user.tenant_id:
        abort(403, description='当前账号尚未关联企业')
    if user.tenant_id != tenant_id:
        abort(403, description='无权访问其他企业库存')

@bp.route('/items', methods=['GET'])
@jwt_required()
def list_inventory_items():
    user = _get_current_inventory_user()
    tenant_id = request.args.get('tenant_id', type=int)
    if user.role not in {'admin', 'regulator'}:
        tenant_id = user.tenant_id
    _ensure_tenant_access(user, tenant_id)
```

### 4.3 B2B 订单状态流转

药店创建订单后，订单从待确认开始。供应商负责确认与发货，物流企业负责在途更新和送达，药店确认收货后订单完成。待确认阶段存在药店取消、供应商拒绝和系统超时取消三条分支。

![订单状态流转图](docs/post-assets/flowcharts/order-lifecycle.png)

*图 5：B2B 采购订单状态流转。*

### 4.4 流通追溯与监管分析

订单发货后生成流通记录，物流企业依据运单持续上传位置和状态。监管人员可按订单、运单或药品批号检索流通链路；库存预警、运输异常和认证风险能够进入监管工作台。

![监管工作台真实截图](docs/post-assets/real-screenshots/regulator-dashboard.png)

*图 6：监管分析仪表盘。*

### 4.5 UI 美化与多角色界面

平台为不同角色提供各自导航、快捷入口和业务面板，避免将监管、采购和运输操作混在同一界面中。

![平台首页真实截图](docs/post-assets/real-screenshots/homepage.png)

*图 7：平台首页。*

![药店工作台真实截图](docs/post-assets/real-screenshots/pharmacy-dashboard.png)

*图 8：药店运营仪表盘。*

![供应商工作台真实截图](docs/post-assets/real-screenshots/supplier-dashboard.png)

*图 9：供应协同仪表盘。*

![物流工作台真实截图](docs/post-assets/real-screenshots/logistics-dashboard.png)

*图 10：物流履约仪表盘。*

---

## 五、关键技术难点与解决思路

| 问题 | 原因 | 解决方式 | 结果 |
| --- | --- | --- | --- |
| 跨企业越权访问 | 请求参数可能携带其他企业 ID | 后端根据角色覆盖或校验 `tenant_id` | 非监管角色不能读取其他企业库存 |
| 库存余额无法追溯 | 仅保存当前数量会丢失变动来源 | 单独维护 `inventory_transactions` | 可按时间、订单与操作者回溯 |
| 订单状态混乱 | 多角色可操作同一订单 | 以状态机约束可转换状态与操作角色 | 履约过程可解释、可审计 |
| 批次链路断裂 | 库存、订单、物流独立建模 | 在订单明细、流通记录中关联批号 | 支持批次级追溯 |
| 风险发现滞后 | 仅在人工查询时发现临期或缺货 | 定时扫描库存并提供预警 API | 可提前处理库存风险 |

---

## 六、系统启动与验证

### 6.1 启动后端

```bash
cd backend
python run.py
```

后端默认运行于：

```text
http://127.0.0.1:5000
```

### 6.2 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端默认运行于：

```text
http://127.0.0.1:5173
```

### 6.3 页面功能验证

可依次验证注册、登录、企业认证、库存管理、供给发布、采购订单、物流工作台和监管工作台。密码找回页支持邮箱或手机号验证方式，验证码有效期按项目规则控制。

![找回密码页真实截图](docs/post-assets/real-screenshots/forgot-password.png)

*图 11：找回密码页。*

### 6.4 API 验证

```bash
# 登录获取 JWT
curl -X POST http://127.0.0.1:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"pharmacy1","password":"password123"}'

# 查询库存预警（需替换为实际 token）
curl "http://127.0.0.1:5000/api/v1/inventory/warnings?page=1&per_page=20" \
  -H "Authorization: Bearer <access_token>"

# 查询采购订单
curl "http://127.0.0.1:5000/api/orders?page=1&per_page=20" \
  -H "Authorization: Bearer <access_token>"
```

---

## 七、项目结构与成果文件

### 7.1 项目目录

```text
SH-Drug-Mgmt/
├── backend/                 # Flask API、模型、业务模块与测试
│   ├── auth.py              # 认证与密码管理
│   ├── inventory_warning.py # 库存与预警
│   ├── orders.py            # 订单管理
│   ├── circulation.py       # 流通追溯
│   ├── logistics.py         # 物流状态
│   └── models.py            # SQLAlchemy 模型
├── frontend/                # Vue 3 前端
│   └── src/
│       ├── views/           # 角色页面与业务页面
│       ├── api/             # API 调用封装
│       ├── router/          # 路由守卫
│       └── utils/           # 会话、角色和地图工具
├── data/                    # 示例数据
└── docs/
    ├── 上海药品监管信息平台-项目展示帖.md
    └── post-assets/         # 真实截图与流程图 PNG
```

### 7.2 成果文件

| 文件 | 说明 |
| --- | --- |
| `docs/上海药品监管信息平台-项目展示帖.md` | 本项目展示帖 |
| `docs/post-assets/real-screenshots/` | 本地项目真实页面截图 |
| `docs/post-assets/flowcharts/` | 图像流程图与架构图 |
| `backend/tests/` | 后端测试用例 |
| `frontend/tests/` | 前端单元测试 |

---

## 八、总结与展望

本项目将药品批次、库存流水、供应信息、订单履约、物流节点和监管分析放入同一条数据链路中。与单一库存管理页面相比，它更关注多企业之间的数据协同、状态可控和过程可审计。

后续可以从以下方向继续完善：

1. 接入冷链传感器数据，扩展温湿度异常预警；
2. 引入电子签章、召回流程与更严格的资质文件校验；
3. 扩展监管报表、风险规则引擎和跨区域流通分析；
4. 在 PostgreSQL 与消息队列基础上增强并发处理和实时推送能力；
5. 根据生产环境合规要求完善脱敏、备份、监控和审计策略。

