#!/usr/bin/env pwsh
# build_all.ps1 — 从 sources/font.svg 一条命令重跑全部产物，并且**必须**校验通过。
#
#   ./build_all.ps1                     # 用现有的 sources/font.svg
#   ./build_all.ps1 -Svg D:\x\font.svg  # 顺便把新的 SVG 同步进 sources/
#   ./build_all.ps1 -SkipVerify         # 只编译（不推荐：等于放弃证明）

param(
    [string]$Svg,
    [switch]$SkipVerify
)

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $here
try {
    if ($Svg) {
        if (-not (Test-Path -LiteralPath $Svg)) { throw "找不到 SVG: $Svg" }
        New-Item -ItemType Directory -Force sources | Out-Null
        Copy-Item -LiteralPath $Svg -Destination (Join-Path $here 'sources\font.svg') -Force
        Write-Host "sources/font.svg <- $Svg"
    }
    if (-not (Test-Path sources\font.svg)) {
        throw "缺少 sources/font.svg（用 -Svg 指定源文件）"
    }

    Write-Host "`n== 1/5 编译字体 ==" -ForegroundColor Cyan
    python tools\build_font.py
    if ($LASTEXITCODE -ne 0) { throw "tools/build_font.py 失败" }

    Write-Host "`n== 2/5 生成参考渲染（浏览器，校验用的独立裁判）==" -ForegroundColor Cyan
    $edge = @(
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
        "$env:LOCALAPPDATA\Microsoft\Edge\Application\msedge.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1

    if ($edge) {
        $svgUrl = ([Uri](Resolve-Path sources\font.svg).Path).AbsoluteUri
        # Edge 会往 stderr 打无关的日志；用 Start-Process 免得 $ErrorActionPreference 把它当致命错误
        $edgeArgs = @(
            '--headless=new', '--disable-gpu', '--hide-scrollbars',
            '--force-device-scale-factor=2', '--window-size=1152,600',
            "--user-data-dir=$env:TEMP\dc-display-edgeshot",
            "--screenshot=$here\docs\reference-sheet.png", $svgUrl
        )
        $log = Join-Path $env:TEMP 'dc-display-edge-shot.log'
        $proc = Start-Process -FilePath $edge -ArgumentList $edgeArgs -NoNewWindow -Wait -PassThru `
                              -RedirectStandardError $log -RedirectStandardOutput "$log.out"
        if (Test-Path docs\reference-sheet.png) {
            Write-Host "docs/reference-sheet.png 已更新（$((Get-Item docs\reference-sheet.png).Length) 字节）"
        }
        else {
            Write-Warning "截图失败（退出码 $($proc.ExitCode)），B/C 校验会被跳过：$log"
        }
    }
    else {
        Write-Warning "没有找到 Edge，跳过参考渲染（可先安装 Edge，或用 python tools/verify_font.py --quick）"
    }

    Write-Host "`n== 3/5 校验 ==" -ForegroundColor Cyan
    if ($SkipVerify) {
        Write-Warning "已跳过校验：产物未被证明"
    }
    else {
        New-Item -ItemType Directory -Force docs | Out-Null
        # 注意：Tee-Object 在 Windows PowerShell 里写的是 UTF-16，仓库里要 UTF-8（LF）
        $report = python tools\verify_font.py 2>&1 | Out-String
        $code = $LASTEXITCODE
        # 仓库里的文本一律 LF，这里显式转一次，免得 Windows 上写出 CRLF
        [IO.File]::WriteAllText((Join-Path $here 'docs\verify-report.txt'),
                               ($report -replace "`r`n", "`n"),
                               (New-Object Text.UTF8Encoding($false)))
        Write-Host $report.TrimEnd()
        if ($code -ne 0) { throw "校验未通过，产物不可信" }
    }

    Write-Host "`n== 4/5 浏览器探针（kerning 到底有没有生效）==" -ForegroundColor Cyan
    if ($edge) {
        python tools\probe_browser.py
        if ($LASTEXITCODE -ne 0) { throw "浏览器没有应用 kerning，GPOS 有问题" }
    }
    else {
        Write-Warning "没有 Edge，跳过探针"
    }

    Write-Host "`n== 5/5 样张 ==" -ForegroundColor Cyan
    python tools\specimen.py
    if ($LASTEXITCODE -ne 0) { throw "tools/specimen.py 失败" }

    Write-Host "`n完成。fonts/ 是字体，docs/ 是样张与校验证据。" -ForegroundColor Green
    $script:code = 0
}
catch {
    Write-Host "`n失败：$($_.Exception.Message)" -ForegroundColor Red
    $script:code = 1
}
finally {
    Pop-Location
}
exit $script:code
