import paho.mqtt.client as mqtt
import json
import logging
import sys
import os
from datetime import datetime

# Adiciona o diretório raiz ao path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import config

# Configuração do Logging
logger = config.logging.getLogger("Notificacao")

# --- Lógica de Notificação ---
def formatar_notificacao(alerta_dict: dict) -> str:
    """Formata um dicionário de alerta em uma string amigável para o console."""
    try:
        leitura = alerta_dict['leitura_original']
        
        # Formata timestamps para leitura humana
        ts_alerta = datetime.fromisoformat(alerta_dict['timestamp_alerta']).strftime('%Y-%m-%d %H:%M:%S')
        ts_leitura = datetime.fromisoformat(leitura['timestamp']).strftime('%Y-%m-%d %H:%M:%S')

        # Cria uma "notificação" formatada
        msg = f"""
        =================================================
        🔔 ALERTA DE SISTEMA DE MONITORAMENTO 🔔
        =================================================
        Sensor:     {leitura['sensor_id']}
        Tipo:       {leitura['tipo'].upper()}
        Mensagem:   {alerta_dict['mensagem']}
        Valor Lido: {leitura['valor']}
        
        Timestamp Alerta:   {ts_alerta}
        Timestamp Leitura:  {ts_leitura}
        =================================================
        """
        return msg
    except Exception as e:
        logger.error(f"Erro ao formatar notificação: {e}")
        return f"[ERRO AO FORMATAR ALERTA: {alerta_dict}]"

# --- Callbacks MQTT ---
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        logger.info("Conectado ao Broker MQTT!")
        # Assina o tópico wildcard para TODOS os alertas
        topico_subscribe = f"{config.TOPICO_ALERTAS}/#"
        client.subscribe(topico_subscribe, qos=1)
        logger.info(f"Inscrito no tópico: {topico_subscribe}")
    else:
        logger.error(f"Falha ao conectar, código de retorno: {rc}")

def on_message(client, userdata, msg):
    """Callback principal: recebe alertas e os "notifica" (imprime no console)."""
    try:
        payload_str = msg.payload.decode('utf-8')
        logger.info(f"Alerta recebido em {msg.topic}")
        
        alerta_dict = json.loads(payload_str)
        
        notificacao = formatar_notificacao(alerta_dict)
        
        # Simula a notificação (Email, SMS, PagerDuty, etc.)
        # imprimindo no console.
        print(notificacao)

    except json.JSONDecodeError:
        logger.error(f"Erro ao decodificar JSON do alerta: {payload_str}")
    except Exception as e:
        logger.error(f"Erro inesperado no on_message: {e}")

# --- Lógica Principal ---
def main():
    client = mqtt.Client(client_id=config.CLIENT_ID_NOTIFICACAO, protocol=mqtt.MQTTv311, clean_session=True)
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
        client.loop_forever()
    except KeyboardInterrupt:
        logger.info("Serviço de notificação interrompido.")
    finally:
        client.disconnect()
        logger.info("Desconectado e encerrado.")

if __name__ == "__main__":
    main()