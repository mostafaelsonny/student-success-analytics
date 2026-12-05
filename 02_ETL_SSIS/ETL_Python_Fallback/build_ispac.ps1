param(
    [string]$ProjectDir = (Join-Path (Split-Path -Parent $PSScriptRoot) "Packages\StudentSuccess_ETL"),
    [string]$OutIspac = (Join-Path (Split-Path -Parent $PSScriptRoot) "Deployment\StudentAnalytics_ETL.ispac")
)

$ErrorActionPreference = "Stop"
[System.Reflection.Assembly]::Load("Microsoft.SqlServer.ManagedDTS, Version=16.0.0.0, Culture=neutral, PublicKeyToken=89845dcd8080cc91") | Out-Null

$outDir = Split-Path -Parent $OutIspac
if (-not (Test-Path $outDir)) {
    New-Item -ItemType Directory -Path $outDir -Force | Out-Null
}
if (Test-Path $OutIspac) {
    Remove-Item $OutIspac -Force
}

$proj = [Microsoft.SqlServer.Dts.Runtime.Project]::CreateProject($OutIspac)
$proj.Name = "StudentSuccess_ETL"
$proj.Description = "OULAD Student Success Analytics SSIS Project (SQL Server 2022)"
$proj.TargetServerVersion = [Microsoft.SqlServer.Dts.Runtime.DTSTargetServerVersion]::SQLServer2022

[xml]$paramsXml = Get-Content (Join-Path $ProjectDir "Project.params") -Raw
foreach ($p in $paramsXml.Parameters.Parameter) {
    $props = @{}
    foreach ($pr in $p.Properties.Property) {
        $props[$pr.Name] = $pr.'#text'
    }
    $tc = [System.TypeCode]([int]$props["DataType"])
    $po = $proj.Parameters.Add($p.Name, $tc)
    $po.Value = [System.Convert]::ChangeType($props["Value"], $tc)
    $po.Description = $props["Description"]
}

Get-ChildItem $ProjectDir -Filter "*.conmgr" | Sort-Object Name | ForEach-Object {
    [xml]$cmXml = Get-Content $_.FullName -Raw
    $creationName = $cmXml.DocumentElement.GetAttribute("CreationName", "www.microsoft.com/SqlServer/Dts")
    $ci = $proj.ConnectionManagerItems.Add($creationName, $_.Name)
    $ci.ConnectionManager.LoadFromXML($cmXml.OuterXml, $null)
}

Get-ChildItem $ProjectDir -Filter "*.dtsx" | Sort-Object Name | ForEach-Object {
    $pkg = New-Object Microsoft.SqlServer.Dts.Runtime.Package
    $pkg.LoadFromXML((Get-Content $_.FullName -Raw), $null)
    $proj.PackageItems.Add($pkg, $_.Name) | Out-Null
}

$proj.Save()
$proj.Dispose()

$sizeKB = [Math]::Round((Get-Item $OutIspac).Length / 1KB, 2)
Write-Output "Built ISPAC -> $OutIspac ($sizeKB KB)"
