// Trading Bot V1 Dashboard - JavaScript Functionality

class TradingDashboard {
    constructor() {
        this.autoRefreshInterval = null;
        this.refreshIntervalMs = 60000; // 1 minuto
        this.lastUpdateTime = null;
        
        this.initializeEventListeners();
        this.loadInitialData();
        this.startAutoRefresh();
    }

    initializeEventListeners() {
        // Auto refresh toggle
        document.getElementById('autoRefresh').addEventListener('change', (e) => {
            if (e.target.checked) {
                this.startAutoRefresh();
            } else {
                this.stopAutoRefresh();
            }
        });

        // Filtros
        document.getElementById('filterPriority').addEventListener('change', () => this.applyFilters());
        document.getElementById('filterRecommendation').addEventListener('change', () => this.applyFilters());
        document.getElementById('filterSymbol').addEventListener('input', () => this.applyFilters());
        
        // Refresh button
        document.getElementById('refreshBtn').addEventListener('click', () => this.refreshData());
    }

    async loadInitialData() {
        try {
            await Promise.all([
                this.loadPortfolioSummary(),
                this.loadAlerts()
            ]);
            this.updateLastUpdateTime();
        } catch (error) {
            this.showToast('Error', 'Error cargando datos iniciales: ' + error.message, 'danger');
        }
    }

    async loadPortfolioSummary() {
        try {
            const response = await fetch('/api/resumen');
            const data = await response.json();
            
            if (data.status === 'success') {
                this.displayPortfolioSummary(data);
            } else {
                throw new Error(data.message);
            }
        } catch (error) {
            console.error('Error loading portfolio summary:', error);
            this.showToast('Error', 'Error cargando resumen del portafolio', 'warning');
        }
    }

    async loadAlerts() {
        try {
            const response = await fetch('/api/alertas');
            const data = await response.json();
            
            if (data.status === 'success') {
                this.displayAlerts(data.alertas);
                document.getElementById('activeAlerts').textContent = data.total;
            } else {
                throw new Error(data.message);
            }
        } catch (error) {
            console.error('Error loading alerts:', error);
            this.displayAlertsError();
        }
    }

    displayPortfolioSummary(data) {
        document.getElementById('totalSymbols').textContent = data.total_symbols;
        document.getElementById('totalRecords').textContent = data.total_records.toLocaleString();
        document.getElementById('recentRecs').textContent = data.recent_recommendations;
        document.getElementById('activeAlerts').textContent = data.active_alerts;
        
        // Mostrar distribución de recomendaciones
        const badgesContainer = document.getElementById('recommendationBadges');
        badgesContainer.innerHTML = '';
        
        for (const [rec, count] of Object.entries(data.distribucion_recomendaciones)) {
            const badge = document.createElement('span');
            badge.className = `rec-badge ${rec}`;
            badge.textContent = `${rec}: ${count}`;
            badgesContainer.appendChild(badge);
        }
    }

    displayAlerts(alerts) {
        const container = document.getElementById('alertsList');
        
        if (alerts.length === 0) {
            container.innerHTML = this.getEmptyState();
            return;
        }

        let html = '';
        for (const alert of alerts) {
            html += this.createAlertCard(alert);
        }
        
        container.innerHTML = html;
        this.attachAlertEventListeners();
    }

    createAlertCard(alert) {
        const priorityIcon = {
            'danger': 'fas fa-exclamation-triangle',
            'warning': 'fas fa-exclamation',
            'success': 'fas fa-arrow-up',
            'info': 'fas fa-info-circle'
        };

        const formatDate = (dateString) => {
            const date = new Date(dateString);
            return date.toLocaleTimeString('es-ES', { 
                hour: '2-digit', 
                minute: '2-digit',
                second: '2-digit'
            });
        };

        return `
            <div class="alert-card card priority-${alert.nivel} fade-in" data-symbol="${alert.ticker}" data-priority="${alert.nivel}" data-type="${alert.tipo}">
                <div class="card-body">
                    <div class="row align-items-center">
                        <div class="col-md-3">
                            <div class="d-flex align-items-center">
                                <i class="${priorityIcon[alert.nivel]} text-${alert.nivel} me-2"></i>
                                <div>
                                    <div class="alert-symbol">${alert.ticker}</div>
                                    <small class="text-muted">${alert.nombre} (${alert.pais})</small>
                                </div>
                            </div>
                        </div>
                        <div class="col-md-2">
                            <div class="alert-tipo">
                                <span class="badge bg-${alert.nivel === 'danger' ? 'danger' : alert.nivel === 'warning' ? 'warning' : 'success'}">${alert.tipo}</span>
                            </div>
                        </div>
                        <div class="col-md-2">
                            <div class="alert-valor">${alert.valor}</div>
                            <small class="text-muted">Indicador</small>
                        </div>
                        <div class="col-md-3">
                            <div class="alert-mensaje">${alert.mensaje}</div>
                        </div>
                        <div class="col-md-2">
                            <small class="text-muted">${formatDate(alert.fecha)}</small>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    attachAlertEventListeners() {
        // Event listeners para cards de alertas si es necesario
    }

    applyFilters() {
        const priorityFilter = document.getElementById('filterPriority').value;
        const typeFilter = document.getElementById('filterRecommendation').value; // Mantener ID pero usar para tipo
        const symbolFilter = document.getElementById('filterSymbol').value.toUpperCase();
        
        const cards = document.querySelectorAll('.alert-card');
        
        cards.forEach(card => {
            const priority = card.dataset.priority;
            const alertType = card.dataset.type;
            const symbol = card.dataset.symbol;
            
            let show = true;
            
            if (priorityFilter !== 'all' && priority !== priorityFilter) show = false;
            if (typeFilter !== 'all' && alertType !== typeFilter) show = false;
            if (symbolFilter && !symbol.includes(symbolFilter)) show = false;
            
            card.style.display = show ? 'block' : 'none';
        });
    }

    async showMLPrediction(symbol) {
        const modal = new bootstrap.Modal(document.getElementById('mlModal'));
        document.getElementById('mlModalSymbol').textContent = symbol;
        document.getElementById('mlContent').innerHTML = `
            <div class="text-center py-4">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Procesando IA...</span>
                </div>
                <p class="mt-2">Ejecutando predicciones ML para ${symbol}...</p>
            </div>
        `;
        
        modal.show();
        
        try {
            const response = await fetch(`/api/ml/predict/${symbol}`);
            const data = await response.json();
            
            if (data.status === 'success') {
                this.displayMLPredictions(data.predictions, symbol);
            } else {
                throw new Error(data.message);
            }
        } catch (error) {
            document.getElementById('mlContent').innerHTML = `
                <div class="alert alert-warning">
                    <h6><i class="fas fa-exclamation-triangle me-2"></i>Modelo ML no disponible</h6>
                    <p>${error.message}</p>
                    <p class="mb-0">El modelo necesita ser entrenado primero. Usa el botón "Entrenar Modelo" para crearlo.</p>
                </div>
            `;
        }
    }

    displayMLPredictions(predictions, symbol) {
        let html = '<div class="row">';
        
        // Predicción de Precio
        if (predictions.price) {
            const price = predictions.price;
            const changeClass = price.price_change_pct >= 0 ? 'text-success' : 'text-danger';
            const changeIcon = price.price_change_pct >= 0 ? 'fa-arrow-up' : 'fa-arrow-down';
            
            html += `
                <div class="col-md-6">
                    <div class="card">
                        <div class="card-header bg-primary text-white">
                            <h6 class="mb-0"><i class="fas fa-chart-line me-2"></i>Predicción de Precio</h6>
                        </div>
                        <div class="card-body">
                            <div class="row">
                                <div class="col-6">
                                    <small class="text-muted">Precio Actual</small>
                                    <h5 class="mb-0">$${price.current_price.toFixed(2)}</h5>
                                </div>
                                <div class="col-6">
                                    <small class="text-muted">Precio Predicho</small>
                                    <h5 class="mb-0 ${changeClass}">$${price.predicted_price.toFixed(2)}</h5>
                                </div>
                            </div>
                            <hr>
                            <div class="d-flex justify-content-between align-items-center">
                                <span>Cambio Esperado:</span>
                                <span class="${changeClass}">
                                    <i class="fas ${changeIcon} me-1"></i>
                                    ${Math.abs(price.price_change_pct).toFixed(2)}%
                                </span>
                            </div>
                            <div class="d-flex justify-content-between align-items-center mt-2">
                                <span>Confianza:</span>
                                <span class="badge bg-info">${price.confidence}</span>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        } else {
            html += `
                <div class="col-md-6">
                    <div class="alert alert-warning">
                        <h6>Predicción de Precio</h6>
                        <p class="mb-0">Modelo no disponible</p>
                    </div>
                </div>
            `;
        }
        
        // Predicción de Señal
        if (predictions.signal) {
            const signal = predictions.signal;
            let signalClass = 'secondary';
            let signalIcon = 'fa-minus';
            
            if (signal.signal === 'BUY') {
                signalClass = 'success';
                signalIcon = 'fa-arrow-up';
            } else if (signal.signal === 'SELL') {
                signalClass = 'danger';
                signalIcon = 'fa-arrow-down';
            }
            
            const confidenceClass = signal.confidence === 'Alta' ? 'success' : 
                                   signal.confidence === 'Media' ? 'warning' : 'secondary';
            
            html += `
                <div class="col-md-6">
                    <div class="card">
                        <div class="card-header bg-${signalClass} text-white">
                            <h6 class="mb-0"><i class="fas fa-robot me-2"></i>Señal de Trading</h6>
                        </div>
                        <div class="card-body text-center">
                            <div class="mb-3">
                                <i class="fas ${signalIcon} fa-3x text-${signalClass}"></i>
                            </div>
                            <h3 class="text-${signalClass} mb-2">${signal.signal}</h3>
                            <div class="mb-3">
                                <span class="badge bg-${confidenceClass}">Confianza: ${signal.confidence}</span>
                            </div>
                            <div class="small">
                                <div>Probabilidad: ${(signal.probability * 100).toFixed(1)}%</div>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        } else {
            html += `
                <div class="col-md-6">
                    <div class="alert alert-warning">
                        <h6>Señal de Trading</h6>
                        <p class="mb-0">Modelo no disponible</p>
                    </div>
                </div>
            `;
        }
        
        html += '</div>';
        
        // Información adicional
        html += `
            <div class="row mt-3">
                <div class="col-12">
                    <div class="alert alert-info">
                        <h6><i class="fas fa-info-circle me-2"></i>Sobre las Predicciones ML</h6>
                        <ul class="mb-0 small">
                            <li><strong>Predicción de Precio:</strong> Usa Random Forest con 20+ indicadores técnicos</li>
                            <li><strong>Señal de Trading:</strong> Clasificación basada en patrones históricos</li>
                            <li><strong>Confianza:</strong> Alta (>60%), Media (40-60%), Baja (<40%)</li>
                            <li><strong>Advertencia:</strong> Las predicciones son probabilísticas, no garantías</li>
                        </ul>
                    </div>
                </div>
            </div>
        `;
        
        document.getElementById('mlContent').innerHTML = html;
    }

    async trainMLModel() {
        const symbol = document.getElementById('mlModalSymbol').textContent;
        const trainBtn = document.getElementById('mlTrainBtn');
        
        // Deshabilitar botón
        trainBtn.disabled = true;
        trainBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Entrenando...';
        
        try {
            const response = await fetch(`/api/ml/train/${symbol}`);
            const data = await response.json();
            
            if (data.status === 'success') {
                this.showToast('Éxito', `Entrenamiento ML iniciado para ${symbol}`, 'success');
            } else {
                throw new Error(data.message);
            }
        } catch (error) {
            this.showToast('Error', 'Error iniciando entrenamiento: ' + error.message, 'danger');
        } finally {
            // Rehabilitar botón
            trainBtn.disabled = false;
            trainBtn.innerHTML = '<i class="fas fa-graduation-cap me-2"></i>Entrenar Modelo';
        }
    }

    async showAnalysisModal(symbol) {
        const modal = new bootstrap.Modal(document.getElementById('analysisModal'));
        document.getElementById('modalSymbol').textContent = symbol;
        document.getElementById('analysisContent').innerHTML = `
            <div class="text-center py-4">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Analizando...</span>
                </div>
                <p class="mt-2">Ejecutando análisis de ${symbol}...</p>
            </div>
        `;
        
        modal.show();
        
        try {
            const response = await fetch(`/api/analisis/${symbol}`);
            const data = await response.json();
            
            if (data.status === 'success') {
                this.displayAnalysisResult(data.analysis);
            } else {
                throw new Error(data.message);
            }
        } catch (error) {
            document.getElementById('analysisContent').innerHTML = `
                <div class="alert alert-danger">
                    <h6>Error en el análisis</h6>
                    <p>${error.message}</p>
                </div>
            `;
        }
    }

    displayAnalysisResult(analysis) {
        let html = '';
        
        for (const [key, value] of Object.entries(analysis)) {
            if (typeof value === 'object' && value !== null) {
                html += `
                    <div class="analysis-item">
                        <h6>${this.formatKey(key)}</h6>
                        <div class="row">
                `;
                
                for (const [subKey, subValue] of Object.entries(value)) {
                    html += `
                        <div class="col-md-6">
                            <div class="tech-indicator">
                                <span class="tech-label">${this.formatKey(subKey)}</span>
                                <span class="tech-value">${this.formatValue(subValue)}</span>
                            </div>
                        </div>
                    `;
                }
                
                html += '</div></div>';
            } else {
                html += `
                    <div class="analysis-item">
                        <h6>${this.formatKey(key)}</h6>
                        <p class="analysis-value">${this.formatValue(value)}</p>
                    </div>
                `;
            }
        }
        
        document.getElementById('analysisContent').innerHTML = html;
    }

    formatKey(key) {
        return key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
    }

    formatValue(value) {
        if (typeof value === 'number') {
            return value.toFixed(2);
        }
        return value;
    }

    getEmptyState() {
        return `
            <div class="empty-state">
                <i class="fas fa-bell-slash"></i>
                <h5>No hay alertas activas</h5>
                <p>No se encontraron alertas que coincidan con los criterios actuales.</p>
                <button class="btn btn-primary" onclick="dashboard.refreshData()">
                    <i class="fas fa-sync-alt me-2"></i>Actualizar datos
                </button>
            </div>
        `;
    }

    displayAlertsError() {
        document.getElementById('alertsList').innerHTML = `
            <div class="alert alert-warning text-center">
                <i class="fas fa-exclamation-triangle fa-2x mb-3"></i>
                <h5>Error cargando alertas</h5>
                <p>No se pudieron cargar las alertas. Verifica la conexión a la base de datos.</p>
                <button class="btn btn-warning" onclick="dashboard.loadAlerts()">
                    <i class="fas fa-redo me-2"></i>Reintentar
                </button>
            </div>
        `;
    }

    async refreshData() {
        const btn = document.getElementById('refreshBtn');
        const icon = btn.querySelector('i');
        
        // Mostrar estado de carga
        btn.disabled = true;
        icon.classList.add('fa-spin');
        
        try {
            // Ejecutar refresh en el backend
            const response = await fetch('/api/refresh');
            const data = await response.json();
            
            if (data.status === 'success') {
                this.showToast('Éxito', 'Análisis iniciado en segundo plano', 'success');
                
                // Recargar datos después de un momento
                setTimeout(() => {
                    this.loadInitialData();
                }, 5000);
            } else {
                throw new Error(data.message);
            }
        } catch (error) {
            this.showToast('Error', 'Error al refrescar datos: ' + error.message, 'danger');
        } finally {
            btn.disabled = false;
            icon.classList.remove('fa-spin');
        }
    }

    startAutoRefresh() {
        this.stopAutoRefresh(); // Limpiar interval existente
        
        this.autoRefreshInterval = setInterval(() => {
            this.loadInitialData();
        }, this.refreshIntervalMs);
        
        console.log('Auto-refresh iniciado (cada 1 minuto)');
    }

    stopAutoRefresh() {
        if (this.autoRefreshInterval) {
            clearInterval(this.autoRefreshInterval);
            this.autoRefreshInterval = null;
            console.log('Auto-refresh detenido');
        }
    }

    updateLastUpdateTime() {
        const now = new Date();
        this.lastUpdateTime = now;
        document.getElementById('lastUpdate').textContent = 
            `Última actualización: ${now.toLocaleTimeString()}`;
    }

    showToast(title, message, type = 'info') {
        const toastContainer = document.getElementById('toastContainer');
        const toastId = 'toast-' + Date.now();
        
        const bgColor = {
            'success': 'bg-success',
            'warning': 'bg-warning',
            'danger': 'bg-danger',
            'info': 'bg-info'
        };
        
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white ${bgColor[type]} border-0`;
        toast.id = toastId;
        toast.setAttribute('role', 'alert');
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    <strong>${title}:</strong> ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;
        
        toastContainer.appendChild(toast);
        
        const bsToast = new bootstrap.Toast(toast, { delay: 5000 });
        bsToast.show();
        
        // Limpiar toast después de que se oculte
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }
}

// Inicializar dashboard cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', () => {
    window.dashboard = new TradingDashboard();
});

// Manejar visibilidad de la página para pausar/reanudar auto-refresh
document.addEventListener('visibilitychange', () => {
    if (window.dashboard) {
        if (document.hidden) {
            window.dashboard.stopAutoRefresh();
        } else if (document.getElementById('autoRefresh').checked) {
            window.dashboard.startAutoRefresh();
        }
    }
});

// Función global para análisis individual (llamada desde HTML)
window.analyzeSymbol = (symbol) => {
    if (window.dashboard) {
        window.dashboard.showAnalysisModal(symbol);
    }
};