# Ağ Süzgeci

Ağ Süzgeci, bir tanıdığının LinkedIn bağlantıları içinde sana uyan kişileri bulan bir terminal aracı. Senin profilinden ilgi alanlarını çıkarır, tanıdığının ağında arama yapar ve kişileri sana uygunluklarına göre sıralar. Seçtiğin kişiler için tanıdığına gönderebileceğin bir tanıştırma isteği de yazar.

Yapay zekâ olarak bilgisayarında açık olan **Claude Code oturumunu** kullanır; varsayılan model Opus 5.5, efor high. API anahtarı gerekmez.

## Kurulum

Homebrew varsa:

```
brew install yusuf44777/suzgec/suzgec
```

Homebrew yoksa:

```
curl -fsSL https://raw.githubusercontent.com/yusuf44777/homebrew-suzgec/main/install.sh | bash
```

Bir de **Claude Code** gerekli. [claude.com/claude-code](https://claude.com/claude-code) adresinden kur, sonra bir kez `claude auth login` çalıştır.

## Kullanım

```
suzgec            # arayüzü aç
suzgec kontrol    # kurulumu kontrol et
```

İlk açılışta **F2** ile iki şey girilir:
- **Ağ sahibinin adı:** bağlantılarında arama yapacağın kişi. Tanıştırma mesajında bu ad geçer.
- **Bağlantılar sayfasının linki:** LinkedIn'de bu kişinin profilini aç, bağlantı sayısına tıkla ve açılan sayfanın linkini yapıştır.

Sonra arayüz seni beş adımda götürür: **Profil → Temalar → Arama → Sonuçlar → Mesaj**.

| Tuş | Ne yapar |
|---|---|
| **F1** | Yardım: bulunduğun adımın anlatımı, kısayollar, sorun giderme |
| **F2** | Kurulum: ağ sahibinin adı ve bağlantılar linki |
| **F3** | Rapor: kim kimi seçti, çakışmalar |
| **F4** | Ayarlar: model, efor, kişi sayıları |
| **Ctrl+P** | Komutlar, deneme modu dahil |

Önce nasıl çalıştığını görmek istersen **Ctrl+P → Deneme modu**. Uydurma bir profil ve uydurma sayfalarla, LinkedIn'i açmadan bütün akışı gösterir.

## Hesabın neden güvende

LinkedIn otomatik gezinen bot ve eklentileri yasaklıyor; bunları kullanan hesaplar kapatılabiliyor. Ağ Süzgeci LinkedIn'e **hiç dokunmaz**:

- LinkedIn'de gezinen sensin, kendi tarayıcınla.
- Araç yalnızca arama linkini tarayıcında açar.
- Sonuç sayfasını sen kopyalarsın (Cmd+A, Cmd+C). Araç kopyaladığını bilgisayarında okur.
- Bot, Chromium, çerez ya da LinkedIn'e otomatik istek yok.

## Gizlilik

- Pano yalnızca profil ve arama adımlarında izlenir. LinkedIn sayfasına benzemeyen içerik alınmaz.
- Sıralama adımında Claude'a kişilerin isimleri gönderilmez. Claude yalnızca sayfada gerçekten geçen kişileri listeleyebilir.
- Claude araçsız çalışır: dosya okuyamaz, komut çalıştıramaz. Konuşmalar diske kaydedilmez.
- Ayarların, oturumun ve seçimlerin `~/.suzgec` klasöründe durur. Bu klasör başkalarının isimlerini içerir, herkese açık bir yere yükleme.
- Kişilerle iletişim **ağ sahibinin tanıştırmasıyla** kurulur. Listeden bulduğun kişilere doğrudan toplu mesaj atma.

## Güncelleme ve kaldırma

```
brew upgrade suzgec     # güncelle
brew uninstall suzgec   # kaldır (verilerin ~/.suzgec klasöründe kalır)
```

## Geliştirme

```
python3 -m venv .venv && .venv/bin/pip install -e .
.venv/bin/suzgec
```
