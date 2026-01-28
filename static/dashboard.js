// Trading Bot V1 Dashboard - JavaScript Functionality

class TradingDashboard {
    constructor() {
        this.autoRefreshInterval = null;
        this.refreshIntervalMs = 30000; // 30 segundos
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
                this.displayPortfolioSummary(data.resumen);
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

    displayPortfolioSummary(resumen) {
        document.getElementById('totalSymbols').textContent = resumen.total_symbols;
        document.getElementById('totalRecords').textContent = resumen.total_records.toLocaleString();
        document.getElementById('recentRecs').textContent = resumen.recent_recommendations;
        
        // Mostrar distribución de recomendaciones
        const badgesContainer = document.getElementById('recommendationBadges');
        badgesContainer.innerHTML = '';
        
        for (const [rec, count] of Object.entries(resumen.distribution)) {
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

        const conditions = alert.conditions.map(condition => 
            `<span class="badge bg-secondary">${condition}</span>`
        ).join('');

        return `
            <div class="alert-card card priority-${alert.priority} fade-in" data-symbol="${alert.symbol}" data-priority="${alert.priority}" data-recommendation="${alert.recommendation}">
                <div class="card-body">
                    <div class="row align-items-center">
                        <div class="col-md-2">
                            <div class="d-flex align-items-center">
                                <i class="${priorityIcon[alert.priority]} text-${alert.priority} me-2"></i>
                                <span class="alert-symbol">${alert.symbol}</span>
                            </div>
                            <small class="text-muted">${alert.timestamp}</small>
                        </div>
                        <div class="col-md-2">
                            <div class="alert-price text-${alert.priority}">$${alert.price}</div>
                            <small class="text-muted">Precio actual</small>
                        </div>
                        <div class="col-md-2">
                            <div class="alert-rsi">RSI: ${alert.rsi}</div>
                            <small class="text-muted">SMA20: $${alert.sma20}</small>
                        </div>
                        <div class="col-md-2">
                            <span class="rec-badge ${alert.recommendation}">${alert.recommendation}</span>
                        </div>
                        <div class="col-md-3">
                            <div class="alert-conditions">
                                ${conditions}
                            </div>
                        </div>
                        <div class="col-md-1">
                            <button class="btn btn-analyze btn-sm" onclick="dashboard.showAnalysisModal('${alert.symbol}')">
                                <i class="fas fa-chart-bar"></i>
                            </button>
                        </div>
                    </div>
                    <div class="row mt-2">
                        <div class="col-12">
                            <small class="text-muted"><strong>Razón:</strong> ${alert.reason}</small>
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
        const recFilter = document.getElementById('filterRecommendation').value;
        const symbolFilter = document.getElementById('filterSymbol').value.toUpperCase();
        
        const cards = document.querySelectorAll('.alert-card');
        
        cards.forEach(card => {
            const priority = card.dataset.priority;
            const recommendation = card.dataset.recommendation;
            const symbol = card.dataset.symbol;
            
            let show = true;
            
            if (priorityFilter !== 'all' && priority !== priorityFilter) show = false;
            if (recFilter !== 'all' && recommendation !== recFilter) show = false;
            if (symbolFilter && !symbol.includes(symbolFilter)) show = false;
            
            card.style.display = show ? 'block' : 'none';
        });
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
        
        console.log('Auto-refresh iniciado (cada 30 segundos)');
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