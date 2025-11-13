document.addEventListener('DOMContentLoaded', () => {
    const socket = io(); 

    // Elementos dos Cards
    const temperaturaValue = document.getElementById('temperatura-value');
    const umidadeValue = document.getElementById('umidade-value');
    const pressaoValue = document.getElementById('pressao-value');
    
    // Elementos da Tabela de Anomalia
    const anomalyTableBody = document.querySelector('#anomaly-table tbody');
    const noAnomalyMessage = document.getElementById('no-anomaly-message');

    // Função para adicionar uma nova anomalia à tabela
    function addAnomalyRow(anomaly) {
        if (noAnomalyMessage) {
            noAnomalyMessage.style.display = 'none'; // Esconde a mensagem "Nenhuma anomalia..."
        }

        const newRow = anomalyTableBody.insertRow(0); // Adiciona no topo da tabela
        newRow.classList.add('anomaly-row'); // Adiciona classe para estilo

        newRow.innerHTML = `
            <td>${anomaly.hora}</td>
            <td>${anomaly.sensor}</td>
            <td>${anomaly.tipo.charAt(0).toUpperCase() + anomaly.tipo.slice(1)}</td>
            <td>${anomaly.valor}</td>
            <td>${anomaly.mensagem}</td>
        `;

        // Limita o número de linhas para não sobrecarregar
        if (anomalyTableBody.rows.length > 10) {
            anomalyTableBody.deleteRow(10); // Remove a linha mais antiga
        }
    }

    // --- Listeners de Eventos Socket.IO ---

    // Evento para atualizar os cards superiores
    socket.on('sensor_update', (data) => {
        console.log('Atualização de card recebida:', data);
        const valueElement = document.getElementById(`${data.type}-value`);
        if (valueElement) {
            valueElement.textContent = `${data.value}${data.unit}`;
        }
    });

    // Evento para carregar dados iniciais dos cards
    socket.on('current_sensor_data', (data) => {
        console.log('Dados de sensores iniciais recebidos:', data);
        for (const type in data) {
            const valueElement = document.getElementById(`${type}-value`);
            if (valueElement) {
                valueElement.textContent = `${data[type].valor}${data[type].unidade}`;
            }
        }
    });

    // Evento para carregar anomalias existentes ao conectar
    socket.on('current_anomalies', (anomalies) => {
        console.log('Anomalias iniciais recebidas:', anomalies);
        anomalies.forEach(anomaly => addAnomalyRow(anomaly));
        if (anomalies.length === 0 && noAnomalyMessage) {
             noAnomalyMessage.style.display = 'block';
        }
    });

    // Evento para adicionar novas anomalias em tempo real
    socket.on('new_anomaly_alert', (anomaly) => {
        console.log('Nova anomalia recebida:', anomaly);
        addAnomalyRow(anomaly);
    });

    // --- Logs de Conexão ---
    socket.on('connect', () => console.log('Conectado ao servidor Socket.IO!'));
    socket.on('disconnect', () => console.log('Desconectado do servidor Socket.IO.'));
    socket.on('connect_error', (error) => console.error('Erro de conexão Socket.IO:', error));
});