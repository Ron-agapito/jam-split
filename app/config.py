from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "output"
STATIC_DIR = BASE_DIR / "static"

MODEL = "htdemucs_6s"

ALL_STEMS = ("drums", "bass", "other", "vocals", "guitar", "piano")

STEM_LABELS = {
    "drums": "Drums",
    "bass": "Bass",
    "other": "Other",
    "vocals": "Vocals",
    "guitar": "Guitar",
    "piano": "Piano",
}

PRESETS = {
    "karaoke": {
        "label": "No vocals (karaoke)",
        "exclude": ("vocals",),
    },
    "no_drums": {
        "label": "No drums",
        "exclude": ("drums",),
    },
    "no_bass": {
        "label": "No bass",
        "exclude": ("bass",),
    },
    "no_guitar": {
        "label": "No guitar",
        "exclude": ("guitar",),
    },
    "no_piano": {
        "label": "No piano",
        "exclude": ("piano",),
    },
    "acapella": {
        "label": "Vocals only",
        "exclude": ("drums", "bass", "other", "guitar", "piano"),
    },
    "instrumental": {
        "label": "Instrumental (no vocals)",
        "exclude": ("vocals",),
    },
}
