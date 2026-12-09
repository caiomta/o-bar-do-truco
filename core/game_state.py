"""Estado global da campanha do jogador entre o mapa, inventário e partidas."""

from __future__ import annotations

from dataclasses import dataclass, field

from core.inventory import Inventory
from data.items import PRELIMINARY_TABLES, Item, get_table_item


@dataclass
class GameState:
    """Armazena o progresso global da campanha do Bar do Truco."""

    inventory: Inventory = field(default_factory=Inventory)
    defeated_tables: set[int] = field(default_factory=set)
    boss_defeated: bool = False
    current_table: int | None = None
    last_match_won: bool | None = None

    @property
    def coins(self) -> int:
        """Retorna a quantidade de moedas obtidas (1 por mesa preliminar vencida)."""
        return len(self.defeated_tables)

    @property
    def is_boss_unlocked(self) -> bool:
        """Indica se todas as três mesas preliminares já foram vencidas."""
        return all(table in self.defeated_tables for table in PRELIMINARY_TABLES)

    def is_table_defeated(self, table_number: int) -> bool:
        """Verifica se uma mesa preliminar específica já foi vencida.

        Args:
            table_number: Número da mesa preliminar (1, 2 ou 3).

        Returns:
            `True` se a mesa já constar como concluída.
        """
        if isinstance(table_number, bool):
            return False
        return table_number in self.defeated_tables

    def record_table_victory(self, table_number: int) -> Item | None:
        """Registra a vitória em uma mesa preliminar e concede o item correspondente.

        Args:
            table_number: Número da mesa preliminar vencida (1, 2 ou 3).

        Returns:
            O `Item` adicionado ao inventário, ou `None` se a mesa já havia sido
            vencida anteriormente ou se o inventário estiver cheio.

        Raises:
            ValueError: Se `table_number` não corresponder a uma mesa preliminar válida.
        """
        if isinstance(table_number, bool) or table_number not in PRELIMINARY_TABLES:
            raise ValueError(f'Mesa preliminar inválida: {table_number}')

        self.last_match_won = True
        if table_number in self.defeated_tables:
            return None

        self.defeated_tables.add(table_number)
        reward = get_table_item(table_number)
        if self.inventory.add_item(reward):
            return reward
        return None

    def record_boss_victory(self) -> None:
        """Marca o desafio final contra o Sr. Ovudo Dumpty como vencido."""
        self.last_match_won = True
        self.boss_defeated = True

    def record_defeat(self) -> None:
        """Registra que a última partida terminou em derrota."""
        self.last_match_won = False

    def reset(self) -> None:
        """Reinicia completamente o progresso da campanha para um novo jogo."""
        self.inventory.clear()
        self.defeated_tables.clear()
        self.boss_defeated = False
        self.current_table = None
        self.last_match_won = None
