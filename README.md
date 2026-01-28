# 🚀 TRADING BOT V1

Sistema de análisis automático de acciones del **IPC México** y **IBEX España** con análisis técnico, sentimientos de noticias y persistencia de datos SQLite.

## 📋 Características

✅ **Análisis Técnico Completo**
- RSI (Índice de Fuerza Relativa)
- Medias Móviles (SMA 20, SMA 50)
- Bandas de Bollinger
- Detección de tendencias

✅ **Análisis de Sentimientos**
- Scraping de noticias de Yahoo Finance
- Fallback a Google News
- Análisis con TextBlob
- Clasificación positivo/neutral/negativo

✅ **Persistencia de Datos**
- Base de datos SQLite ligera
- Cache inteligente (no re-descarga)
- Historial de recomendaciones
- Seguimiento de sentimientos

✅ **51 Acciones Monitoreadas**
- 🇲🇽 México: IPC (WALMEX, CEMEX, FEMSA, etc.)
- 🇪🇸 España: IBEX 35 (Santander, BBVA, Inditex, etc.)

## 📦 Instalación

```bash
# Instalar dependencias
pip install yfinance textblob beautifulsoup4 requests pandas matplotlib lxml

# Clonar el repositorio
git clone <tu-repo>
cd trading-botV1
```

## 🚀 Uso

### Script Principal: `trading_bot.py`

```bash
# Analizar todas las acciones (proceso completo)
python trading_bot.py

# Analizar una acción específica
python trading_bot.py -s WALMEX.MX
python trading_bot.py -s SAN.MC

# Ver resumen del portafolio con oportunidades
python trading_bot.py --summary

# Listar todas las acciones disponibles
python trading_bot.py --list

# Sin banner (para scripts automatizados)
python trading_bot.py --no-banner --summary
```

### Scripts de Utilidades

```bash
# Ver estadísticas detalladas de la base de datos
python show_stats.py

# Ejecutar tests del sistema de persistencia
python test_persistence.py

# Análisis completo (método legacy)
python processor.py
```

## 🗂️ Estructura del Proyecto

```
trading-botV1/
├── 📄 trading_bot.py        # Script principal
├── 📄 processor.py          # Lógica de análisis técnico
├── 📄 database.py           # Sistema de persistencia SQLite
├── 📄 sentimiento.py        # Análisis de noticias
├── 📄 acciones.py           # Lista de acciones a monitorear
├── 📄 show_stats.py         # Estadísticas de la BD
├── 📄 test_persistence.py   # Tests del sistema
├── 📊 trading_data.db       # Base de datos SQLite (auto-creada)
└── 📄 README.md             # Este archivo
```

## 📊 Base de Datos

El sistema crea automáticamente una base de datos SQLite (`trading_data.db`) con las siguientes tablas:

- **`price_data`**: Precios históricos OHLCV
- **`technical_indicators`**: Indicadores calculados (RSI, SMA, Bollinger)
- **`recommendations`**: Recomendaciones de compra/venta
- **`sentiment_analysis`**: Análisis de noticias
- **`stocks_metadata`**: Información de las acciones

## 🎯 Interpretación de Recomendaciones

| Código | Recomendación | Descripción | Color |
|--------|---------------|-------------|--------|
| 1 | Sin datos | No hay información suficiente | ⚪ |
| 2 | Datos insuficientes | Faltan indicadores | ⚪ |
| 3 | Neutral | Sin señales claras | ⚪ |
| 4 | Sobrecompra | Posible venta | 🔴 |
| 5 | Sobreventa | Oportunidad de compra | 🟢 |
| 6 | Compra | Señal alcista | 🟢 |
| 7 | Venta | Señal bajista | 🔴 |

## 🔔 Ejemplos de Uso

### 1. Análisis Rápido de Portafolio
```bash
python trading_bot.py --summary
```
**Output esperado:**
```
🚀 OPORTUNIDADES DE COMPRA:
   🟢 LABB.MX (Genomma Lab) - Sobreventa - $16.90
   🟢 TEF.MC (Telefónica) - Compra - $3.35

⚠️ SEÑALES DE VENTA:
   🔴 GMEXICOB.MX (Grupo México) - Sobrecompra - $199.95
```

### 2. Análisis Detallado de una Acción
```bash
python trading_bot.py -s BBVA.MC
```
**Output esperado:**
```
📊 Precio actual: $8.45
📈 RSI (14): 72.34
🎯 Recomendación: Sobrecompra
📊 Tendencia: Tendencia alcista
📰 Noticias analizadas: 5
```

## ⚡ Rendimiento

- **Cache inteligente**: Evita re-descargas innecesarias
- **Análisis incremental**: Solo nuevos datos
- **Base ligera**: ~1.6 MB para 51 acciones con 1 año de datos
- **Velocidad**: Análisis completo en ~2-5 minutos

## 🔧 Configuración Avanzada

### Personalizar Lista de Acciones
Edita `acciones.py` para agregar/quitar acciones:

```python
ACCIONES_IPC_IBEX = [
    ('TICKER.MX', 'Nombre Empresa', 'Mexico'),
    ('TICKER.MC', 'Nombre Empresa', 'España'),
]
```

### Ajustar Parámetros de Análisis
En `processor.py`, modifica:
- Períodos de medias móviles (SMA20, SMA50)
- Período RSI (14 días por defecto)
- Multiplicador Bandas de Bollinger (2σ)

## 🚀 Roadmap / Próximas Funcionalidades

- [ ] 🤖 **Agente de Alertas**: Notificaciones automáticas
- [ ] 📊 **Dashboard Web**: Interfaz visual con Flask
- [ ] 🧠 **Machine Learning**: Modelos predictivos
- [ ] 📱 **API REST**: Endpoints para aplicaciones
- [ ] 🔔 **Telegram Bot**: Alertas por mensajes
- [ ] 📈 **Backtesting**: Evaluación de estrategias
- [ ] 🌐 **Más mercados**: NYSE, NASDAQ, otros

## 🐛 Troubleshooting

**Error: "No hay datos para graficar"**
- Verificar conexión a internet
- Algunos tickers pueden estar deslistados

**Error: "Failed to connect"**
- Yahoo Finance a veces tiene límites de rate
- Esperar unos minutos y reintentar

**Error: "Datos insuficientes"**
- Acción nueva o con poco historial
- Reducir período de análisis (3mo en lugar de 1y)

## 📄 Licencia

Este proyecto es de código abierto. Siéntete libre de usar, modificar y distribuir.

---

**Autor**: Tu nombre  
**Fecha**: Enero 2026  
**Versión**: 1.0  

🚀 **¡Happy Trading!** 📈