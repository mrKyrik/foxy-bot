# Bare-except dar dilimi: web/api voice sahiplik (t_589d9864)

## Kapsam
`web/api/main.py` — `delete_voice_room_force` (DELETE `/api/voice_rooms/{channel_id}`) ve
`kick_voice_room_user` (POST `/api/voice_rooms/{channel_id}/kick/{user_id}`) içindeki
1151, 1174, 1197 bare `except:` noktaları.

## Etki analizi (öncesi)
- İki endpoint de önce `private_voice_rooms.owner_id == req_user_id` kontrolü yapıyor;
  kontrol DB hatasında `is_owner=False` kalıp yetkisiz dönüyordu (fail-closed).
- Dashboard çağıranı tek noktada: `web/dashboard/src/components/RoomAdminPanel.jsx`
  (DELETE satır 38, kick satır 57). Yanıt sözleşmesi `data.success` / `data.error`
  alanlarına bakıyor — hata metinleri ve alanlar değişmedi.
- Dosyada logger altyapısı yok; hata loglama biçimi dosya geneli `print(...)`
  (örn. satır 154) olduğundan aynı biçim kullanıldı.

## Değişiklik
Üç bare `except:` → `except Exception as e:` + `print(...)` logu.
- 1151/1197 (sahiplik): hata durumunda akış aynı — `is_owner` False kalır, yetkisiz
  mesajı döner. Fark yalnızca hatanın loglanması. BaseException (KeyboardInterrupt vb.)
  artık yutulmayıp yayılır; normal DB hatalarının tamamı Exception alt sınıfı olduğundan
  fail-closed sözleşmesi korunur.
- 1174 (silme sonrası DB temizleme): davranış bu kartta KORUNDU — hata olsa bile
  `{"success": True, ...}` dönülüyor, yalnız hata loglanıyor.

## Ayrı kart notu (davranış değişikliği önerisi)
1174 noktasında Discord kanalı silinmiş ama DB satırı temizlenememişse kullanıcıya
"başarıyla silindi" deniyor; DB'de artık satır kalıyor. İstenirse ayrı kartta hata
durumunda `{"error": ...}` dönülmesi değerlendirilebilir; bu kartta sözleşme gereği
dokunulmadı.

## Doğrulama
- `python -m py_compile web/api/main.py tests/test_voice_owner_fail_closed.py` OK
- `grep -n "except:" web/api/main.py` → sonuç yok (dosya genelinde bare except 0)
- Yeni `tests/test_voice_owner_fail_closed.py`: bozuk (RuntimeError fırlatan) fake DB
  bağlantısıyla delete/kick yetkisiz dönüşü (2 test geçti). Discord çağrısına hiç
  ulaşılmıyor.
- SQL/Discord akışı değişmedi (diff yalnızca except blokları).
