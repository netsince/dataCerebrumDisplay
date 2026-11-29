﻿﻿﻿﻿﻿﻿﻿#!/usr/bin/env pwsh
# build_all.ps1 — 从 sources/glyphs/*.svg 一条命令重跑全部产物，并且**必须**校验通过。
#
#   ./build_all.ps1                        # 用现有的数据表
#   ./build_all.ps1 -DesignSheet D:\x.svg  # 换掉设计样张（不自动重抽数据表）
#   ./build_all.ps1 -SkipVerify            # 只编译（不推荐：等于放弃证明）

param(
    [string]$DesignSheet,
    [switch]$SkipVerify
)

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $here
try {
    if ($DesignSheet) {
        if (-not (Test-Path -LiteralPath $DesignSheet)) { throw "找不到 SVG: $DesignSheet" }
        Copy-Item -LiteralPath $DesignSheet -Destination (Join-Path $here 'sources\design-sheet.svg') -Force
        Write-Host "sources/design-sheet.svg <- $DesignSheet"
        Write-Host "提示：要据它重抽数据表，跑 python tools/import_sheet.py"
    }
    if (-not (Get-ChildItem sources\glyphs\*.svg -ErrorAction SilentlyContinue)) {
        throw "sources/glyphs 里没有数据表（先跑 python tools/import_sheet.py）"
    }

    Write-Host "`n== 1/5 编译字体（三个字重 + 不可见码位对照字体）==" -ForegroundColor Cyan
    foreach ($weight in @('regular', 'bold', 'thin')) {
        python tools\build_font.py --weight $weight
        if ($LASTEXITCODE -ne 0) { throw "tools/build_font.py --weight $weight 失败" }
    }
    # debug 字体依赖 text 字重的 metrics（"和数字同宽"这类语义要读它），所以放在最后
    python tools\build_font.py --profile debug
    if ($LASTEXITCODE -ne 0) { throw "tools/build_font.py --profile debug 失败" }

    Write-Host "`n== 2/5 生成参考渲染（浏览器，校验用的独立裁判）==" -ForegroundColor Cyan
    $edge = @(
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
        "$env:LOCALAPPDATA\Microsoft\Edge\Application\msedge.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1

    if ($edge) {
        # 每张数据表各截一张参考图：校验拿它当独立裁判，所以必须渲染「构建真正读的那些文件」
        New-Item -ItemType Directory -Force docs\reference | Out-Null
        $sheets = @(Get-ChildItem sources\glyphs\*.svg) + @(Get-ChildItem sources\controls\*.svg -ErrorAction SilentlyContinue) | Sort-Object Name
        if (-not $sheets) { throw "sources/glyphs 里没有 .svg" }
        foreach ($s in $sheets) {
            $text = [IO.File]::ReadAllText($s.FullName, [Text.Encoding]::UTF8)
            $m = [regex]::Match($text, 'viewBox="0 0 (\d+(?:\.\d+)?) (\d+(?:\.\d+)?)"')
            $w = if ($m.Success) { [int][double]$m.Groups[1].Value } else { 1152 }
            $h = if ($m.Success) { [int][double]$m.Groups[2].Value } else { 600 }

            $out = Join-Path $here ('docs\reference\' + $s.BaseName + '.png')
            # Edge 会往 stderr 打无关的日志；用 Start-Process 免得 $ErrorActionPreference 把它当致命错误
            $edgeArgs = @(
                '--headless=new', '--disable-gpu', '--hide-scrollbars',
                '--force-device-scale-factor=2', "--window-size=$w,$h",
                "--user-data-dir=$env:TEMP\dc-display-edgeshot",
                "--screenshot=$out", ([Uri]$s.FullName).AbsoluteUri
            )
            $log = Join-Path $env:TEMP ('dc-display-edge-' + $s.BaseName + '.log')
            $proc = Start-Process -FilePath $edge -ArgumentList $edgeArgs -NoNewWindow -Wait -PassThru `
                                  -RedirectStandardError $log -RedirectStandardOutput "$log.out"
            if (Test-Path $out) {
                $msg = "docs/reference/{0}.png 已更新（{1}x{2} → {3:N0} 字节）" -f `
                       $s.BaseName, $w, $h, (Get-Item $out).Length
                Write-Host $msg
            }
            else {
                Write-Warning "截图失败（$($s.Name)，退出码 $($proc.ExitCode)）：$log"
            }
        }
    }
    else {
        Write-Warning "没有找到 Edge，跳过参考渲染（可先安装 Edge，或用 python tools/verify_font.py --quick）"
    }

    Write-Host "`n== 3/5 校验（三个字重）==" -ForegroundColor Cyan
    if ($SkipVerify) {
        Write-Warning "已跳过校验：产物未被证明"
    }
    else {
        New-Item -ItemType Directory -Force docs | Out-Null
        # 注意：Tee-Object 在 Windows PowerShell 里写的是 UTF-16，仓库里要 UTF-8（LF）
        $parts = @()
        $targets = @(@('text', 'regular'), @('text', 'bold'), @('text', 'thin'), @('debug', 'regular'))
        foreach ($target in $targets) {
            $profile = $target[0]
            $weight = $target[1]
            $out = python tools\verify_font.py --profile $profile --weight $weight 2>&1 | Out-String
            $code = $LASTEXITCODE
            $parts += ("### profile: {0}  weight: {1}`n{2}" -f $profile, $weight, $out.TrimEnd())
            Write-Host $out.TrimEnd()
            if ($code -ne 0) {
                [IO.File]::WriteAllText((Join-Path $here 'docs\verify-report.txt'),
                                       (($parts -join "`n`n") -replace "`r`n", "`n"),
                                       (New-Object Text.UTF8Encoding($false)))
                throw "校验未通过（$profile/$weight），产物不可信"
            }
        }
        [IO.File]::WriteAllText((Join-Path $here 'docs\verify-report.txt'),
                               (($parts -join "`n`n") -replace "`r`n", "`n"),
                               (New-Object Text.UTF8Encoding($false)))
    }

    Write-Host "`n== 4/5 浏览器探针（kerning 到底有没有生效）==" -ForegroundColor Cyan
    if ($edge) {
        python tools\probe_browser.py
        if ($LASTEXITCODE -ne 0) { throw "浏览器没有应用 kerning，GPOS 有问题" }
    }
    else {
        Write-Warning "没有 Edge，跳过探针"
    }

    Write-Host "`n== 5/5 样张与海报 ==" -ForegroundColor Cyan
    python tools\specimen.py
    if ($LASTEXITCODE -ne 0) { throw "tools/specimen.py 失败" }
    # 海报里的文字全部转成路径（HarfBuzz 排版 + 字体轮廓），所以不依赖读者装字体
    python tools\poster_build.py
    if ($LASTEXITCODE -ne 0) { throw "tools/poster_build.py 失败" }
    python tools\poster_terminal.py
    if ($LASTEXITCODE -ne 0) { throw "tools/poster_terminal.py 失败" }
    python tools\poster_swiss.py
    if ($LASTEXITCODE -ne 0) { throw "tools/poster_swiss.py 失败" }
    # README 里的「字符集 / 文件用途 / 后续规划」三节由工具写入，数字现场生成
    python tools\readme_status.py
    if ($LASTEXITCODE -ne 0) { throw "tools/readme_status.py 失败" }
    # 许可证也在用这套字呈现：HTML 是真文字，封面是轮廓
    python tools\license_page.py
    if ($LASTEXITCODE -ne 0) { throw "tools/license_page.py 失败" }
    # 首屏图（1200×630），亮/暗两版
    python tools\hero.py
    if ($LASTEXITCODE -ne 0) { throw "tools/hero.py 失败" }
    # GitHub Pages 从 /docs 发布，站点根不含 ../fonts —— 复制一份并保持同步
    python tools\sync_site_fonts.py
    if ($LASTEXITCODE -ne 0) { throw "tools/sync_site_fonts.py 失败" }
    # 实拍风：把字形铣进拉丝铝板（离屏渲染，不依赖 3D 软件）
    python tools\poster_plate.py
    if ($LASTEXITCODE -ne 0) { throw "tools/poster_plate.py 失败" }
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
