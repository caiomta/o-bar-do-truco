"""gerenciamento de áudio do jogo."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .audio_config import MUSIC_FILES, MUSIC_VOLUME, SFX_FILES, SFX_VOLUME


class AudioManager:

    def __init__(self, base_path: str | Path | None = None) -> None:

        self.base_path = Path(base_path) if base_path else Path(__file__).resolve().parents[1]
        self.enabled = False
        self.muted = False
        self.music_volume = MUSIC_VOLUME
        self.sfx_volume = SFX_VOLUME
        self.current_music: str | None = None
        self._pygame: Any = None
        self._sounds: dict[str, Any] = {}

        try:
            import pygame

            self._pygame = pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self.enabled = bool(pygame.mixer.get_init())
            if self.enabled:
                self._load_sounds()
                pygame.mixer.music.set_volume(self.music_volume)
        except (ImportError, OSError, RuntimeError, ValueError) as error:
            self.enabled = False
            self._log_unavailable(error)

    def _log_unavailable(self, error: Exception) -> None:
        """Registra uma mensagem de diagnóstico sem interromper o jogo."""
        print(f"[AudioManager] Áudio desativado: {error}")

    def _asset_path(self, relative_path: str) -> Path:
        """Retorna o caminho absoluto de um recurso de áudio."""
        return self.base_path / relative_path

    def _load_sounds(self) -> None:

        if not self.enabled or self._pygame is None:
            return

        for name, relative_path in SFX_FILES.items():
            path = self._asset_path(relative_path)
            if not path.is_file():
                print(f"[AudioManager] Efeito não encontrado: {path}")
                continue
            try:
                self._sounds[name] = self._pygame.mixer.Sound(str(path))
            except (self._pygame.error, OSError, RuntimeError) as error:
                print(f"[AudioManager] Não foi possível carregar {name}: {error}")

    def play_music(self, scene: str, loops: int = -1, fade_ms: int = 700) -> None:

        if not self.enabled or self._pygame is None:
            return

        relative_path = MUSIC_FILES.get(scene)
        if relative_path is None:
            print(f"[AudioManager] Cena sem trilha configurada: {scene}")
            return

        path = self._asset_path(relative_path)
        if not path.is_file():
            print(f"[AudioManager] Música não encontrada: {path}")
            return

        if self.current_music == scene and self._pygame.mixer.music.get_busy():
            return

        try:
            self._pygame.mixer.music.load(str(path))
            self._pygame.mixer.music.set_volume(self.music_volume)
            self._pygame.mixer.music.play(loops=loops, fade_ms=fade_ms)
            if self.muted:
                self._pygame.mixer.music.pause()
            self.current_music = scene
        except (self._pygame.error, OSError, RuntimeError) as error:
            print(f"[AudioManager] Não foi possível tocar a música: {error}")

    def stop_music(self, fade_ms: int = 500) -> None:

        if not self.enabled or self._pygame is None:
            return
        try:
            self._pygame.mixer.music.fadeout(fade_ms)
            self.current_music = None
        except (self._pygame.error, RuntimeError) as error:
            print(f"[AudioManager] Não foi possível parar a música: {error}")

    def play_sfx(self, name: str) -> None:

        if not self.enabled or self.muted:
            return
        sound = self._sounds.get(name)
        if sound is None:
            return
        try:
            sound.set_volume(self.sfx_volume)
            sound.play()
        except (self._pygame.error, RuntimeError) as error:
            print(f"[AudioManager] Não foi possível tocar {name}: {error}")

    def toggle_mute(self) -> bool:

        self.muted = not self.muted
        if self.enabled and self._pygame is not None:
            try:
                if self.muted:
                    self._pygame.mixer.music.pause()
                else:
                    self._pygame.mixer.music.unpause()
                    self._pygame.mixer.music.set_volume(self.music_volume)
            except (self._pygame.error, RuntimeError) as error:
                print(f"[AudioManager] Não foi possível alternar o mute: {error}")
        return self.muted

    def handle_event(self, event: Any) -> bool:

        if self._pygame is None:
            return False
        if event.type == self._pygame.KEYDOWN and event.key == self._pygame.K_m:
            self.toggle_mute()
            return True
        return False

    def set_music_volume(self, volume: float) -> None:

        self.music_volume = max(0.0, min(1.0, volume))
        if self.enabled and self._pygame is not None and not self.muted:
            try:
                self._pygame.mixer.music.set_volume(self.music_volume)
            except (self._pygame.error, RuntimeError) as error:
                print(f"[AudioManager] Não foi possível ajustar a música: {error}")

    def set_sfx_volume(self, volume: float) -> None:

        self.sfx_volume = max(0.0, min(1.0, volume))
        for sound in self._sounds.values():
            try:
                sound.set_volume(self.sfx_volume)
            except (self._pygame.error, RuntimeError) as error:
                print(f"[AudioManager] Não foi possível ajustar um efeito: {error}")

    def shutdown(self) -> None:

        if not self.enabled or self._pygame is None:
            return
        try:
            self._pygame.mixer.music.stop()
        except (self._pygame.error, RuntimeError) as error:
            print(f"[AudioManager] Erro ao encerrar áudio: {error}")
        self.current_music = None
