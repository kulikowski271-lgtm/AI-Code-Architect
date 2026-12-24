class LLMError(Exception):
    """Bazowy blad warstwy modeli."""


class ProviderUnavailable(LLMError):
    """Brak klucza, wylaczony serwer albo nieistniejacy model."""


class RateLimited(LLMError):
    """Przekroczony limit zapytan."""


class ServerError(LLMError):
    """Blad po stronie dostawcy albo przekroczony czas."""


class InvalidOutput(LLMError):
    """Model zwrocil odpowiedz niezgodna z oczekiwanym formatem."""


class BadRequest(LLMError):
    """Blad w naszym zapytaniu. Nie ma sensu probowac innego modelu."""