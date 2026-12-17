param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('storage-up','storage-wait','storage-report','storage-layout',
        'storage-integrity','storage-outage','storage-restart','storage-evidence')]
    [string]$Command
)
$ErrorActionPreference='Stop'
$nodes=@('datanode1','datanode2','datanode3')
$daemons=@('namenode')+$nodes
$services=$daemons+@('hadoop-client')
$image='docker.io/apache/hadoop:3.4.2@sha256:0f79c18d27a2b15984868a41e245b09c98daa5638b573b4dbd848be650f05635'
$local='data/local'
$evidence='evidence/AC02'
[void][IO.Directory]::CreateDirectory((Join-Path (Get-Location) $local))
$runPath=Join-Path $local 'phase3-run.txt'
if (!(Test-Path -LiteralPath $runPath)) {
    Set-Content -LiteralPath $runPath -Value ('phase3-'+[guid]::NewGuid().ToString('N')) -Encoding ASCII
}
$run=(Get-Content -LiteralPath $runPath -Raw).Trim()
if ($run -notmatch '^phase3-[a-f0-9]{32}$') { throw 'Invalid Phase 3 run ID.' }
$rev=& git rev-parse --verify --quiet HEAD
if ($LASTEXITCODE -ne 0) { $rev='unborn HEAD' }
$remoteDir="/data/bronze/_storage_test/$run"
$fixture="$remoteDir/multi-block-test.bin"
$source="$run-source.bin"

function Log($file,$message) {
    $safe=$message.Replace((Get-Location).Path,'<workspace>').Replace(
        ((Get-Location).Path -replace '\\','/'),'<workspace>').Replace(
        (Get-Location).Path.Replace('\','\\'),'<workspace>')
    $safe=$safe -replace '(?i)[A-Z]:[\\/]Users[\\/][^\\/\s"]+','<windows-user-path>'
    $safe=$safe -replace '\?Expires=[^"\r\n]+','?<signed-query-redacted>'
    Add-Content -LiteralPath "$evidence/$file" -Encoding UTF8 -Value @(
        "[$([DateTimeOffset]::UtcNow.ToString('o'))] run=$run git=$rev image=$image", $safe
    )
}
function Invoke-DockerLogged($file,[string[]]$argv,[switch]$allow) {
    $ErrorActionPreference='Continue'
    Log $file ('docker '+(($argv | ForEach-Object { if($_ -match '\s'){'"'+$_+'"'}else{$_} }) -join ' '))
    $out=& docker @argv 2>&1 | ForEach-Object { $_.ToString() }
    $code=$LASTEXITCODE
    $body=$out -join [Environment]::NewLine
    Log $file ("exit=$code"+[Environment]::NewLine+$body)
    if (!$allow -and $code -ne 0) { throw "Docker exit $code. See $file." }
    [pscustomobject]@{Code=$code;Text=$body}
}
function Invoke-StorageCompose($file,[string[]]$argv,[switch]$allow) {
    Invoke-DockerLogged $file (@('compose','--profile','storage')+$argv) -allow:$allow
}
function Invoke-Hdfs($file,[string[]]$argv,[string]$identity,[switch]$allow) {
    $options=@('exec','-T')
    if ($identity) { $options+=@('-e',"HADOOP_USER_NAME=$identity") }
    Invoke-StorageCompose $file ($options+@('hadoop-client','hdfs')+$argv) -allow:$allow
}
function Complete-Gate($gate) {
    Set-Content -LiteralPath "$local/$run-$gate.ok" -Value passed
    Write-Output "Phase 3 $gate verified."
}
function Need-Gate($gate) {
    $marker="$local/$run-$gate.ok"
    if (!(Test-Path -LiteralPath $marker) -or (Get-Content -LiteralPath $marker) -ne 'passed') {
        throw "Run $gate successfully first."
    }
}
function Inventory {
    [void](Invoke-DockerLogged 'volume-inventory.txt' @('ps','-a','--format','{{.Names}} {{.Status}}'))
    [void](Invoke-DockerLogged 'volume-inventory.txt' @('network','ls'))
    (Invoke-DockerLogged 'volume-inventory.txt' @('volume','ls','--format','{{.Name}}')).Text -split '\r?\n'
}
function Model {
    $json=& docker compose --profile storage config --format json
    if ($LASTEXITCODE -ne 0) {throw 'Could not resolve Compose configuration.'}
    $json | ConvertFrom-Json
}
function Volumes($manifest) {
    $v=@{}
    foreach($service in $daemons) {
        $mounts=@($manifest.services.$service.volumes | Where-Object {
            $_.type -eq 'volume' -and $_.target -eq '/var/lib/hdfs'
        })
        if($mounts.Count -ne 1){throw "Unexpected HDFS mount for $service."}
        $v[$service]=$manifest.volumes.($mounts[0].source).name
    }
    if(@($v.Values|Sort-Object -Unique).Count -ne 4){throw 'Expected four separate volumes.'}
    $v
}
function Snapshot($file) {
    $v=Volumes (Model)
    foreach($service in $daemons) {
        $id=(Invoke-StorageCompose $file @('ps','-q',$service)).Text.Trim()
        if(!$id){throw "$service is not running."}
        $mounts=(Invoke-DockerLogged $file @('inspect','--format',
            '{{range .Mounts}}{{.Name}} {{.Destination}}{{println}}{{end}}',$id)).Text -split '\r?\n'
        $entry=@($mounts | Where-Object {$_ -match '^\S+ /var/lib/hdfs$'})
        if($entry.Count -ne 1){throw "$service volume mount is missing."}
        $name=($entry[0] -split ' ')[0]
        if($name -ne $v[$service]){throw "$service has an unexpected volume."}
        $created=(Invoke-DockerLogged $file @('volume','inspect','--format','{{.CreatedAt}}',$name)).Text
        "$service $name $created"
    }
}
function Service-Logs {
    [void](Invoke-StorageCompose 'service-status.txt' @('ps','-a') -allow)
    foreach($service in $daemons) {
        $tail=if($service -eq 'namenode'){'200'}else{'100'}
        [void](Invoke-StorageCompose 'service-status.txt' @('logs','--no-color',"--tail=$tail",$service) -allow)
    }
}
function Storage-Up {
    $existing=@(Inventory)
    $context=(Invoke-DockerLogged 'compose-config.txt' @('context','show')).Text.Trim()
    $os=(Invoke-DockerLogged 'compose-config.txt' @('info','--format','{{.OSType}}')).Text.Trim()
    if($context -ne 'desktop-linux' -or $os -ne 'linux'){throw 'Docker Desktop Linux is required.'}
    [void](Invoke-StorageCompose 'compose-config.txt' @('config','--quiet'))
    [void](Invoke-StorageCompose 'compose-config.txt' @('config','--services'))
    $manifest=Model
    $v=Volumes $manifest
    foreach($service in $services){
        $spec=$manifest.services.$service
        if($spec.image -ne $image -or
            ($spec.networks.PSObject.Properties.Name -join ',') -ne 'platform') {
            throw "Unexpected image or network for $service."
        }
        if($spec.PSObject.Properties['ports']){
            foreach($port in $spec.ports){
                if(!$port.PSObject.Properties['host_ip'] -or $port.host_ip -ne '127.0.0.1'){
                    throw 'Non-loopback port.'
                }
            }
        }
        foreach($xml in 'core-site.xml','hdfs-site.xml'){
            $mount=@($spec.volumes|Where-Object{
                $_.type -eq 'bind' -and $_.target -eq "/opt/hadoop/etc/hadoop/$xml" -and
                $_.PSObject.Properties['read_only'] -and $_.read_only -and
                [IO.Path]::GetFullPath($_.source) -eq
                    [IO.Path]::GetFullPath((Join-Path (Get-Location) "configs/hadoop/$xml"))
            })
            if($mount.Count -ne 1){throw "Unexpected $xml mount for $service."}
        }
        Log 'compose-config.txt' ($spec|ConvertTo-Json -Depth 12)
    }
    foreach($service in $daemons){Log 'volume-inventory.txt' "$service $($v[$service]) existing=$($v[$service] -in $existing)"}
    [void](Invoke-DockerLogged 'compose-config.txt' @('image','inspect','--format',
        '{{.Os}}/{{.Architecture}} {{json .Config.Entrypoint}} {{.Config.User}}',$image))
    [void](Invoke-DockerLogged 'compose-config.txt' @('run','--rm','--pull','never','--network','none',
        '--entrypoint','/bin/sh',$image,'-ec','id hadoop; cat /opt/starter.sh'))
    if($v.namenode -notin $existing){
        foreach($node in $nodes){if($v[$node] -in $existing){throw 'Existing DataNode storage without NameNode volume.'}}
        if($v.namenode -in @(Inventory)){throw 'NameNode volume appeared after preflight.'}
        Log 'volume-inventory.txt' 'Decision: initialize only the newly identified empty NameNode volume with the image starter.'
        [void](Invoke-StorageCompose 'volume-inventory.txt' @('run','--rm','--no-deps','--pull','never','-T',
            '--entrypoint','/bin/sh','namenode','/phase3-initialize.sh'))
    }
    [void](Invoke-StorageCompose 'service-status.txt' (@('up','-d','--pull','never')+$services))
    Service-Logs
    Complete-Gate 'storage-up'
}
function Wait-Ready($live,$file) {
    for($i=0;$i -lt 48;$i++){
        $report=Invoke-Hdfs $file @('dfsadmin','-report') -allow
        $mode=Invoke-Hdfs $file @('dfsadmin','-safemode','get') -allow
        if($report.Code -eq 0 -and $mode.Code -eq 0 -and
            $report.Text -match "Live datanodes \($live\)" -and $mode.Text -match 'Safe mode is OFF'){return}
        Start-Sleep -Seconds 5
    }
    throw "Timed out waiting for $live live DataNodes and safe mode OFF."
}
function Config-Readback {
    $reference=$null
    foreach($service in $services){
        $fs=(Invoke-StorageCompose 'hdfs-config.txt' @('exec','-T',$service,'hdfs','getconf','-confKey','fs.defaultFS')).Text
        $rep=(Invoke-StorageCompose 'hdfs-config.txt' @('exec','-T',$service,'hdfs','getconf','-confKey','dfs.replication')).Text
        $namePath=(Invoke-StorageCompose 'hdfs-config.txt' @('exec','-T',$service,'hdfs','getconf','-confKey',
            'dfs.namenode.name.dir')).Text
        $blockPath=(Invoke-StorageCompose 'hdfs-config.txt' @('exec','-T',$service,'hdfs','getconf','-confKey',
            'dfs.datanode.data.dir')).Text
        $xml=(Invoke-StorageCompose 'hdfs-config.txt' @('exec','-T',$service,'sha256sum',
            '/opt/hadoop/etc/hadoop/core-site.xml','/opt/hadoop/etc/hadoop/hdfs-site.xml')).Text
        if($fs.Trim() -ne 'hdfs://namenode:8020' -or $rep.Trim() -ne '2' -or
            $namePath.Trim() -ne 'file:///var/lib/hdfs/name' -or
            $blockPath.Trim() -ne 'file:///var/lib/hdfs/blocks' -or
            ($reference -and $xml -ne $reference)){
            throw "Effective configuration differs for $service."
        }
        $reference=$xml
    }
    [void](Snapshot 'volume-inventory.txt')
}

$policy=[ordered]@{
    bronze=@('ingestion','approved_reader')
    silver=@('quality','consumer')
    gold=@('batch','consumer')
    quarantine=@('quality','platform_operator')
    rejected=@('quality','platform_operator')
    products=@('publisher','consumer')
    stream=@('streaming','consumer')
    checkpoints=@('streaming','platform_operator')
}
function Exists($file,$path) {
    $check=Invoke-Hdfs $file @('dfs','-test','-e',$path) -allow
    if($check.Code -ne 0 -and ($check.Code -ne 1 -or $check.Text)){throw "Cannot check $path."}
    $check.Code -eq 0
}
function Read-Layout($file) {
    foreach($layer in $policy.Keys){[void](Invoke-Hdfs $file @('dfs','-test','-d',"/data/$layer"))}
    [void](Invoke-Hdfs $file @('dfs','-ls','-R','/data'))
}
function Write-Layout {
    Need-Gate 'storage-wait'
    [void](Invoke-Hdfs 'directory-layout.txt' @('dfs','-mkdir','-p','/data'))
    foreach($layer in $policy.Keys){
        $writer,$reader=$policy[$layer]
        $path="/data/$layer"
        $acl=@('user::rwx',"user:$($writer):rwx","user:$($reader):r-x",'group::---','mask::rwx','other::---')
        $acl+=@($acl|ForEach-Object{"default:$_"})
        if(!(Exists 'permissions.txt' $path)){
            [void](Invoke-Hdfs 'permissions.txt' @('dfs','-mkdir',$path))
            [void](Invoke-Hdfs 'permissions.txt' @('dfs','-setfacl','--set',($acl -join ','),$path))
        }
        $actual=(Invoke-Hdfs 'permissions.txt' @('dfs','-getfacl',$path)).Text
        $entries=@($actual -split '\r?\n'|Where-Object{$_ -match '^(user|group|mask|other|default):'})
        if($actual -notmatch '(?m)^# owner: hadoop\s*$' -or
            @(Compare-Object ($acl|Sort-Object) ($entries|Sort-Object)).Count){
            throw "$path ACL differs. Preserve the existing policy and stop."
        }
        [void](Invoke-Hdfs 'permissions.txt' @('dfs','-ls',$path) -identity $reader)
        $probe="$path/_phase3_writer_$run"
        $denied=Invoke-Hdfs 'permissions.txt' @('dfs','-mkdir',"$probe-denied") -identity $reader -allow
        if($denied.Code -eq 0 -or $denied.Text -notmatch 'Permission denied'){throw "$path reader write denial failed."}
        $denied=Invoke-Hdfs 'permissions.txt' @('dfs','-ls',$path) -identity 'unapproved_reader' -allow
        if($denied.Code -eq 0 -or $denied.Text -notmatch 'Permission denied'){throw "$path outsider read denial failed."}
        [void](Invoke-Hdfs 'permissions.txt' @('dfs','-mkdir','-p',$probe) -identity $writer)
    }
    Read-Layout 'directory-layout.txt'
    [void](Invoke-Hdfs 'permissions.txt' @('dfs','-getfacl','-R','/data'))
    [void](Invoke-Hdfs 'permissions.txt' @('dfs','-ls','-R','/data'))
    Complete-Gate 'storage-layout'
}
function Fsck($file){
    $result=Invoke-Hdfs $file @('fsck',$fixture,'-files','-blocks','-locations')
    if($result.Text -notmatch '\bHEALTHY\b' -or $result.Text -notmatch '([2-9]|[1-9]\d+) block\(s\)'){
        throw "Healthy multi-block fixture not verified. See $file."
    }
    $result.Text
}
function Download-Hash($file,$stage){
    $target="$run-$stage-$([guid]::NewGuid().ToString('N')).bin"
    [void](Invoke-Hdfs $file @('dfs','-get',$fixture,"/phase3-test/$target") -identity 'approved_reader')
    $expected=(Get-FileHash -LiteralPath "$local/$source" -Algorithm SHA256).Hash
    $actual=(Get-FileHash -LiteralPath "$local/$target" -Algorithm SHA256).Hash
    Log $file "Get-FileHash -Algorithm SHA256 source=$expected downloaded=$actual stage=$stage"
    if($actual -ne $expected){throw "$stage hash mismatch."}
}
function Replica-Nodes($file,$fsck){
    foreach($node in $nodes){
        $id=(Invoke-StorageCompose $file @('ps','-q',$node)).Text.Trim()
        if(!$id){continue}
        $ip=(Invoke-DockerLogged $file @('inspect','--format','{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}',$id)).Text.Trim()
        if($ip -and ($fsck -match ([regex]::Escape($ip)+':9866') -or $fsck -match "$($node):9866")){
            Log $file "$node at $ip hosts a fixture replica."
            $node
        }
    }
}
function Integrity {
    Need-Gate 'storage-layout'
    if(!(Test-Path -LiteralPath "$local/$source")){
        $pattern=[byte[]](0..250)
        $bytes=New-Object byte[] (3MB)
        for($offset=0;$offset -lt $bytes.Length;$offset+=$pattern.Length){
            [Array]::Copy($pattern,0,$bytes,$offset,[Math]::Min($pattern.Length,$bytes.Length-$offset))
        }
        [IO.File]::WriteAllBytes((Join-Path (Get-Location) "$local/$source"),$bytes)
    }
    Log 'source-sha256.txt' "Get-FileHash -Algorithm SHA256 $source = $((Get-FileHash -LiteralPath "$local/$source" -Algorithm SHA256).Hash). 3 MiB test file with 1 MiB blocks."
    [void](Invoke-Hdfs 'fsck-before.txt' @('dfs','-mkdir','-p',$remoteDir) -identity 'ingestion')
    if(!(Exists 'fsck-before.txt' $fixture)){
        [void](Invoke-Hdfs 'fsck-before.txt' @('dfs','-D','dfs.blocksize=1048576','-D','dfs.replication=2',
            '-put',"/phase3-test/$source",$fixture) -identity 'ingestion')
    }
    $stat=(Invoke-Hdfs 'fsck-before.txt' @('dfs','-stat','%n %b %o %r %y',$fixture)).Text
    if($stat -notmatch 'multi-block-test\.bin 3145728 1048576 2 '){throw 'Unexpected fixture stat.'}
    $blocks=Fsck 'fsck-before.txt'
    if(@(Replica-Nodes 'replica-locations-before.txt' $blocks).Count -lt 2 -or
        $blocks -notmatch 'Under[- ]replicated blocks:\s+0\b'){throw 'Replica placement not verified.'}
    [void](Invoke-Hdfs 'dfsadmin-before.txt' @('dfsadmin','-report'))
    Download-Hash 'download-sha256.txt' 'before-outage'
    Complete-Gate 'storage-integrity'
}
function Outage {
    Need-Gate 'storage-integrity'
    $candidates=@(Replica-Nodes 'replica-locations-before.txt' (Fsck 'fsck-before.txt'))
    if($candidates.Count -lt 2){throw 'Expected replicas on at least two DataNodes.'}
    $selected=$candidates[0]
    [void](Invoke-Hdfs 'dfsadmin-before.txt' @('dfsadmin','-report'))
    Log 'datanode-outage.txt' "Selected $selected from current fixture replica locations."
    [void](Invoke-StorageCompose 'datanode-outage.txt' @('stop',$selected))
    try {
        Wait-Ready 2 'dfsadmin-during-outage.txt'
        $report=Invoke-Hdfs 'dfsadmin-during-outage.txt' @('dfsadmin','-report','-dead')
        if($report.Text -notmatch "(?m)^\s*Hostname: $selected\s*$"){
            throw "The dead-node report did not identify $selected."
        }
        [void](Fsck 'fsck-during-outage.txt')
        Download-Hash 'datanode-outage.txt' 'during-outage'
    } finally {
        [void](Invoke-StorageCompose 'datanode-recovery.txt' @('start',$selected))
        Wait-Ready 3 'datanode-recovery.txt'
        $report=Invoke-Hdfs 'datanode-recovery.txt' @('dfsadmin','-report','-live')
        if($report.Text -notmatch "(?m)^\s*Hostname: $selected\s*$"){
            throw "The live report did not confirm $selected rejoined."
        }
        [void](Fsck 'datanode-recovery.txt')
    }
    Complete-Gate 'storage-outage'
}
function Restart-Storage {
    Need-Gate 'storage-outage'
    $file='restart-persistence.txt'
    $before=@(Snapshot $file)
    Read-Layout $file
    Download-Hash $file 'before-restart'
    [void](Fsck $file)
    [void](Invoke-StorageCompose $file (@('stop')+$daemons))
    [void](Invoke-StorageCompose $file (@('start')+$daemons))
    Wait-Ready 3 $file
    Read-Layout $file
    Download-Hash $file 'after-restart'
    [void](Fsck $file)
    if(@(Compare-Object $before @(Snapshot $file)).Count){throw 'Volume identity changed.'}
    Complete-Gate 'storage-restart'
}
try {
    Set-Content -LiteralPath "$local/$run-$Command.ok" -Value pending
    switch($Command){
        'storage-up' { Storage-Up }
        'storage-wait' { Wait-Ready 3 'dfsadmin-before.txt'; Config-Readback; Complete-Gate 'storage-wait' }
        'storage-report' {
            Service-Logs
            [void](Invoke-Hdfs 'dfsadmin-before.txt' @('dfsadmin','-report'))
            [void](Invoke-Hdfs 'dfsadmin-before.txt' @('dfsadmin','-safemode','get'))
            Config-Readback
            Complete-Gate 'storage-report'
        }
        'storage-layout' { Write-Layout }
        'storage-integrity' { Integrity }
        'storage-outage' { Outage }
        'storage-restart' { Restart-Storage }
        'storage-evidence' {
            foreach($gate in 'storage-up','storage-wait','storage-report','storage-layout','storage-integrity',
                'storage-outage','storage-restart'){Need-Gate $gate}
            foreach($file in 'compose-config.txt','service-status.txt','hdfs-config.txt',
                'dfsadmin-before.txt','fsck-before.txt','directory-layout.txt','permissions.txt',
                'source-sha256.txt','download-sha256.txt','replica-locations-before.txt',
                'datanode-outage.txt','dfsadmin-during-outage.txt','fsck-during-outage.txt',
                'datanode-recovery.txt','restart-persistence.txt','volume-inventory.txt'){
                if(!(Test-Path -LiteralPath "$evidence/$file") -or
                    !(Select-String -LiteralPath "$evidence/$file" -SimpleMatch "run=$run" -Quiet)){
                    throw "Missing current evidence in $file."
                }
            }
            Complete-Gate 'storage-evidence'
        }
        default {throw 'Unknown storage command.'}
    }
} catch {
    Log 'service-status.txt' "BLOCKED: $Command. $($_.Exception.Message)"
    Service-Logs
    [void](Inventory)
    [void](Invoke-Hdfs 'dfsadmin-before.txt' @('dfsadmin','-report') -allow)
    foreach($service in $services){
        [void](Invoke-StorageCompose 'hdfs-config.txt' @('exec','-T',$service,'hdfs','getconf','-confKey','fs.defaultFS') -allow)
        [void](Invoke-StorageCompose 'hdfs-config.txt' @('exec','-T',$service,'hdfs','getconf','-confKey','dfs.replication') -allow)
    }
    try {
        $resolved=Model
        [void](Invoke-DockerLogged 'service-status.txt' @('network','inspect','--format',
            '{{.Driver}} {{range .Containers}}{{println .Name .IPv4Address}}{{end}}',
            $resolved.networks.platform.name) -allow)
    } catch {
        Log 'service-status.txt' "Network inventory unavailable: $($_.Exception.Message)"
    }
    throw
}

