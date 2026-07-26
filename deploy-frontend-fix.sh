#!/bin/bash

# 上海药品监管平台 - 前端部署脚本
# 修复双重/api路径问题后的重新部署

echo "========================================="
echo "前端重新构建和部署"
echo "========================================="

# 1. 进入前端目录
cd frontend || exit 1

# 2. 安装依赖（如果需要）
# npm install

# 3. 构建生产版本
echo "📦 开始构建生产版本..."
npm run build

if [ $? -ne 0 ]; then
    echo "❌ 构建失败！"
    exit 1
fi

echo "✅ 构建完成！"

# 4. 打包构建文件
echo "📦 打包dist目录..."
cd dist
tar -czf frontend-dist-$(date +%Y%m%d-%H%M%S).tar.gz *
cd ..

echo "✅ 打包完成！文件位于: frontend/dist/frontend-dist-*.tar.gz"

echo ""
echo "========================================="
echo "接下来需要手动执行的步骤："
echo "========================================="
echo ""
echo "1. 上传到服务器："
echo "   scp frontend/dist/frontend-dist-*.tar.gz root@119.3.155.21:/tmp/"
echo ""
echo "2. SSH登录服务器："
echo "   ssh root@119.3.155.21"
echo ""
echo "3. 在服务器上执行："
echo "   cd /var/www/sh-drug-frontend  # 或你的前端部署目录"
echo "   # 备份当前版本"
echo "   mv dist dist.backup-\$(date +%Y%m%d-%H%M%S)"
echo "   # 解压新版本"
echo "   mkdir dist"
echo "   cd dist"
echo "   tar -xzf /tmp/frontend-dist-*.tar.gz"
echo "   # 重启nginx（如果需要）"
echo "   sudo systemctl restart nginx"
echo ""
echo "4. 测试："
echo "   浏览器访问 http://119.3.155.21/enterprise-monitor"
echo "   检查控制台是否还有双重/api问题"
echo ""
echo "========================================="
