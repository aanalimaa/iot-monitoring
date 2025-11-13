from dataclasses import dataclass
from datetime import datetime

@dataclass
class Leitura:
    """
    Representa uma única leitura de sensor.
    Usamos dataclass para uma definição de modelo de dados limpa e robusta.
    """
    timestamp: datetime
    valor: float
    tipo: str
    sensor_id: str