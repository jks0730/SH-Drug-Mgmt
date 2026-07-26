# 上海药品监管平台 - 前端部署脚本 (Windows PowerShell)
# 修复双重/api路径问题后的重新部署

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "前端重新构建和部署" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# 1. 进入前端目录
Set-Location frontend

# 2. 构建生产版本
Write-Host "📦 开始构建生产版本..." -ForegroundColor Yellow
npm run build

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ 构建失败！" -ForegroundColor Red
    exit 1
}

Write-Host "✅ 构建完成！" -ForegroundColor Green
Write-Host ""

# 3. 显示dist目录内容
Write-Host "📁 构建文件列表：" -ForegroundColor Yellow
Get-ChildItem dist -Recurse -File | Select-Object FullName, Length | Format-Table -AutoSize

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "接下来需要手动执行的步骤：" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "方式1: 使用SCP上传（推荐）" -ForegroundColor Yellow
Write-Host "--------------------------------------" -ForegroundColor Gray
Write-Host "1. 压缩dist目录：" -ForegroundColor White
Write-Host "   Compress-Archive -Path .\dist\* -DestinationPath frontend-dist.zip -Force" -ForegroundColor Green
Write-Host ""
Write-Host "2. 使用WinSCP/FileZilla上传 frontend-dist.zip 到服务器" -ForegroundColor White
Write-Host "   目标: root@119.3.155.21:/tmp/" -ForegroundColor Green
Write-Host ""
Write-Host "3. SSH登录服务器并执行：" -ForegroundColor White
Write-Host @"
   ssh root@119.3.155.21
   cd /var/www/sh-drug-frontend  # 或你的前端部署目录
   
   # 备份当前版本
   mv dist dist.backup-`$(date +%Y%m%d-%H%M%S)
   
   # 解压新版本
   unzip /tmp/frontend-dist.zip -d dist/
   
   # 设置权限
   chown -R www-data:www-data dist/
   chmod -R 755 dist/
   
   # 重启nginx
   sudo systemctl restart nginx
"@ -ForegroundColor Green

Write-Host ""
Write-Host "方式2: 使用Git部署" -ForegroundColor Yellow
Write-Host "--------------------------------------" -ForegroundColor Gray
Write-Host "1. 提交代码到Git：" -ForegroundColor White
Write-Host "   git add frontend/src/views/EnterpriseMonitor.vue" -ForegroundColor Green
Write-Host "   git add frontend/src/views/SmartDispatch.vue" -ForegroundColor Green
Write-Host "   git commit -m 'fix: 修复生产环境双重/api路径问题'" -ForegroundColor Green
Write-Host "   git push" -ForegroundColor Green
Write-Host ""
Write-Host "2. SSH登录服务器并执行：" -ForegroundColor White
Write-Host @"
   ssh root@119.3.155.21
   cd /path/to/SH-Drug-Mgmt
   git pull
   cd frontend
   npm run build
   
   # 备份并替换
   cd /var/www/sh-drug-frontend
   mv dist dist.backup-`$(date +%Y%m%d-%H%M%S)
   cp -r /path/to/SH-Drug-Mgmt/frontend/dist .
   
   # 重启nginx
   sudo systemctl restart nginx
"@ -ForegroundColor Green

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "4. 测试验证" -ForegroundColor Yellow
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "   浏览器访问: http://119.3.155.21/enterprise-monitor" -ForegroundColor White
Write-Host "   按F12打开控制台，Network标签查看请求：" -ForegroundColor White
Write-Host "   ✅ 正确: /api/regulator/enterprises" -ForegroundColor Green
Write-Host "   ❌ 错误: /api/api/regulator/enterprises" -ForegroundColor Red
Write-Host ""

Set-Location ..
