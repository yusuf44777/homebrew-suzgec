# Ağ Süzgeci

Ağ Süzgeci, bir tanıdığının LinkedIn bağlantıları içinde sana uyan kişileri bulan bir terminal aracı. Senin profilinden ilgi alanlarını çıkarır, tanıdığının ağında arama yapar ve kişileri sana uygunluklarına göre sıralar. Seçtiğin kişiler için tanıdığına gönderebileceğin bir tanıştırma isteği de yazar.

Yapay zekâ olarak bilgisayarında açık olan **Claude Code** ya da **ChatGPT (Codex CLI)** oturumunu kullanır. API anahtarı gerekmez, aboneliğinle çalışır. Varsayılan: Claude Opus 5.5, efor high.

## Kurulum

### macOS

Homebrew varsa:

```
brew install yusuf44777/suzgec/suzgec
```

Homebrew yoksa:

```
curl -fsSL https://raw.githubusercontent.com/yusuf44777/homebrew-suzgec/main/install.sh | bash
```

### Windows 10/11

PowerShell'i aç ve çalıştır:

```
irm https://raw.githubusercontent.com/yusuf44777/homebrew-suzgec/main/install.ps1 | iex
```

Sonra **yeni** bir terminal penceresinde `suzgec`. Windows Terminal önerilir. Windows'ta kısayollarda **Cmd** yerine **Ctrl** kullanılır (sayfayı kopyalamak için Ctrl+A, Ctrl+C).

### Yapay zekâ oturumu

Bir de yapay zekâ oturumu gerekli. Hangisi varsa o yeter:

| | Kur | Giriş |
|---|---|---|
| **Claude** | macOS: `curl -fsSL https://claude.ai/install.sh \| bash` · Windows: `irm https://claude.ai/install.ps1 \| iex` | `claude auth login` |
| **ChatGPT** | `brew install --cask codex` ya da `npm i -g @openai/codex` | `codex login` (ChatGPT hesabınla) |

Claude yoksa ve ChatGPT oturumu açıksa araç kendiliğinden ChatGPT'ye geçer. Elle değiştirmek için **F4 · Ayarlar → Yapay zekâ**.

## Kullanım

```
suzgec            # arayüzü aç
suzgec kontrol    # kurulumu kontrol et
```

İlk açılışta **F2** ile ağ sahibinin adını gir ve arama linkini yapıştır. Ağ sahibi, bağlantılarında arama yapacağın kişi; tanıştırma mesajında da bu ad geçer.

| Yöntem | Ne zaman | Nasıl çalışır |
|---|---|---|
| **Ağ sahibinin bağlantılarında** (önerilen) | Neredeyse her zaman; profilinde listesi gizli olsa da çoğu zaman çalışır | LinkedIn kişi aramasında **Tüm filtreler → Bağlantıları** (Connections of) kutusuna ağ sahibinin adını yaz, 1./2./3.+ dereceleri seç, açılan sayfanın linkini F2'ye yapıştır. Aramalar yalnızca onun bağlantılarında yapılır; her sonuç onun bağlantısıdır. |
| **Ortak bağlantılarla** (yedek) | Bağlantıları filtresi ağ sahibini bulamazsa | Sen ağ sahibine bağlı olduğun için onun bağlantıları senin 2. derece ağındadır. Arama orada yapılır; araç kartların "ortak bağlantı" satırını okur: ağ sahibi geçiyorsa ✓, geçmediği kesinse ✗, belli değilse ? (Sonuçlar'da **D** ile doğrularsın). Link gerekmez. |

Sonra arayüz seni beş adımda götürür: **Profil → Temalar → Arama → Sonuçlar → Mesaj**.

Profil adımında LinkedIn profilini (PDF ya da pano), **CV'ni** ya da ikisini birden verebilirsin. Herkes LinkedIn'e her şeyi yazmadığı için CV eklemek çoğu zaman temaları iyileştirir. CV PDF, Word (docx; macOS'ta eski doc da), RTF, ODT ya da düz metin olabilir; bilgisayarında metne çevrilir.

| Tuş | Ne yapar |
|---|---|
| **F1** | Yardım: bulunduğun adımın anlatımı, kısayollar, sorun giderme |
| **F2** | Kurulum: ağ sahibinin adı ve arama yöntemi |
| **F3** | Rapor: kim kimi seçti, çakışmalar |
| **F4** | Ayarlar: yapay zekâ (Claude / ChatGPT), model, efor, kişi sayıları |
| **Ctrl+P** | Komutlar, deneme modu dahil |

Önce nasıl çalıştığını görmek istersen **Ctrl+P → Deneme modu**. Uydurma bir profil ve uydurma sayfalarla, LinkedIn'i açmadan bütün akışı gösterir.

## Hesabın neden güvende

LinkedIn otomatik gezinen bot ve eklentileri yasaklıyor; bunları kullanan hesaplar kapatılabiliyor. Ağ Süzgeci LinkedIn'e **hiç dokunmaz**:

- LinkedIn'de gezinen sensin, kendi tarayıcınla.
- Araç yalnızca arama linkini tarayıcında açar.
- Sonuç sayfasını sen kopyalarsın (Cmd+A, Cmd+C; Windows'ta Ctrl+A, Ctrl+C). Araç kopyaladığını bilgisayarında okur.
- Bot, Chromium, çerez ya da LinkedIn'e otomatik istek yok.

## Gizlilik

- Pano yalnızca profil ve arama adımlarında izlenir. LinkedIn sayfasına benzemeyen içerik alınmaz.
- Sıralama adımında yapay zekâya kişilerin isimleri gönderilmez. Yapay zekâ yalnızca sayfada gerçekten geçen kişileri listeleyebilir.
- Yapay zekâ araçsız çalışır: dosya okuyamaz, komut çalıştıramaz. Konuşmalar diske kaydedilmez.
- ChatGPT kullanıyorsan ChatGPT ayarlarında *Veri kontrolleri → Modeli herkes için geliştir* seçeneğini kapatman önerilir.
- Ayarların, oturumun ve seçimlerin `~/.suzgec` (Windows'ta `%USERPROFILE%\.suzgec`) klasöründe durur. Bu klasör başkalarının isimlerini içerir, herkese açık bir yere yükleme.
- Kişilerle iletişim **ağ sahibinin tanıştırmasıyla** kurulur. Listeden bulduğun kişilere doğrudan toplu mesaj atma.

## Güncelleme ve kaldırma

```
brew update && brew upgrade suzgec   # güncelle (önce brew update, yoksa eski sürüm görünür)
brew uninstall suzgec                # kaldır (verilerin ~/.suzgec klasöründe kalır)
```

Windows'ta (ya da uv ile kurduysan): güncellemek için kurulum komutunu tekrar çalıştır, kaldırmak için `uv tool uninstall suzgec`.

## Geliştirme

```
python3 -m venv .venv && .venv/bin/pip install -e .
.venv/bin/suzgec
```
