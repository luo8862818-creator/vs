$username = $env:USERNAME
$configPath = "C:\Users\$username\repo\att\vs\framework2\products\network\config.yml"
$configContent = Get-Content -Path $configPath -Raw
$config = ConvertFrom-Yaml -Yaml $configContent
$ipAddress = $config.ENGINE.IP

pushd "C:\Users\$username\Downloads\simulate"
    SimulateBS.exe 4851ab050016 48510000386D SimulateXYZ.txt 1000000 $ipAddress
popd
