"""Estado global de progressão da campanha do Bar do Truco."""

from __future__ import annotations

PRELIMINARY_TABLES: frozenset[str] = frozenset({'mesa_1', 'mesa_2', 'mesa_3'})
REQUIRED_BOSS_COINS: int = 3


class GameState:
    """Armazena as mesas preliminares vencidas e o progresso de moedas (0/3)."""

    def __init__(self) -> None:
        """Inicializa o estado global sem mesas vencidas."""
        self._defeated_tables: set[str] = set()

    @property
    def defeated_tables(self) -> frozenset[str]:
        """Retorna o conjunto imutável de mesas preliminares já vencidas."""
        return frozenset(self._defeated_tables)

    @property
    def coins(self) -> int:
        """Retorna a quantidade de moedas conquistadas (0 a 3)."""
        return min(REQUIRED_BOSS_COINS, len(self._defeated_tables))

    @property
    def is_boss_unlocked(self) -> bool:
        """Indica se o jogador já coletou as 3 moedas para enfrentar o Boss."""
        return self.coins >= REQUIRED_BOSS_COINS

    def is_table_defeated(self, table_id: str) -> bool:
        """Verifica se uma mesa específica já foi vencida.

        Args:
            table_id: Identificador da mesa (`mesa_1`, `mesa_2` ou `mesa_3`).

        Returns:
            ``True`` se a mesa já estiver registrada como vencida.
        """
        return table_id in self._defeated_tables

    def record_table_victory(self, table_id: str) -> bool:
        """Registra a vitória em uma mesa preliminar e concede 1 moeda inédita.

        Args:
            table_id: Identificador da mesa vencida.

        Returns:
            ``True`` se uma nova moeda foi adicionada; ``False`` se não for
            uma mesa preliminar válida ou se já tiver sido vencida antes.
        """
        if table_id not in PRELIMINARY_TABLES or table_id in self._defeated_tables:
            return False

        self._defeated_tables.add(table_id)
        return True

    def reset(self) -> None:
        """Reinicia o progresso de mesas vencidas e moedas para 0/3."""
        self._defeated_tables.clear()
