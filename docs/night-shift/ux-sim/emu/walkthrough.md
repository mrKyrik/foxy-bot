# EMU-UI walkthrough — web arayüzü (DC sohbet görünümü)

## Ne geldi

`docs/night-shift/ux-sim/emu/index.html` — tek dosya, harici bağımlılık yok (CSS+JS inline).
Discord koyu teması: sol sunucu/kanal paneli, orta mesaj akışı, alt mesaj kutusu.

Özellikler:

- **Persona seçici** (açılışta): `persona_id` serbest metin + hazır çipler
  (admin / moderator / member / newbie / tester) ve `locale` select'i (tr/en/de/fr).
  Başlat → `POST /api/session`. Hatalı/boş persona'da buton disabled, hata kartın altında gösterilir.
- **Kanal listesi**: guild adı, `channels` (# ad + topic tooltip), aktif kanal başlığı + topic,
  roller (varsa hap şeklinde).
- **Mesaj akışı**: avatar (isimden üretilen renk) + isim + BOT rozeti + zaman damgası,
  çok satırlı içerik (XSS-safe escape ile).
- **Embed kartları**: title / description / fields (name-value, tek alanda tek sütun) / footer,
  sol kenar vurgu çizgisi.
- **Butonlar**: embed altında (ve mesaj seviyesinde gelirse) tıklanabilir;
  style → primary/secondary/success/danger/link renk eşlemesi; `disabled` durumu gerçekten
  disabled + soluk görünür. Tıklama → `POST .../act {"type":"button","button_id":...}`.
- **Select'ler**: placeholder'lı açılır liste; seçim → `{"type":"select","select_id":...,"values":[...]}`.
- **Mesaj kutusu**: textarea, Enter gönderir (Shift+Enter satır atlar), yazı yoksa gönder butonu disabled.
  Gönderim → `{"type":"message","content":...}`.
- **Modal (savunma)**: Sözleşmedeki `modal_submit` akışı için STATE'de modal tanımı yok;
  buton nesnesinde `modal_id` veya `modal:{id,title,fields:[{id,label}]}` gelirse küçük form açılır
  ve `{"type":"modal_submit","modal_id":...,"values":{...}}` gönderilir. Gelmezse hiç tetiklenmez.
- **State yenileme**: her aksiyondan dönen `state` anında render + 2 sn'de bir
  `GET /api/session/{id}/state` polling (sekme gizliyken atlanır, içerik değişmediyse re-render yok).
- **Session linki**: sol altta `?session_id=...` URL'si + Kopyala butonu; link açılınca oturum
  sürdürülür (`GET state`), oturum yoksa persona seçiciye düşülür. Ayrıca Transcript görüntüleyici
  ve "Yeni oturum" butonu var.
- **Kanal filtresi (savunma)**: STATE mesajlarında `channel_id` varsa tıklanan kanala göre filtrelenir;
  yoksa tüm mesajlar görünür (sözleşmedeki STATE'de `channel_id` yok — davranış buna göre ayarlı).
- **Hata bandı**: sunucuya ulaşılamazsa üstte kırmızı bant (poll 2 sn'de bir tekrar dener).

## Manager entegrasyon notu (EMU-CORE)

- Bu kart `server.py`'ye **dokunmadı**. `index.html` statik servis edilecek şekilde yazıldı:
  API çağrıları aynı origin'e (`location.origin`) göreli yapılır; sayfa `file://` açılırsa
  `http://127.0.0.1:8799`'a gider.
- Entegrasyon: EMU-CORE `server.py`'sinde `GET /` (ve istenirse `/index.html`) → bu dosyanın
  baytları, `Content-Type: text/html; charset=utf-8`. API zaten aynı port (8799) üzerinde,
  ek CORS gerekmez.
- Persona listesi sözleşmede sabit değil: gerçek persona id'leri EMU-CORE'da netleşince
  sayfadaki datalist/çipler (`#persona-list`, `#persona-chips`) güncellenebilir;
  serbest metin girişi her id'yi kabul ettiği için engel değil.

## Manuel doğrulama (yapıldı — 2026-12-13)

Repo dışı geçici bir mock sunucuyla (sabit sözleşmenin aynısı: session/state/act/transcript,
embed'li + disabled butonlu + select'li örnek state, index.html'i `/`'de sunar) gerçek
tarayıcıda (taze profil, 127.0.0.1:8799):

1. Sayfa açıldı → persona seçici kartı geldi. `member` + `tr` ile Başlat'a basıldı.
2. `POST /api/session` → 201, oturum açıldı; kanal listesi (genel/yardim), guild adı,
   roller ve session linki (`?session_id=fc74e7a0c1f7`) render edildi.
3. Bot mesajı + embed kartı (title/description/2 field/footer) doğru basıldı.
4. Butonlar: `help:page:2` aktif, `help:page:0` **disabled** (doğrulandı: `disabled=true`).
5. Mesaj kutusuna `f.help` yazıp Enter → kullanıcı mesajı + bot cevabı (yeni embed + `tur:next`
   yeşil butonu) akışa düştü.
6. `help:page:2` butonuna tıklandı → "Buton tiklandi: help:page:2" mesajı geldi.
7. Select'ten `en` seçildi → "Select secildi: ['en']" mesajı geldi.
8. Ekran görüntüsüyle layout kontrol edildi: sol panel / mesaj akışı / embed / composer
   bozukluk olmadan oturdu.

Not: Adım 5-7'deki metinler mock sunucunun ASCII cevaplarıdır; arayüzün kendi metinleri
Türkçe karakterlidir. Mock doğrulama sonrası kapatıldı; repo'da mock/server kodu bırakılmadı.

## EMU-CORE bağlanınca tekrar kontrol edilecekler

- [ ] Gerçek persona id'leriyle açılış (datalist/çip id'leri gerekirse güncellenir)
- [ ] Gerçek buton id'leri (tur-kararlı deterministik id'ler) ve disabled semantiği
- [ ] 2 sn polling altında canlı çok-turlu akış + transcript çıktısı
- [ ] Varsa modal_submit akışının gerçek modal tanımı şekli (STATE'e alan eklenirse UI uyarlanır)
