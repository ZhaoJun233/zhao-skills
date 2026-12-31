#requires -Version 7.2
[CmdletBinding(DefaultParameterSetName='Run')]
param(
    [Parameter(Mandatory,Position=0,ParameterSetName='Run')][scriptblock]$Action,
    [Parameter(Mandatory,ParameterSetName='Check')][switch]$Check,
    [string]$EnginePath
)
$ErrorActionPreference = 'Stop'
if (!$IsWindows -or ![Environment]::Is64BitOperatingSystem) { throw '需要 64 位 Windows 和 PowerShell 7.2+。' }

# Use the registered installation. Custom paths must pass the same publisher check.
function Find-WorkBuddyEngine {
    $keys = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall',
            'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall',
            'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall'
    foreach ($reg in $keys) {
        if (!(Test-Path -LiteralPath $reg)) { continue }
        $apps = Get-ItemProperty -Path "$reg\*" | Where-Object {
            $_.DisplayName -match '^WorkBuddy(?:\s+\d+(?:\.\d+)*)?$' -and $_.DisplayVersion -match '^\d+(\.\d+)+$'
        }
        foreach ($app in $apps) {
            $icon = ([string]$app.DisplayIcon -replace ',\s*-?\d+$','').Trim('"')
            foreach ($root in $app.InstallLocation, [IO.Path]::GetDirectoryName($icon)) {
                if (!$root -or $root -notmatch '^[a-z]:[\\/]') { continue }
                $candidate = Join-Path $root "versions/$($app.DisplayVersion)/resources/app.asar.unpacked/node_modules/@tencent/tencent-docs-ai-engine/bin/win32-x64/editor_sdk.exe"
                if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
            }
        }
    }
    throw '未找到 WorkBuddy 编辑引擎。请检查 Windows 客户端安装，或用 -EnginePath 指定安装目录内的 editor_sdk.exe。'
}
$exe = if ($EnginePath) { $EnginePath } else { Find-WorkBuddyEngine }
if ($exe -notmatch '^[a-z]:[\\/].*[\\/]editor_sdk\.exe$' -or !(Test-Path -LiteralPath $exe -PathType Leaf)) {
    throw '请提供本机 WorkBuddy 安装目录下 editor_sdk.exe 的绝对路径。'
}
$sig = Get-AuthenticodeSignature -LiteralPath $exe
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.GetNameInfo('SimpleName',$false) -ne 'Tencent Technology (Shenzhen) Company Limited') {
    throw '无法验证腾讯编辑引擎签名，已停止。'
}
$listener = [Net.Sockets.TcpListener]::new([ipaddress]::Loopback,0)
try { $listener.Start(); $port = $listener.LocalEndpoint.Port } finally { $listener.Stop() }
$key = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$request = @{
    Uri="http://127.0.0.1:$port/mcp"; Headers=@{Authorization="Bearer $key"; Accept='application/json'}
    ContentType='application/json; charset=utf-8'; Method='Post'; NoProxy=$true; MaximumRedirection=0; TimeoutSec=60
}
function Send-OfficeRequest([string]$Method,[hashtable]$Parameters) {
    if ($engine.HasExited) { throw "WorkBuddy 引擎已退出，代码 $($engine.ExitCode)" }
    $body = @{jsonrpc='2.0'; id=1; method=$Method; params=$Parameters} | ConvertTo-Json -Compress -Depth 60
    $reply = Invoke-RestMethod @request -Body $body
    if ($reply -is [string]) { $reply = $reply | ConvertFrom-Json -Depth 100 }
    if ($reply.error) { throw "$($Parameters.name) $($reply.error.code) $($reply.error.message)" }
    if ($reply.result.isError) { throw "$($Parameters.name) $($reply.result.content.text -join ' ')" }
    if ($null -eq $reply.result) { throw '引擎未返回结果。' }
    $reply.result
}
function Get-WorkBuddyTool([string]$Name='*') {
    $tools.Values | Where-Object name -like $Name | Sort-Object name
}
function Invoke-WorkBuddyTool([string]$Name,[hashtable]$Data=@{}) {
    if (!$tools.ContainsKey($Name)) { throw "当前 Office 引擎未提供 $Name" }
    $Data = $Data.Clone()
    if ($Name -in 'save_file','open_file') {
        $path = [string]$Data.file_path
        if ($path -notmatch '^[A-Za-z]:[\\/].+\.(docx|xlsx|pptx)$') { throw '请指定本机 .docx、.xlsx 或 .pptx 绝对路径。' }
        if ($Name -eq 'open_file') {
            if (!(Test-Path -LiteralPath $path -PathType Leaf)) { throw "输入文件不存在 $path" }
            $Data.wait = $true
        } else {
            if (Test-Path -LiteralPath $path) { throw "目标已存在，请另存副本 $path" }
            if ($Data.allow_format_change -or $Data.allow_overwrite_external) { throw '只支持同格式另存为新文件。' }
        }
    }
    if ($Name -like 'create_*' -and $Data.file_id -and $Data.file_id -notmatch '^[a-zA-Z0-9_-]+$') { throw '新文件 ID 仅使用字母、数字、下划线或短横线。' }
    $result = Send-OfficeRequest 'tools/call' @{name=$Name; arguments=$Data}
    if ($Name -like 'create_*') {
        # create_* returns before the model is ready. Only retry a read.
        $id = $result.file_id
        if (!$id) { throw "$Name 未返回文件 ID" }
        $deadline = [datetime]::UtcNow.AddSeconds(15)
        do {
            Start-Sleep -Milliseconds 100
            try {
                $ready = switch ($Name) {
                    'create_doc'   { (Invoke-WorkBuddyTool doc_resolve_document_structure @{file_id=$id;limit=1}).nodes.Count -gt 0 }
                    'create_sheet' { (Invoke-WorkBuddyTool sheet_get_sheet_info @{file_id=$id}).sheets.Count -gt 0 }
                    'create_slide' { (Invoke-WorkBuddyTool slide_get_info @{file_id=$id}).is_open }
                }
                if ($ready) { return $id }
            } catch { if ($_.Exception.Message -notmatch 'not open|not ready|still loading') { throw } }
        } while ([datetime]::UtcNow -lt $deadline)
        throw "$Name 文档就绪超时"
    }
    foreach ($part in $result.content) {
        if ($part.type -ne 'text') { $part }
        elseif ($part.text -match '^\s*[\[{]' -and ($part.text | Test-Json -ErrorAction SilentlyContinue)) {
            $part.text | ConvertFrom-Json -Depth 100 -NoEnumerate
        } else { $part.text }
    }
}

$engine = Start-Process -FilePath $exe -WindowStyle Hidden -WorkingDirectory $env:TEMP -PassThru -ArgumentList "--port=$port","--token=$key"
try {
    $tools = @{}
    $deadline = [datetime]::UtcNow.AddSeconds(12)
    do {
        Start-Sleep -Milliseconds 150
        try { $catalog = Send-OfficeRequest 'tools/list' @{}; break }
        catch [System.Net.Http.HttpRequestException] {
            if ($_.Exception.StatusCode -or [datetime]::UtcNow -ge $deadline) { throw }
        }
    } while ($true)
    foreach ($item in $catalog.tools) {
        if ($item.name -match '^(doc_(?!python_)|sheet_|slide_|create_(doc|sheet|slide)$|open_file$|save_file$|close_file$|get_pool_status$|find$)') {
            $tools[$item.name]=$item
        }
    }
    foreach ($required in 'open_file','save_file','doc_find','sheet_get_sheet_info','slide_get_info') {
        if (!$tools.ContainsKey($required)) { throw "WorkBuddy 缺少接口 $required，请检查版本兼容性。" }
    }
    if ($Check) {
        [pscustomobject]@{Ready=$true; ToolCount=$tools.Count; Formats='docx, xlsx, pptx'}
    } else {
        & $Action
    }
} finally {
    if (!$engine.HasExited) {
        try {
            $request.TimeoutSec=3
            $null = Send-OfficeRequest 'tools/call' @{name='shutdown';arguments=@{force=$true}}
        } catch { Write-Warning "临时引擎未正常响应退出请求。$($_.Exception.Message)" }
        if (!$engine.WaitForExit(2500)) { Stop-Process -InputObject $engine -ErrorAction Stop }
    }
    $engine.Dispose()
}
