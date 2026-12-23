Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    $quotedScript = '"' + $PSCommandPath + '"'
    $arguments = "-NoProfile -ExecutionPolicy Bypass -File $quotedScript"
    try {
        $elevated = Start-Process -FilePath "powershell.exe" -Verb RunAs -ArgumentList $arguments -Wait -PassThru
        exit $elevated.ExitCode
    } catch {
        Write-Error "Windows did not grant Administrator access. MySQL was not changed. $($_.Exception.Message)"
        exit 1
    }
}

$mysqlBin = "C:\Program Files\MySQL\MySQL Server 8.0\bin"
$defaultsFile = "C:\ProgramData\MySQL\MySQL Server 8.0\my.ini"
$initFile = "C:\mysql-init.txt"
$mysqlServer = Join-Path $mysqlBin "mysqld.exe"
$mysqlAdmin = Join-Path $mysqlBin "mysqladmin.exe"
$logDirectory = Join-Path $env:TEMP "upi-shield-mysql-reset"
$stdoutLog = Join-Path $logDirectory "mysqld-out.log"
$stderrLog = Join-Path $logDirectory "mysqld-error.log"
$serverProcess = $null
$failure = $null
$password = $null

try {
    if (Test-Path -LiteralPath $initFile) {
        throw "C:\mysql-init.txt already exists. Check it before running this reset again."
    }
    foreach ($path in @($defaultsFile, $mysqlServer, $mysqlAdmin)) {
        if (-not (Test-Path -LiteralPath $path)) {
            throw "Required MySQL installation file was not found: $path"
        }
    }

    $securePassword = Read-Host "Enter a NEW private MySQL root password (at least 16 characters)" -AsSecureString
    $secureConfirmation = Read-Host "Enter the new password again" -AsSecureString
    if ($securePassword.Length -lt 16) {
        throw "Choose a password with at least 16 characters."
    }

    $passwordPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($securePassword)
    $confirmPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureConfirmation)
    try {
        $password = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($passwordPointer)
        $confirmation = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($confirmPointer)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($passwordPointer)
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($confirmPointer)
        $securePassword.Dispose()
        $secureConfirmation.Dispose()
    }
    if ($password -cne $confirmation) {
        throw "The passwords did not match. No MySQL changes were made."
    }
    if ($password.Contains("'") -or $password.Contains("\") -or $password.Contains("`r") -or $password.Contains("`n")) {
        throw "Use a password without apostrophes, backslashes, or line breaks. No MySQL changes were made."
    }
    $confirmation = $null

    New-Item -ItemType Directory -Force -Path $logDirectory | Out-Null
    [IO.File]::WriteAllText(
        $initFile,
        "ALTER USER 'root'@'localhost' IDENTIFIED BY '$password';",
        [Text.UTF8Encoding]::new($false)
    )

    Stop-Service -Name MySQL80 -ErrorAction Stop
    (Get-Service -Name MySQL80).WaitForStatus(
        [ServiceProcess.ServiceControllerStatus]::Stopped,
        [TimeSpan]::FromSeconds(30)
    )

    $serverArguments = '--defaults-file="' + $defaultsFile + '" --init-file=C:\\mysql-init.txt --console'
    $serverProcess = Start-Process -FilePath $mysqlServer -ArgumentList $serverArguments `
        -WorkingDirectory $mysqlBin -PassThru -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog

    $ready = $false
    $deadline = (Get-Date).AddSeconds(90)
    while ((Get-Date) -lt $deadline) {
        $serverProcess.Refresh()
        $serverLog = ""
        foreach ($logPath in @($stdoutLog, $stderrLog)) {
            if (Test-Path -LiteralPath $logPath) {
                $serverLog += Get-Content -LiteralPath $logPath -Raw -ErrorAction SilentlyContinue
            }
        }
        if ($serverLog -match "(?i)ready for connections") {
            $ready = $true
            break
        }
        if ($serverProcess.HasExited) {
            throw "Temporary MySQL server stopped before becoming ready. Check its logs in $logDirectory."
        }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) {
        throw "Temporary MySQL server did not become ready within 90 seconds. Check its logs in $logDirectory."
    }

    $previousMysqlPassword = $env:MYSQL_PWD
    try {
        $env:MYSQL_PWD = $password
        Push-Location $mysqlBin
        try {
            & $mysqlAdmin --protocol=TCP --host=127.0.0.1 --port=3306 --user=root shutdown
            if ($LASTEXITCODE -ne 0) {
                throw "MySQL did not accept a shutdown request using the new password. Check logs in $logDirectory."
            }
        } finally {
            Pop-Location
        }
    } finally {
        if ($null -eq $previousMysqlPassword) {
            Remove-Item Env:\MYSQL_PWD -ErrorAction SilentlyContinue
        } else {
            $env:MYSQL_PWD = $previousMysqlPassword
        }
    }
    $serverProcess.WaitForExit()
} catch {
    $failure = $_
} finally {
    if ($null -ne $serverProcess) {
        $serverProcess.Refresh()
        if (-not $serverProcess.HasExited) {
            Stop-Process -Id $serverProcess.Id -Force -ErrorAction SilentlyContinue
        }
    }
    Remove-Item -LiteralPath $initFile -Force -ErrorAction SilentlyContinue
    try {
        $service = Get-Service -Name MySQL80 -ErrorAction Stop
        if ($service.Status -ne [ServiceProcess.ServiceControllerStatus]::Running) {
            Start-Service -Name MySQL80 -ErrorAction Stop
            (Get-Service -Name MySQL80).WaitForStatus(
                [ServiceProcess.ServiceControllerStatus]::Running,
                [TimeSpan]::FromSeconds(30)
            )
        }
    } catch {
        if ($null -eq $failure) {
            $failure = $_
        }
    }
    $password = $null
}

if ($null -ne $failure) {
    Write-Error $failure
    if (Test-Path -LiteralPath $stdoutLog) { Get-Content -LiteralPath $stdoutLog -Tail 30 }
    if (Test-Path -LiteralPath $stderrLog) { Get-Content -LiteralPath $stderrLog -Tail 30 }
    exit 1
}

Write-Host "MySQL root password reset completed. MySQL80 is running, and C:\mysql-init.txt was removed."
exit 0
