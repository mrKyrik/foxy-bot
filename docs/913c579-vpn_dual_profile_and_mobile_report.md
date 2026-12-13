# Development Report: Kumiho Dual WireGuard & Sing-box Mobile VPN Architecture

**Date and Time:** September 30, 2026, 08:33:00 (+03:00)  
**Commit Reference:** `913c579`  
**Scope:** Bypassing School Network Restrictions (PC WSTunnel + Android Sing-box VLESS WebSocket)

---

## 1. Overview and Problem Definition
Due to UDP blocking (51820, 1194, etc.) and outbound traffic filtering encountered by the user on restrictive corporate networks such as Abdullah Gül University (AGÜ) and similar, direct WireGuard and OpenVPN connections could not be established. The goal was to build a modern architecture that runs with a single click on both PC and Android devices by hiding traffic behind standard HTTPS/WebSocket (Port 443) at school, while preserving high-speed pure UDP WireGuard performance at home.

---

## 2. Problems Solved on the PC Side and Final Architecture
1. **Kill-Switch Obstacle (Windows Filtering Platform):**
   * When the *"Block untunneled traffic (kill-switch)"* box in the WireGuard Windows interface was checked, the WFP bridge tool `wstunnel` was prevented from sending packets to the server (`144.24.243.224:443`) over the physical Wi-Fi.
   * By disabling this option, `wstunnel`'s physical internet egress was opened.
2. **Routing Loop Protection:**
   * In `Kumiho-Okul.conf`, the `AllowedIPs` list was subjected to CIDR splitting so as to exclude `144.24.243.224/32` (the server IP).
   * In this way, the WebSocket tunnel's TCP communication with the server was prevented from entering the tunnel, blocking the loop.
3. **Desktop Tools:**
   * `Baslat-Okul-Tuneli.bat` (automatic zombie wstunnel cleanup and the `timeout_sec=0` parameter for uninterrupted connection).
   * `Arka-Planda-Baslat.bat` (run in the background).
   * `Durdur-Okul-Tuneli.bat` (terminate the bridge with a single click).

---

## 3. Android / Mobile Architecture (Sing-box VLESS-over-WebSocket)
To eliminate the difficulty of running command-line tools in the background in the Android ecosystem, a direct **Sing-box**-compatible server-client architecture was built:

1. **Server Components:**
   * **sing-box v1.14.2 (linux-amd64):** Installed to `/usr/local/bin/sing-box`, enabled as a systemd service (`sing-box.service`).
   * **Inbound:** VLESS protocol, listening over WebSocket (`/kumiho-mobile`) on `127.0.0.1:10086`.
   * **Nginx Reverse Proxy:** The `/kumiho-mobile` location was added to the `kyrik.duckdns.org` 443 SSL block. It forwards incoming WebSocket traffic to the local sing-box service.
2. **Client Components:**
   * `Kumiho-Mobile-QR.png` created on the desktop.
   * `Kumiho-Mobile-Singbox.json` and `Kumiho-Mobile-Link.txt` profile files prepared.
   * The user can scan a single QR code to transfer the profile to Sing-box and, by tapping "Connect", route both TCP and UDP traffic as a full tunnel (TUN).

---

## 4. Verification and Test Results
* Nginx syntax and live WebSocket upgrade (`HTTP 101 Switching Protocols`) verified with local/remote tests.
* Syntax and routing verification of the client configuration with the sing-box v1.14 core passed successfully.
* After removing the kill-switch on the PC Windows client, uninterrupted data transfer over the tunnel was achieved.
