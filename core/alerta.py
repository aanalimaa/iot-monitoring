from dataclasses import dataclass
from datetime import datetime
from .leitura import Leitura

@dataclass
class Alerta:
    """
    Representa um alerta de anomalia gerado pelo serviço de análise.
    Contém a leitura original que disparou o alerta.
    """
    timestamp_alerta: datetime
    mensagem: str
    leitura_original: Leitura