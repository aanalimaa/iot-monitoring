import paho.mqtt.client as mqtt
import json
import logging
from datetime import datetime
import sys
import os

# Adiciona o diretório raiz ao path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.leitura import Leitura
from core.alerta import Alerta
import config

# Configuração do Logging
logger = config.logging.getLogger("AnaliseDados")

# --- Lógica de Análise ---
def detectar_anomalia(tipo: str, valor: float) -> tuple[bool, str]:
    """
    Verifica se um valor está fora dos limites definidos em config.py.
    """
    regras = config.REGRAS_ANOMALIA.get(tipo)
    if not regras:
        return False, "" # Tipo de sensor sem regras de anomalia

    if valor < regras['min']:
        return True, f"Valor {valor} abaixo do limite mínimo ({regras['min']})"
    if valor > regras['max']:
        return True, f"Valor {valor} acima do limite máximo ({regras['max']})"
    
    return False, ""

# --- Lógica de Publicação ---
def json_serializer(obj):
    """Serializador JSON customizado para objetos Alerta, Leitura e datetime."""
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, Leitura):
         # Converte Leitura para dict, e seu timestamp interno para string
         leitura_dict = obj.__dict__
         leitura_dict['timestamp'] = leitura_dict['timestamp'].isoformat()
         return leitura_dict
    raise TypeError(f"Type {type(obj)} not serializable")

def publicar_alerta(client, alerta: Alerta):
    """Serializa e publica um Alerta no tópico MQTT apropriado."""
    try:
        # O objeto Alerta contém um objeto Leitura, que precisa ser serializado
        payload = json.dumps(alerta.__dict__, default=json_serializer)
        topico = f"{config.TOPICO_ALERTAS}/{alerta.leitura_original.tipo}"
        
        result = client.publish(topico, payload, qos=1)
        result.wait_for_publish(timeout=5)

        if result.is_published():
            logger.info(f"ALERTA Publicado: {payload} em {topico}")
        else:
            logger.warning(f"Falha ao publicar alerta em {topico}.")

    except Exception as e:
        logger.error(f"Erro ao publicar alerta: {e}")

# --- Callbacks MQTT ---
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        logger.info("Conectado ao Broker MQTT!")
        # Assina o tópico wildcard para TODAS as leituras de TODOS os tipos
        topico_subscribe = f"{config.TOPICO_LEITURAS}/#"
        client.subscribe(topico_subscribe, qos=1)
        logger.info(f"Inscrito no tópico: {topico_subscribe}")
    else:
        logger.error(f"Falha ao conectar, código de retorno: {rc}")

def on_message(client, userdata, msg):
    """Callback principal: processa cada mensagem de leitura recebida."""
    try:
        payload_str = msg.payload.decode('utf-8')
        logger.debug(f"Recebido em {msg.topic}: {payload_str}")
        
        dados = json.loads(payload_str)
        
        # Recria o objeto Leitura (type safety)
        leitura = Leitura(
            timestamp=datetime.fromisoformat(dados['timestamp']),
            valor=float(dados['valor']),
            tipo=dados['tipo'],
            sensor_id=dados['sensor_id']
        )

        # Executa a lógica de detecção
        eh_anomalia, mensagem = detectar_anomalia(leitura.tipo, leitura.valor)

        if eh_anomalia:
            logger.warning(f"ANOMALIA DETECTADA: {mensagem} (Sensor: {leitura.sensor_id})")
            alerta = Alerta(
                timestamp_alerta=datetime.now(),
                mensagem=mensagem,
                leitura_original=leitura
            )
            # Publica o alerta de volta no broker MQTT
            publicar_alerta(client, alerta)
        else:
            logger.info(f"Dado normal recebido: {leitura.tipo}={leitura.valor}")

    except json.JSONDecodeError:
        logger.error(f"Erro ao decodificar JSON: {payload_str}")
    except KeyError as e:
        logger.error(f"Payload JSON incompleto, faltando chave: {e}")
    except Exception as e:
        logger.error(f"Erro inesperado no on_message: {e}", exc_info=True)

# --- Lógica Principal ---
def main():
    client = mqtt.Client(client_id=config.CLIENT_ID_ANALISE, protocol=mqtt.MQTTv311, clean_session=True)
    client.on_connect = on_connect
    client.on_message = on_message
    
    client.enable_logger(logger)

    try:
        logger.info(f"Conectando ao broker em {config.MQTT_BROKER_HOST}:{config.MQTT_BROKER_PORT}")
        client.connect(config.MQTT_BROKER_HOST, config.MQTT_BROKER_PORT, config.MQTT_KEEPALIVE)
    except Exception as e:
        logger.critical(f"Não foi possível conectar ao broker MQTT: {e}")
        return

    try:
        # loop_forever() bloqueia a thread principal e processa callbacks
        client.loop_forever() 
    except KeyboardInterrupt:
        logger.info("Serviço de análise interrompido.")
    finally:
        client.disconnect()
        logger.info("Desconectado e encerrado.")

if __name__ == "__main__":
    main()