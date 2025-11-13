import paho.mqtt.client as mqtt
import time
import json
import logging
from datetime import datetime
import sys
import os

# Adiciona o diretório raiz ao path para encontrar os módulos 'core' e 'config'
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.sensor import Sensor
from core.leitura import Leitura
import config

# Configuração do Logging
logger = config.logging.getLogger("ColetaDados")

# --- Sensores Simulados ---
# Usamos desvios padrão (std) diferentes para simular sensores
# mais ou menos estáveis, aumentando a chance de anomalias.
SENSORES = [
    Sensor(tipo="temperatura", normal_mean=17.5, normal_std=10), # Sensor propenso a anomalias
    Sensor(tipo="temperatura", normal_mean=22, normal_std=2),    # Sensor estável
    Sensor(tipo="umidade", normal_mean=50, normal_std=20),       # Sensor propenso a anomalias
    Sensor(tipo="pressao", normal_mean=1000, normal_std=30),     # Sensor muito propenso a anomalias
    Sensor(tipo="pressao", normal_mean=1013, normal_std=5),      # Sensor estável
]

# Serializador JSON customizado para lidar com objetos datetime
def json_serializer(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")

# --- Callbacks MQTT ---
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        logger.info(f"Conectado ao Broker MQTT! ({config.MQTT_BROKER_HOST})")
    else:
        logger.error(f"Falha ao conectar, código de retorno: {rc}")

def on_disconnect(client, userdata, rc):
    logger.warning(f"Desconectado do Broker MQTT. Tentando reconectar... (rc={rc})")
    # A biblioteca paho-mqtt lida com a reconexão automaticamente

def on_publish(client, userdata, mid):
    logger.debug(f"Mensagem {mid} publicada.")

# --- Lógica Principal ---
def publicar_leitura(client, leitura: Leitura):
    """Serializa e publica uma leitura de sensor no tópico MQTT apropriado."""
    try:
        # Serializa o objeto Leitura (dataclass) para um dicionário e depois JSON
        payload = json.dumps(leitura.__dict__, default=json_serializer)
        
        # Publica em um subtópico dinâmico (ex: iot/dados/leitura/temperatura)
        # Isso permite que serviços se inscrevam apenas nos dados que lhes interessam.
        topico = f"{config.TOPICO_LEITURAS}/{leitura.tipo}"
        
        # Publica com QoS 1 (Garante que a mensagem seja entregue pelo menos uma vez)
        result = client.publish(topico, payload, qos=1)
        
        # Espera pela confirmação (opcional, mas bom para robustez)
        result.wait_for_publish(timeout=5) 
        
        if result.is_published():
             logger.info(f"Publicado: {payload} em {topico}")
        else:
             logger.warning(f"Falha ao publicar mensagem em {topico}.")
   
    except TypeError as e:
        logger.error(f"Erro ao serializar leitura: {e}")
    except Exception as e:
        logger.error(f"Erro inesperado ao publicar: {e}")

def main():
    client = mqtt.Client(client_id=config.CLIENT_ID_COLETA, protocol=mqtt.MQTTv311, clean_session=True)
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_publish = on_publish
    
    # Habilita logging da biblioteca paho-mqtt
    client.enable_logger(logger) 

    try:
        logger.info(f"Conectando ao broker em {config.MQTT_BROKER_HOST}:{config.MQTT_BROKER_PORT}")
        client.connect(config.MQTT_BROKER_HOST, config.MQTT_BROKER_PORT, config.MQTT_KEEPALIVE)
    except Exception as e:
        logger.critical(f"Não foi possível conectar ao broker MQTT: {e}")
        return

    # Inicia a thread de rede em background para lidar com reconexão e publicações
    client.loop_start() 

    try:
        while True:
            for sensor in SENSORES:
                leitura = sensor.gerar_leitura()
                publicar_leitura(client, leitura)
            
            time.sleep(3) # Intervalo de coleta (3 segundos)
    except KeyboardInterrupt:
        logger.info("Serviço de coleta interrompido pelo usuário.")
    finally:
        client.loop_stop() # Para a thread de rede
        client.disconnect()
        logger.info("Desconectado e encerrado.")

if __name__ == "__main__":
    main()