<#
Copy the prototype code to MIT Engaging (ORCD) and submit the experiment workers.

    .\cluster\ship_to_orcd.ps1 -User KERB                  # learn + attacks on pg_2.155, 6-hour jobs, 64 workers, 8 rounds
    .\cluster\ship_to_orcd.ps1 -User KERB -Check           # copy, then preflight only (partition, environment, sbatch --test-only)
    .\cluster\ship_to_orcd.ps1 -User KERB -Partition mit_preemptable -Time 12:00:00 -Workers 200
    .\cluster\ship_to_orcd.ps1 -User KERB -DryRun          # show what it would do, contact nothing

If scripts are blocked on this machine:
    powershell -ExecutionPolicy Bypass -File .\cluster\ship_to_orcd.ps1 -User KERB

Each experiment gets -Rounds chained arrays of -Workers jobs, each job -Time long.  A round starts when
the one before ends; workers skip stored games, so a round with nothing left ends at once.  Before
anything is submitted, the remote side checks that the partition exists (the time is lowered to its
limit if needed), that ~/wargame-env works (created the first time), that the code runs, and that
Slurm accepts each job (sbatch --test-only).  Any failure is printed as an ERROR line.

Run from the repo's prototype\ folder or anywhere (paths are taken from this file's location).
Log in once at https://orcd-ood.mit.edu first: it covers Duo for SSH for about a day.  The copy and
the submit are one scp and one ssh, so expect at most two Duo prompts.

What is copied: the Python files of prototype\ and the cluster\ folder (no results).  They are
unpacked into -RemoteDir (default ~/wargame/prototype, the folder of the original git clone), so
results already on Engaging (results_w2/...) are kept, and workers skip games already stored.
#>
param(
    [Parameter(Mandatory = $true)][string]$User,
    [string]$Partition = 'pg_2.155',
    [int]$Workers = 64,
    [int]$Rounds = 8,
    [ValidateSet('learn', 'attacks', 'suite')][string[]]$Experiments = @('learn', 'attacks'),
    [string]$Time = '06:00:00',
    [string]$Account = '',
    [string]$HostName = 'orcd-login.mit.edu',
    [string]$RemoteDir = '~/wargame/prototype',
    [switch]$Check,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$proto = Split-Path -Parent $PSScriptRoot
$pkg = Join-Path $env:TEMP 'wargame_pkg.tgz'
$target = "$User@$HostName"

# 1. package the code (Python files and cluster\, nothing from results)
Push-Location $proto
try {
    $files = @(Get-ChildItem -File -Filter *.py | ForEach-Object Name) + @('README.md', 'cluster')
    if (Test-Path $pkg) { Remove-Item $pkg -Confirm:$false }
    & tar.exe -czf $pkg $files
    if ($LASTEXITCODE -ne 0) { throw "tar failed" }
} finally { Pop-Location }
Write-Host ("Packaged {0} ({1:N0} KB): {2}" -f $pkg, ((Get-Item $pkg).Length / 1KB), ($files -join ', '))

# 2. the remote commands: unpack, fix Windows line endings in the shell scripts, submit
$submit = @('-p', $Partition, '-n', $Workers, '-r', $Rounds, '-t', $Time)
if ($Account) { $submit += @('-A', $Account) }
if ($Check) { $submit += '--check' }
if ($DryRun) { $submit += '--dry-run' }
$submit += $Experiments
$remote = "set -e; mkdir -p $RemoteDir; tar xzf ~/wargame_pkg.tgz -C $RemoteDir; cd $RemoteDir; " +
          "sed -i 's/\r`$//' cluster/*.sh cluster/*.sbatch; bash cluster/submit.sh $($submit -join ' ')"

if ($DryRun) {
    Write-Host "Dry run. Would run:"
    Write-Host "  scp $pkg ${target}:wargame_pkg.tgz"
    Write-Host "  ssh $target `"$remote`""
    return
}
& scp $pkg "${target}:wargame_pkg.tgz"
if ($LASTEXITCODE -ne 0) { throw "scp failed (log in at https://orcd-ood.mit.edu first?)" }
& ssh $target $remote
if ($LASTEXITCODE -ne 0) { throw "remote step failed: see the ERROR line in the output above" }
if ($Check) { Write-Host "Check passed. Run again without -Check to submit."; return }
Write-Host ""
Write-Host "Submitted. Progress:  ssh $target `"cd $RemoteDir && RESULTS=results_w2 ~/wargame-env/bin/python learn_experiments.py plan`""
Write-Host "Results back:        ssh $target `"cd $RemoteDir && tar czf ~/w2new.tgz results_w2/learning/*.csv results_w2/attacks/*.csv`"  then  scp ${target}:w2new.tgz ."
