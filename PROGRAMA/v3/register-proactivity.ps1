param(
 [Parameter(Mandatory=$true)][string]$Db,
 [Parameter(Mandatory=$true)][string]$FormerSource,
 [string[]]$DiscoveryRoot=@()
)
$ErrorActionPreference='Stop'
# Explicit local scope; do not distribute local configuration or receipt.
$dest=Join-Path $env:LOCALAPPDATA 'BIM\supervisao-motriz-v1\proactivity-r2-durable'
$exe=Join-Path $env:LOCALAPPDATA 'Programs\BIM\python\pythonw.exe'
$script=Join-Path $dest 'proactivity_sidecar.py'
if(!(Test-Path -LiteralPath $exe -PathType Leaf) -or !(Test-Path -LiteralPath $script -PathType Leaf)){throw 'Install and verify candidate dependencies first.'}
if($FormerSource -notmatch '^[\w .-]{1,100}$' -or $FormerSource -in @('.','..')){throw 'Invalid direct historical source name.'}
if($Db.Contains('"') -or !(Test-Path -LiteralPath $Db -PathType Leaf)){throw 'Invalid explicit index path.'}
$args='-B "'+$script+'" --db "'+$Db+'" --source "'+$FormerSource+'"'
foreach($n in $DiscoveryRoot){
 if($n -notmatch '^[\w .-]{1,100}$' -or $n -in @('.','..')){throw 'Invalid direct root name.'}
 $args+=' --root "'+$n+'"'
}
$args+=' --rounds 1'
$taskName='BIM-Proactivity-Metadata'
if(Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue){throw 'Existing task; preserve and review.'}
$action=New-ScheduledTaskAction -Execute $exe -Argument $args -WorkingDirectory $dest
$periodic=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(5) -RepetitionInterval (New-TimeSpan -Minutes 5)
$logon=New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings=New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 2) -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -Hidden
$principal=New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger @($periodic,$logon) -Settings $settings -Principal $principal -Description 'BIM read-only metadata diagnosis; guarded, exclusive lock, stop flag; no source changes.'
