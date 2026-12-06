# Ag Suzgeci kurulumu (Windows 10/11, PowerShell 5.1 ve ustu):
#   irm https://raw.githubusercontent.com/yusuf44777/homebrew-suzgec/main/install.ps1 | iex
#
# Not: iex ile calistigi icin her sey bir betik blogu icinde; 'exit' kullanilmaz (pencereyi kapatirdi)
# ve kullanicinin oturumundaki ayarlar degistirilmez. Mesajlar konsol kod sayfasi sorun cikarmasin diye ASCII.

& {
    $ErrorActionPreference = 'Stop'
    $Arsiv = 'https://github.com/yusuf44777/homebrew-suzgec/archive/refs/heads/main.tar.gz'
    $YerelBin = Join-Path $env:USERPROFILE '.local\bin'

    function Yaz([string]$Metin, [string]$Renk = 'Gray') { Write-Host $Metin -ForegroundColor $Renk }

    # Yerel komut calistirir; ciktisi ekrana gider, cikis kodu doner. stderr'e yazan araclar (uv ilerleme
    # cubugu gibi) 'Stop' yuzunden hata sayilmasin diye bu sure icin 'Continue'.
    function Calistir([string]$Dosya, [string[]]$Argumanlar) {
        $onceki = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            & $Dosya @Argumanlar | Out-Host
            return $LASTEXITCODE
        } finally {
            $ErrorActionPreference = $onceki
        }
    }

    function PathEkle([string]$Klasor) {
        if ((Test-Path $Klasor) -and (($env:Path -split ';') -notcontains $Klasor)) {
            $env:Path = "$Klasor;$env:Path"
        }
    }

    if ([Environment]::OSVersion.Platform -ne 'Win32NT') {
        Yaz 'Bu betik Windows icindir. macOS icin: curl -fsSL https://raw.githubusercontent.com/yusuf44777/homebrew-suzgec/main/install.sh | bash' 'Yellow'
        return
    }

    # Eski Windows 10'da GitHub'a baglanmak icin TLS 1.2
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    } catch { }

    Yaz '-> Ag Suzgeci kuruluyor...' 'Cyan'

    # 1) uv (Python'u ve araci kendisi kurar; yonetici izni gerekmez)
    PathEkle $YerelBin
    PathEkle (Join-Path $env:USERPROFILE '.cargo\bin')
    $uv = Get-Command uv -ErrorAction SilentlyContinue
    if (-not $uv) {
        Yaz '-> uv kuruluyor...' 'Cyan'
        # Ayri bir PowerShell surecinde: kurucunun kendi ayarlari/cikisi bu pencereyi etkilemesin
        $kod = Calistir 'powershell.exe' @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command',
            '[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12; irm https://astral.sh/uv/install.ps1 | iex')
        PathEkle $YerelBin
        PathEkle (Join-Path $env:USERPROFILE '.cargo\bin')
        $uv = Get-Command uv -ErrorAction SilentlyContinue
        if (-not $uv) {
            Yaz "X uv kurulamadi (cikis kodu: $kod). https://docs.astral.sh/uv/ adresindeki adimlarla kurup bu komutu tekrar calistir." 'Red'
            return
        }
    }
    $uvYolu = $uv.Source

    # 2) Ag Suzgeci
    $kod = Calistir $uvYolu @('tool', 'install', '--force', '--refresh', '--python', '3.12', $Arsiv)
    if ($kod -ne 0) {
        Yaz "X Ag Suzgeci kurulamadi (cikis kodu: $kod). Internet baglantini kontrol edip tekrar dene." 'Red'
        return
    }
    # uv'nin arac klasorunu (genelde %USERPROFILE%\.local\bin) kalici PATH'e ekler
    $null = Calistir $uvYolu @('tool', 'update-shell')
    PathEkle $YerelBin

    # 3) Yapay zeka oturumu: Claude Code ya da ChatGPT (Codex CLI)
    $claudeVar = (Get-Command claude -ErrorAction SilentlyContinue) -or (Test-Path (Join-Path $YerelBin 'claude.exe'))
    $codexVar = [bool](Get-Command codex -ErrorAction SilentlyContinue)
    if (-not $claudeVar) {
        Yaz ''
        Yaz '! Claude Code kurulu degil. Kurmak icin PowerShell''de:' 'Yellow'
        Yaz '    irm https://claude.ai/install.ps1 | iex' 'White'
        Yaz '  Sonra yeni bir pencerede calistir ve tarayicida giris yap:' 'Yellow'
        Yaz '    claude' 'White'
        if (-not $codexVar) {
            Yaz '  ChatGPT hesabin varsa Claude yerine Codex CLI de olur:' 'Yellow'
            Yaz '    irm https://chatgpt.com/codex/install.ps1 | iex' 'White'
            Yaz '    codex login' 'White'
        }
    }

    Yaz ''
    Yaz 'OK Hazir. YENI bir terminal penceresi ac (Windows Terminal onerilir) ve calistir:' 'Green'
    Yaz '    suzgec' 'White'
}
