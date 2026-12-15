# G-Helper on Linux (Debian / Ubuntu)

ASUS dizüstü bilgisayarlar için Windows'taki **G-Helper** deneyimini ve arayüzünü Linux'a (Debian, Ubuntu, Pop!_OS, Linux Mint vb.) taşıyan resmi olmayan (unofficial) açık kaynak PyQt6 kontrol aracı.

> [!NOTE]
> Bu proje, [seerge/g-helper](https://github.com/seerge/g-helper) uygulamasının arayüzü ve kullanım mantığından esinlenilerek Linux çekirdeği ve masaüstü ortamları için sıfırdan Python + PyQt6 ile yazılmıştır. Resmi `seerge/g-helper` projesi değildir.

## Özellikler
- **Hibrit Donanım Arka Ucu:** Sistemde `asusctl` (`asusd`) / `supergfxctl` (`supergfxd`) servisleri çalışıyorsa onları kullanır; kurulu değilse doğrudan Linux çekirdeğindeki `asus-armoury`, `asus-nb-wmi`, `hwmon`, `power_supply` ve `leds` (`sysfs`) arayüzleriyle çalışır.
- **Performans Modları:** `Sessiz`, `Dengeli`, `Turbo` modları ve `powerprofilesctl` güç profili eşleştirmesi.
- **Fanlar + Güç (`Fans + Power`):** Etkileşimli 8 noktalı CPU / GPU / Mid fan eğrisi editörü, PL1/PL2/fPPT güç sınırları ve CPU Boost kontrolü.
- **GPU Modları:** `Eco`, `Standard`, `Ultimate` (MUX), pil/fiş durumuna göre otomatik geçiş yapan `Optimized` modu ve `GPU Uygulamalarını Durdur`.
- **Ekran:** X11 (`xrandr`) ve wlroots Wayland (`wlr-randr`) üzerinden `Otomatik` (pilde 60Hz, prizde maksimum Hz), `60Hz`, maksimum Hz (`kscreen-doctor` ile okuma desteği dahil) ve `Overdrive` (`panel_od`).
- **Klavye:** Aura modları (`Static`, `Breathe`, `Color Cycle`, `Rainbow`, `Strobe`), renk seçici, parlaklık, animasyon hızı ve `Fn-Kilidi`.
- **Pil Şarj Sınırı:** `%40 – %100` arası şarj limiti (`charge_control_end_threshold`) ve tek tıkla `%100` seçeneği.
- **Sistem Tepsisi & Tema:** GPU moduna göre renklenen sistem tepsisi ikonu, Koyu/Açık tema ve Türkçe / İngilizce dil desteği.

---

## Debian / Ubuntu Tabanlı Sistemlerde Kurulum

### Seçenek 1: `.deb` Paketi Oluşturup Kurma (Önerilen)
```bash
chmod +x build_deb.sh
./build_deb.sh
sudo apt install ./dist/ghelper-linux_0.1.0_all.deb
```
*(Kullanıcınız `plugdev` grubunda değilse `sudo usermod -aG plugdev $USER` çalıştırıp oturumu kapatıp açın; böylece şifre sormadan `sysfs` yazabilir.)*

### Seçenek 2: Kurulum Betiği ile Doğrudan Kurulum
```bash
chmod +x install.sh
./install.sh
```

### Çalıştırma
```bash
ghelper
# veya sistem tepsisinde simge olarak başlatmak için:
ghelper --minimized
```

---

## Testleri Çalıştırma
```bash
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests -v
```

---

## Teşekkür ve Referanslar
- [G-Helper](https://github.com/seerge/g-helper) — Arayüz tasarımı ve kullanıcı deneyimi ilhamı
- [asus-linux (`asusctl` / `supergfxctl`)](https://gitlab.com/asus-linux) — Linux ASUS WMI / D-Bus ekosistemi

## Lisans ve Sorumluluk Reddi
Bu proje **GNU General Public License v3.0 (GPL-3.0)** altında lisanslanmıştır; ayrıntılar için [LICENSE](LICENSE) dosyasına bakın.

"Asus", "ROG", "TUF" ve "Armoury Crate", **AsusTek Computer, Inc.** şirketine ait tescilli markalardır. Bu proje AsusTek Computer ile ilişkili değildir ve bu isimler yalnızca uyumluluk/bilgilendirme amacıyla kullanılmıştır.

YAZILIM "OLDUĞU GİBİ", AÇIK VEYA ZIMNİ HİÇBİR GARANTİ OLMAKSIZIN SUNULMAKTADIR. YANLIŞ KULLANIM SİSTEM KARARSIZLIĞINA VEYA DONANIM/YAZILIM SORUNLARINA YOL AÇABİLİR.
