class Tape:
    """
    Representa uma fita dinamicamente expansível de uma máquina de Turing
    """

    BLANK = "_"

    def __init__(self, word: str = "") -> None:
        self._cells: dict[int, str] = {}
        self._head: int = 0
        self.reset(word)


    @property
    def head(self) -> int:
        """
        Retorna a posição atual da cabeça
        """
    
        return self._head

    def reset(self, word: str = "") -> None:
        """Reinicializa a fita com uma cadeia de entrada"""

        self._cells = {
            index: symbol
            for index, symbol in enumerate(word)
        }

        self._head = 0
        self._ensure_position(self._head)

    def _ensure_position(self, position: int) -> None:
        """Inicializa uma célula inexistente com branco"""

        if position not in self._cells:
            self._cells[position] = self.BLANK

    def read(self) -> str:
        """Lê o símbolo na posição atual da cabeça"""

        return self._cells[self._head]

    def write(self, symbol: str) -> None:
        """Escreve um símbolo na posição atual"""

        if not isinstance(symbol, str) or len(symbol) != 1:
            raise ValueError("O símbolo deve possuir exatamente um caractere")

        self._cells[self._head] = symbol

    def move(self, direction: str) -> None:
        """Movimenta a cabeça para esquerda ou direita"""

        if direction == "E":
            self._head -= 1
        elif direction == "D":
            self._head += 1
        else:
            raise ValueError(
                f"Direção inválida: {direction}. Utilize E ou D"
            )

        self._ensure_position(self._head)

    def get_bounds(self) -> tuple[int, int]:
        """Retorna os limites esquerdo e direito da fita"""

        return min(self._cells), max(self._cells)

    def get_content(self) -> list[str]:
        """Retorna o conteúdo ordenado da fita"""

        left, right = self.get_bounds()

        return [
            self._cells.get(position, self.BLANK)
            for position in range(left, right + 1)
        ]

    def snapshot(self) -> dict:
        """Retorna uma cópia da configuração atual da fita"""

        left, right = self.get_bounds()

        return {
            "head": self._head,
            "left": left,
            "right": right,
            "cells": self._cells.copy(),
            "content": self.get_content()
        }
