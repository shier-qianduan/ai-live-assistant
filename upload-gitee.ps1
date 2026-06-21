# 上传项目到 Gitee，并提示在线 Demo 部署方式

$ErrorActionPreference = "Stop"
$projectPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectPath

$repoName = "ai-live-script-generator"
$description = "AI直播内容助手 - Streamlit Demo"

function Get-GiteeToken {
    if ($env:GITEE_TOKEN) { return $env:GITEE_TOKEN.Trim() }
    if ($env:GITEE_ACCESS_TOKEN) { return $env:GITEE_ACCESS_TOKEN.Trim() }
    return $null
}

function Get-GiteeUser {
    param([string]$Token)
    $user = Invoke-RestMethod -Uri "https://gitee.com/api/v5/user?access_token=$Token" -Method Get
    return $user.login
}

function Test-GiteeRepo {
    param([string]$Owner, [string]$Name, [string]$Token)
    try {
        Invoke-RestMethod -Uri "https://gitee.com/api/v5/repos/$Owner/$Name?access_token=$Token" -Method Get | Out-Null
        return $true
    } catch {
        return $false
    }
}

function New-GiteeRepo {
    param([string]$Name, [string]$Desc, [string]$Token)
    $body = @{
        access_token = $Token
        name         = $Name
        description  = $Desc
        has_issues   = $true
        has_wiki     = $true
        private      = $false
    } | ConvertTo-Json -Compress
    Invoke-RestMethod -Uri "https://gitee.com/api/v5/user/repos" -Method Post -Body $body -ContentType "application/json; charset=utf-8" | Out-Null
}

Write-Host "==> 切换到 main 分支..."
git branch -M main

$token = Get-GiteeToken
if (-not $token) {
    Write-Host ""
    Write-Host "未找到 Gitee 私人令牌。" -ForegroundColor Yellow
    Write-Host "请前往 https://gitee.com/profile/personal_access_tokens 创建令牌"
    Write-Host "然后执行："
    Write-Host '  $env:GITEE_TOKEN="你的令牌"' -ForegroundColor Cyan
    Write-Host "  .\upload-gitee.ps1"
    exit 1
}

Write-Host "==> 检查 Gitee 账号..."
try {
    $giteeUser = Get-GiteeUser -Token $token
} catch {
    Write-Host "Gitee 令牌无效，请重新生成后重试。" -ForegroundColor Red
    exit 1
}

Write-Host "==> 检查/创建 Gitee 仓库..."
if (-not (Test-GiteeRepo -Owner $giteeUser -Name $repoName -Token $token)) {
    Write-Host "正在创建仓库 $giteeUser/$repoName ..."
    New-GiteeRepo -Name $repoName -Desc $description -Token $token
} else {
    Write-Host "仓库已存在。"
}

$repoUrl = "https://gitee.com/$giteeUser/$repoName"

Write-Host "==> 推送代码到 Gitee..."
git remote remove gitee 2>$null
git remote add gitee "https://gitee.com/$giteeUser/$repoName.git"
git push -u gitee main

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Gitee 上传成功！" -ForegroundColor Green
Write-Host "仓库链接: $repoUrl" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "在线 Demo（Gitee AI 应用引擎）:" -ForegroundColor Yellow
Write-Host "1. 打开 https://ai.gitee.com/solutions/app-engine"
Write-Host "2. 点击「新建应用引擎」"
Write-Host "3. 选择 Streamlit，关联仓库: $giteeUser/$repoName"
Write-Host "4. 入口文件: app.py"
Write-Host "5. 部署完成后可获得公网访问链接，格式类似："
Write-Host "   https://ai.gitee.com/app/$giteeUser/你的应用名" -ForegroundColor Cyan
Write-Host ""
Write-Host "说明：访客需在侧边栏自行填写 DeepSeek/OpenAI API Key。"
