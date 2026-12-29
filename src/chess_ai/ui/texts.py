"""Every text shown in the window. Translate this file to change the language."""

from __future__ import annotations

from ..engine.constants import Color
from ..notation import POLISH

PIECE_LETTERS = POLISH
WINDOW_TITLE: str = "Szachy"

# Menu
MENU_TITLE: str = "Zagraj z moim kodem"
MENU_LEAD: str = "Wybierz planszę. W czasie partii możesz ją w każdej chwili zmienić."
VIEW_NAMES: dict[str, str] = {"2d": "2D", "3d": "3D", "search": "Algorytm"}
VIEW_LEADS: dict[str, str] = {
    "2d": "Czytelna plansza z podglądem silnika",
    "3d": "Plansza, którą obracasz myszą",
    "search": "Zobacz, jak komputer szuka ruchu",
}
OPPONENT: str = "Przeciwnik"
OPPONENTS: tuple[str, str] = ("Komputer", "Druga osoba")
DEPTH: str = "Głębokość"
DEPTH_HINT: str = "Liczba ruchów naprzód. 4 i 5 liczą dłużej."
START: str = "Zagraj"
RESUME_GAME: str = "Wróć do partii"
NO_3D: str = "Ten komputer nie obsługuje OpenGL 3.3, dlatego działa tylko widok 2D."

# Game
YOUR_TURN: str = "Twój ruch"
THINKING: str = "Komputer liczy"
TURN: dict[Color, str] = {
    Color.WHITE: "Ruch białych",
    Color.BLACK: "Ruch czerwonych",
}
CHECK: str = "Szach"
YOU_WON: str = "Mat, wygrywasz"
COMPUTER_WON: str = "Mat, wygrywa komputer"
WON: dict[Color, str] = {
    Color.WHITE: "Mat, wygrywają białe",
    Color.BLACK: "Mat, wygrywają czerwone",
}
STALEMATE: str = "Pat, remis"
COMPUTER_PLAYED: str = "Komputer zagrał {}."
WHITE_STARTS: str = "Grasz białymi."
SEARCH_LEAD: str = "Im wyższe pole, tym więcej pozycji sprawdził po ruchu na nie."
SEARCH_BEST: str = "Najlepszy ruch: {}."
SEARCH_IDLE: str = "Zagraj, a pola pokażą pracę komputera."
ROTATE_HINT: str = "Przeciągnij, aby obrócić. Kółko przybliża."
PROMOTION: str = "Wybierz figurę"

# Panel
SCORE: str = "Ocena"
POSITIONS: str = "Pozycje"
TIME: str = "Czas"
WORK: str = "Praca na każdy z {} ruchów"
WORK_MAX: str = "maks. {}"
WORK_EMPTY: str = "Tu zobaczysz pracę silnika nad ruchem"
IMPROVEMENTS: str = "Najlepszy ruch w trakcie szukania"
MOVE_OF: str = "ruch {} z {}"
BEST_SO_FAR: str = "Najlepszy dotąd"
SPEED: str = "Tempo"
UNDO: str = "Cofnij"
NEW_GAME: str = "Nowa partia"
MENU: str = "Menu"
RESET_VIEW: str = "Ustaw widok"
PAUSE: str = "Pauza"
RESUME: str = "Wznów"
REPLAY: str = "Odtwórz"
MATE: str = "mat"


def number(value: int) -> str:
    return f"{value:,}".replace(",", "\u00a0")


def decimal(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}".replace(".", ",").replace("-", "−")


def score(centipawns: float, mate_score: float) -> str:
    """Format a score in pawns. Positive scores favor White."""
    if abs(centipawns) >= mate_score:
        return MATE if centipawns > 0 else f"−{MATE}"
    text = decimal(centipawns / 100)
    return f"+{text}" if centipawns > 0 else text
