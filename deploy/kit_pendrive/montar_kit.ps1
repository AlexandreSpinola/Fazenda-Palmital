<#
.SYNOPSIS
    Monta o kit portatil (pen drive) que roda o vacas-cocho em qualquer
    Windows 64 bits, sem instalar nada, sem internet e sem placa de video.

.DESCRIPTION
    1. Baixa o Python "embeddable" oficial (mesma versao do venv) e confere a assinatura.
    2. Instala no kit o PyTorch CPU + o pacote vacas_cocho e as dependencias.
    3. Copia as DLLs do Visual C++ e baixa o vc_redist (reserva).
    4. Copia configs, modelos, atalhos .bat e gera o LEIA-ME/roteiro em HTML.
    5. Pre-compila o Python (cache .pyc): sem isso, a 1a execucao a partir de
       um pen drive lento leva >10 min.

    Monte numa pasta do disco local e depois copie para o pen drive
    (robocopy). Montar direto no pen drive e muito mais lento.

.EXAMPLE
    .\deploy\kit_pendrive\montar_kit.ps1 -Destino C:\temp\KIT_FAZENDA -Video "C:\videos\...Ch.1...2026-10-01-05-00-23.mp4" -ModeloColega ..\Colega\best.pt
    robocopy C:\temp\KIT_FAZENDA D:\KIT_FAZENDA /E /MT:8
#>
param(
    [Parameter(Mandatory = $true)] [string]$Destino,
    [string]$Video,                 # video curto (.mp4/.dav) para o teste 1_TESTAR_KIT
    [string]$ModeloColega,          # .pt do modelo da colega (opcional)
    [string]$Python                 # python do venv (padrao: ..\venv ao lado do repositorio)
)
# "Continue": o pip e o Python escrevem avisos no stderr, que o PowerShell 5.1
# trataria como erro fatal. Cada passo confere o resultado e para com throw.
$ErrorActionPreference = "Continue"
$PSDefaultParameterValues["*:ErrorAction"] = "Stop"   # cmdlets (Copy-Item etc.) param no erro
$repo = (Resolve-Path "$PSScriptRoot\..\..").Path
if (-not $Python) { $Python = (Resolve-Path "$repo\..\venv\Scripts\python.exe").Path }
if (Test-Path $Destino) { throw "A pasta de destino ja existe: $Destino" }

$versao = (& $Python -c "import platform; print(platform.python_version())").Trim()
$mm = (& $Python -c "import sys; print(f'{sys.version_info[0]}{sys.version_info[1]}')").Trim()
$torch = (& $Python -c "import torch; print(torch.__version__.split('+')[0])").Trim()
$tv = (& $Python -c "import torchvision; print(torchvision.__version__.split('+')[0])").Trim()
Write-Host "Python $versao | torch $torch | torchvision $tv"

# 1. Python embeddable
$tmp = Join-Path $env:TEMP "kit_vacas_cocho_$(Get-Random)"
New-Item -ItemType Directory -Force $tmp, "$Destino\python", "$Destino\extras", "$Destino\videos" | Out-Null
Invoke-WebRequest "https://www.python.org/ftp/python/$versao/python-$versao-embed-amd64.zip" -OutFile "$tmp\py.zip" -UseBasicParsing
Expand-Archive "$tmp\py.zip" "$Destino\python"
$sig = Get-AuthenticodeSignature "$Destino\python\python.exe"
if ($sig.Status -ne "Valid" -or $sig.SignerCertificate.Subject -notlike "*Python Software Foundation*") { throw "Assinatura invalida do python.exe" }
[IO.File]::WriteAllLines("$Destino\python\python$mm._pth", @("python$mm.zip", ".", "Lib\site-packages", "import site"))

# 2. Pacotes (no PyPI, o torch para Windows e a versao CPU)
Write-Host "Instalando pacotes (~1,2 GB)..."
& $Python -m pip install -q --target "$Destino\python\Lib\site-packages" "torch==$torch" "torchvision==$tv" "$repo"
if ($LASTEXITCODE -ne 0) { throw "pip falhou" }

# 3. Visual C++ (o torch precisa; o PC de destino pode nao ter)
foreach ($d in "msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll", "msvcp140_atomic_wait.dll",
               "msvcp140_codecvt_ids.dll", "concrt140.dll", "vcomp140.dll") {
    Copy-Item "C:\Windows\System32\$d" "$Destino\python\"
}
Invoke-WebRequest "https://aka.ms/vs/17/release/vc_redist.x64.exe" -OutFile "$Destino\extras\vc_redist.x64.exe" -UseBasicParsing
if ((Get-AuthenticodeSignature "$Destino\extras\vc_redist.x64.exe").Status -ne "Valid") { throw "Assinatura invalida do vc_redist" }

# 4. App: configs, modelos, pastas de dados; atalhos e documentos
New-Item -ItemType Directory -Force "$Destino\app\modelos", "$Destino\app\dados\resultados" | Out-Null
Copy-Item "$repo\configs" "$Destino\app\configs" -Recurse
Copy-Item "$repo\modelos\yoloe-vaca.pt" "$Destino\app\modelos\"
if ($ModeloColega) { Copy-Item $ModeloColega "$Destino\app\modelos\colega.pt" }
if ($Video) { Copy-Item $Video "$Destino\videos\" }
Copy-Item "$PSScriptRoot\*.bat" "$Destino\"
& $Python "$PSScriptRoot\md_para_html.py" "$Destino\LEIA-ME.html" "$PSScriptRoot\LEIA-ME.md" "Kit da fazenda"
& $Python "$PSScriptRoot\md_para_html.py" "$Destino\VISITA_FAZENDA.html" "$repo\docs\visita_fazenda.md" "Roteiro da visita"

# 5. Cache .pyc (1a execucao rapida) e teste de importacao com o Python do kit
Write-Host "Pre-compilando..."
# unchecked-hash: o cache nao depende do horario dos arquivos. O FAT32 grava
# horarios com resolucao de 2 s; com o modo padrao (por horario), copiar o
# kit para o pen drive invalidava todo o cache e a 1a execucao levava >10 min.
& "$Destino\python\python.exe" -m compileall -q -j 0 --invalidation-mode unchecked-hash "$Destino\python\Lib\site-packages" | Out-Null
$env:VACAS_COCHO_RAIZ = "$Destino\app"
& "$Destino\python\python.exe" -c "import torch, ultralytics, vacas_cocho.cli.contar_visitas; print('kit ok: torch', torch.__version__)"
if ($LASTEXITCODE -ne 0) { throw "O kit nao importou corretamente" }
Remove-Item $tmp -Recurse -Force
Write-Host "Kit pronto em $Destino. Copie para o pen drive com: robocopy `"$Destino`" <pen drive>\KIT_FAZENDA /E /MT:8"
