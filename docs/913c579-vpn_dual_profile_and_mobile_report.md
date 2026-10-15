# Geliştirme Raporu: Kumiho Dual WireGuard & Sing-box Mobil VPN Mimarisi

**Tarih ve Saat:** 30 Eylül 2026, 08:33:00 (+03:00)  
**Commit Referansı:** `913c579`  
**Kapsam:** Okul Ağı Kısıtlamalarını Aşma (PC WSTunnel + Android Sing-box VLESS WebSocket)

---

## 1. Genel Bakış ve Problem Tanımı
Kullanıcının Abdullah Gül Üniversitesi (AGÜ) ve benzeri kısıtlayıcı kurumsal ağlarda karşılaştığı UDP engelleme (51820, 1194 vb.) ve giden trafik filtreleri nedeniyle, doğrudan WireGuard ve OpenVPN bağlantıları kurulamamaktaydı. Amaç, evde yüksek hızlı saf UDP WireGuard performansını korurken, okulda trafiği standart HTTPS/WebSocket (Port 443) arkasına gizleyerek hem PC hem Android cihazlarda tek tıkla çalışan modern bir mimari kurmaktı.

---

## 2. PC Tarafında Çözülen Sorunlar ve Nihai Mimari
1. **Kill-Switch Engeli (Windows Filtering Platform):**
   * WireGuard Windows arayüzündeki *"Tünellenmemiş trafiği engelle (kill-switch)"* kutucuğu işaretli olduğunda, WFP köprü aracı olan `wstunnel`'in fiziksel Wi-Fi üzerinden sunucuya (`144.24.243.224:443`) paket göndermesini engelliyordu.
   * Bu seçenek devre dışı bırakılarak `wstunnel`'in fiziksel internet çıkışı açıldı.
2. **Yönlendirme Döngüsü (Routing Loop) Koruması:**
   * `Kumiho-Okul.conf` içerisinde `AllowedIPs` listesi `144.24.243.224/32` (sunucu IP'si) hariç tutulacak şekilde CIDR parçalamasına tabi tutuldu.
   * Bu sayede WebSocket tünelinin sunucuyla olan TCP iletişimi tünel içine girmeyerek döngü engellendi.
3. **Masaüstü Araçları:**
   * `Baslat-Okul-Tuneli.bat` (otomatik zombi wstunnel temizliği ve kesintisiz bağlantı için `timeout_sec=0` parametresi).
   * `Arka-Planda-Baslat.bat` (arka planda çalıştırma).
   * `Durdur-Okul-Tuneli.bat` (tek tıkla köprüyü sonlandırma).

---

## 3. Android / Mobil Mimari (Sing-box VLESS-over-WebSocket)
Android ekosisteminde arka planda komut satırı araçları çalıştırma zorluğunu ortadan kaldırmak için doğrudan **Sing-box** uyumlu sunucu-istemci mimarisi kuruldu:

1. **Sunucu Bileşenleri:**
   * **sing-box v1.14.2 (linux-amd64):** `/usr/local/bin/sing-box` konumuna yüklendi, systemd servisi olarak etkinleştirildi (`sing-box.service`).
   * **Inbound:** VLESS protokolü, `127.0.0.1:10086` üzerinde WebSocket (`/kumiho-mobile`) ile dinliyor.
   * **Nginx Reverse Proxy:** `kyrik.duckdns.org` 443 SSL bloğuna `/kumiho-mobile` konumu eklendi. Gelen WebSocket trafiğini yerel sing-box servisine aktarıyor.
2. **İstemci Bileşenleri:**
   * Masaüstüne `Kumiho-Mobile-QR.png` oluşturuldu.
   * `Kumiho-Mobile-Singbox.json` ve `Kumiho-Mobile-Link.txt` profil dosyaları hazırlandı.
   * Kullanıcı tek bir QR kod taramasıyla profili Sing-box'a aktarıp "Connect" diyerek hem TCP hem UDP trafiğini tam tünel (TUN) olarak yönlendirebilir.

---

## 4. Doğrulama ve Test Sonuçları
* Nginx sözdizimi ve canlı WebSocket yükseltmesi (`HTTP 101 Switching Protocols`) yerel/uzak testlerle doğrulandı.
* sing-box v1.14 çekirdeği ile istemci konfigürasyonunun sözdizimi ve yönlendirme doğrulaması başarıyla geçti.
* PC Windows istemcisi üzerinde kill-switch kaldırıldıktan sonra tünel üzerinden kesintisiz veri aktarımı sağlandı.
