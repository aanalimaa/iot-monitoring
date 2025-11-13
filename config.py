import logging

# Configurações do Broker MQTT
MQTT_BROKER_HOST = "localhost"
MQTT_BROKER_PORT = 1883
MQTT_KEEPALIVE = 60

# Tópicos MQTT (usando wildcards para extensibilidade)
TOPICO_LEITURAS = "iot/dados/leitura"  # Tópico base para leituras
TOPICO_ALERTAS = "iot/dados/alerta"   # Tópico base para alertas

# IDs dos Clientes MQTT
CLIENT_ID_COLETA = "coleta_servico_01"
CLIENT_ID_ANALISE = "analise_servico_01"
CLIENT_ID_NOTIFICACAO = "notificacao_servico_01"
CLIENT_ID_DASHBOARD = "dashboard_servico_01" 

# Formato de Log
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)

# Regras de Negócio para Detecção de Anomalias
# Centralizadas aqui para fácil modificação sem alterar a lógica do serviço.
REGRAS_ANOMALIA = {
    'temperatura': {'min': -5.0, 'max': 40.0},
    'umidade': {'min': 20.0, 'max': 80.0},
    'pressao': {'min': 950.0, 'max': 1050.0},
}