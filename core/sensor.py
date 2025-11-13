import numpy as np
from datetime import datetime
from .leitura import Leitura
import uuid

class Sensor:
    """
    Classe POO que simula um sensor físico.
    Utiliza NumPy para gerar leituras baseadas em uma distribuição normal,
    o que permite a simulação natural de valores normais e anômalos.
    """
    def __init__(self, tipo: str, normal_mean: float, normal_std: float, sensor_id: str = None):
        """
        Inicializa o sensor.
        
        Args:
            tipo (str): 'temperatura', 'umidade' ou 'pressao'.
            normal_mean (float): O valor médio "normal" para este sensor.
            normal_std (float): O desvio padrão, controla a variação dos dados.
                                Um std maior gerará anomalias mais frequentes.
            sensor_id (str, optional): ID único. Se não fornecido, é gerado.
        """
        self.sensor_id = sensor_id or f"{tipo}-{str(uuid.uuid4())[:4]}"
        self.tipo = tipo
        self.normal_mean = normal_mean
        self.normal_std = normal_std

    def gerar_leitura(self) -> Leitura:
        """
        Gera uma nova Leitura simulada.
        
        Returns:
            Leitura: Um objeto Leitura com dados simulados.
        """
        # Gera valor com distribuição normal
        valor = np.random.normal(self.normal_mean, self.normal_std)
        
        # Ajustes de formatação e limites físicos
        if self.tipo == 'umidade':
            # Umidade não pode ser < 0 ou > 100
            valor = max(0, min(100, round(valor, 2)))
        else:
             valor = round(valor, 2)

        return Leitura(
            timestamp=datetime.now(),
            valor=valor,
            tipo=self.tipo,
            sensor_id=self.sensor_id
        )

    def __repr__(self):
        return f"<Sensor(id={self.sensor_id}, tipo={self.tipo}, mean={self.normal_mean})>"