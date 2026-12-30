param([Parameter(Mandatory=$true)][long]$From,[Parameter(Mandatory=$true)][long]$To)
$ErrorActionPreference='Stop'
$start=[DateTimeOffset]::FromUnixTimeSeconds($From).LocalDateTime
$end=[DateTimeOffset]::FromUnixTimeSeconds($To).LocalDateTime
if($end -lt $start -or ($end-$start).TotalMinutes -gt 15){throw 'Invalid event interval'}
$out=@()
$names=@('Kaspersky Event Log','Microsoft-Windows-Windows Defender/Operational','Microsoft-Windows-CodeIntegrity/Operational','Microsoft-Windows-AppLocker/EXE and DLL','Security','Application')
foreach($log in $names){
 try{
  $meta=Get-WinEvent -ListLog $log -ErrorAction Stop
  if(!$meta.IsEnabled){$out+=@{log=$log;status='disabled';matches=@()};continue}
  try{
   # Filter exact candidate name/path; discard other events and report no raw messages.
   $rows=@(Get-WinEvent -FilterHashtable @{LogName=$log;StartTime=$start;EndTime=$end} -MaxEvents 400 -ErrorAction Stop)
   $e=@($rows|Where-Object {$_.Message -match 'MegaVisi\.exe|phase1-functional-candidate'}|Select-Object -First 12|ForEach-Object {@{id=$_.Id;provider=$_.ProviderName;time=$_.TimeCreated.ToUniversalTime().ToString('o')}})
   $out+=@{log=$log;status=if($rows.Count -ge 400){'bounded_query'}else{'queried'};records_examined=$rows.Count;matches=$e}
  }catch{
   $id=$_.FullyQualifiedErrorId
   $status=if($id -like 'NoMatchingEventsFound*'){'no_events'}elseif($id -like 'LogInfoUnavailable*'){'access_unavailable'}else{'query_unavailable'}
   $out+=@{log=$log;status=$status;matches=@()}
  }
 }catch{$out+=@{log=$log;status=if($_.Exception -is [UnauthorizedAccessException]){'access_unavailable'}else{'log_unavailable'};matches=@()}}
}
$providers=@()
try{$providers=@(Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntiVirusProduct -ErrorAction Stop|ForEach-Object {@{name=$_.displayName;state_raw=$_.productState}})}catch{}
@{schema='bim-megavisi-security-probe/1';logs=$out;providers=$providers;from=$From;to=$To;changes=0}|ConvertTo-Json -Depth 5 -Compress

