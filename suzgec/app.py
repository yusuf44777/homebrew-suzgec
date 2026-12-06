"""Ağ Süzgeci: terminal arayüzü (Textual).

    suzgec            arayüzü aç
    suzgec kontrol    kurulumu kontrol et
    suzgec --surum    sürümü yaz
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
import webbrowser

from rich.text import Text
from textual import on, work
from textual.css.query import NoMatches
from textual.app import App, ComposeResult, SystemCommand
from textual.binding import Binding
from textual.containers import Grid, Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (
    Button, ContentSwitcher, DataTable, Footer, Header, Input, Label, Markdown,
    OptionList, ProgressBar, RichLog, Select, Static, TabbedContent, TabPane, TextArea,
)
from textual.widgets.option_list import Option

from . import __version__
from . import motor as m

MAC = sys.platform == "darwin"
WINDOWS = sys.platform == "win32"

# macOS dışında kısayollar ve adlar: Cmd → Ctrl, Finder → Dosya Gezgini …
_MAC_DISI = [
    ("Cmd+", "Ctrl+"),
    ("PDF'in Mac'in kendi PDF okuyucusuyla bilgisayarında metne çevrilir", "PDF'in bilgisayarında, yerelde metne çevrilir"),
    ("Mac'te F tuşları için **fn** tuşuna basman gerekebilir.",
     "Dizüstü bilgisayarlarda F tuşları için **Fn** tuşuna basman gerekebilir."),
    ("(`brew install --cask codex` ya da `npm i -g @openai/codex`)", "(`npm i -g @openai/codex`)"),
]
_WINDOWS_ADLAR = [
    ("Finder'da", "Dosya Gezgini'nde"),
    ("Finder", "Dosya Gezgini"),
    ("~/.suzgec/ayar.json", "%USERPROFILE%\\.suzgec\\ayar.json"),
]
_LINUX_ADLAR = [("Finder'da", "dosya yöneticisinde"), ("Finder", "dosya yöneticisi")]


def tus(s: str, mac: bool | None = None, windows: bool | None = None) -> str:
    """Kullanıcıya gösterilen metni işletim sistemine uyarlar; macOS'ta metni olduğu gibi bırakır."""
    mac = MAC if mac is None else mac
    windows = WINDOWS if windows is None else windows
    if mac:
        return s
    for eski, yeni in _MAC_DISI + (_WINDOWS_ADLAR if windows else _LINUX_ADLAR):
        s = s.replace(eski, yeni)
    return s


ADIMLAR = [("profil", "Profil"), ("temalar", "Temalar"), ("arama", "Arama"), ("sonuclar", "Sonuçlar"), ("mesaj", "Mesaj")]
DONME = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"


# ====================================================================== yardım metinleri

YARDIM_ADIM = {
    "profil": """## 1 · Profil

Bu adımda yapay zekâya kim olduğunu ve ne aradığını anlatıyorsun.

1. **Adın soyadın.** Tanıştırma mesajının altına yazılır ve seçim kaydında görünür.
2. **Ne arıyorsun?** Yapay zekâ arama temalarını ve sıralamayı buna göre yapar. Listede yoksa *Başka bir şey…* seç ve kendi cümleni yaz.
3. **Profilin.** İki yol var:
   - **PDF (önerilen):** LinkedIn'de kendi profilinde **Daha fazla → PDF olarak kaydet**. İnen dosyayı bu penceredeki *Profil PDF'i* kutusuna sürükle. Profilin eksiksiz gelir.
   - **Pano:** *Panodan al* düğmesine bas, sonra tarayıcıda kendi profil sayfanda **Cmd+A** ve **Cmd+C** yap.
4. **CV (isteğe bağlı ama önerilir).** Herkes LinkedIn'e her şeyi yazmaz. CV'ni (PDF, Word, RTF, ODT ya da metin) *CV* kutusuna sürükle. Yapay zekâ profil ile CV'yi birlikte okur; ikisi çelişirse daha ayrıntılı ve güncel olanı esas alır. Yalnızca CV verip LinkedIn profilini boş da bırakabilirsin. Dosya bilgisayarında metne çevrilir; metin yalnızca seçtiğin yapay zekâ oturumuna (Claude ya da ChatGPT) gider.
5. **Not (isteğe bağlı).** Profilinde olmayan ama yapay zekânın bilmesini istediğin şeyler. Örnek: "Yaz stajı arıyorum, online olabilir."
6. **Profilimi incele.** Yapay zekâ özetini, ilgi alanlarını ve arama temalarını çıkarır. Genelde 20–60 saniye sürer.
""",
    "temalar": """## 2 · Temalar

Her tema, ağ sahibinin bağlantıları içinde **ayrı bir LinkedIn araması**. Sorgular LinkedIn'in Boolean yazımıyla hazırlanır:
`"dental" OR "dentistry" OR "diş hekimi"`

| Tuş | Ne yapar |
|---|---|
| **Boşluk** | Temayı aç/kapat (kapalı temalar aranmaz) |
| **Enter** ya da **E** | Temayı düzenle |
| **A** | Yeni tema ekle: kendi cümlenle yaz, **✨ Sorguya çevir** ile yapay zekâ LinkedIn sorgusuna çevirsin; ya da sorguyu kendin yaz |
| **Del** | Temayı sil |

İpuçları:
- **↻ Yeniden öner:** notunu ya da amacını değiştirdiysen temaları baştan önerir (elle eklenenler silinir).
- Sorgular yalnızca **OR** ile kurulur. **AND** ve parantez LinkedIn'in ücretsiz aramasında sonuç vermiyor, kullanma.
- 3–4 tema yeterli. Fazlası seni yorar, LinkedIn'in arama sınırına da yaklaştırır.
- Bir arama 0 sonuç verirse terim sayısını azalt. Çok sonuç verirse daha özel terimler kullan.
- Tırnak içindeki ifade birebir aranır. **OR** büyük harfle yazılmalı.
""",
    "arama": """## 3 · Arama

Bu adımda LinkedIn'de **sen** geziyorsun. Araç yalnızca linki açıyor ve kopyaladığını okuyor.

1. Tablodan bir arama seç, **Enter**'a bas. Arama tarayıcında açılır. *Ağ sahibinin bağlantılarında* yönteminde (önerilen) yalnızca onun bağlantıları, *ortak bağlantılarla* yönteminde senin 2. derece ağın gösterilir.
2. Sonuç sayfasında **Cmd+A**, ardından **Cmd+C** yap. Araç sayfayı kendisi alır ve günlükte "✓ sayfa alındı" yazar.
3. Sayfanın altındaki **Sonraki** düğmesiyle ikinci sayfaya geç, yine **Cmd+A**, **Cmd+C** yap.
4. 2–3 sayfa yeterli. Sonra **N** ile sıradaki aramaya geç.
5. Yeterince sayfa topladığında **Kişileri bul ve sırala**. Her temayı aramak zorunda değilsin: tek bir temadan tek sayfa bile yeter, beğenmediğin temaları atla.
   Basınca altta turuncu bir ilerleme kutusu çıkar: önce sayfalar parça parça okunur (aynı anda 3 parça), sonra kişiler sıralanır. 10 sayfa Opus high ile birkaç dakika sürebilir.

Notlar:
- Aynı sayfayı iki kez kopyalarsan bir kez sayılır.
- LinkedIn sayfasına benzemeyen bir şey kopyalarsan alınmaz. Pano yalnızca bu adımdayken izlenir.
- Pano çalışmazsa sayfayı tarayıcıda **Cmd+S** ile kaydet, **F** ile *Dosyadan sayfa ekle*.
""",
    "sonuclar": """## 4 · Sonuçlar

Yapay zekâ, kopyaladığın sayfalardaki kişileri senin profiline göre sıraladı.

| Tuş | Ne yapar |
|---|---|
| **↑ ↓** | Kişiler arasında gez, sağda ayrıntı görünür |
| **Boşluk** ya da **Enter** | Kişiyi seç ya da seçimi kaldır |
| **O** | Kişinin profilini tarayıcıda aç (sen bakıyorsun, otomasyon yok) |
| **D** | Ağ sahibinin bağlantısı mı doğrula (? olanlar için) |

- **Puan**, yapay zekânın bu kişinin sana uygunluğu için tahminidir. Yalnızca başlığa dayanır, mutlaka profile kendin de bak.
- **Ağ** sütunu, kişinin ağ sahibinin bağlantısı olup olmadığını gösterir. Tanıştırma ancak onun bağlantılarına istenebilir:
  - **✓** bağlantısı: kartta ortak bağlantı olarak adı geçiyor ya da doğruladın.
  - **✗** bağlantısı değil: kart bütün ortak bağlantıları sayıyor ve ağ sahibi aralarında yok, ya da doğrulama öyle çıktı. Bunlar sıralamaya hiç girmez, seçilemez.
  - **?** belli değil: kart "A, B ve 5 diğer" diyor, ağ sahibi o 5 kişinin içinde olabilir. **D** ile doğrula.
- **D · Doğrula:** kişinin ortak bağlantılar sayfası, arama kutusunda ağ sahibinin adıyla tarayıcında açılır. Sayfa yüklenince **Cmd+A, Cmd+C** yap; araç ağ sahibi listede mi diye bakar ve ✓ ya da ✗ koyar. İmleç belli olan birindeyse D sıradaki "?"e geçer. Her doğrulama tek sayfa, LinkedIn'e otomatik istek yok.
- **Tip** sütunu kişinin başlığına göre tahmini seviyesidir: Lider (YK başkanı, CEO, genel müdür, ülke direktörü), Yönetici (C-level, direktör), Girişimci (kurucu), Global (yurt dışındaki Türk profesyonel). Yalnızca bir öneri, aramayı ve sıralamayı etkilemez. Üstteki **Kişi tipi** listesinden tek bir tipi süzebilirsin.
- **Diğer** sütunu bu kişiyi kaç kullanıcının daha seçtiğini gösterir. ⚠ varsa ağ sahibine tek bir ortak tanıştırma önermek daha iyi olur.
- En fazla 5 kişi seçebilirsin (Ayarlar'dan değişir). Ağ sahibinin zamanı sınırlı.
""",
    "mesaj": """## 5 · Mesaj

Ağ sahibine gidecek tanıştırma isteği hazır. **Metni istediğin gibi düzenleyebilirsin.**

- **Panoya kopyala:** WhatsApp ya da LinkedIn mesajına yapıştırmak için.
- **Kaydet:** Mesajı ve her kişi için ilk görüşme sorusunu `secimler/<adın>.md` dosyasına yazar. Seçimlerini ortak kayda ekler; böylece başka kullanıcılar aynı kişiyi seçtiğinde uyarı görür.
- **Yeni arama:** Oturumu temizler ve baştan başlar.

Mesajı göndermeden önce bir kez oku: yapay zekânın yazdığı "neden" cümleleri senin ağzından. Sana uymayan bir şey varsa düzelt.
""",
}

YARDIM_GENEL = {
    "Başlarken": """## Başlarken

**Ağ Süzgeci** senin LinkedIn profilinden ilgi alanlarını çıkarır, ağ sahibinin bağlantıları içinde sana uyan kişileri bulur ve seçtiklerin için ağ sahibine gönderebileceğin bir tanıştırma isteği yazar.

### İlk kurulum (bir kez)
1. **Yapay zekâ oturumu:** iki seçenek var, biri yeter.
   - **Claude:** Claude Code kurulu olsun, ayrı bir terminalde `claude auth login`.
   - **ChatGPT:** Codex CLI kurulu olsun (`brew install --cask codex` ya da `npm i -g @openai/codex`), ayrı bir terminalde `codex login` ve ChatGPT hesabınla giriş yap. Sonra **F4 · Ayarlar**'da *Yapay zekâ* olarak ChatGPT'yi seç.
2. **F2 · Kurulum:** ağ sahibinin adını yaz ve arama linkini yapıştır. Link: LinkedIn kişi aramasında **Tüm filtreler → Bağlantıları** (Connections of) kutusuna ağ sahibinin adını yaz, 1./2./3.+ dereceleri seç, açılan sayfanın linkini kopyala. Profilinde listesi gizli olsa da genelde çalışır. Çalışmazsa *Ortak bağlantılarla* yöntemi link istemez. Oluşan `ayar.json` dosyasını ekip arkadaşlarına verirsen onlar bu adımı atlar.

### Akış
**Profil → Temalar → Arama → Sonuçlar → Mesaj.** Soldaki adım listesinden ya da **Ctrl+→ / Ctrl+←** ile gezebilirsin. Henüz açılmamış adımlar soluk görünür.

### Denemek istersen
**Ctrl+P → "Deneme modu"** uydurma bir profil ve uydurma arama sayfalarıyla her şeyi LinkedIn'i açmadan gösterir. Deneme modunda ortak kayda bir şey yazılmaz.

### Kaldığın yerden
Oturum her adımda kaydedilir. Uygulamayı kapatıp açtığında devam etmek isteyip istemediğin sorulur.
""",
    "Nasıl çalışır": """## Nasıl çalışır

1. **Profil:** PDF'in Mac'in kendi PDF okuyucusuyla bilgisayarında metne çevrilir (CV de öyle). Yapay zekâ bundan özet, ilgi alanları ve arama temaları çıkarır.
2. **Arama:** Her tema için hazır bir LinkedIn arama linki üretilir: senin 2. derece ağın (ya da ağ sahibinin bağlantı listesi) + anahtar kelimeler. Link **senin tarayıcında** açılır.
   Bağlantı listesi gizli olsa bile **ortak bağlantılar her zaman görünür**. Sen ağ sahibine bağlı olduğun için onun bağlantıları senin 2. derecendedir; araç her kartın "ortak bağlantı" satırını okur: ağ sahibi geçiyorsa ✓, kart bütün ortakları sayıp onu saymıyorsa ✗, "ve N diğer" diyorsa ?. "?" olanları Sonuçlar'da **D** ile tek sayfayla doğrularsın.
3. **Toplama:** Sen sayfayı kopyalarsın. Araç panodaki HTML'den metni ve profil linklerini çıkarır.
4. **Ayıklama:** Yapay zekâ sayfalardaki kişileri listeler. Her kişi doğrulanır: ismi sayfada gerçekten geçmeli, linki sayfada gerçekten bulunmalı. Uydurma kişi giremez.
5. **Sıralama:** Ağ sahibinin bağlantısı olmadığı kesin olanlar (✗) elenir. Yapay zekâ kalanları senin profiline göre puanlar, ✓ olanları öne alır. Bu adımda **isimler gönderilmez**, yalnızca başlık ve konum gider.
6. **Mesaj:** Seçtiklerin için tanıştırma isteği ve görüşme soruları hazırlanır.

### Yapay zekâ: Claude ya da ChatGPT
Bu bilgisayarda oturum açık olan yapay zekâ kullanılır. API anahtarı gerekmez, aboneliğinle çalışır. Ortamda bir API anahtarı tanımlı olsa bile bilerek kullanılmaz. **F4 · Ayarlar**'dan seçilir.

- **Claude** (varsayılan): Claude Code (`claude -p`), claude.ai aboneliği. Varsayılan model **Opus 5.5**, efor **high**.
- **ChatGPT**: Codex CLI (`codex exec`), ChatGPT hesabı. Model boş bırakılırsa hesabının varsayılanı kullanılır, efor **high**.

İkisi de araçsız çalışır: dosya okuyamaz, komut çalıştıramaz, internete çıkamaz. Yalnızca verilen metni okuyup JSON döndürür. Konuşmalar diske kaydedilmez.

ChatGPT kullanıyorsan: ChatGPT ayarlarında *Veri kontrolleri → Modeli herkes için geliştir* açıksa konuşmalar eğitimde kullanılabilir. Profilini ve başkalarının sayfalarını gönderdiğin için kapatman iyi olur.
""",
    "Kısayollar": """## Kısayollar

| Tuş | Ne yapar |
|---|---|
| **F1** ya da **?** | Yardım (bu pencere) |
| **F2** | Kurulum: ağ sahibinin adı ve arama yöntemi |
| **F3** | Rapor: kim kimi seçti, çakışmalar |
| **F4** | Ayarlar: yapay zekâ (Claude / ChatGPT), model, efor, kişi sayıları |
| **Ctrl+P** | Komut paleti: her şeye yazarak ulaş |
| **Ctrl+→ / Ctrl+←** | Sonraki / önceki adım |
| **Tab / Shift+Tab** | Alanlar arasında gezin |
| **Esc** | Açık pencereyi kapat |
| **Ctrl+Q** | Çıkış (oturum kaydedilir) |

### Tablolarda
| Yer | Tuş | Ne yapar |
|---|---|---|
| Temalar | Boşluk / Enter / A / Del | Aç-kapat / düzenle / ekle / sil |
| Arama | Enter / N / F | Tarayıcıda aç / sonraki arama / dosyadan ekle |
| Sonuçlar | Boşluk / O / D | Seç / profili aç / ağ sahibinin bağlantısı mı doğrula |

Mac'te F tuşları için **fn** tuşuna basman gerekebilir. Fare de çalışır.
""",
    "Güvenlik": """## Hesap güvenliği ve gizlilik

### LinkedIn hesabın neden güvende
LinkedIn, sayfaları otomatik gezen bot ve eklentileri yasaklıyor; bunları kullanan hesaplar kısıtlanabiliyor ya da kapatılabiliyor. Bu araç LinkedIn'e **hiç dokunmuyor**:
- LinkedIn'de gezinen sensin, kendi tarayıcınla.
- Araç yalnızca link açar (tıklamakla aynı şey) ve senin kopyaladığını bilgisayarında okur.
- Bot, Chromium, çerez ya da LinkedIn'e otomatik istek yok.

### Gizlilik
- Pano yalnızca *Panodan al* ve *Arama* adımlarında izlenir. LinkedIn sayfasına benzemeyen içerik alınmaz.
- Sıralama adımında yapay zekâya kişilerin isimleri gönderilmez.
- Kişilerle iletişim **ağ sahibinin tanıştırmasıyla** kurulur. Listeden bulduğun kişilere doğrudan toplu mesaj atma.
- `secimler/` klasöründe başkalarının isimleri var. Klasörü herkese açık bir yere yükleme.

### Arama sınırı
LinkedIn ücretsiz hesaplarda çok fazla arama yapılınca aramayı ay sonuna kadar kısıtlayabiliyor. Bu hesap kapatma değil. Kişi başı 4 arama × 2–3 sayfa bunun çok altında kalır.
""",
    "Sorun giderme": """## Sorun giderme

**"Claude oturumu açık değil"**
Ayrı bir terminalde `claude auth login` çalıştır, sonra **Ctrl+P → Yapay zekâ bağlantısını test et**.

**"ChatGPT oturumu açık değil"**
Ayrı bir terminalde `codex login` çalıştır ve ChatGPT hesabınla giriş yap. `codex login status` "Logged in using ChatGPT" demeli.

**Claude da ChatGPT de yok**
Birini kurman gerek. Codex'in hangi ChatGPT planlarında açık olduğu zamanla değişebiliyor; `codex login` girişi kabul etmezse Claude'u kullan.

**Kopyaladım ama alınmadı**
- Sayfa tam yüklenmeden kopyalamış olabilirsin. Sayfanın altına kaydır, tekrar **Cmd+A**, **Cmd+C** yap.
- Aynı sayfayı ikinci kez kopyalarsan bir kez sayılır, bu normal.
- Arama adımında mısın? Pano yalnızca o adımda izlenir.

**Pano hiç çalışmıyor**
Sayfayı tarayıcıda **Cmd+S** ile kaydet (*Web Sayfası, Tümü*), sonra Arama adımında **F** ile *Dosyadan sayfa ekle*.

**Arama 0 sonuç veriyor**
Temayı düzenle ve terim sayısını azalt. `OR` büyük harfle yazılmalı.

**Ağ sahibinin bağlantı listesi açılmıyor**
Ağ sahibi bağlantılarını gizlemiş. Sorun değil: **F2 · Kurulum**'da *Ortak bağlantılarla* yöntemini seç. Ortak bağlantılar her zaman görünür; araç ağ sahibiyle ortak olan kişileri ✓ ile işaretler.

**Ortak sütununda ✓ az çıkıyor**
LinkedIn kartta en fazla bir iki ortak bağlantı adı gösterir. Ağ sahibi "ve 5 diğer" içinde kalmış olabilir. Önemli bir kişide **O** ile profilini aç ve ortak bağlantılar satırına tıklayıp bak.

**Çok yavaş**
**F4 · Ayarlar**'dan eforu *medium* ya da modeli *Sonnet 5.5* yap.

**"Arama sınırına ulaştınız"**
LinkedIn'in ücretsiz hesaplardaki aylık arama sınırı. Hesabın kapanmaz, ay başında açılır.

**Sonuçlar garip**
Kopyaladığın sayfayı **Cmd+S** ile kaydedip ekiple paylaş, ayıklama düzeltilebilir. Kişisel veri içerdiği için herkese açık bir yere koyma.
""",
}

YARDIM_ADIM = {k: tus(v) for k, v in YARDIM_ADIM.items()}
YARDIM_GENEL = {k: tus(v) for k, v in YARDIM_GENEL.items()}


# ====================================================================== tablolar

class TemaTablosu(DataTable):
    BINDINGS = [
        Binding("space", "app.tema_degistir", "Aç/kapat"),
        Binding("e", "app.tema_duzenle", "Düzenle"),
        Binding("a", "app.tema_ekle", "Ekle"),
        Binding("delete,backspace", "app.tema_sil", "Sil"),
    ]


class AramaTablosu(DataTable):
    BINDINGS = [
        Binding("n", "app.sonraki_arama", "Sonraki arama"),
        Binding("f", "app.dosya_ekle", "Dosyadan ekle"),
    ]


class SonucTablosu(DataTable):
    BINDINGS = [
        Binding("space", "app.secim_degistir", "Seç"),
        Binding("o", "app.profil_ac", "Profili aç"),
        Binding("d", "app.dogrula", "Ağda mı? doğrula"),
    ]


# ====================================================================== pencereler

class YardimEkrani(ModalScreen):
    BINDINGS = [Binding("escape,f1,q", "dismiss", "Kapat")]

    def __init__(self, adim: str):
        super().__init__()
        self.adim = adim

    def compose(self) -> ComposeResult:
        with Vertical(classes="pencere", id="yardim-pencere"):
            yield Static("Yardım  [dim]Esc ile kapat · ←/→ ile sekme değiştir[/]", classes="pencere-baslik")
            with TabbedContent(initial="sekme-adim"):
                with TabPane("Bu adım", id="sekme-adim"):
                    with VerticalScroll():
                        yield Markdown(YARDIM_ADIM.get(self.adim, ""))
                for i, (ad, metin) in enumerate(YARDIM_GENEL.items()):
                    with TabPane(ad, id=f"sekme-{i}"):
                        with VerticalScroll():
                            yield Markdown(metin)


class OnayEkrani(ModalScreen[bool]):
    BINDINGS = [Binding("escape", "hayir", "Hayır")]

    def __init__(self, soru: str, evet: str = "Evet", hayir: str = "Hayır"):
        super().__init__()
        self.soru, self.evet, self.hayir = soru, evet, hayir

    def compose(self) -> ComposeResult:
        with Vertical(classes="pencere kucuk"):
            yield Static(self.soru, classes="soru")
            with Horizontal(classes="butonlar"):
                yield Button(self.evet, id="evet", variant="primary")
                yield Button(self.hayir, id="hayir")

    @on(Button.Pressed, "#evet")
    def _evet(self):
        self.dismiss(True)

    @on(Button.Pressed, "#hayir")
    def action_hayir(self):
        self.dismiss(False)


class HosgeldinEkrani(ModalScreen[str]):
    BINDINGS = [Binding("escape", "kapat", "Kapat")]

    def compose(self) -> ComposeResult:
        with Vertical(classes="pencere"):
            yield Static("Ağ Süzgeci'ne hoş geldin", classes="pencere-baslik")
            yield Markdown(
                "Bu araç LinkedIn profilinden ilgi alanlarını çıkarır, **ağ sahibinin bağlantıları** içinde sana uyan "
                "kişileri bulur ve seçtiklerin için bir tanıştırma isteği yazar.\n\n"
                "LinkedIn'de gezinen her zaman **sensin**: araç bot kullanmaz, hesabın risk altında değil.\n\n"
                "Yapay zekâ olarak bilgisayarındaki **Claude Code** ya da **ChatGPT (Codex CLI)** oturumu kullanılır; "
                "hangisi varsa o. API anahtarı gerekmez.\n\n"
                "Başlamak için ağ sahibinin adı bir kez kaydedilmeli; bağlantı listesi gizli olsa da çalışır. "
                "Önce nasıl çalıştığını görmek istersen deneme modunu aç."
            )
            with Horizontal(classes="butonlar"):
                yield Button("Kuruluma başla", id="kurulum", variant="primary")
                yield Button("Deneme modu", id="deneme")
                yield Button("Yardımı oku", id="yardim")

    @on(Button.Pressed)
    def _sec(self, e: Button.Pressed):
        self.dismiss(e.button.id)

    def action_kapat(self):
        self.dismiss("")


class KurulumEkrani(ModalScreen[bool]):
    BINDINGS = [Binding("escape", "vazgec", "Vazgeç")]

    ACIKLAMA = {
        "ortak": (
            "**Yedek yöntem:** önce *Ağ sahibinin bağlantılarında* yöntemini dene. Bağlantıları filtresi ağ sahibini "
            "bulamıyorsa bu yöntem çalışır, çünkü **ortak bağlantılar her zaman görünür**. Bu yöntemde aramalar senin 2. derece ağında yapılır "
            "(arkadaşlarının arkadaşları). Her sonuç kartında \"… ortak bağlantı\" satırı yazar; araç ağ sahibinin adının "
            "geçtiği kişileri ✓ ile işaretler ve öne alır.\n\n"
            "**Linki boş bırak**, araç kendisi oluşturur. Açılan arama 2. derece filtresiz gelirse LinkedIn'de bir kişi "
            "araması yap, filtrelerden **2.** dereceyi seç ve o sayfanın linkini buraya yapıştır."
        ),
        "liste": (
            "**En doğru yöntem:** aramalar yalnızca ağ sahibinin bağlantılarında yapılır, her sonuç onun bağlantısıdır. "
            "Profilinde bağlantı listesi gizli olsa da çoğu zaman çalışır.\n\n"
            "**Link nasıl bulunur?**\n"
            "1. LinkedIn'de üstteki aramaya herhangi bir şey yaz, **Kişiler** (People) sekmesine geç.\n"
            "2. **Tüm filtreler** (All filters) → **Bağlantıları** (Connections of) kutusuna ağ sahibinin adını yaz ve seç.\n"
            "3. Derece olarak **1., 2. ve 3.+** üçünü de seç (kimse dışarıda kalmasın), **Sonuçları göster**.\n"
            "4. Üstte ağ sahibinin adıyla yeşil bir filtre görünür. Adres çubuğundaki linki kopyala, buraya yapıştır.\n\n"
            "Ağ sahibiyle 1. derece bağlantı olman gerekir. Filtrede adı çıkmıyorsa **ortak bağlantılarla** yöntemini seç."
        ),
    }

    def compose(self) -> ComposeResult:
        ayar = m.ayar_oku()
        with Vertical(classes="pencere"):
            yield Static("Kurulum", classes="pencere-baslik")
            yield Label("Ağ sahibinin adı (LinkedIn'de göründüğü gibi; tanıştırma mesajında da bu ad geçer)")
            yield Input(ayar["ag_sahibi"], id="k-ag-sahibi", placeholder="Ör. Ayşe Kaya")
            yield Label("Arama yöntemi")
            yield Select([(ad, k) for k, ad in m.YONTEMLER.items()], value=ayar.get("yontem", "liste"),
                         allow_blank=False, id="k-yontem")
            yield Label("", id="k-url-etiket")
            yield Input(id="k-url")
            yield Static("", id="k-dogrulama")
            yield Markdown("", id="k-aciklama")
            yield Static(tus("Ayarların ~/.suzgec/ayar.json dosyasında durur; ekip arkadaşlarına verirsen onlar bu adımı atlar."),
                         classes="aciklama")
            with Horizontal(classes="butonlar"):
                yield Button("Kaydet", id="kaydet", variant="primary")
                yield Button("Vazgeç", id="vazgec")

    def on_mount(self):
        self._yontem_ciz(self.query_one("#k-yontem", Select).value)

    def _yontem(self) -> str:
        return self.query_one("#k-yontem", Select).value

    def _yontem_ciz(self, yontem: str):
        ayar = m.ayar_oku()
        url = self.query_one("#k-url", Input)
        if yontem == "liste":
            self.query_one("#k-url-etiket", Label).update("Ağ sahibinin bağlantılar sayfasının linki")
            url.placeholder = "https://www.linkedin.com/search/results/people/?connectionOf=…"
            url.value = ayar.get("baglanti_url", "")
        else:
            self.query_one("#k-url-etiket", Label).update("2. derece arama linki (isteğe bağlı)")
            url.placeholder = "Boş bırak: araç kendisi oluşturur"
            url.value = ayar.get("baglanti_url_ortak", "")
        self.query_one("#k-aciklama", Markdown).update(self.ACIKLAMA[yontem])
        self._dogrula()

    @on(Select.Changed, "#k-yontem")
    def _yontem_degisti(self, e: Select.Changed):
        self._yontem_ciz(e.value)

    @on(Input.Changed, "#k-url")
    def _degisti(self):
        self._dogrula()

    def _gecici_ayar(self) -> dict:
        ayar = m.ayar_oku()
        ayar["yontem"] = self._yontem()
        url = self.query_one("#k-url", Input).value.strip()
        ayar["baglanti_url" if ayar["yontem"] == "liste" else "baglanti_url_ortak"] = url
        return ayar

    def _dogrula(self) -> bool:
        ayar = self._gecici_ayar()
        _, sorun = m.taban_url(ayar)
        if ayar["yontem"] == "liste" and not ayar["baglanti_url"]:
            sorun = "Link henüz girilmedi."
        k = self.query_one("#k-dogrulama", Static)
        if sorun:
            k.update(Text(f"✗ {sorun}", style="yellow"))
        elif ayar["yontem"] == "ortak" and not ayar["baglanti_url_ortak"]:
            k.update(Text("✓ Otomatik 2. derece araması kullanılacak", style="green"))
        else:
            k.update(Text("✓ Link geçerli görünüyor", style="green"))
        return not sorun

    @on(Button.Pressed, "#kaydet")
    def _kaydet(self):
        ag_sahibi = self.query_one("#k-ag-sahibi", Input).value.strip()
        if not ag_sahibi:
            self.app.notify("Ağ sahibinin adını yaz.", severity="warning", markup=False)
            self.query_one("#k-ag-sahibi", Input).focus()
            return
        if not self._dogrula():
            self.app.notify("Link geçerli değil.", severity="warning", markup=False)
            return
        ayar = self._gecici_ayar()
        ayar["ag_sahibi"] = ag_sahibi
        m.ayar_yaz(ayar)
        self.dismiss(True)

    @on(Button.Pressed, "#vazgec")
    def action_vazgec(self):
        self.dismiss(False)


class AyarlarEkrani(ModalScreen[bool]):
    BINDINGS = [Binding("escape", "vazgec", "Vazgeç")]
    SAYILAR = [("kisi_sayisi", "Gösterilecek kişi sayısı"), ("max_secim", "Kullanıcı başına en fazla seçim"),
               ("tema_sayisi", "En fazla arama teması"), ("kisi_limiti", "Çakışma uyarısı (kaç kullanıcı)")]

    def compose(self) -> ComposeResult:
        ayar = m.ayar_oku()
        with Vertical(classes="pencere"):
            yield Static("Ayarlar", classes="pencere-baslik")
            with Grid(id="ayar-form"):
                yield Label("Yapay zekâ")
                yield Select([(ad, k) for k, ad in m.SAGLAYICILAR.items()], value=m.saglayici(ayar),
                             allow_blank=False, id="a-saglayici")
                yield Label("Claude modeli")
                yield Select([(ad, k) for k, ad in m.MODELLER.items()], value=ayar["model"], allow_blank=False, id="a-model")
                yield Label("Claude eforu")
                yield Select([(e, e) for e in m.EFORLAR], value=ayar["efor"], allow_blank=False, id="a-efor")
                yield Label("ChatGPT modeli")
                yield Input(ayar.get("codex_model", ""), placeholder="boş = hesabının varsayılanı", id="a-codex-model")
                yield Label("ChatGPT eforu")
                yield Select([(e, e) for e in m.CODEX_EFORLAR], value=ayar.get("codex_efor", "high")
                             if ayar.get("codex_efor") in m.CODEX_EFORLAR else "high", allow_blank=False, id="a-codex-efor")
                for anahtar, etiket in self.SAYILAR:
                    yield Label(etiket)
                    yield Input(str(ayar[anahtar]), type="integer", id=f"a-{anahtar}")
            yield Static("Claude için Claude Code (claude auth login), ChatGPT için Codex CLI (codex login) oturumu gerekir. "
                         "Yüksek efor daha iyi sonuç verir ama daha yavaştır. Varsayılan: Claude Opus 5.5 · high.", classes="aciklama")
            with Horizontal(classes="butonlar"):
                yield Button("Kaydet", id="kaydet", variant="primary")
                yield Button("Varsayılana dön", id="varsayilan")
                yield Button("Vazgeç", id="vazgec")

    @on(Button.Pressed, "#kaydet")
    def _kaydet(self):
        ayar = m.ayar_oku()
        ayar["model"] = self.query_one("#a-model", Select).value
        ayar["efor"] = self.query_one("#a-efor", Select).value
        ayar["saglayici"] = self.query_one("#a-saglayici", Select).value
        ayar["codex_model"] = self.query_one("#a-codex-model", Input).value.strip()
        ayar["codex_efor"] = self.query_one("#a-codex-efor", Select).value
        for anahtar, _ in self.SAYILAR:
            try:
                ayar[anahtar] = max(1, int(self.query_one(f"#a-{anahtar}", Input).value))
            except ValueError:
                pass
        m.ayar_yaz(ayar)
        self.dismiss(True)

    @on(Button.Pressed, "#varsayilan")
    def _varsayilan(self):
        self.query_one("#a-model", Select).value = m.VARSAYILAN_AYAR["model"]
        self.query_one("#a-efor", Select).value = m.VARSAYILAN_AYAR["efor"]
        self.query_one("#a-codex-model", Input).value = ""
        self.query_one("#a-codex-efor", Select).value = m.VARSAYILAN_AYAR["codex_efor"]
        for anahtar, _ in self.SAYILAR:
            self.query_one(f"#a-{anahtar}", Input).value = str(m.VARSAYILAN_AYAR[anahtar])

    @on(Button.Pressed, "#vazgec")
    def action_vazgec(self):
        self.dismiss(False)


class RaporEkrani(ModalScreen):
    BINDINGS = [Binding("escape,f3,q", "dismiss", "Kapat")]

    def compose(self) -> ComposeResult:
        kisiler, kullanicilar = m.rapor_verisi()
        limit = m.ayar_oku()["kisi_limiti"]
        with Vertical(classes="pencere", id="rapor-pencere"):
            yield Static("Rapor: kim kimi seçti", classes="pencere-baslik")
            if not kisiler:
                yield Static("Henüz kaydedilmiş seçim yok.")
            else:
                yield Static(f"{len(kullanicilar)} kullanıcı, {len(kisiler)} farklı kişi seçti. "
                             f"⚠ = {limit} ya da daha fazla kullanıcı aynı kişiyi istemiş: tek bir ortak tanıştırma düşünülebilir.",
                             classes="aciklama")
                t = DataTable(id="rapor-tablo", zebra_stripes=True, cursor_type="row")
                yield t
                yield Static(Text("Kullanıcı başına: " + " · ".join(f"{f}: {n}" for f, n in kullanicilar.items())), classes="aciklama")
            with Horizontal(classes="butonlar"):
                yield Button("Kapat", id="kapat")

    def on_mount(self):
        tablo = self.query("#rapor-tablo")
        if not tablo:
            return
        t = tablo.first(DataTable)
        limit = m.ayar_oku()["kisi_limiti"]
        t.add_columns("", "Sayı", "Ad Soyad", "Başlık", "Seçen kullanıcılar")
        for e in m.rapor_verisi()[0]:
            n = len(e["kullanici"])
            t.add_row("⚠" if n >= limit else "", str(n), Text(e["ad"]), Text(m.kisalt(e["baslik"], 50)),
                      Text(", ".join(sorted(e["kullanici"]))))

    @on(Button.Pressed, "#kapat")
    def _kapat(self):
        self.dismiss()


class TemaEkrani(ModalScreen[dict | None]):
    BINDINGS = [Binding("escape", "vazgec", "Vazgeç")]

    def __init__(self, tema: dict | None = None):
        super().__init__()
        self.tema = tema or {"ad": "", "sorgu": ""}

    def compose(self) -> ComposeResult:
        with Vertical(classes="pencere"):
            yield Static("Tema düzenle" if self.tema.get("ad") else "Yeni tema", classes="pencere-baslik")
            yield Label("Ne arıyorsun? Kendi cümlenle yaz, yapay zekâ sorguya çevirsin (isteğe bağlı)")
            with Horizontal(id="t-tarif-satir"):
                yield Input(id="t-tarif", placeholder="Ör. sağlıkta yapay zekâ girişimi kurmuş kişiler")
                yield Button("✨ Sorguya çevir", id="t-cevir")
            yield Label("Tema adı")
            yield Input(self.tema["ad"], id="t-ad", placeholder="Ör. Sağlık girişimleri")
            yield Label("LinkedIn arama sorgusu")
            yield Input(self.tema["sorgu"], id="t-sorgu", placeholder='"healthtech" OR "dijital sağlık" OR "medical AI"')
            yield Static('Sorguyu kendin de yazabilirsin: ifadeleri çift tırnakla, alternatifleri büyük harfli OR ile yaz, '
                         'en fazla 5–6 terim. AND ve parantez kullanma: LinkedIn\'in ücretsiz aramasında sonuç vermiyor.',
                         classes="aciklama")
            with Horizontal(classes="butonlar"):
                yield Button("Tamam", id="tamam", variant="primary")
                yield Button("Vazgeç", id="vazgec")

    @on(Button.Pressed, "#t-cevir")
    @on(Input.Submitted, "#t-tarif")
    def _cevir(self):
        tarif = self.query_one("#t-tarif", Input).value.strip()
        if not tarif:
            self.app.notify("Önce ne aradığını yaz.", severity="warning", markup=False)
            return
        b = self.query_one("#t-cevir", Button)
        b.disabled, b.label = True, "Yazılıyor…"
        self._cevir_is(tarif)

    @work(thread=True, exclusive=True)
    def _cevir_is(self, tarif: str):
        try:
            sonuc = m.tema_sorgusu_yaz(tarif, self.app.ayar)
            self.app.call_from_thread(self._cevrildi, sonuc, None)
        except m.MotorHatasi as e:
            self.app.call_from_thread(self._cevrildi, None, str(e))

    def _cevrildi(self, sonuc: dict | None, hata: str | None):
        b = self.query_one("#t-cevir", Button)
        b.disabled, b.label = False, "✨ Sorguya çevir"
        if hata:
            self.app.notify(hata, severity="error", markup=False)
            return
        self.query_one("#t-ad", Input).value = sonuc.get("ad", "")
        self.query_one("#t-sorgu", Input).value = sonuc.get("sorgu", "")
        self.app.notify("Sorgu hazır. İstersen düzelt, sonra Tamam.", markup=False)

    @on(Button.Pressed, "#tamam")
    @on(Input.Submitted, "#t-ad, #t-sorgu")
    def _tamam(self):
        ad = self.query_one("#t-ad", Input).value.strip()
        sorgu = self.query_one("#t-sorgu", Input).value.strip()
        if not sorgu:
            self.app.notify("Sorgu boş olamaz.", severity="warning", markup=False)
            return
        self.dismiss({"ad": ad or m.kisalt(sorgu, 30), "sorgu": sorgu})

    @on(Button.Pressed, "#vazgec")
    def action_vazgec(self):
        self.dismiss(None)


class DosyaEkrani(ModalScreen[str | None]):
    BINDINGS = [Binding("escape", "vazgec", "Vazgeç")]

    def compose(self) -> ComposeResult:
        with Vertical(classes="pencere"):
            yield Static("Dosyadan sayfa ekle", classes="pencere-baslik")
            yield Static(tus("Tarayıcıda Cmd+S ile kaydettiğin arama sonuç sayfasını buraya sürükle ya da yolunu yapıştır. "
                             "Sayfa, tabloda seçili aramaya eklenir."), classes="aciklama")
            yield Input(id="d-yol", placeholder="C:\\Users\\…\\LinkedIn araması.html" if WINDOWS
                        else "/Users/…/LinkedIn araması.html")
            with Horizontal(classes="butonlar"):
                yield Button("Ekle", id="ekle", variant="primary")
                yield Button("Vazgeç", id="vazgec")

    @on(Button.Pressed, "#ekle")
    @on(Input.Submitted)
    def _ekle(self):
        self.dismiss(self.query_one("#d-yol", Input).value)

    @on(Button.Pressed, "#vazgec")
    def action_vazgec(self):
        self.dismiss(None)


# ====================================================================== ana uygulama

class AgSuzgeci(App):
    TITLE = f"Ağ Süzgeci {__version__}"
    CSS = """
    #govde { height: 1fr; }
    #yan { width: 32; padding: 0 1; background: $panel; border-right: vkey $primary 40%; }
    #logo { text-align: center; text-style: bold; color: $accent; padding: 1 0 0 0; height: auto; }
    #logo-alt { text-align: center; color: $text-muted; padding: 0 0 1 0; height: auto; }
    #adimlar { height: auto; border: none; background: transparent; padding: 0; }
    #yan-durum { height: auto; padding: 1 0; }
    #icerik { width: 1fr; padding: 0 2; }
    .adim { height: 1fr; }
    .baslik { text-style: bold; color: $accent; padding: 1 0 0 0; }
    .aciklama { color: $text-muted; padding: 0 0 1 0; }
    .soru { padding: 1 0; }
    .gizli { display: none; }
    .butonlar { height: auto; padding: 1 0 0 0; }
    .butonlar Button { margin-right: 1; }
    #profil-form, #ayar-form { grid-size: 2; grid-columns: 24 1fr; grid-rows: auto; grid-gutter: 1 1; height: auto; }
    #profil-form Label, #ayar-form Label { padding: 1 0 0 0; }
    #pdf-satir { height: auto; }
    #pdf { width: 1fr; }
    #not { height: 5; }
    #profil-kaynak { padding: 1 0 0 0; height: auto; }
    #t-tarif-satir { height: auto; }
    #t-tarif { width: 1fr; }
    #sonuc-ust { height: auto; }
    #sonuc-ust #secim-sayac { width: 1fr; height: auto; padding: 1 0 0 0; }
    #tip-filtre { width: 30; }
    #cv { width: 1fr; }
    #profil-sonuc { border: round $success; padding: 0 1; height: auto; margin-top: 1; }
    #tema-tablo, #arama-tablo { height: auto; max-height: 16; }
    #nasil { border: round $primary; padding: 0 1; height: auto; margin-bottom: 1; }
    #arama-log { height: 1fr; min-height: 6; border: round $primary 50%; margin-top: 1; }
    #sonuc-govde { height: 1fr; }
    #sonuc-tablo { width: 1fr; height: 1fr; }
    #detay { width: 42; border: round $primary; padding: 0 1; height: 1fr; }
    #mesaj-metni { height: 1fr; min-height: 12; }
    #sorular { height: auto; max-height: 12; border: round $primary 50%; padding: 0 1; margin-top: 1; }
    #durum-cubugu { dock: bottom; height: 1; padding: 0 1; background: $boost; }
    .ilerleme { height: auto; border: round $warning; padding: 0 1; margin: 1 0 0 0; }
    .ilerleme-yazi { height: auto; color: $warning; text-style: bold; }
    .ilerleme ProgressBar { margin: 1 0 0 0; }
    ModalScreen { align: center middle; }
    .pencere { width: 96; max-width: 95%; height: auto; max-height: 90%; border: thick $primary; background: $surface; padding: 1 2; }
    .pencere.kucuk { width: 70; }
    .pencere-baslik { text-style: bold; color: $accent; padding: 0 0 1 0; }
    #yardim-pencere { width: 112; height: 90%; }
    #yardim-pencere TabbedContent { height: 1fr; }
    #yardim-pencere TabPane { height: 1fr; padding: 0; }
    #rapor-pencere { width: 120; }
    #rapor-tablo { height: auto; max-height: 24; }
    """
    BINDINGS = [
        Binding("f1", "yardim", "Yardım"),
        Binding("question_mark", "yardim", "Yardım", show=False),
        Binding("f2", "kurulum", "Kurulum"),
        Binding("f3", "rapor", "Rapor"),
        Binding("f4", "ayarlar", "Ayarlar"),
        Binding("ctrl+p", "command_palette", "Komutlar", show=False, priority=True, tooltip="Komut paleti"),
        Binding("ctrl+right", "ileri", "Sonraki adım", show=False),
        Binding("ctrl+left", "geri", "Önceki adım", show=False),
        Binding("ctrl+q", "cikis", "Çıkış", priority=True),
    ]

    def __init__(self):
        super().__init__()
        self.ayar = m.ayar_oku()
        self.durum = self._bos_durum()
        self.deneme = False
        self.claude_bilgi = {"acik": None}
        self._pano_modu: str | None = None
        self._pano_dur = threading.Event()
        self._pano_thread: threading.Thread | None = None
        self._pano_goruldu: set[str] = set()
        self._mesgul: str | None = None
        self._mesgul_bas = 0.0
        self._donme_i = 0

    # ------------------------------------------------------------ durum

    @staticmethod
    def _bos_durum() -> dict:
        return {"adim": "profil", "ad": "", "amac": m.AMACLAR[0], "amac_diger": "", "not": "",
                "profil_metni": "", "profil_kaynak": "", "cv_metni": "", "cv_kaynak": "", "tip_filtre": "", "profil": None, "temalar": [], "tema_sayac": 0,
                "aktif_tema": None, "sayfalar": [], "adaylar": [], "sonuc": [], "secili": [], "mesaj": "",
                "kaydedildi": False, "deneme": False}

    def ag_sahibi(self) -> str:
        return "Ali Örnek" if self.deneme else self.ayar.get("ag_sahibi", "")

    def amac(self) -> str:
        d = self.durum
        return d["amac_diger"].strip() if d["amac"] == "__diger" else d["amac"]

    def kaydet(self):
        if not self.deneme:
            m.oturum_kaydet(self.durum)

    def bildir(self, mesaj: str, seviye: str = "information", baslik: str = "", sure: float | None = None):
        mesaj = tus(mesaj)
        if sure:
            self.notify(mesaj, title=baslik, severity=seviye, markup=False, timeout=sure)
        else:
            self.notify(mesaj, title=baslik, severity=seviye, markup=False)

    # ------------------------------------------------------------ düzen

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="govde"):
            with Vertical(id="yan"):
                yield Static("AĞ SÜZGECİ", id="logo")
                yield Static("bağlantı arama", id="logo-alt")
                yield OptionList(id="adimlar")
                yield Static("", id="yan-durum")
            with ContentSwitcher(initial="adim-profil", id="icerik"):
                yield from self._adim_profil()
                yield from self._adim_temalar()
                yield from self._adim_arama()
                yield from self._adim_sonuclar()
                yield from self._adim_mesaj()
        yield Static("", id="durum-cubugu")
        yield Footer()

    def _adim_profil(self):
        with VerticalScroll(id="adim-profil", classes="adim"):
            yield Static("1 · Profilin", classes="baslik")
            yield Static("Kim olduğunu ve ne aradığını anlat. Yapay zekâ profilinden ve CV'nden arama temaları çıkaracak. Yardım: F1", classes="aciklama")
            with Grid(id="profil-form"):
                yield Label("Adın soyadın")
                yield Input(id="ad", placeholder="Ör. Ayşe Yılmaz")
                yield Label("Ne arıyorsun?")
                yield Select([(a[0].upper() + a[1:], a) for a in m.AMACLAR] + [("Başka bir şey…", "__diger")],
                             value=m.AMACLAR[0], allow_blank=False, id="amac")
                yield Label("", classes="amac-diger gizli")
                yield Input(id="amac-diger", placeholder="Kendi cümlenle: ne arıyorsun?", classes="amac-diger gizli")
                yield Label("Profil PDF'i")
                with Horizontal(id="pdf-satir"):
                    yield Input(id="pdf", placeholder="LinkedIn → Daha fazla → PDF olarak kaydet; dosyayı buraya sürükle")
                    yield Button("Panodan al", id="pano-profil")
                yield Label("CV (isteğe bağlı)")
                yield Input(id="cv", placeholder="PDF, Word ya da metin; CV dosyanı buraya sürükle")
                yield Label("Not (isteğe bağlı)")
                yield TextArea(id="not", placeholder="Profilinde olmayan ama yapay zekânın bilmesini istediğin şeyler")
            yield Static("", id="profil-kaynak")
            with Horizontal(classes="butonlar"):
                yield Button("Profilimi incele", id="incele", variant="primary")
                yield Button("Temalara geç →", id="temalara", variant="success", classes="gizli")
            with Vertical(id="profil-ilerleme", classes="ilerleme gizli"):
                yield Static("", classes="ilerleme-yazi")
            yield Markdown("", id="profil-sonuc", classes="gizli")

    def _adim_temalar(self):
        with Vertical(id="adim-temalar", classes="adim"):
            yield Static("2 · Arama temaları", classes="baslik")
            yield Static("Her tema ağ sahibinin ağında ayrı bir LinkedIn araması. "
                         "Boşluk: aç/kapat · Enter: düzenle · A: ekle · Del: sil", classes="aciklama", id="tema-aciklama")
            yield TemaTablosu(id="tema-tablo", cursor_type="row", zebra_stripes=True)
            with Horizontal(classes="butonlar"):
                yield Button("+ Tema ekle", id="tema-ekle")
                yield Button("↻ Yeniden öner", id="tema-yeniden")
                yield Button("Düzenle", id="tema-duzenle")
                yield Button("Sil", id="tema-sil")
                yield Button("Aramaya geç →", id="aramaya", variant="success")
            with Vertical(id="tema-ilerleme", classes="ilerleme gizli"):
                yield Static("", classes="ilerleme-yazi")

    def _adim_arama(self):
        with Vertical(id="adim-arama", classes="adim"):
            yield Static("3 · Arama", classes="baslik")
            yield Static(tus(
                "[b]1.[/] Bir arama seç, [b]Enter[/]: tarayıcında açılır.   "
                "[b]2.[/] Sonuç sayfasında [b]Cmd+A[/], [b]Cmd+C[/]: araç sayfayı alır.   "
                "[b]3.[/] [i]Sonraki[/] sayfaya geç, tekrarla (2–3 sayfa yeter).   "
                "[b]4.[/] [b]N[/]: sıradaki arama. Her temayı aramak zorunda değilsin; tek tema da yeter.\n"
                "[dim]LinkedIn'de geziyorsun; araç yalnızca link açar ve kopyaladığını okur. Bot yok, hesap riski yok.[/]"),
                id="nasil",
            )
            yield AramaTablosu(id="arama-tablo", cursor_type="row", zebra_stripes=True)
            with Horizontal(classes="butonlar"):
                yield Button("Tarayıcıda aç", id="ac", variant="primary")
                yield Button("Sonraki arama", id="sonraki")
                yield Button("Dosyadan sayfa ekle", id="dosya-ekle")
                yield Button("Kişileri bul ve sırala →", id="sirala", variant="success")
            with Vertical(id="arama-ilerleme", classes="ilerleme gizli"):
                yield Static("", classes="ilerleme-yazi")
                yield ProgressBar(id="arama-ilerleme-bar", show_eta=False)
            yield RichLog(id="arama-log", markup=True, wrap=True)

    def _adim_sonuclar(self):
        with Vertical(id="adim-sonuclar", classes="adim"):
            yield Static("4 · Sonuçlar", classes="baslik")
            with Horizontal(id="sonuc-ust"):
                yield Static("", id="secim-sayac", classes="aciklama")
                yield Select([("Kişi tipi: hepsi", "hepsi")] + [(f"Yalnız {ad}", k) for k, ad in m.TIP_KISA.items()],
                             value="hepsi", allow_blank=False, id="tip-filtre")
            with Horizontal(id="sonuc-govde"):
                yield SonucTablosu(id="sonuc-tablo", cursor_type="row", zebra_stripes=True)
                with VerticalScroll(id="detay"):
                    yield Markdown("", id="detay-md")
            with Horizontal(classes="butonlar"):
                yield Button("Seç / kaldır", id="sec")
                yield Button("Profili tarayıcıda aç", id="profil-ac")
                yield Button("Ağda mı? Doğrula", id="dogrula")
                yield Button("Yeniden sırala", id="yeniden")
                yield Button("Mesajı hazırla →", id="mesaja", variant="success")

    def _adim_mesaj(self):
        with Vertical(id="adim-mesaj", classes="adim"):
            yield Static("5 · Tanıştırma isteği", classes="baslik")
            yield Static("Metni istediğin gibi düzenleyebilirsin. Göndermeden önce bir kez oku.", classes="aciklama")
            yield TextArea(id="mesaj-metni")
            with VerticalScroll(id="sorular"):
                yield Markdown("", id="sorular-md")
            with Horizontal(classes="butonlar"):
                yield Button("Panoya kopyala", id="kopyala", variant="primary")
                yield Button("Kaydet", id="kaydet", variant="success")
                yield Button("Yeni arama", id="yeni", variant="error")
            yield Static("", id="kayit-durum")

    # ------------------------------------------------------------ açılış

    def on_mount(self):
        self.sub_title = self._alt_baslik()
        self.set_interval(0.1, self._durum_cubugu_ciz)
        self.adimlari_ciz()
        self.yan_ciz()
        for tablo, kolonlar in (
            ("#tema-tablo", [("", "a"), ("Tema", "ad"), ("Sorgu", "sorgu"), ("Neden", "neden")]),
            ("#arama-tablo", [("", "aktif"), ("Arama", "ad"), ("Sayfa", "sayfa"), ("Profil linki", "link"), ("Durum", "durum")]),
            ("#sonuc-tablo", [("✓", "sec"), ("Puan", "puan"), ("Ad Soyad", "ad"), ("Başlık", "baslik"), ("Tip", "tip"), ("Ağ", "ortak"), ("Diğer", "diger")]),
        ):
            t = self.query_one(tablo, DataTable)
            for etiket, anahtar in kolonlar:
                t.add_column(etiket, key=anahtar)
        self.claude_kontrol()
        self.call_after_refresh(self._acilis_akisi)

    def _acilis_akisi(self):
        oturum = m.oturum_oku()
        if oturum and (oturum.get("profil") or oturum.get("profil_metni")):
            adim = dict(ADIMLAR).get(oturum.get("adim", "profil"), "")
            soru = f"Kaldığın yerden devam edilsin mi?\n\n{oturum.get('ad') or 'İsimsiz'} · {adim} adımı"

            def cevap(devam: bool | None):
                if devam:
                    self.oturumu_yukle(oturum)
                else:
                    m.oturum_sil()
                    self._kurulum_kontrol()
            self.push_screen(OnayEkrani(soru, "Devam et", "Baştan başla"), cevap)
        elif not m.AYAR.exists():
            def secim(s: str | None):
                if s == "kurulum":
                    self.action_kurulum()
                elif s == "deneme":
                    self.deneme_baslat()
                elif s == "yardim":
                    self.push_screen(YardimEkrani("profil"))
            self.push_screen(HosgeldinEkrani(), secim)
        else:
            self._kurulum_kontrol()

    def _kurulum_kontrol(self):
        if not self.ayar["ag_sahibi"] or m.taban_url(self.ayar)[1]:
            self.bildir("Kurulum eksik: ağ sahibinin adı kayıtlı değil. F2 ile kurulumu yap ya da Ctrl+P → Deneme modu.",
                        "warning", "Kurulum gerekli")

    def _alt_baslik(self) -> str:
        alt = f"Ağ: {self.ag_sahibi() or '—'} · {m.model_etiketi(self.ayar)}"
        return f"DENEME MODU · {alt}" if self.deneme else alt

    # ------------------------------------------------------------ kenar çubuğu ve durum

    def adim_acik_mi(self, adim: str) -> tuple[bool, str]:
        d = self.durum
        kosul = {
            "profil": (True, ""),
            "temalar": (bool(d["profil"]), "Önce profilini incelet."),
            "arama": (any(t["aktif"] for t in d["temalar"]), "En az bir açık tema gerekli."),
            "sonuclar": (bool(d["sonuc"]), "Önce kişileri bul ve sırala."),
            "mesaj": (bool(d["secili"]), "Önce en az bir kişi seç."),
        }
        return kosul[adim]

    def adimlari_ciz(self):
        ol = self.query_one("#adimlar", OptionList)
        sira = [a for a, _ in ADIMLAR]
        simdiki = sira.index(self.durum["adim"])
        ol.clear_options()
        for i, (anahtar, ad) in enumerate(ADIMLAR):
            acik, _ = self.adim_acik_mi(anahtar)
            if i == simdiki:
                isaret, stil = "▶", "bold"
            elif i < simdiki and acik:
                isaret, stil = "✓", "green"
            else:
                isaret, stil = "·", "" if acik else "dim"
            ol.add_option(Option(Text(f" {isaret} {i + 1}  {ad}", style=stil), id=anahtar))
        ol.highlighted = simdiki

    def yan_ciz(self):
        c = self.claude_bilgi
        if c.get("acik") is None:
            claude = Text("… kontrol ediliyor", style="dim")
        elif c["acik"]:
            claude = Text(f"✓ oturum açık ({c.get('yontem')})", style="green")
        else:
            claude = Text("✗ oturum kapalı", style="red")
        model = m.model_etiketi(self.ayar)
        link_ok = self.deneme or not m.taban_url(self.ayar)[1]
        yontem = "ortak bağlantılarla" if self._yontem() == "ortak" else "ağ sahibinin bağlantıları"
        d = self.durum
        pano = {"profil": ("● profil bekleniyor", "yellow"), "arama": ("● izleniyor", "green"),
                "dogrula": ("● doğrulama bekleniyor", "yellow")}.get(
            self._pano_modu or "", ("○ kapalı", "dim"))
        t = Text()
        t.append(f"{m.yz_adi(self.ayar)}\n", style="bold")
        t.append_text(claude)
        t.append(f"\n{model}\n\n", style="")
        t.append("Ağ sahibi\n", style="bold")
        t.append(f"{self.ag_sahibi()}\n" if self.ag_sahibi() else "✗ ad yok (F2)\n",
                 style="" if self.ag_sahibi() else "yellow")
        t.append(f"✓ {yontem}\n\n" if link_ok else "✗ link yok (F2)\n\n", style="green" if link_ok else "yellow")
        t.append("Pano\n", style="bold")
        t.append(pano[0] + "\n\n", style=pano[1])
        t.append("Oturum\n", style="bold")
        t.append(f"{len(d['sayfalar'])} sayfa · {len(d['adaylar'])} kişi\n{len(d['secili'])} seçili")
        if self.deneme:
            t.append("\n\nDENEME MODU", style="bold magenta")
        self.query_one("#yan-durum", Static).update(t)

    def _durum_cubugu_ciz(self):
        try:
            cubuk = self.query_one("#durum-cubugu", Static)
        except NoMatches:  # kapanırken zamanlayıcı bir kez daha tetiklenebilir
            return
        if self._mesgul:
            self._donme_i = (self._donme_i + 1) % len(DONME)
            sure = int(time.monotonic() - self._mesgul_bas)
            yazi = f"{DONME[self._donme_i]} {m.model_etiketi(self.ayar)}: {self._mesgul}… {sure} sn"
            cubuk.update(Text(yazi, style="bold"))
            for kutu in self.query(".ilerleme-yazi"):
                kutu.update(Text(f"{yazi}\nÇalışıyor, bekle. Pencereyi kapatma; diğer adımlara bakabilirsin.", style=""))
        elif self._pano_modu == "arama":
            cubuk.update(Text(tus("● Pano izleniyor: LinkedIn sonuç sayfasında Cmd+A, Cmd+C yap"), style="green"))
        elif self._pano_modu == "dogrula":
            cubuk.update(Text(tus("● Doğrulama bekleniyor: açılan ortak bağlantılar sayfasında Cmd+A, Cmd+C yap"),
                              style="yellow"))
        elif self._pano_modu == "profil":
            cubuk.update(Text(tus("● Profil bekleniyor: kendi LinkedIn profil sayfanda Cmd+A, Cmd+C yap"), style="yellow"))
        else:
            cubuk.update(Text("F1 yardım · Ctrl+P komutlar · F2 kurulum · F4 ayarlar", style="dim"))

    def mesgul(self, ne: str | None, ilk: bool = True):
        """ne: yapılan iş (None = bitti). ilk=False: süre sayacını sıfırlamadan yazıyı güncelle."""
        self._mesgul = ne
        if ilk or not ne:
            self._mesgul_bas = time.monotonic()
        for b in ("#incele", "#sirala", "#yeniden", "#tema-yeniden"):
            self.query_one(b, Button).disabled = bool(ne)
        for kutu in self.query(".ilerleme"):
            kutu.set_class(not ne, "gizli")
        if not ne:
            self.query_one("#arama-ilerleme-bar", ProgressBar).update(total=None, progress=0)

    def ilerleme_ayarla(self, tamam: int, toplam: int, ne: str):
        self.query_one("#arama-ilerleme-bar", ProgressBar).update(total=toplam, progress=tamam)
        self.mesgul(ne, ilk=False)

    # ------------------------------------------------------------ adımlar arası

    def adima_git(self, adim: str, zorla: bool = False):
        acik, neden = self.adim_acik_mi(adim)
        if not acik and not zorla:
            self.bildir(neden, "warning")
            return
        self.durum["adim"] = adim
        self.query_one("#icerik", ContentSwitcher).current = f"adim-{adim}"
        if adim == "arama":
            self.pano_baslat("arama")
        elif self._pano_modu in ("arama", "dogrula"):
            self.pano_durdur()
        odak = {"profil": "#ad", "temalar": "#tema-tablo", "arama": "#arama-tablo",
                "sonuclar": "#sonuc-tablo", "mesaj": "#mesaj-metni"}[adim]
        self.query_one(odak).focus()
        self.adimlari_ciz()
        self.yan_ciz()
        self.kaydet()

    @on(OptionList.OptionSelected, "#adimlar")
    def _adim_secildi(self, e: OptionList.OptionSelected):
        self.adima_git(e.option.id)

    def action_ileri(self):
        sira = [a for a, _ in ADIMLAR]
        i = sira.index(self.durum["adim"])
        if i + 1 < len(sira):
            self.adima_git(sira[i + 1])

    def action_geri(self):
        sira = [a for a, _ in ADIMLAR]
        i = sira.index(self.durum["adim"])
        if i > 0:
            self.adima_git(sira[i - 1])

    # ------------------------------------------------------------ komutlar

    def action_yardim(self):
        if not isinstance(self.screen, YardimEkrani):
            self.push_screen(YardimEkrani(self.durum["adim"]))

    def action_kurulum(self):
        def bitti(kaydedildi: bool | None):
            if kaydedildi:
                self.ayar = m.ayar_oku()
                self.sub_title = self._alt_baslik()
                self.yan_ciz()
                self.bildir("Kurulum kaydedildi.", baslik="Kurulum")
        self.push_screen(KurulumEkrani(), bitti)

    def action_ayarlar(self):
        def bitti(kaydedildi: bool | None):
            if kaydedildi:
                onceki = m.saglayici(self.ayar)
                self.ayar = m.ayar_oku()
                self.sub_title = self._alt_baslik()
                if m.saglayici(self.ayar) != onceki:
                    self.claude_bilgi = {"acik": None}
                    self.claude_kontrol()
                self.yan_ciz()
                self.bildir(f"Ayarlar kaydedildi: {m.model_etiketi(self.ayar)}")
        self.push_screen(AyarlarEkrani(), bitti)

    def action_rapor(self):
        self.push_screen(RaporEkrani())

    def klasoru_ac(self):
        m.veri_hazirla()
        if MAC:
            subprocess.run(["open", str(m.SECIM_DIR)])
        elif WINDOWS:
            os.startfile(str(m.SECIM_DIR))
        else:
            try:
                subprocess.run(["xdg-open", str(m.SECIM_DIR)])
            except FileNotFoundError:
                self.bildir(f"Klasör: {m.SECIM_DIR}")

    def action_cikis(self):
        self.pano_durdur()
        self.kaydet()
        self.exit()

    def get_system_commands(self, screen):
        yield from super().get_system_commands(screen)
        yield SystemCommand("Yardım", "Bu adımın ve aracın kullanım kılavuzu (F1)", self.action_yardim)
        yield SystemCommand("Kurulum", "Ağ sahibinin adı ve arama yöntemi (F2)", self.action_kurulum)
        yield SystemCommand("Rapor", "Kim kimi seçti, çakışmalar (F3)", self.action_rapor)
        yield SystemCommand("Ayarlar", "Yapay zekâ (Claude / ChatGPT), model, efor, kişi sayıları (F4)", self.action_ayarlar)
        yield SystemCommand("Deneme modu", "Uydurma profil ve sayfalarla LinkedIn'i açmadan dene", self.deneme_baslat)
        yield SystemCommand("Yapay zekâ bağlantısını test et", "Oturumu ve seçili modeli küçük bir çağrıyla dene", self.claude_test)
        yield SystemCommand("Yeni arama", "Oturumu temizle ve baştan başla", self.action_yeni)
        yield SystemCommand("Seçimler klasörünü aç", tus(f"Finder'da aç: {m.SECIM_DIR}"), self.klasoru_ac)
        for anahtar, ad in ADIMLAR:
            yield SystemCommand(f"Adıma git: {ad}", f"{ad} adımına geç", lambda a=anahtar: self.adima_git(a))

    # ------------------------------------------------------------ Claude kontrolü

    @work(thread=True, group="kontrol")
    def claude_kontrol(self):
        bilgi = m.yz_durum(self.ayar)
        gecis = False
        if not bilgi["acik"] and m.saglayici(self.ayar) == "claude":
            diger = m.codex_durum()
            if diger["acik"]:  # Claude yok ama ChatGPT oturumu var: ona geç
                ayar = m.ayar_oku()
                ayar["saglayici"] = "codex"
                m.ayar_yaz(ayar)
                self.ayar = ayar
                bilgi, gecis = diger, True
        self.call_from_thread(self._claude_bilgi, bilgi, gecis)

    def _claude_bilgi(self, bilgi: dict, gecis: bool = False):
        self.claude_bilgi = bilgi
        self.sub_title = self._alt_baslik()
        self.yan_ciz()
        if gecis:
            self.bildir("Claude oturumu yok ama ChatGPT oturumu açık: ChatGPT kullanılacak. F4 ile değiştirebilirsin.",
                        "information", "ChatGPT")
        elif m.saglayici(self.ayar) == "codex":
            if not bilgi["acik"]:
                self.bildir("ChatGPT oturumu kapalı. Ayrı bir terminalde: codex login (ya da F4'ten Claude'u seç)",
                            "error", "ChatGPT")
            elif bilgi.get("abonelik") != "ChatGPT":
                self.bildir("Codex, ChatGPT hesabıyla değil (ör. API anahtarıyla) açılmış görünüyor; ücretlendirilebilir.",
                            "warning", "ChatGPT")
        elif not bilgi["acik"]:
            self.bildir("Claude Code oturumu kapalı. Ayrı bir terminalde: claude auth login. "
                        "Claude yoksa ChatGPT de olur: codex login, sonra F4.", "error", "Claude")
        elif bilgi.get("yontem") != "claude.ai":
            self.bildir("Claude oturumu abonelikle değil, başka bir yöntemle açılmış görünüyor.", "warning", "Claude")

    @work(thread=True, exclusive=True, group="claude")
    def claude_test(self):
        self.call_from_thread(self.mesgul, "bağlantı testi")
        bas = time.monotonic()
        try:
            m.yz_cagir("Sadece {\"tamam\": true} döndür.",
                           {"type": "object", "properties": {"tamam": {"type": "boolean"}}, "required": ["tamam"]}, self.ayar)
            sure = time.monotonic() - bas
            self.call_from_thread(self.bildir, f"{m.yz_adi(self.ayar)} çalışıyor ({sure:.1f} sn).", "information", "Bağlantı testi")
        except m.MotorHatasi as e:
            self.call_from_thread(self.bildir, str(e), "error", "Bağlantı testi")
        finally:
            self.call_from_thread(self.mesgul, None)

    # ------------------------------------------------------------ pano

    def pano_baslat(self, mod: str):
        self._pano_modu = mod
        if not (self._pano_thread and self._pano_thread.is_alive()):
            self._pano_dur.clear()
            self._pano_thread = threading.Thread(target=self._pano_dongu, daemon=True)
            self._pano_thread.start()
        self.yan_ciz()

    def pano_durdur(self):
        self._pano_modu = None
        self._pano_dur.set()
        if self.is_running:
            self.yan_ciz()

    def _pano_dongu(self):
        son = m.pano_sayac()
        while not self._pano_dur.is_set():
            time.sleep(0.6)
            n = m.pano_sayac()
            if n and n != son:
                son = n
                p = m.pano_oku()
                sayfa = m.sayfa_hazirla(p.get("html", ""), p.get("text", ""))
                if not self._pano_dur.is_set():
                    self.call_from_thread(self.pano_geldi, sayfa)

    def pano_geldi(self, sayfa: dict):
        if self._pano_modu == "profil":
            if not m.profil_sayfasi_mi(sayfa):
                self.bildir("Kopyalanan içerik profil sayfası gibi görünmüyor.", "warning")
                return
            self.durum["profil_metni"] = sayfa["metin"]
            self.durum["profil_kaynak"] = f"pano ({len(sayfa['metin']):,} karakter)".replace(",", ".")
            self.pano_durdur()
            self.profil_kaynak_ciz()
            self.bildir("Profil panodan alındı.", baslik="Profil")
        elif self._pano_modu == "arama":
            self.sayfa_ekle(sayfa, kaynak="pano")
        elif self._pano_modu == "dogrula":
            self.dogrulama_geldi(sayfa)

    # ------------------------------------------------------------ 1 · profil

    @on(Select.Changed, "#amac")
    def _amac(self, e: Select.Changed):
        self.durum["amac"] = e.value
        for w in self.query(".amac-diger"):
            w.set_class(e.value != "__diger", "gizli")

    @on(Input.Changed, "#pdf")
    def _pdf(self, e: Input.Changed):
        yol = m.yol_temizle(e.value) if e.value.strip() else None
        if not yol or not yol.is_file():
            return
        try:
            self.durum["profil_metni"] = m.profil_dosyasi_oku(yol)
            self.durum["profil_kaynak"] = f"{yol.name} ({len(self.durum['profil_metni']):,} karakter)".replace(",", ".")
            if self._pano_modu == "profil":
                self.pano_durdur()
            self.profil_kaynak_ciz()
        except m.MotorHatasi as h:
            self.bildir(str(h), "error")

    @on(Input.Changed, "#cv")
    def _cv(self, e: Input.Changed):
        yol = m.yol_temizle(e.value) if e.value.strip() else None
        if not yol or not yol.is_file():
            return
        try:
            self.durum["cv_metni"] = m.profil_dosyasi_oku(yol, "CV")
            self.durum["cv_kaynak"] = f"{yol.name} ({len(self.durum['cv_metni']):,} karakter)".replace(",", ".")
            self.profil_kaynak_ciz()
        except m.MotorHatasi as h:
            self.bildir(str(h), "error")

    @on(Button.Pressed, "#pano-profil")
    def _pano_profil(self):
        self.pano_baslat("profil")
        self.bildir("Tarayıcıda kendi LinkedIn profil sayfanı aç ve Cmd+A, Cmd+C yap.", baslik="Panodan al")

    def profil_kaynak_ciz(self):
        k = self.durum["profil_kaynak"]
        self.query_one("#profil-kaynak", Static).update(
            self._kaynak_metni())

    def _kaynak_metni(self) -> Text:
        d = self.durum
        t = Text()
        if d["profil_kaynak"]:
            t.append(f"✓ Profil okundu: {d['profil_kaynak']}", style="green")
        else:
            t.append("LinkedIn profili verilmedi.", style="dim")
        t.append("\n")
        if d.get("cv_kaynak"):
            t.append(f"✓ CV okundu: {d['cv_kaynak']}", style="green")
        else:
            t.append("CV verilmedi (isteğe bağlı; LinkedIn'de olmayanları yapay zekâ CV'den öğrenir).", style="dim")
        return t

    @on(Button.Pressed, "#incele")
    def _incele(self):
        d = self.durum
        d["ad"] = self.query_one("#ad", Input).value.strip()
        d["amac_diger"] = self.query_one("#amac-diger", Input).value
        d["not"] = self.query_one("#not", TextArea).text
        if not d["ad"]:
            self.bildir("Adını yaz.", "warning")
            self.query_one("#ad").focus()
            return
        if not self.amac():
            self.bildir("Ne aradığını yaz.", "warning")
            return
        if not d["profil_metni"] and not d.get("cv_metni"):
            self.bildir("Profilini ya da CV'ni ver: dosyayı sürükle ya da Panodan al.", "warning")
            return
        self.profil_incele_is()

    @work(thread=True, exclusive=True, group="claude")
    def profil_incele_is(self):
        self.call_from_thread(self.mesgul, "profilin inceleniyor")
        try:
            sonuc = m.profili_incele(self.durum["profil_metni"], self.amac(), self.durum["not"], self.ayar,
                                      cv=self.durum.get("cv_metni", ""))
            self.call_from_thread(self.profil_hazir, sonuc)
        except m.MotorHatasi as e:
            self.call_from_thread(self.bildir, str(e), "error", m.yz_adi(self.ayar))
        finally:
            self.call_from_thread(self.mesgul, None)

    def profil_hazir(self, profil: dict):
        d = self.durum
        d["profil"] = profil
        d["temalar"] = []
        for t in profil.get("temalar", [])[: self.ayar["tema_sayisi"]]:
            self._tema_ekle_veri(t["ad"], t["sorgu"], t.get("neden", ""))
        self.profil_sonuc_ciz()
        self.temalar_ciz()
        self.arama_ciz()
        self.adimlari_ciz()
        self.kaydet()
        self.bildir("Profilin incelendi. Temalara geçebilirsin.", baslik="Hazır")

    def profil_sonuc_ciz(self):
        p = self.durum["profil"]
        md = self.query_one("#profil-sonuc", Markdown)
        if not p:
            md.add_class("gizli")
            self.query_one("#temalara", Button).add_class("gizli")
            return
        ilgi = " · ".join(p["ilgi_alanlari"])
        temalar = "\n".join(f"- **{t['ad']}**: {t.get('neden', '')}" for t in p.get("temalar", []))
        md.update(f"### {m.yz_adi(self.ayar)} seni böyle özetledi\n\n{p['ozet']}\n\n**İlgi alanları:** {ilgi}\n\n**Önerilen aramalar**\n\n{temalar}")
        md.remove_class("gizli")
        self.query_one("#temalara", Button).remove_class("gizli")

    @on(Button.Pressed, "#tema-yeniden")
    def _tema_yeniden(self):
        if not self.durum["profil_metni"] and not self.durum.get("cv_metni"):
            self.bildir("Profil ya da CV yok; Profil adımından ver.", "warning")
            return
        def bitti(evet: bool | None):
            if evet:
                self.profil_incele_is()
        self.push_screen(OnayEkrani("Temalar profiline, amacına ve notuna göre baştan önerilsin mi? "
                                    "Elle eklediğin ya da düzenlediğin temalar silinir.", "Yeniden öner", "Vazgeç"), bitti)

    @on(Button.Pressed, "#temalara")
    def _temalara(self):
        self.adima_git("temalar")

    # ------------------------------------------------------------ 2 · temalar

    def _tema_ekle_veri(self, ad: str, sorgu: str, neden: str = "") -> dict:
        self.durum["tema_sayac"] += 1
        t = {"id": self.durum["tema_sayac"], "ad": ad, "sorgu": sorgu, "neden": neden, "aktif": True}
        self.durum["temalar"].append(t)
        return t

    def temalar_ciz(self, imlec: int | None = None):
        t = self.query_one("#tema-tablo", DataTable)
        eski = t.cursor_row
        t.clear()
        for tema in self.durum["temalar"]:
            t.add_row(Text("●", style="green") if tema["aktif"] else Text("○", style="dim"),
                      Text(tema["ad"], style="" if tema["aktif"] else "dim"),
                      Text(tema["sorgu"], style="" if tema["aktif"] else "dim"),
                      Text(m.kisalt(tema.get("neden", ""), 60), style="dim"), key=str(tema["id"]))
        if self.durum["temalar"]:
            t.move_cursor(row=min(imlec if imlec is not None else eski, len(self.durum["temalar"]) - 1))

    def _secili_tema(self) -> dict | None:
        t = self.query_one("#tema-tablo", DataTable)
        if not self.durum["temalar"] or t.cursor_row is None:
            return None
        return self.durum["temalar"][min(t.cursor_row, len(self.durum["temalar"]) - 1)]

    def action_tema_degistir(self):
        tema = self._secili_tema()
        if tema:
            tema["aktif"] = not tema["aktif"]
            self.temalar_ciz()
            self.arama_ciz()
            self.adimlari_ciz()
            self.kaydet()

    def action_tema_duzenle(self):
        tema = self._secili_tema()
        if not tema:
            return

        def bitti(yeni: dict | None):
            if yeni:
                tema.update(yeni)
                self.temalar_ciz()
                self.arama_ciz()
                self.kaydet()
        self.push_screen(TemaEkrani(tema), bitti)

    def action_tema_ekle(self):
        def bitti(yeni: dict | None):
            if yeni:
                self._tema_ekle_veri(yeni["ad"], yeni["sorgu"], "Kendi araman")
                self.temalar_ciz(imlec=len(self.durum["temalar"]) - 1)
                self.arama_ciz()
                self.adimlari_ciz()
                self.kaydet()
        self.push_screen(TemaEkrani(), bitti)

    def action_tema_sil(self):
        tema = self._secili_tema()
        if tema:
            self.durum["temalar"].remove(tema)
            self.temalar_ciz()
            self.arama_ciz()
            self.adimlari_ciz()
            self.kaydet()

    @on(DataTable.RowSelected, "#tema-tablo")
    def _tema_enter(self):
        self.action_tema_duzenle()

    @on(Button.Pressed, "#tema-ekle")
    def _b_tema_ekle(self):
        self.action_tema_ekle()

    @on(Button.Pressed, "#tema-duzenle")
    def _b_tema_duzenle(self):
        self.action_tema_duzenle()

    @on(Button.Pressed, "#tema-sil")
    def _b_tema_sil(self):
        self.action_tema_sil()

    @on(Button.Pressed, "#aramaya")
    def _aramaya(self):
        self.adima_git("arama")

    # ------------------------------------------------------------ 3 · arama

    def _aktif_temalar(self) -> list[dict]:
        return [t for t in self.durum["temalar"] if t["aktif"]]

    def arama_ciz(self):
        t = self.query_one("#arama-tablo", DataTable)
        eski = t.cursor_row
        t.clear()
        for tema in self._aktif_temalar():
            sayfalar = [s for s in self.durum["sayfalar"] if s.get("tema_id") == tema["id"]]
            linkler = len(set().union(*(s["linkler"] for s in sayfalar))) if sayfalar else 0
            aktif = self.durum["aktif_tema"] == tema["id"]
            durum = (Text("● açık", style="green") if aktif
                     else Text("✓ tamam", style="green") if len(sayfalar) >= 2
                     else Text(f"{len(sayfalar)} sayfa", style="yellow") if sayfalar else Text("bekliyor", style="dim"))
            t.add_row(Text("▶" if aktif else ""), Text(tema["ad"]), str(len(sayfalar)), str(linkler), durum, key=str(tema["id"]))
        if t.row_count:
            t.move_cursor(row=min(eski, t.row_count - 1))

    def _imlecteki_arama(self) -> dict | None:
        aktifler = self._aktif_temalar()
        t = self.query_one("#arama-tablo", DataTable)
        if not aktifler:
            return None
        return aktifler[min(t.cursor_row, len(aktifler) - 1)]

    def gunluk(self, mesaj: str, stil: str = ""):
        saat = time.strftime("%H:%M:%S")
        satir = Text(f"{saat}  ", style="dim")
        satir.append(tus(mesaj), style=stil)
        self.query_one("#arama-log", RichLog).write(satir)

    def arama_ac(self, tema: dict):
        self.durum["aktif_tema"] = tema["id"]
        if self.deneme:
            dosyalar = sorted(m.ORNEK.glob("arama-*.html"))
            i = [x["id"] for x in self._aktif_temalar()].index(tema["id"])
            if i < len(dosyalar):
                self.gunluk(f"Deneme modu: tarayıcı yerine örnek sayfa yüklendi ({dosyalar[i].name})", "magenta")
                self.sayfa_ekle(m.sayfa_dosyasi_oku(dosyalar[i]), kaynak="örnek")
            else:
                self.gunluk("Deneme modu: bu arama için örnek sayfa yok.", "magenta")
            self.arama_ciz()
            return
        taban, sorun = m.taban_url(self.ayar)
        if sorun or not self.ag_sahibi():
            self.bildir("Önce kurulum: ağ sahibinin adı ve arama yöntemi (F2).", "warning")
            self.action_kurulum()
            return
        webbrowser.open(m.arama_url(taban, tema["sorgu"]))
        self.gunluk(f"“{tema['ad']}” tarayıcıda açıldı. Sonuç sayfasında Cmd+A, Cmd+C yap.", "bold")
        self.arama_ciz()
        self.kaydet()

    def sayfa_ekle(self, sayfa: dict, kaynak: str):
        tema = next((t for t in self.durum["temalar"] if t["id"] == self.durum["aktif_tema"]), None) \
            or self._imlecteki_arama()
        if not tema:
            self.gunluk("Önce tablodan bir arama aç.", "yellow")
            return
        if sayfa["ozet"] in self._pano_goruldu or any(s["ozet"] == sayfa["ozet"] for s in self.durum["sayfalar"]):
            self.gunluk("Bu sayfa zaten alınmıştı, atlandı.", "dim")
            return
        if m.bos_sonuc_sayfasi_mi(sayfa):
            self.gunluk(f"“{tema['ad']}” aramasında LinkedIn hiç sonuç bulamadı. Temayı Enter ile düzenleyip terimleri "
                        "azalt ya da genelleştir, veya N ile sıradaki aramaya geç.", "yellow")
            self.bildir("Bu aramada sonuç yok: temayı sadeleştir ya da sıradakine geç.", "warning", "LinkedIn")
            return
        if not m.sonuc_sayfasi_mi(sayfa):
            self.gunluk("Kopyalanan içerik LinkedIn arama sonucu gibi görünmüyor, alınmadı.", "yellow")
            return
        self._pano_goruldu.add(sayfa["ozet"])
        self.durum["sayfalar"].append({**sayfa, "tema": tema["ad"], "tema_id": tema["id"]})
        n = sum(1 for s in self.durum["sayfalar"] if s["tema_id"] == tema["id"])
        self.gunluk(f"✓ “{tema['ad']}”: {n}. sayfa alındı ({len(sayfa['linkler'])} profil linki, {kaynak})", "green")
        self.arama_ciz()
        self.yan_ciz()
        self.kaydet()

    @on(DataTable.RowSelected, "#arama-tablo")
    def _arama_enter(self):
        tema = self._imlecteki_arama()
        if tema:
            self.arama_ac(tema)

    @on(Button.Pressed, "#ac")
    def _b_ac(self):
        self._arama_enter()

    def action_sonraki_arama(self):
        aktifler = self._aktif_temalar()
        if not aktifler:
            return
        ids = [t["id"] for t in aktifler]
        i = ids.index(self.durum["aktif_tema"]) + 1 if self.durum["aktif_tema"] in ids else 0
        if i >= len(aktifler):
            self.bildir("Bütün aramalar açıldı. Hazırsan: Kişileri bul ve sırala.")
            return
        self.query_one("#arama-tablo", DataTable).move_cursor(row=i)
        self.arama_ac(aktifler[i])

    @on(Button.Pressed, "#sonraki")
    def _b_sonraki(self):
        self.action_sonraki_arama()

    def action_dosya_ekle(self):
        def bitti(yol: str | None):
            if not yol:
                return
            try:
                if self.durum["aktif_tema"] is None and self._imlecteki_arama():
                    self.durum["aktif_tema"] = self._imlecteki_arama()["id"]
                self.sayfa_ekle(m.sayfa_dosyasi_oku(m.yol_temizle(yol)), kaynak="dosya")
            except m.MotorHatasi as e:
                self.bildir(str(e), "error")
        self.push_screen(DosyaEkrani(), bitti)

    @on(Button.Pressed, "#dosya-ekle")
    def _b_dosya(self):
        self.action_dosya_ekle()

    @on(Button.Pressed, "#sirala")
    def _b_sirala(self):
        if not self.durum["sayfalar"]:
            self.bildir("Henüz sayfa alınmadı. Bir aramayı aç ve sonuç sayfasını kopyala.", "warning")
            return
        self.sirala_is(ayikla=True)

    @work(thread=True, exclusive=True, group="claude")
    def sirala_is(self, ayikla: bool):
        d = self.durum
        try:
            if ayikla:
                def ilerleme(i, n):
                    if i == 0:
                        self.call_from_thread(
                            self.gunluk, f"{len(d['sayfalar'])} sayfa {n} parçada okunuyor; parçalar aynı anda "
                            f"(en fazla 3) gönderiliyor. Parça başı 30–90 sn sürebilir.", "bold")
                    else:
                        self.call_from_thread(self.gunluk, f"  ✓ parça {i}/{n} okundu", "green")
                    self.call_from_thread(self.ilerleme_ayarla, i, n + 1,
                                          f"Adım 1/2 · kişiler ayıklanıyor: {i}/{n} parça tamam")
                d["adaylar"] = m.kisileri_cikar(d["sayfalar"], self.ayar, ilerleme)
                self.call_from_thread(self.gunluk, f"{len(d['adaylar'])} farklı kişi bulundu. Şimdi sıralanıyor…", "bold")
                if not d["adaylar"]:
                    self.call_from_thread(self.bildir, "Sayfalarda kişi bulunamadı. Arama sonuç sayfasını mı kopyaladın?", "warning")
                    return
            self.call_from_thread(self.mesgul, f"Adım 2/2 · {len(d['adaylar'])} kişi sana göre sıralanıyor "
                                  "(isimler gönderilmiyor)", not ayikla)
            sonuc = m.sirala(d["adaylar"], d["profil"], self.amac(), {**self.ayar, "yontem": self._yontem()}, self.ag_sahibi())
            self.call_from_thread(self.sonuc_hazir, sonuc)
        except m.MotorHatasi as e:
            self.call_from_thread(self.bildir, str(e), "error", m.yz_adi(self.ayar))
        finally:
            self.call_from_thread(self.mesgul, None)

    def sonuc_hazir(self, sonuc: list[dict]):
        if not sonuc:
            self.bildir("Güçlü bir eşleşme çıkmadı. Temaları değiştirip tekrar dene.", "warning")
            return
        self.durum["sonuc"] = sonuc
        gecerli = {k["anahtar"] for k in sonuc}
        self.durum["secili"] = [a for a in self.durum["secili"] if a in gecerli]
        self.sonuclar_ciz()
        self.adima_git("sonuclar")
        self.bildir(f"{len(sonuc)} kişi sıralandı. Boşluk ile seç.", baslik="Hazır")

    # ------------------------------------------------------------ 4 · sonuçlar

    def _talep(self) -> dict[str, set]:
        return {} if self.deneme else m.talep_haritasi(self.durum["ad"])

    def sonuclar_ciz(self):
        t = self.query_one("#sonuc-tablo", DataTable)
        eski = t.cursor_row
        t.clear()
        talep = self._talep()
        limit = self.ayar["kisi_limiti"]
        for k in self._gorunen():
            sec = k["anahtar"] in self.durum["secili"]
            diger = len(talep.get(k["anahtar"], ()))
            puan_stil = "bold green" if k["puan"] >= 80 else "yellow" if k["puan"] >= 60 else "dim"
            t.add_row(Text("✓", style="bold green") if sec else Text("·", style="dim"),
                      Text(str(k["puan"]), style=puan_stil), Text(k["ad_soyad"], style="bold" if sec else ""),
                      Text(m.kisalt(k["baslik"], 26)),
                      Text(m.TIP_KISA.get(k.get("tip", ""), ""), style="cyan"),
                      self._ortak_hucre(k),
                      Text(f"{diger}{' ⚠' if diger >= limit else ''}" if diger else "", style="yellow"),
                      key=k["anahtar"])
        if t.row_count:
            t.move_cursor(row=min(eski, t.row_count - 1))
        self.secim_sayac_ciz()
        self.detay_ciz()

    def _gorunen(self) -> list[dict]:
        """Tip filtresine göre tabloda görünen sonuçlar (sıra korunur)."""
        f = self.durum.get("tip_filtre", "")
        return [k for k in self.durum["sonuc"] if not f or k.get("tip") == f]

    @on(Select.Changed, "#tip-filtre")
    def _tip_filtre(self, e: Select.Changed):
        self.durum["tip_filtre"] = "" if e.value == "hepsi" else e.value
        if self.durum["sonuc"]:
            self.sonuclar_ciz()
            if not self._gorunen():
                self.bildir("Bu tipte kimse çıkmadı. Daha çok kişi için Ayarlar'dan kişi sayısını artırıp "
                            "Yeniden sırala, ya da bu tipe uygun bir tema ekleyip ara.", "warning")

    def _ag_durumu(self, k: dict) -> str:
        return m.ag_durumu(k, self.ag_sahibi(), self._yontem())

    def _yontem(self) -> str:
        return "ortak" if self.deneme else self.ayar.get("yontem", "liste")  # deneme sayfaları ortak bağlantı biçiminde

    def _ortak_mu(self, k: dict) -> bool:
        return self._ag_durumu(k) == "evet"

    def _ortak_hucre(self, k: dict) -> Text:
        d = self._ag_durumu(k)
        if d == "evet":
            return Text("✓", style="bold green")
        if d == "hayir":
            return Text("✗", style="red")
        return Text("? D", style="yellow")

    def secim_sayac_ciz(self):
        n, ust = len(self.durum["secili"]), self.ayar["max_secim"]
        self.query_one("#secim-sayac", Static).update(
            Text(f"Seçili: {n}/{ust}  ·  Boşluk: seç · O: profili aç · D: doğrula · ↑↓: gez",
                 style="green" if n else ""))

    def _imlecteki_kisi(self) -> dict | None:
        t = self.query_one("#sonuc-tablo", DataTable)
        s = self._gorunen()
        return s[min(t.cursor_row, len(s) - 1)] if s else None

    def detay_ciz(self):
        k = self._imlecteki_kisi()
        md = self.query_one("#detay-md", Markdown)
        if not k:
            md.update("")
            return
        diger = self._talep().get(k["anahtar"], set())
        satirlar = [f"## {k['ad_soyad']}", f"**{k['baslik']}**"]
        if k.get("konum"):
            satirlar.append(f"📍 {k['konum']}")
        ortak, n = k.get("ortak", []), k.get("ortak_sayi", 0)
        durum = self._ag_durumu(k)
        if durum == "evet":
            kaynak = " (doğrulandı)" if k.get("dogrulama") == "evet" else ""
            satirlar.append(f"✅ **{self.ag_sahibi()}** bu kişiyle bağlantılı{kaynak}.")
        elif durum == "hayir":
            satirlar.append(f"❌ **{self.ag_sahibi()}** bu kişinin bağlantısı değil; tanıştırma isteyemezsin.")
        else:
            satirlar.append(tus(f"❔ Ağ sahibi kartta görünmüyor, \"ve N diğer\" içinde olabilir. **D** ile doğrula: "
                                "ortak bağlantılar sayfası onun adıyla açılır, sen Cmd+A, Cmd+C yaparsın."))
        if ortak or n:
            ek = f" (+{n - len(ortak)})" if n > len(ortak) else ""
            satirlar.append(f"**Ortak bağlantılar:** {', '.join(ortak) or '-'}{ek}")
        if k.get("tip") in m.KISI_TIPLERI:
            satirlar.append(f"**Kişi tipi:** {m.KISI_TIPLERI[k['tip']][0]}")
        satirlar += [f"**Puan:** {k['puan']}/100 · **Arama:** {k.get('tema') or '-'}",
                     f"### Neden\n{k['neden']}", f"### İlk soru\n{k['soru']}"]
        if diger:
            satirlar.append(f"> ⚠ Bu kişiyi {len(diger)} kullanıcı daha seçti: {', '.join(sorted(diger))}")
        if k.get("url"):
            satirlar.append(f"`{k['url']}`")
        md.update("\n\n".join(satirlar))

    @on(DataTable.RowHighlighted, "#sonuc-tablo")
    def _kisi_vurgu(self):
        self.detay_ciz()

    @on(DataTable.RowSelected, "#sonuc-tablo")
    def _kisi_enter(self):
        self.action_secim_degistir()

    def action_secim_degistir(self):
        k = self._imlecteki_kisi()
        if not k:
            return
        secili = self.durum["secili"]
        if k["anahtar"] in secili:
            secili.remove(k["anahtar"])
        elif len(secili) >= self.ayar["max_secim"]:
            self.bildir(f"En fazla {self.ayar['max_secim']} kişi seçebilirsin. Ağ sahibinin zamanı sınırlı.", "warning")
            return
        else:
            if self._ag_durumu(k) == "hayir":
                self.bildir(f"{k['ad_soyad']} ağ sahibinin bağlantısı değil; ondan tanıştırma isteyemezsin.", "warning")
                return
            secili.append(k["anahtar"])
            if not self._ortak_mu(k):
                self.bildir(f"{k['ad_soyad']} seçildi ama ağ sahibinin bağlantısı olduğu henüz belli değil. "
                            "D ile doğrula.", "warning")
        self.durum["kaydedildi"] = False
        self.sonuclar_ciz()
        self.adimlari_ciz()
        self.yan_ciz()
        self.kaydet()

    def action_profil_ac(self):
        k = self._imlecteki_kisi()
        if not k or not k.get("url"):
            self.bildir("Bu kişinin profil linki yok.", "warning")
        elif self.deneme:
            self.bildir("Deneme modunda kişiler uydurma, profil açılmıyor.")
        else:
            webbrowser.open(k["url"])

    # ------------------------------------------------------------ ağ sahibi doğrulaması

    def action_dogrula(self):
        k = self._imlecteki_kisi()
        if k and self._ag_durumu(k) != "?":
            # imleçteki kişi zaten belli: sıradaki doğrulanmamış kişiye geç
            t = self.query_one("#sonuc-tablo", DataTable)
            sira = next((i for i, x in enumerate(self._gorunen()) if self._ag_durumu(x) == "?"), None)
            if sira is None:
                self.bildir("Listede doğrulanacak kişi kalmadı: herkesin durumu belli.", baslik="Doğrulama")
                return
            t.move_cursor(row=sira)
            k = self._gorunen()[sira]
        if not k:
            return
        if self.deneme:
            self.bildir("Deneme modunda kişiler uydurma; doğrulama gerçek LinkedIn sayfasıyla yapılır.")
            return
        url = m.dogrulama_url(k, self.ag_sahibi())
        self._dogrulanan = k["anahtar"]
        if url:
            webbrowser.open(url)
            self.bildir(f"{k['ad_soyad']}: ortak bağlantılar sayfası {self.ag_sahibi()} adıyla açıldı. "
                        "Sayfa yüklenince Cmd+A, Cmd+C yap.", baslik="Doğrula")
        elif k.get("url"):
            webbrowser.open(k["url"])
            self.bildir(f"{k['ad_soyad']} profilinde \"ortak bağlantı\" yazısına tıkla, açılan aramada "
                        f"\"{m.ad_parcalari(self.ag_sahibi())}\" yaz, sonra Cmd+A, Cmd+C yap.", baslik="Doğrula", sure=15)
        else:
            self.bildir("Bu kişinin linki yok, doğrulanamıyor.", "warning")
            return
        self.pano_baslat("dogrula")

    def dogrulama_geldi(self, sayfa: dict):
        anahtar = getattr(self, "_dogrulanan", None)
        k = next((x for x in self.durum["sonuc"] if x["anahtar"] == anahtar), None)
        if not k:
            self.pano_durdur()
            return
        sonuc = m.dogrulama_sonucu(sayfa, self.ag_sahibi())
        if sonuc is None:
            self.bildir("Sayfadan anlaşılamadı. Sayfa tam yüklenince tekrar Cmd+A, Cmd+C yap; liste uzunsa arama "
                        f"kutusuna \"{m.ad_parcalari(self.ag_sahibi())}\" yaz.", "warning", "Doğrula")
            return
        for x in self.durum["sonuc"] + self.durum["adaylar"]:
            if x["anahtar"] == anahtar:
                x["dogrulama"] = sonuc
        self.pano_durdur()
        if sonuc == "evet":
            self.bildir(f"✓ {k['ad_soyad']}, {self.ag_sahibi()} ile bağlantılı.", baslik="Doğrulandı")
        else:
            if anahtar in self.durum["secili"]:
                self.durum["secili"].remove(anahtar)
            self.bildir(f"✗ {k['ad_soyad']}, {self.ag_sahibi()} ile bağlantılı değil; seçimden çıkarıldı.",
                        "warning", "Doğrulandı")
        kalan = sum(1 for x in self.durum["sonuc"] if self._ag_durumu(x) == "?")
        if kalan:
            self.bildir(f"{kalan} kişi daha doğrulanabilir: D ile sıradakine geç.", baslik="Doğrulama")
        self.durum["kaydedildi"] = False
        self.sonuclar_ciz()
        self.yan_ciz()
        self.kaydet()

    @on(Button.Pressed, "#dogrula")
    def _b_dogrula(self):
        self.action_dogrula()

    @on(Button.Pressed, "#sec")
    def _b_sec(self):
        self.action_secim_degistir()

    @on(Button.Pressed, "#profil-ac")
    def _b_profil_ac(self):
        self.action_profil_ac()

    @on(Button.Pressed, "#yeniden")
    def _b_yeniden(self):
        self.sirala_is(ayikla=False)

    @on(Button.Pressed, "#mesaja")
    def _mesaja(self):
        if not self.durum["secili"]:
            self.bildir("Önce en az bir kişi seç (Boşluk).", "warning")
            return
        self.mesaj_hazirla()
        self.adima_git("mesaj")

    # ------------------------------------------------------------ 5 · mesaj

    def _secili_kisiler(self) -> list[dict]:
        harita = {k["anahtar"]: k for k in self.durum["sonuc"]}
        return [harita[a] for a in self.durum["secili"] if a in harita]

    def mesaj_hazirla(self):
        d = self.durum
        secili = self._secili_kisiler()
        d["mesaj"] = m.mesaj_olustur(d["ad"], self.ag_sahibi(), d["profil"], self.amac(), secili)
        self.mesaj_ciz()

    def mesaj_ciz(self):
        self.query_one("#mesaj-metni", TextArea).text = self.durum["mesaj"]
        sorular = "\n".join(f"- **{k['ad_soyad']}**: {k['soru']}" for k in self._secili_kisiler())
        self.query_one("#sorular-md", Markdown).update(f"**Görüşme için ilk sorular**\n\n{sorular}")
        self.query_one("#kayit-durum", Static).update(
            Text("✓ Kaydedildi", style="green") if self.durum["kaydedildi"] else "")

    @on(TextArea.Changed, "#mesaj-metni")
    def _mesaj_degisti(self, e: TextArea.Changed):
        self.durum["mesaj"] = e.text_area.text

    @on(Button.Pressed, "#kopyala")
    def _kopyala(self):
        m.panoya_yaz(self.query_one("#mesaj-metni", TextArea).text)
        self.bildir("Mesaj panoya kopyalandı. WhatsApp ya da LinkedIn mesajına yapıştırabilirsin.")

    @on(Button.Pressed, "#kaydet")
    def _kaydet(self):
        d = self.durum
        metin = self.query_one("#mesaj-metni", TextArea).text
        ilk_kez = not d["kaydedildi"]
        dosya = m.secimleri_kaydet(d["ad"], self.ag_sahibi(), metin, self._secili_kisiler(),
                                   kayda_yaz=ilk_kez and not self.deneme, deneme=self.deneme)
        d["kaydedildi"] = True
        self.kaydet()
        self.query_one("#kayit-durum", Static).update(Text(f"✓ Kaydedildi → {dosya}", style="green"))
        ek = " Seçimlerin ortak kayda eklendi." if ilk_kez and not self.deneme else ""
        self.bildir(f"Kaydedildi: {dosya.name}.{ek}", baslik="Kaydet")

    @on(Button.Pressed, "#yeni")
    def action_yeni(self):
        def cevap(evet: bool | None):
            if evet:
                self.sifirla()
        self.push_screen(OnayEkrani("Oturum temizlenip baştan başlansın mı? Kaydedilmiş seçimler silinmez."), cevap)

    # ------------------------------------------------------------ oturum

    def sifirla(self, deneme: bool = False):
        self.pano_durdur()
        if not self.deneme:
            m.oturum_sil()
        self.deneme = deneme
        self.durum = self._bos_durum()
        self.durum["deneme"] = deneme
        self._pano_goruldu.clear()
        self.query_one("#ad", Input).value = ""
        self.query_one("#pdf", Input).value = ""
        self.query_one("#cv", Input).value = ""
        self.query_one("#not", TextArea).text = ""
        self.query_one("#amac", Select).value = m.AMACLAR[0]
        self.query_one("#arama-log", RichLog).clear()
        self.profil_kaynak_ciz()
        self.profil_sonuc_ciz()
        self.temalar_ciz()
        self.arama_ciz()
        self.sonuclar_ciz()
        self.sub_title = self._alt_baslik()
        self.adima_git("profil", zorla=True)

    def deneme_baslat(self):
        self.sifirla(deneme=True)
        d = self.durum
        d["ad"] = "Deneme Kullanıcı"
        d["profil_metni"] = (m.ORNEK / "profil-ornek.txt").read_text(encoding="utf-8")
        d["profil_kaynak"] = "örnek profil (uydurma)"
        self.query_one("#ad", Input).value = d["ad"]
        self.query_one("#amac", Select).value = m.AMACLAR[1]
        self.profil_kaynak_ciz()
        self.yan_ciz()
        self.bildir("Deneme modu: uydurma profil yüklendi. 'Profilimi incele' ile başla. "
                    "Arama adımında tarayıcı yerine örnek sayfalar yüklenir.", baslik="Deneme modu", seviye="information")

    def oturumu_yukle(self, oturum: dict):
        self.durum = {**self._bos_durum(), **oturum}
        d = self.durum
        self._pano_goruldu = {s["ozet"] for s in d["sayfalar"]}
        self.query_one("#ad", Input).value = d["ad"]
        self.query_one("#not", TextArea).text = d["not"]
        self.query_one("#amac", Select).value = d["amac"] if d["amac"] in m.AMACLAR or d["amac"] == "__diger" else m.AMACLAR[0]
        self.query_one("#amac-diger", Input).value = d["amac_diger"]
        self.query_one("#tip-filtre", Select).value = d.get("tip_filtre", "") or "hepsi"
        if any(") AND (" in tm.get("sorgu", "") for tm in d["temalar"]):
            self.bildir("Bu oturumdaki bazı temalar LinkedIn'de sonuç vermeyen AND'li biçimde. Temalar adımında "
                        "↻ Yeniden öner'e bas ya da o temaları düzenle.", "warning", "Temalar", sure=15)
        self.profil_kaynak_ciz()
        self.profil_sonuc_ciz()
        self.temalar_ciz()
        self.arama_ciz()
        if d["sonuc"]:
            self.sonuclar_ciz()
        if d["secili"] and d["mesaj"]:
            self.mesaj_ciz()
        self.adima_git(d["adim"], zorla=True)
        self.bildir("Oturum yüklendi.")


def kontrol():
    """Arayüzsüz kurulum kontrolü."""
    print("Ağ Süzgeci: kontrol\n")
    ayar = m.ayar_oku()
    c = m.claude_durum()
    if c["acik"]:
        print(f"✓ Claude Code oturumu açık ({c['yontem']}, {c['abonelik']})")
    else:
        print("· Claude Code oturumu yok → claude auth login")
    x = m.codex_durum()
    if x["acik"]:
        print(f"✓ ChatGPT (Codex CLI) oturumu açık ({x['yontem']})")
    else:
        print("· ChatGPT (Codex CLI) oturumu yok → codex login")
    secili = m.yz_adi(ayar)
    if not (x if m.saglayici(ayar) == "codex" else c)["acik"]:
        print(f"✗ Seçili yapay zekâ ({secili}) kullanılamıyor → oturum aç ya da suzgec içinde F4 · Ayarlar")
    print(f"✓ Yapay zekâ: {m.model_etiketi(ayar)}")
    if MAC:
        print("✓ Pano okunabiliyor" if m.pano_sayac().isdigit() else "✗ Pano okunamadı (macOS gerekli)")
    else:
        print("✓ Pano okunabiliyor" if m.pano_sayac().isdigit() else
              "✗ Pano okunamadı (pano izleme yalnızca macOS ve Windows'ta çalışır; sayfayı kaydedip F ile ekle)")
    _, sorun = m.taban_url(ayar)
    if not ayar["ag_sahibi"] or sorun:
        print(f"✗ Kurulum eksik ({sorun or 'ağ sahibinin adı yok'}) → suzgec açıp F2 · Kurulum")
    else:
        print(f"✓ Ağ sahibi: {ayar['ag_sahibi']} · yöntem: {m.YONTEMLER[ayar.get('yontem', 'ortak')]}")
    print(f"✓ Seçim kaydı: {len(m.kaydi_oku())} satır")
    print(f"  Veri klasörü: {m.VERI}")


def main():
    if WINDOWS:  # çıktı yönlendirilince eski kod sayfası ✓ gibi karakterlerde hata vermesin
        for akis in (sys.stdout, sys.stderr):
            try:
                akis.reconfigure(errors="replace")
            except (AttributeError, ValueError):
                pass
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "kontrol":
        kontrol()
    elif arg in ("--surum", "--version", "-v"):
        print(f"suzgec {__version__}")
    elif arg in ("--yardim", "--help", "-h"):
        print(__doc__)
    elif arg:
        print(f"Bilinmeyen komut: {arg}\n{__doc__}")
        sys.exit(2)
    else:
        m.veri_hazirla()
        AgSuzgeci().run()


if __name__ == "__main__":
    main()
