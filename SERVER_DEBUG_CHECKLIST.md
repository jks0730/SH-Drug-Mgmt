# 服务器部署问题诊断清单

## 当前问题
- 本地运行正常 ✅
- 服务器 (119.3.155.21) 显示：
  - ❌ "加载库存数据失败"
  - ❌ "加载企业列表失败"

---

## 🔍 第一步：检查浏览器控制台（重要！）

**请按F12打开浏览器开发者工具，然后：**

1. **切换到 Console 标签页**
   - 查看红色错误信息
   - 截图发给我

2. **切换到 Network 标签页**
   - 刷新页面
   - 查找失败的API请求（红色的）
   - 点击失败的请求，查看：
     - Request URL（请求地址）
     - Status Code（状态码）
     - Response（响应内容）
   - 截图发给我

常见问题：
- **404 Not Found** → 后端路由不存在或服务未启动
- **403 Forbidden** → 权限问题
- **500 Internal Server Error** → 后端代码错误
- **CORS error** → 跨域配置问题
- **ERR_CONNECTION_REFUSED** → 后端服务未启动

---

## 🔍 第二步：检查前端配置

### 方法1：检查部署的前端代码
在浏览器中打开：`http://119.3.155.21/你的前端路径/assets/index-xxx.js`

搜索 `VITE_API_BASE_URL` 或 `api/regulator`，看API基础URL是什么。

### 方法2：检查构建时的环境变量
运行以下命令查看前端配置：

```bash
# 在本地检查
cd frontend
cat .env
cat .env.production

# 期望看到类似：
VITE_API_BASE_URL=http://119.3.155.21:5000
# 或
VITE_API_BASE_URL=http://你的域名/api
```

---

## 🔍 第三步：检查服务器后端

### SSH登录服务器后执行：

```bash
# 1. 检查Flask服务是否运行
ps aux | grep python
ps aux | grep gunicorn
systemctl status sh-drug-backend  # 或你的服务名

# 2. 检查端口是否监听
netstat -tlnp | grep :5000
# 或
lsof -i :5000

# 3. 检查最近的日志
tail -100 /var/log/sh-drug-backend.log
# 或
journalctl -u sh-drug-backend -n 100

# 4. 测试API是否可访问（在服务器上）
curl http://127.0.0.1:5000/api/regulator/enterprises -H "Authorization: Bearer 你的token"

# 5. 检查nginx配置（如果使用）
cat /etc/nginx/sites-enabled/sh-drug
nginx -t
```

---

## 🔍 第四步：检查数据库

```bash
# 在服务器上
cd /path/to/SH-Drug-Mgmt/backend
python -c "
from app import create_app
from extensions import db
from models import Tenant, User

app = create_app()
with app.app_context():
    print('企业总数:', Tenant.query.count())
    print('监管用户:', [(u.username, u.role) for u in User.query.filter(User.role.in_(['admin', 'regulator'])).all()])
"
```

---

## 🔧 常见问题及解决方案

### 问题1：前端API地址配置错误

**症状：** Network显示请求到了 `http://127.0.0.1:5000` 而不是服务器地址

**解决：**
```bash
# 1. 创建 frontend/.env.production
echo "VITE_API_BASE_URL=http://119.3.155.21:5000" > frontend/.env.production

# 2. 重新构建前端
cd frontend
npm run build

# 3. 重新部署到服务器
```

---

### 问题2：后端服务未启动

**症状：** Network显示 ERR_CONNECTION_REFUSED

**解决：**
```bash
# SSH登录服务器
systemctl start sh-drug-backend
systemctl enable sh-drug-backend
```

---

### 问题3：Nginx反向代理配置问题

**症状：** 502 Bad Gateway

**检查nginx配置：**
```nginx
# /etc/nginx/sites-enabled/sh-drug
location /api/ {
    proxy_pass http://127.0.0.1:5000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
}
```

**重启nginx：**
```bash
nginx -t
systemctl restart nginx
```

---

### 问题4：权限问题（403 Forbidden）

**症状：** Response显示 `{"error": "权限不足，仅监管用户可访问"}`

**解决：** 确认登录用户的角色是 `admin` 或 `regulator`

---

## 📝 请提供以下信息

为了帮您更快定位问题，请提供：

1. ✅ 浏览器F12 Console的错误截图
2. ✅ 浏览器F12 Network中失败请求的截图
3. ✅ 前端实际请求的API地址（从Network中复制）
4. ✅ 服务器后端日志的最后100行
5. ✅ 您是用什么用户登录的（admin还是regulator）

---

## 🚀 快速测试脚本

在本地运行此脚本测试服务器API：

```bash
# 替换成您的实际token
TOKEN="your_actual_token_here"
SERVER="http://119.3.155.21:5000"

# 测试企业列表API
curl -v "${SERVER}/api/regulator/enterprises" \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json"

# 测试库存API
curl -v "${SERVER}/api/regulator/inventory/overview" \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json"
```
