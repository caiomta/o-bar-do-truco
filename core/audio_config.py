"""Caminhos e volumes padrão dos recursos de áudio."""

MUSIC_FILES: dict[str, str] = {
    'menu': 'assets/audio/music/menu.wav',
    'bar': 'assets/audio/music/bar.wav',
    'final': 'assets/audio/music/final.wav',
}

SFX_FILES: dict[str, str] = {
    'card': 'assets/audio/sfx/card.wav',
    'truco': 'assets/audio/sfx/truco.wav',
    'signal': 'assets/audio/sfx/signal.wav',
    'coin': 'assets/audio/sfx/coin.wav',
    'collect': 'assets/audio/sfx/collect.wav',
    'victory': 'assets/audio/sfx/victory.wav',
    'defeat': 'assets/audio/sfx/defeat.wav',
}

MUSIC_VOLUME: float = 0.30
SFX_VOLUME: float = 0.65
