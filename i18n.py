"""Localization strings for G-Helper Linux (Turkish and English)."""

from __future__ import annotations

import locale
import os


STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "G-Helper",
        "performance_mode": "Performance Mode",
        "silent": "Silent",
        "balanced": "Balanced",
        "turbo": "Turbo",
        "fans_power": "Fans + Power",
        "gpu_mode": "GPU Mode",
        "eco": "Eco",
        "standard": "Standard",
        "ultimate": "Ultimate",
        "optimized": "Optimized",
        "stop_gpu_apps": "Kill GPU Apps",
        "laptop_screen": "Laptop Screen",
        "auto_mode": "Auto",
        "overdrive": "Overdrive",
        "miniled": "Multizone",
        "keyboard": "Laptop Keyboard",
        "color": "Color",
        "extra": "Extra",
        "fn_lock": "Fn-Lock",
        "battery_limit": "Battery Charge Limit",
        "charge_full_once": "100%",
        "run_on_startup": "Run on Startup",
        "quit": "Quit",
        "open": "Open G-Helper",
        "on_battery": "On Battery",
        "plugged_in": "Plugged in",
        "charging": "Charging",
        "discharging": "Discharging",
        "full": "Full",
        "fan_curves": "Fan Curves",
        "apply_fan_curve": "Apply Custom Fan Curve",
        "reset": "Factory",
        "power_limits": "Power Limits",
        "apply_power_limits": "Auto-apply Power Limits",
        "power_mode": "Linux Power Profile",
        "cpu_pl1": "CPU Sustained (PL1 / SPL)",
        "cpu_pl2": "CPU Slow Boost (PL2 / sPPT)",
        "cpu_fppt": "CPU Fast Boost (fPPT)",
        "cpu_boost": "CPU Boost",
        "apply": "Apply",
        "close": "Close",
        "aura_static": "Static",
        "aura_breathe": "Breathe",
        "aura_cycle": "Color Cycle",
        "aura_rainbow": "Rainbow",
        "aura_strobe": "Strobe",
        "aura_slow": "Slow",
        "aura_normal": "Normal",
        "aura_fast": "Fast",
        "kbd_brightness": "Keyboard Brightness",
        "kbd_speed": "Animation Speed",
        "theme": "Theme",
        "theme_dark": "Dark",
        "theme_light": "Light",
        "language": "Language",
        "diagnostics": "Backend Diagnostics",
        "settings": "Settings",
        "extra_title": "Extra Settings",
        "fans_title": "Fans + Power",
        "reboot_required": "Reboot required to apply GPU MUX change.",
        "backend_unavailable": "Hardware interface not detected (Demo/Read-only mode).",
        "cpu_fan": "CPU Fan",
        "gpu_fan": "GPU Fan",
        "mid_fan": "Mid Fan",
        "auto_gpu_tip": "Switches between Eco on battery and Standard on AC",
        "auto_screen_tip": "60Hz on battery, max Hz on AC",
    },
    "tr": {
        "app_title": "G-Helper",
        "performance_mode": "Performans Modu",
        "silent": "Sessiz",
        "balanced": "Dengeli",
        "turbo": "Turbo",
        "fans_power": "Fanlar + Güç",
        "gpu_mode": "GPU Modu",
        "eco": "Eko Modu",
        "standard": "Standart Mod",
        "ultimate": "Ultimate Mod",
        "optimized": "Optimize Edildi",
        "stop_gpu_apps": "GPU Uygulamalarını Durdur",
        "laptop_screen": "Dizüstü Ekran",
        "auto_mode": "Otomatik",
        "overdrive": "Overdrive",
        "miniled": "Çoklu Bölge",
        "keyboard": "Dizüstü Klavye",
        "color": "Renk",
        "extra": "Ekstra",
        "fn_lock": "Fn-Kilidi",
        "battery_limit": "Pil Şarj Sınırı",
        "charge_full_once": "100%",
        "run_on_startup": "Başlangıçta Çalıştır",
        "quit": "Çıkış",
        "open": "G-Helper'ı Aç",
        "on_battery": "Pilde",
        "plugged_in": "Fişe Takılı",
        "charging": "Şarj oluyor",
        "discharging": "Pil kullanılıyor",
        "full": "Tam Dolu",
        "fan_curves": "Fan Eğrileri",
        "apply_fan_curve": "Fan Eğrisini Uygula",
        "reset": "Varsayılan",
        "power_limits": "Güç Sınırları",
        "apply_power_limits": "Güç Sınırlarını Otomatik Uygula",
        "power_mode": "Linux Güç Profili",
        "cpu_pl1": "CPU Sürekli (PL1 / SPL)",
        "cpu_pl2": "CPU Yavaş Boost (PL2 / sPPT)",
        "cpu_fppt": "CPU Hızlı Boost (fPPT)",
        "cpu_boost": "CPU Boost",
        "apply": "Uygula",
        "close": "Kapat",
        "aura_static": "Sabit",
        "aura_breathe": "Nefes",
        "aura_cycle": "Renk Döngüsü",
        "aura_rainbow": "Gökkuşağı",
        "aura_strobe": "Flaş",
        "aura_slow": "Yavaş",
        "aura_normal": "Normal",
        "aura_fast": "Hızlı",
        "kbd_brightness": "Klavye Parlaklığı",
        "kbd_speed": "Animasyon Hızı",
        "theme": "Tema",
        "theme_dark": "Koyu",
        "theme_light": "Açık",
        "language": "Dil",
        "diagnostics": "Arka Uç Tanılama",
        "settings": "Ayarlar",
        "extra_title": "Ekstra Ayarlar",
        "fans_title": "Fanlar + Güç",
        "reboot_required": "GPU MUX değişikliğini uygulamak için yeniden başlatma gerekiyor.",
        "backend_unavailable": "ASUS donanım arayüzü bulunamadı (Önizleme / Salt okunur mod).",
        "cpu_fan": "CPU Fanı",
        "gpu_fan": "GPU Fanı",
        "mid_fan": "Orta Fan",
        "auto_gpu_tip": "Pilde Eko, fişe takılıyken Standart moda geçer",
        "auto_screen_tip": "Pilde 60Hz, fişe takılıyken en yüksek Hz",
    },
}


class Translator:
    """Simple localization helper with system locale fallback."""

    def __init__(self, language: str = "") -> None:
        self.lang = self._resolve_lang(language)

    @staticmethod
    def _resolve_lang(language: str) -> str:
        if language in STRINGS:
            return language
        env_lang = (
            os.environ.get("LC_ALL")
            or os.environ.get("LC_MESSAGES")
            or os.environ.get("LANG")
            or locale.getlocale()[0]
            or "en"
        ).lower()
        if env_lang.startswith("tr"):
            return "tr"
        return "en"

    def set_language(self, language: str) -> None:
        self.lang = self._resolve_lang(language)

    def tr(self, key: str) -> str:
        return STRINGS.get(self.lang, STRINGS["en"]).get(key, STRINGS["en"].get(key, key))
