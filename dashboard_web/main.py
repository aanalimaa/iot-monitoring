# PASSO 1: O MONKEY-PATCH (CRÍTICO)
import eventlet
eventlet.monkey_patch()

# PASSO 2: OS OUTROS IMPORTS
import paho.mqtt.client as mqtt
import json
import logging
import sys
import os
from datetime import datetime
from flask import Flask, render_template
from flask_socketio import SocketIO, emit

# Adiciona o diretório raiz ao path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import config

# Configuração do Logging
logger = config.logging.getLogger("DashboardWeb")

app = Flask(__name__)
app.config['SECRET_KEY'] = 'uma_chave_secreta_muito_forte_e_aleatoria'
socketio = SocketIO(app, async_mode='eventlet')

# Armazenamento em memória para estado atual
sensor_data = {
    'temperatura': {'valor': 'N/A', 'unidade': '°C'},
    'umidade': {'valor': 'N/A', 'unidade': '%'},
    'pressao': {'valor': 'N/A', 'unidade': 'hPa'},
}
# Armazena apenas as anomalias recentes
anomalias_recentes = []

# Cliente MQTT global
mqtt_client = mqtt.Client(client_id=config.CLIENT_ID_DASHBOARD, protocol=mqtt.MQTTv311, clean_session=True)

# --- Rotas e Eventos SocketIO ---
@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('connect')
def test_connect():
    """Envia o estado atual quando um novo cliente se conecta."""
    logger.info('Cliente SocketIO conectado!')
    # Envia os dados atuais dos cards
    emit('current_sensor_data', sensor_data)
    # Envia o histórico de anomalias da sessão
    emit('current_anomalies', anomalias_recentes)

# --- Callbacks MQTT ---
def on_mqtt_connect(client, userdata, flags, rc):
    if rc == 0:
        logger.info("Dashboard conectado ao Broker MQTT!")
        # LÓGICA ORIGINAL: Assina os DOIS tópicos
        client.subscribe(f"{config.TOPICO_LEITURAS}/#", qos=1)
        client.subscribe(f"{config.TOPICO_ALERTAS}/#", qos=1)
        logger.info(f"Inscrito em: {config.TOPICO_LEITURAS}/# e {config.TOPICO_ALERTAS}/#")
    else:
        logger.error(f"Falha ao conectar ao Broker MQTT, código: {rc}")

def on_mqtt_message(client, userdata, msg):
    """
    Processa mensagens de leituras (para os cards) e alertas (para a tabela).
    """
    try:
        payload_str = msg.payload.decode('utf-8')
        data = json.loads(payload_str)
        
        # TÓPICO 1: LEITURAS (para os cards)
        if msg.topic.startswith(config.TOPICO_LEITURAS):
            sensor_type = data['tipo']
            value = round(float(data['valor']), 1)
            unit = ''
            if sensor_type == 'temperatura': unit = '°C'
            elif sensor_type == 'umidade': unit = '%'
            elif sensor_type == 'pressao': unit = 'hPa'
            
            if sensor_type in sensor_data:
                sensor_data[sensor_type]['valor'] = value
                # Emite a atualização do card
                socketio.emit('sensor_update', {'type': sensor_type, 'value': value, 'unit': unit})
                logger.info(f"Leitura de Card recebida: {sensor_type}={value}")

        # TÓPICO 2: ALERTAS (para a tabela)
        elif msg.topic.startswith(config.TOPICO_ALERTAS):
            logger.warning(f"Alerta MQTT recebido: {payload_str}")
            leitura_original = data.get('leitura_original', {})
            
            anomaly_info = {
                'hora': datetime.fromisoformat(data['timestamp_alerta']).strftime('%H:%M:%S'),
                'sensor': leitura_original.get('sensor_id', 'N/A'),
                'tipo': leitura_original.get('tipo', 'N/A'),
                'valor': round(float(leitura_original.get('valor', 0)), 1),
                'mensagem': data['mensagem']
            }
            
            # Adiciona ao histórico da sessão
            anomalias_recentes.insert(0, anomaly_info)
            if len(anomalias_recentes) > 10: # Limita a 10
                anomalias_recentes.pop()
            
            # Emite a nova anomalia para a tabela
            socketio.emit('new_anomaly_alert', anomaly_info)

    except Exception as e:
        logger.error(f"Erro inesperado no on_mqtt_message: {e}", exc_info=True)

# --- Funções de Inicialização ---
def setup_mqtt_client():
    global mqtt_client
    mqtt_client.on_connect = on_mqtt_connect
    mqtt_client.on_message = on_mqtt_message
    mqtt_client.enable_logger(logger) # Correção: enable_logger
    logger.info("Cliente MQTT configurado.")

def start_mqtt_loop():
    global mqtt_client
    try:
        logger.info(f"Conectando ao broker em {config.MQTT_BROKER_HOST}:{config.MQTT_BROKER_PORT}")
        mqtt_client.connect(config.MQTT_BROKER_HOST, config.MQTT_BROKER_PORT, config.MQTT_KEEPALIVE)
        mqtt_client.loop_forever() 
    except Exception as e:
        logger.critical(f"Falha crítica no loop MQTT: {e}", exc_info=True)

# --- Ponto de Entrada ---
if __name__ == '__main__':
    setup_mqtt_client()
    socketio.start_background_task(start_mqtt_loop)
    logger.info("Iniciando servidor Flask-SocketIO (Modo Original)...")
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True, use_reloader=False)