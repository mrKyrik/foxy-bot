# I18N-3: Kullanıcı Deneyimi — Dil Seçimi Akışı Araştırması

> Görev: t_21377804 (I18N-3) · Belge: `docs/night-shift/i18n-research/03-ux-dil-secimi.md`
> Kapsam: Kullanıcıya dil seçtirme yöntemleri ve kafa karışıklığı riskleri.
> Bu bir **araştırma belgesidir**; ürün kodu değiştirilmedi. Öneriler §7'de toplanmıştır.
> Tarih: 2026-12-12

## 0. Tasarım başkenti ve mevcut durum

**Tasarım başkenti (tüm I18N kartları için sabit):**

- Tüm komut adları (prefix + slash) **İngilizce** kalacak; açıklamalar ve bot
  yanıtları kullanıcının dilinde olacak. Komut adı yerelleştirilmez
  (`name_localizations` kullanılmaz); yerelleştirme yalnızca
  `description_localizations` ve yanıt metinlerinde olur.
- Dil çözümleme zinciri: **kullanıcı tercihi** (`/language` ile seçer)
  > **sunucu varsayılan dili** (admin seçer) > **İngilizce**.
- Slash komutlarında `interaction.locale`, kullanıcının dil tercihine
  kaydedilebilir.

**Bu worktree tabanında (ec321a4) doğrulanmış mevcut durum:**

- `interaction.locale` / `guild_locale` kodu hiçbir yerde kullanılmıyor;
  `name_localizations` / `description_localizations` da yok
  (`docs/slash-migration/SUPERVISOR.md` P2-8: "Yerelleştirme (locale) yok").
  Yani dil seçimi akışı tamamen yeni eklenecek; geriye dönük çakışma riski yok.
- Mevcut slash komut adları hâlen yer yer Türkçe (`/komut-kapat`,
  `/form_olustur` …). Bunların İngilizceye dönüşümü slash göç kartlarının
  kapsamındadır; bu belge yalnızca "kullanıcıya dil seçtirme" katmanını çözer.
  Örneklerdeki İngilizce komut adları (`balance`, `daily`, `leaderboard`,
  `rank`, `ping`, `userinfo` …) kodda zaten İngilizce olan gerçek adlardır
  (`Commands/economy.py:582,754,2341`, `Commands/leveling.py:753`,
  `Commands/utils.py`).
- Buton/select UX deseni hazır: `HelpPagesView`
  (`main.py:70-246`) 120 sn `timeout`, sahiplik kontrolü
  (`interaction_check`, `main.py:150-157` — başkası tıklayınca ephemeral
  ret mesajı) ve `on_timeout`'ta mesaj silme kullanıyor. `ModConfirmView`
  ve setup görünümleri de aynı sahiplik desenini izliyor
  (`Commands/administration/moderation.py:1429ff`, `setup.py:22ff`).
  Dil seçimi görünümleri bu desenin aynısını izlemeli; yeni desen icat edilmez.
- **`f.tur` bu tabanda yok.** Onboarding turu, GRUP-6G kartında
  (`Commands/onboarding.py` + `HelpTourView`, `/tur` slash komutu) planlandı.
  §2'deki öneriler o planın üstüne yazılmıştır; tur kartı uygulanmadan
  §2'deki akış tur içine işlenemez (bağımlılık notu).

**Çözümleme kuralı (önerilen, tüm bölümlerde ortak):**

```
çözümlenen dil =
  1. kullanıcı tercihi (kayıtlı, source='user' — /language veya turdan)
  2. sunucu varsayılan dili (kayıtlı, guild ayarı)
  3. slash ise interaction.locale (desteklenen dile eşlenirse)
  4. prefix ise geçici: en (locale prefix'te mevcut değildir)
  5. İngilizce (varsayılan)
```

Not: 3. madde zincire "otomatik kayıt" olarak değil, **öneri** olarak girer
(§1). Kayıtlı kullanıcı tercihinin üstüne locale asla sessizce yazılmaz.

---

## 1. (a) İlk slash kullanımında tek tıklı dil önerisi

### Yöntem

Kullanıcının kayıtlı dil tercihi yokken ve `interaction.locale`
(desteklenen bir dile eşlenip) çözümlenen dilden farklıysa, komutun normal
yanıtının **yanına** ephemeral, tek seferlik bir öneri eklenir:

> **Senaryo A1 — Türkçe istemcili kullanıcı, ilk `/balance` kullanımı**
> *(sunucu varsayılanı İngilizce, kullanıcı tercihi yok, `interaction.locale = "tr"`)*
>
> Bot `/balance` yanıtını normal verir (mevcut dilde). Altına yalnızca
> kullanıcıya görünen ephemeral bir satır:
>
> ```
> 💬 Bu sunucuda bot İngilizce konuşuyor. Türkçe mi konuşalım?
> [ Türkçe kullan ]  [ Hayır, böyle kalsın ]
> ```
>
> - `[Türkçe kullan]` → tercih `tr`, source=`locale-prompt` olarak kaydedilir;
>   ephemeral mesaj "Tamam, bundan sonra Türkçe konuşacağım." olarak
>   güncellenir (mesaj yeni dilde + eski dilde tek satır, §4).
> - `[Hayır, böyle kalsın]` → `locale_prompt_dismissed` işaretlenir; bir daha
>   gösterilmez. Kullanıcı her zaman `/language` ile değiştirebilir.

### Avantajlar

- Sıfır kurulum sürtünmesi: kullanıcının hiçbir şey bilmesine gerek yok,
  istemci dili zaten biliniyor.
- Komut yanıtı engellenmez; öneri asenkron eklenir. Kullanıcı görmezden
  gelirse işi aksamaz.
- Tek tık = düşük hata olasılığı; yazı yazma (modal/input) gerekmez.

### Riskler ve kafa karışıklığı noktaları

| Risk | Açıklama | Önlem |
|---|---|---|
| `locale` ≠ dil tercihi | İstemci dili, kullanıcının botla konuşmak istediği dilden farklı olabilir (örn. Discord'u İngilizce kullanan ama Türkçe sunucuda olan kullanıcı; ortak/paylaşılan hesap). | Sessiz kaydetme yerine **tek tıklı onay** istenir. Öneri, kayıtlı tercihe dönüşür. |
| Tekrarlı rahatsız etme | Her komutta öneri gösterilirse kullanıcı kaçar. | Kullanıcı başına **bir kez**; kabul/red sonrası tekrar yok. Kalıcı "red" bayrağı gerekir (sorgu: kullanıcı tercihi tablosunda `locale_prompt_seen_at`). |
| Sunucu varsayılanıyla çakışma | Sunucu admin'i Türkçe varsayılan seçmişse ve kullanıcının istemcisi İngilizceyse, bot Türkçe yanıt verirken İngilizce önerisi göstermek anlamsızdır. | Öneri yalnızca `locale != çözümlenen dil` **ve** kullanıcı tercihi yoksa gösterilir; sunucu varsayılanı zaten kullanıcının locale'iyle aynıysa öneri çıkmaz. |
| Desteklenmeyen locale | Discord locale'leri (`de`, `es-ES`, `pt-BR` …) desteklenen dil kümesi dışındaysa öneri anlamsızlaşır. | Yalnızca desteklenen dillere eşlenen locale'lerde öneri gösterilir; diğerlerinde sessizce İngilizceye düşülür. |
| Ephemeral + komut çakışması | Komut zaten ephemeral yanıt veriyorsa ikinci ephemeral mesaj teknik olarak ayrıca gönderilmelidir (followup). | Öneri, komutun kendi yanıtı bitirildikten sonra ayrı bir ephemeral followup olarak gönderilir; komut akışı bekletilmez. |
| Herkese açık kanalda tıklama | Öneri ephemeral olduğu için başkası göremez/tıklayamaz. Yine de `HelpPagesView` deseniyle sahiplik kontrolü eklenir. | `interaction_check`: yalnızca komutu çağıran tıklayabilir. |

### Öneri

**Uygula — ama sessiz kaydetme yapma, tek tıklı onayla.** Kart başlığındaki
"otomatik alınıp kaydedilebilir" ihtimali çalışır, fakat yanlış kayıt
kullanıcıyı kendi dilinde olmayan bir bota kilitler ve düzeltme yolu
(`/language`) kullanıcının aklında yokken kaos yaratır (§4). Tek tıklı onay
aynı kolaylığı verir, riski kaldırır. Ek koşullar:

1. Yalnızca ilk slash (veya ilk birkaç) sırasında; kullanıcı başına tek kez.
2. Komutun asıl yanıtı **önce** ve eksiksiz verilir; öneri onu kesmez,
   geciktirmez.
3. Reddedilirse bir daha sorulmaz. Kabul, ret ve gösterim zamanları kullanıcı
   tercihine kaydedilir (ileride "90 günde bir tekrar sor" kararı istenirse
   veri hazır olur).
4. Prefix komutlarında locale yoktur; bu yöntem yalnızca slash için geçerlidir.
   Prefix-only kullanıcıya dil, tur (§2) veya `/language` (§3) üzerinden ulaşır.
5. Öneri metni iki dilli olur: ilk satır kullanıcının *önerilen* dilinde
   (Türkçe kullanıcıya üst satır Türkçe), altında İngilizce karşılığı —
   böylece yanlış eşlemede bile kullanıcı neye tıkladığını anlar.

---

## 2. (b) `f.tur` / `/tur` içinde dil seçimi adımı

### Yöntem

Tur, kullanıcının **kendi isteğiyle** açtığı rehber olduğu için dil seçimi
için en güvenli yüzeydir: kullanıcı yardıma gelmiş, soru sormaya hazırdır.
Ancak tur sayfaları bir dilde yazılmak zorunda — turu hangi dilde açacağımız
klasik tavuk-yumurta sorunu.

### Önerilen akış (tur deseni, adım önerisi)

Turun ilk ekranı **iki dilli minimal bir kapı** olur; metin çevrilmez,
endonym etiketli iki büyük buton konur:

> **Senaryo B1 — tercihi olmayan kullanıcı `/tur` açar**
>
> ```
> 👋 Kumiho'ya hoş geldin! Önce dilini seç / Pick your language:
>
> [ 🇹🇷 Türkçe ]   [ 🇬🇧 English ]
>
> (İstersen geçebilirsin — dili sonra /language ile değiştirebilirsin.
>  Skip for now — you can change it later with /language.)
> ```
>
> - Butona tıklayanın dili kaydedilir (source=`tour`), tur tıklanan dilde
>   devam eder: "Harika! Şimdi sana komutları gezdireyim…"
> - `[Geç / Skip]` → tur varsayılan (çözümlenen) dilde devam eder; kayıt
>   yapılmaz, bir daha sorulmaz (tara §1'deki bayrakla birleştirilir).
> - Kayıtlı tercihi olan kullanıcı turu açarsa kapı ekranı gösterilmez;
>   tur doğrudan onun dilinde başlar. İstersen tur sonuna küçük bir
>   "Dili değiştir: [Türkçe] [English]" satırı eklenebilir — zorunlu adım değil.

### Avantajlar

- Kullanıcı turu zaten "beni yönlendir" niyetiyle açar; dil sorusu aklına
  yatkındır, sürpriz değildir.
- Buton etiketleri endonym (`Türkçe`, `English`) olduğu için **hiçbir dilde
  çevrilmesi gerekmez** — herkes kendi dil adını tanır.
- Tur ileride yeni kullanıcı akışının (onboarding) parçası olursa dil seçimi
  doğal ilk adım olur; ayrıca sorulmuş olur.

### Riskler

| Risk | Açıklama | Önlem |
|---|---|---|
| Tur açılmadan dil sorulamaz | Tura hiç uğramayan kullanıcıya ulaşılmaz. | Tur tek kanal değildir: §1 (slash önerisi) ve §3 (`/language`) paralel çalışır. Tur, üçüncü temas noktasıdır. |
| Zorunlu adım hissi | Tur başında bloklayan dil sorusu, kısa turu uzatır. | `[Geç]` butonu aynı satırda, aynı büyüklükte; geçince tekrar sorulmaz. |
| Desteklenen dil sayısı artarsa | 2 dilden fazlası buton satırına sığmaz. | Başlangıçta tr/en varsayılır; dil sayısı 5'i aşarsa §3'teki select desenine geçilir (aynı buton kümesi orada tasarlandı). |
| İkili metin bakımı | Kapı ekranı metni iki dilli elle yazılır. | Tek ekranlık sabit metin; çeviri JSON'ına geçme aşamasında `welcome.pick_language` anahtarı olarak taşınır. |

### Öneri

**Uygula — tur kapısı olarak, kayıtlı tercihi olana değil `Skip`'li.**
Tur kartı (GRUP-6G) bunu bir sonraki adımda işleyebilecek şekilde tasarla:
tur görünümüne opsiyonel `language_gate=True` parametresi; görünüm, kapı
ekranını yalnızca `user_pref is None` ise gösterir. Tur kartı henüz
kullanıma girmeden bu belge §2'yi uygulayacak kod yazılmaz (bağımlılık).

---

## 3. (c) `/language` komutu — butonlu tasarım

### Yöntem

Kalıcı, bulması kolay ve her zaman çalışır tek komut. Slash + prefix çift
biçimde (`/language`, `f.language`) sunulur; komut adı başkenti gereği
İngilizcedir (mevcut Türkçe slash adlarının İngilizceye göçüyle uyumlu
tek kalıcı istisna değil, kuralın ilk örneği olur).

### Tasarım

> **Senaryo C1 — kullanıcı `/language` çağırır** *(ephemeral, yalnızca çağıran görür)*
>
> ```
> 🌐 Dilin / Your language
> Şu an: Türkçe (tercihin) · Sunucu varsayılanı: İngilizce
>
> [ 🇹🇷 Türkçe ✅ ]  [ 🇬🇧 English ]  [ Sıfırla / Reset ]
> ```
>
> - Mevcut dil butonu `✅` işaretli ve **disabled** (tekrar tıklanmaz).
> - `[Sıfırla / Reset]` kullanıcı tercihini siler; çözümleme sunucu
>   varsayılanına (yoksa İngilizceye) düşer. Metinde açıkça yazılır:
>   "Tercihin silindi; artık bu sunucunun varsayılanı geçerli."
> - Seçim yapılınca ephemeral mesaj yeni dilde güncellenir; ilk satıra
>   eski dilde tek satırlık teyit eklenir (§4 geçiş döneminde iki dillilik).
> - 120 sn'de `on_timeout` → butonlar disable edilir (desen: `main.py:241-246`,
>   fark: burada mesaj silinmez, yalnızca devre dışı bırakılır; kullanıcı
>   `/language`'ı yeniden çağırabilir).

**Buton mu select mi?** Desteklenen dil sayısı ≤ 5 ise **buton satırı**,
değilse select menü. Başlangıç kümesi tr+en (2 dil) olduğundan butonlar
her kullanımda görünür ve tıklama sayısı birdir. Select desenine geçiş
Türkçe placeholder ile ("Dil seç…") yapılabilir; tasarıma şimdiden not düşülür.

**Yazı ile seçim yok.** Kullanıcıdan `tr` / `en` yazması istenmez —
yanlış yazım (`turkce`, `turkish`) ikinci bir hata yüzeyidir. Butonlar
endonym etiketli olduğundan dili okuyamayan bile kendi dil adını bulur.

### Sunucu varsayılanı (admin tarafı)

Zincirin 2. halkası admin komutu gerektirir; aynı görünümün yönetici sürümü:

```
> **Senaryo C2 — admin `/language` çağırır, "sunucu varsayılanı" satırına tıklar**
>
> [Bu sunucunun varsayılanı: 🇬🇧 English]  [değiştir]
> ```
>
- Yalnızca `manage_guild` yetkisiyle görünür; yetkisiz kullanıcıda satır hiç
  gösterilmez (kullanıcı `/language`'ı herkes kullanabilir — kendi tercihi
  kendisine özeldir).
- Değişiklik **onay adımlı** olur: "Bu sunucuda tercihi olmayan herkes
  Türkçe görecek. Emin misin?" `[Evet, Türkçe yap]` `[Vazgeç]`
  (desen: `ModConfirmView`, `moderation.py:1429`).
- Kalıcı panel olmaması için komut çağrısıyla açılıp kapanan ephemeral
  görünüm yeterlidir; sunucu ayarı kalıcı kayıt olur.

### Riskler

| Risk | Önlem |
|---|---|
| Başkası butona tıklayıp başkasının dilini değiştirir | Görünüm ephemeral + `interaction_check` sahipliği (`main.py:150-157` deseni). |
| `/language` bilinmiyor | Bilinmezlik hata mesajlarından değil, §1 ve §2 temas noktalarından çözülür. Ayrıca yanlış dildeki her bot yanıtının footer'ında `/language — dili değiştir` ipucu (§4). |
| Komut adı Türkçe aranırsa bulunamaz | Slash autocomplete'te Türkçe *açıklama* görünür (§5); komut adı İngilizce kalır ama açıklama dili öğretir. Prefix tarafında yazım-hatası önerisi ("bunu mu demek istediniz: `f.language`") aynı işi yapar. |
| Global slash slotu (+1) | `/language` 100 global limitine sayılır. Prefix biçimi (`f.language`) slot harcamaz; slash'ın keşfedilebilirliği için değer. Slot bütçesi diğer I18N/slash kartlarıyla birlikte FINAL-4'te sayılır. |

### Öneri

**Uygula — tek kanonik dil değiştirme yüzeyi olarak.** Tüm öneri akışları
(§1, §2) nihai olarak buraya bağlanır; "dili değiştir" ipucu her yerde
`/language` adını gösterir. Sunucu varsayılanı aynı komutun yetkili
satırından yönetilir.

---

## 4. (d) Yanlış seçimde kolay değiştirme

### Temel ilke

Yanlış dil seçimi ölümcül değildir ve kullanıcının kendini kilitlemesi
**imkânsız** olmalıdır. Bunun üç teknik dayanağı var:

1. `/language` komut adı her dilde aynıdır (İngilizce) — kullanıcı yanlış
   dilde bile komutu ezbere çağırabilir.
2. Dil butonları endonym etiketlidir — dilini okuyamayan kullanıcı bile
   kendi dil adını bulur (örn. bot yanlışlıkla Almanca konuşuyorsa
   `Türkçe` butonu yine "Türkçe" yazar).
3. Slash autocomplete açıklamaları kullanıcının *Discord istemci* dilinde
   yerelleştirilebilir (§5) — bot dilinden bağımsız çalışır.

### Akış

> **Senaryo D1 — kullanıcı yanlışlıkla İngilizce seçer (Türkçe istemeli)**
>
> 1. `/language` teyidi iki dilli gelir:
>    ```
>    ✅ Language set to English.
>    ✅ Dil İngilizce olarak ayarlandı. Değiştirmek için /language yaz.
>    ```
>    Kullanıcı Türkçe satırı okuyup hatayı anında fark eder.
> 2. Teyit mesajında tek tıklık geri alma butonu durur:
>    `[↩️ Önceki dile dön / Switch back]` — 120 sn içinde geçerli.
> 3. Kaçırırsa sonraki ilk bot yanıtının footer'ında / ephemeral dipnotta:
>    `— dili değiştirmek için /language` ipucu (kalıcı footer değil,
>    yanlış-seçim sonrası ilk bir-iki yanıtta; sonsuz ipucu gürültü olur).

Ek kurallar:

- **Değiştirme komutu her zaman açık, cooldown'suz.** Kullanıcı arka arkaya
  deneyebilir; bot buna direnmez. (Küçük anti-spam notu: yalnızca ephemeral
  yanıtlar üretildiğinden kanal kirliliği yoktur.)
- **Sıfırla seçeneği** (§3) kullanıcıya "tercihi sil, sunucudakine dön"
  çıkışı verir — yanlış seçimden kurtulmanın en kısa yolu budur.
- **Sessiz locale kaydı yapılmaz** (§1): yanlış kayıt zaten onay adımıyla
  engellenir; engellenemeyen tek yanlış-kayıt yolu tur kapısıdır, orada da
  `[Geç]` ve iki dilli teyit aynı korumayı sağlar.
- Dilsel geçiş anında bot yanıtları **bir süre iki dilli** kalır:
  teyit mesajı ve ilk yardım/özet yanıtında eski+yeni dil alt alta.
  Bu, "bot bozuldu" hissini engeller.

### Kafa karışıklığı riskleri

| Risk | Önlem |
|---|---|
| Kullanıcı dili değiştirdiğini fark etmez (yanıt dili değişir ama ne olduğunu anlamaz) | Her değişiklik yüksek görünürlüklü ephemeral teyitle duyurulur; teyit iki dillidir. |
| Yanlış dilde kalan kullanıcı `/language`'ı bilmez | `/help` ve turda dil değiştirme yolu öğretilir (§5); yanlış dilde bile `/language` adı değişmez. |
| Paylaşılan hesapta başkası dili değiştirir | Tercih kullanıcı hesabına bağlıdır; mağdur `/language` + `[Sıfırla]` ile iki tıkta eski haline döner. |

---

## 5. (e) Türkçe kullanıcıya İngilizce komut adı öğretme

### Sorun

Başkenta göre `/balance` sonsuza dek `/balance` kalacak; Türkçe kullanıcı
iletişim kutusuna `bakiye` yazma eğilimindedir. Öğretme yükü komut **adında**
değil, kullanıcının komutu *gördüğü* üç yüzeydedir:

1. **Slash autocomplete** (Discord istemcisi): komut adı İngilizce görünür ama
   `description_localizations` sayesinde açıklaması kullanıcının dilinde
   görünür. Kullanıcı `/` yazıp `ba` yazdığında `/balance` + "Bakiyeni gösterir"
   satırını görür — ad akılda kalır.
2. **Yardım** (`MyHelp` / `/tur`): her komut iki biçimde ve Türkçe açıklamayla
   listelenir. Mevcut desen buna hazır: örn. `Commands/forums.py` kullanım
   satırları `{prefix}forum olustur <isim> • /forum olustur isim:<ad>` çiftini
   zaten gösterir (adlar İngilizceleşince aynı çift İngilizce adlarla sürer).
3. **Yazım hatası önerisi**: prefix'te `f.bakiye` yazan kullanıcıya
   "bunu mu demek istediniz: `f.balance`" — mevcut fuzzy öneri deseni
   (UX-A kapsamı) dil eğitimine de hizmet eder.

### Örnek öğretme tablosu (tur / yardımda kullanılacak biçim)

| Türkçe niyet | İngilizce komut | Yardımda görüneceği biçim |
|---|---|---|
| Bakiyem kaç? | `f.balance` · `/balance` | "`balance` — Bakiyeni ve sıralamanı gösterir" |
| Günlük ödülü al | `f.daily` · `/daily` | "`daily` — Her gün ücretsiz para al" |
| Sıralamam ne? | `f.rank` · `/rank` | "`rank` — Seviye ve XP kartın" |
| En iyiler kim? | `f.leaderboard` · `/leaderboard` | "`leaderboard` — Sunucu sıralaması" |
| Bot çalışıyor mu? | `f.ping` · `/ping` | "`ping` — Botun yanıt hızını ölçer" |
| Dilimi değiştir | `f.language` · `/language` | "`language` — Botun dilini seç" |

(Adlar kodda mevcut İngilizce komutlardır; tablo öğretme biçiminin örneğidir,
komut envanteri çıkarmak bu kartın kapsamı değildir.)

### Kural önerileri

- **Türkçe alias eklenmez.** `bakiye` → `balance` alias'ı pratik görünür,
  ancak başkenti ihlal eder (komut adı iki dilli olur), her komutta alias
  bakımı ve autocomplete kirliliği yaratır. Eğitim, açıklamalardan yapılır;
  alias ancak kullanıcı testinde autocomplete'ün yetmediği kanıtlanırsa
  ayrıca tartışılır.
- **Açıklama yerelleştirmesi zorunlu alan olur:** yeni slash komutu,
  `description_localizations`'ta en az tr+en içermeden kabul edilmez
  (P2-8 bulgusu kapanış şartı). Autocomplete'te Türkçe açıklama, İngilizce
  adı öğretmenin ana aracıdır.
- **Tur örnekleri eşli gider:** turda her komut "Türkçe gloss + İngilizce ad"
  çiftiyle tanıtılır (§2'deki B1 akışının devamı). Örnek: "`f.balance` yaz,
  bakiyeni görürsün."
- **Parametre adları da İngilizce** kalır (`user:` yerine `kullanici:` yok);
  parametre açıklamaları yerelleştirilir — autocomplete kullanıcıya
  parametreyi Türkçe anlatır ama adı İngilizce bırakır.
- Prefix tarafında kullanıcı `f.bakiye` yazarsa fuzzy öneri
  "`f.balance` mı demek istediniz?" diye karşılık verir — bu mesaj da
  kullanıcının dilinde olur. Kullanıcı komut adını öğrenerek yanlışından
  döner; bu bir hata değil, öğretme anıdır.

### Riskler

| Risk | Önlem |
|---|---|
| Kullanıcı İngilizce adı hiç öğrenemez, botu bırakır | Autocomplete + yardım + fuzzy öneri üçlüsü; hiçbirinde isim ezberi gerekmez, hepsi "görerek seçme"dir. |
| İstemci dili İngilizce ama kullanıcı Türkçe istiyor | `description_localizations` istemci dilini izler; Türkçe isteyen İngilizce-istemcili kullanıcı açıklamaları İngilizce görür — ama yanıt dili `/language` ile Türkçe olur. Küçük tutarsızlık, kabul edilebilir; asıl kanal bot yanıtıdır. |
| Karışık TR/EN geçmişi (`/komut-kapat` dönemi) | Göç kartları adları İngilizceye çevirirken yardım metinleri aynı anda güncellenir; kullanıcıya "komutlar yenilendi, adlar artık İngilizce ama açıklamalar Türkçe" geçiş notu `/tur` ve yardımda verilir. |

---

## 6. Yöntem karşılaştırma özeti

| Yöntem | Temas anı | Sürtünme | Yanlış-seçim riski | Riskin panzehiri |
|---|---|---|---|---|
| (a) Locale önerisi | İlk slash | Çok düşük (tek tık) | Orta (locale ≠ tercih) | Onay adımı; sessiz kayıt yok |
| (b) Tur kapısı | `/tur` açılışı | Düşük (`Skip` var) | Düşük | İki dilli kapı + geçme hakkı |
| (c) `/language` butonları | Kullanıcı isteği | Düşük (tek komut) | Düşük | Endonym butonlar + Sıfırla |
| (d) Geri alma zinciri | Değişiklik anı | Çok düşük | — | İki dilli teyit + geri-al butonu |
| (e) Ad öğretme | Sürekli (autocomplete/yardım) | Yok | Yok | Açıklama yerelleştirmesi |

Hiçbiri tek başına yeterli değildir; üç temas noktası (a/b/c) birbirini
tamamlar, (d) hepsinin emniyet kemeridir, (e) uzun vadede komut adı
bilinmezliğini çözer.

---

## 7. Önerilen akış (sentez)

1. **Çözümleme:** kullanıcı tercihi > sunucu varsayılanı > bilinmiyorsa
   İngilizce. Slash'ta `interaction.locale` desteklenen dile eşlenirse
   yalnızca *aday* olarak tutulur.
2. **İlk slash temasında** (§1): tercihi olmayan kullanıcıya, komut yanıtı
   verildikten sonra tek tıklı ephemeral dil önerisi. Kabul = kayıt
   (source=`locale-prompt`), ret = bir daha sorma.
3. **Turda** (§2): tercihi olmayana iki dilli kapı; seçim veya `Skip`.
   Tercihi olana kapı gösterilmez.
4. **Kanonik yol** (§3): `/language` (ve `f.language`) her zaman butonlu,
   ephemeral, sahiplik korumalı; içinde *kendi dilini değiştir* +
   *sıfırla* + (yetkiliyse) *sunucu varsayılanını değiştir* seçenekleri.
5. **Değişiklik güvenliği** (§4): her değişiklik iki dilli teyit +
   geri-al butonu; `/language` cooldown'suz; yanlış dilde bile komut adı
   ve buton endonym'leri değişmez.
6. **Öğretme** (§5): tüm slash açıklamaları `description_localizations`
   ile tr+en; yardım ve tur her komutu Türkçe gloss + İngilizce ad çiftiyle
   gösterir; prefix yazım hatası önerisi aynı dili konuşur.
7. **Kayıt modeli (uygulama kartına not):** kullanıcı tercihi tek satır —
   `user_id, lang, source, locale_prompt_seen_at, updated_at`;
   sunucu varsayılanı guild ayarlarına `default_lang` kolonu. Bu belge
   şema tasarlamaz; alanlar yalnızca akışların ihtiyaç duyduğu kadarıyla
   listelenmiştir (bayraklar §1/§2'nin "bir daha sorma" şartındandır).

### Sahibine açık sorular

1. Başlangıç dil kümesi yalnızca **tr+en** mi? (Buton tasarımı §3 buna göre;
   küme büyürse select desenine geçiş gerekir.)
2. Locale önerisi kapalıyken bile kendi kendine mi kaydedilsin, yoksa §1'deki
   **tek tıklı onay** mı? (Öneri: onay.)
3. Reddedilen locale önerisi hiç tekrar sorulmasın mı, yoksa örn. 90 gün
   sonra bir kez mi? (Öneri: hiç; `/language` her zaman kapıdadır.)
4. Sunucu varsayılanı admin ekranı bu kartın mı, setup panel kartının mı
   kapsamına girsin? (Öneri: `/language` satırı bu kartta, panel entegrasyonu
   setup kartında.)

---

## 8. Doğrulama notları

- Bu belge doc-only bir araştırmadır; ürün kodu, şema ve test çalıştırılmadı.
- Dayanaklar: `main.py:70-246` (HelpPagesView deseni),
  `docs/slash-migration/SUPERVISOR.md` P2-8 (locale altyapısı yok),
  `Commands/administration/moderation.py:1429` (onay görünümü deseni),
  `Commands/forums.py` kullanım satırları (çift biçim gösterme deseni),
  mevcut İngilizce komut adları (`Commands/economy.py:582,754,2341`,
  `Commands/leveling.py:753`, `Commands/utils.py` slash adları).
- `f.tur` referansı GRUP-6G planına dayanır; bu tabanda `Commands/onboarding.py`
  henüz yoktur (§0 bağımlılık notu).
