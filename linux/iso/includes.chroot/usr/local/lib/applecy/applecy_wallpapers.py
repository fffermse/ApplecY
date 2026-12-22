"""Built-in wallpaper gallery shared by settings and the session."""
from pathlib import Path

ROOT = Path("/usr/share/backgrounds/applecy")
PICTURES = Path("/usr/share/applecy/pictures")
GALLERY = (
    (ROOT / "aero-lagoon.jpg", "Лагуна", "Lagoon"),
    (ROOT / "riviera.png", "Ривьера", "Riviera"),
    (ROOT / "azure-leap.png", "Лазурный прыжок", "Azure leap"),
    (ROOT / "moonwater.png", "Лунная вода", "Moonwater"),
    (ROOT / "polar-current.svg", "Полярный поток", "Polar current"),
    (ROOT / "citrus-bay.svg", "Лаймовая бухта", "Citrus bay"),
    (ROOT / "dusk-orbit.svg", "Сумерки", "Twilight"),
    (PICTURES / "crystal-falls.jpg", "Водопад", "Crystal falls"),
    (PICTURES / "coral-garden.jpg", "Кораллы", "Coral garden"),
    (PICTURES / "glass-lagoon.jpg", "Стеклянный залив", "Glass lagoon"),
    (PICTURES / "jellyfish-light.jpg", "Медузы", "Jellyfish"),
    (PICTURES / "pearl-at-sunset.jpg", "Жемчужина", "Pearl at sunset"),
)
