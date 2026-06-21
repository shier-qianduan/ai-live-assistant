# 上传项目到 GitHub（首次运行需浏览器登录 GitHub）

$ErrorActionPreference = "Stop"
$projectPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectPath

# 确保 gh 在 PATH 中
$machinePath = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
$userPath = [System.Environment]::GetEnvironmentVariable("Path", "User")
$env:Path = "$machinePath;$userPath"

Write-Host "==> 检查 GitHub 登录状态..."
gh auth status 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "请先完成 GitHub 登录（会打开浏览器）..."
    gh auth login -h github.com -p https -w
}

Write-Host "==> 切换到 main 分支..."
git branch -M main

Write-Host "==> 创建 GitHub 仓库并推送..."
$repoName = "ai-live-script-generator"
$existing = gh repo view $repoName 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "仓库已存在，直接推送..."
    git remote remove origin 2>$null
    $username = gh api user -q .login
    git remote add origin "https://github.com/$username/$repoName.git"
    git push -u origin main
} else {
    gh repo create $repoName `
        --public `
        --source=. `
        --remote=origin `
        --push `
        --description "AI直播内容助手 - Streamlit Demo（话术生成/复盘报告/高光剪辑）"
}

$username = gh api user -q .login
$repoUrl = "https://github.com/$username/$repoName"

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "上传成功！" -ForegroundColor Green
Write-Host "GitHub 仓库链接: $repoUrl" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "如需在线 Demo 链接，请访问: https://share.streamlit.io"
Write-Host "用 GitHub 登录 -> New app -> 选择 $repoName -> Main file: app.py"
