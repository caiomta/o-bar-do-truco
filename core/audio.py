"""Gerenciamento de áudio do jogo: trilhas, efeitos sonoros e mute."""

from __future__ import annotations

from pathlib import Path

import pygame

from core.audio_config import MUSIC_FILES, MUSIC_VOLUME, SFX_FILES, SFX_VOLUME
from ui.theme import COLOR_HUD_BG, COLOR_TEXT

MUTE_INDICATOR_TEXT = 'Som desligado [M]'


class AudioManager:
    """Encapsula o `pygame.mixer` e opera em silêncio se não houver som disponível."""

    def __init__(self, base_path: str | Path | None = None) -> None:
        """Inicializa o mixer e carrega os efeitos sonoros.

        Args:
            base_path: Pasta raiz dos caminhos de `core/audio_config.py`. Se omitida,
                usa a raiz do projeto.
        """
        self.base_path = Path(base_path) if base_path else Path(__file__).resolve().parents[1]
        self.enabled = False
        self.muted = False
        self.music_volume = MUSIC_VOLUME
        self.sfx_volume = SFX_VOLUME
        self.current_music: str | None = None
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._indicator_font: pygame.font.Font | None = None

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self.enabled = bool(pygame.mixer.get_init())
            if self.enabled:
                self._load_sounds()
                pygame.mixer.music.set_volume(self.music_volume)
        except (pygame.error, OSError, RuntimeError, ValueError) as error:
            self.enabled = False
            self._log_unavailable(error)

    def _log_unavailable(self, error: Exception) -> None:
        """Registra uma mensagem de diagnóstico sem interromper o jogo."""
        print(f'[AudioManager] Áudio desativado: {error}')

    def _asset_path(self, relative_path: str) -> Path:
        """Retorna o caminho absoluto de um recurso de áudio."""
        return self.base_path / relative_path

    def _load_sounds(self) -> None:
        """Carrega os efeitos sonoros de `SFX_FILES`, ignorando os ausentes."""
        if not self.enabled:
            return

        for name, relative_path in SFX_FILES.items():
            path = self._asset_path(relative_path)
            if not path.is_file():
                print(f'[AudioManager] Efeito não encontrado: {path}')
                continue
            try:
                self._sounds[name] = pygame.mixer.Sound(str(path))
            except (pygame.error, OSError, RuntimeError) as error:
                print(f'[AudioManager] Não foi possível carregar {name}: {error}')

    def play_music(self, scene: str, loops: int = -1, fade_ms: int = 700) -> None:
        """Toca a trilha configurada para a cena, se ela ainda não estiver tocando.

        Args:
            scene: Chave da trilha em `MUSIC_FILES` (`menu`, `bar` ou `final`).
            loops: Quantidade de repetições; `-1` repete sem parar.
            fade_ms: Duração do fade-in, em milissegundos.
        """
        if not self.enabled:
            return

        relative_path = MUSIC_FILES.get(scene)
        if relative_path is None:
            print(f'[AudioManager] Cena sem trilha configurada: {scene}')
            return

        path = self._asset_path(relative_path)
        if not path.is_file():
            print(f'[AudioManager] Música não encontrada: {path}')
            return

        if self.current_music == scene and pygame.mixer.music.get_busy():
            return

        try:
            pygame.mixer.music.load(str(path))
            # volume zero antes do play evita o estalo de tocar e pausar em seguida
            pygame.mixer.music.set_volume(0.0 if self.muted else self.music_volume)
            pygame.mixer.music.play(loops=loops, fade_ms=fade_ms)
            self.current_music = scene
        except (pygame.error, OSError, RuntimeError) as error:
            print(f'[AudioManager] Não foi possível tocar a música: {error}')

    def stop_music(self, fade_ms: int = 500) -> None:
        """Encerra a trilha atual com fade-out.

        Args:
            fade_ms: Duração do fade-out, em milissegundos.
        """
        if not self.enabled:
            return
        try:
            pygame.mixer.music.fadeout(fade_ms)
            self.current_music = None
        except (pygame.error, RuntimeError) as error:
            print(f'[AudioManager] Não foi possível parar a música: {error}')

    def play_sfx(self, name: str) -> None:
        """Toca um efeito sonoro curto, se o áudio estiver ativo e sem mute.

        Args:
            name: Chave do efeito em `SFX_FILES`.
        """
        if not self.enabled or self.muted:
            return
        sound = self._sounds.get(name)
        if sound is None:
            return
        try:
            sound.set_volume(self.sfx_volume)
            sound.play()
        except (pygame.error, RuntimeError) as error:
            print(f'[AudioManager] Não foi possível tocar {name}: {error}')

    def toggle_mute(self) -> bool:
        """Liga ou desliga o som do jogo.

        Returns:
            `True` se o som ficou desligado.
        """
        self.muted = not self.muted
        if self.enabled:
            try:
                pygame.mixer.music.set_volume(0.0 if self.muted else self.music_volume)
            except (pygame.error, RuntimeError) as error:
                print(f'[AudioManager] Não foi possível alternar o mute: {error}')
        return self.muted

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Trata o atalho global `M` de mute.

        Args:
            event: Evento do Pygame capturado no quadro atual.

        Returns:
            `True` se o evento foi o atalho de mute.
        """
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            self.toggle_mute()
            return True
        return False

    def draw_mute_indicator(self, surface: pygame.Surface) -> None:
        """Mostra um aviso no canto inferior direito enquanto o som estiver desligado.

        Args:
            surface: Superfície principal da tela.
        """
        if not self.muted:
            return
        if self._indicator_font is None:
            self._indicator_font = pygame.font.SysFont('arial', 16, bold=True)
        text = self._indicator_font.render(MUTE_INDICATOR_TEXT, True, COLOR_TEXT)
        rect = text.get_rect(bottomright=(surface.get_width() - 12, surface.get_height() - 10))
        pygame.draw.rect(surface, COLOR_HUD_BG, rect.inflate(16, 8), border_radius=6)
        surface.blit(text, rect)

    def set_music_volume(self, volume: float) -> None:
        """Ajusta o volume da trilha.

        Args:
            volume: Valor entre `0.0` e `1.0`.
        """
        self.music_volume = max(0.0, min(1.0, volume))
        if self.enabled and not self.muted:
            try:
                pygame.mixer.music.set_volume(self.music_volume)
            except (pygame.error, RuntimeError) as error:
                print(f'[AudioManager] Não foi possível ajustar a música: {error}')

    def set_sfx_volume(self, volume: float) -> None:
        """Ajusta o volume dos efeitos sonoros.

        Args:
            volume: Valor entre `0.0` e `1.0`.
        """
        self.sfx_volume = max(0.0, min(1.0, volume))
        for sound in self._sounds.values():
            try:
                sound.set_volume(self.sfx_volume)
            except (pygame.error, RuntimeError) as error:
                print(f'[AudioManager] Não foi possível ajustar um efeito: {error}')

    def shutdown(self) -> None:
        """Para a trilha antes de encerrar o jogo."""
        if not self.enabled:
            return
        try:
            pygame.mixer.music.stop()
        except (pygame.error, RuntimeError) as error:
            print(f'[AudioManager] Erro ao encerrar áudio: {error}')
        self.current_music = None
