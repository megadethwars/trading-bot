#!/usr/bin/env python3
"""
🚀 TRADING BOT V1 - Script Principal
==================================

Sistema de análisis automático de acciones del IPC México y IBEX España
con análisis técnico, sentimientos de noticias y persistencia de datos.

Uso:
    python trading_bot.py [opciones]

Autor: Tu nombre
Fecha: Enero 2026
"""

import argparse
import sys
from database import TradingDatabase
from processorDirect import AccionDirect, main as processor_main
from acciones import ACCIONES_IPC_IBEX

def show_banner():
    """Muestra el banner de inicio del trading bot"""
    print("🚀" + "="*60 + "🚀")
    print("    TRADING BOT V1 - Análisis Automático de Acciones")
    print("="*64)
    print("📊 IPC México + IBEX España | 💾 Base de datos SQLite")
    print("📈 Análisis Técnico | 💭 Sentimientos | 🔔 Alertas")
    print("="*64)

def analyze_single_stock(ticker: str):
    """Analiza una sola acción específica"""
    # Buscar la acción en la lista
    stock_info = None
    for t, name, country in ACCIONES_IPC_IBEX:
        if t.upper() == ticker.upper():
            stock_info = (t, name, country)
            break
    
    if not stock_info:
        print(f"❌ Acción '{ticker}' no encontrada en la lista.")
        print("📋 Acciones disponibles:")
        for t, name, country in ACCIONES_IPC_IBEX[:10]:  # Mostrar solo las primeras 10
            print(f"   • {t} - {name} ({country})")
        print("   ... y más")
        return
    
    ticker, name, country = stock_info
    db = TradingDatabase()
    
    print(f"\n🔍 Analizando: {ticker} - {name} ({country})")
    print("-" * 50)
    
    accion = AccionDirect(ticker, name, country, db)
    accion.descargar_datos(periodo='3mo', intervalo='1d')
    
    if accion.datos is None or accion.datos.empty:
        print(f"❌ No se pudieron obtener datos para {ticker}")
        return
    
    datos_limpios = accion.datos.dropna()
    
    # Mostrar análisis
    rec_code, rec_text = accion.recomendar(datos_limpios)
    trend_code, trend_text = accion.tendencia(datos_limpios)
    
    # Colores para la salida
    rec_color = "\033[92m" if rec_code in [5, 6] else "\033[91m" if rec_code in [4, 7] else ""
    trend_color = "\033[92m" if trend_code == 3 else "\033[91m" if trend_code == 4 else ""
    reset_color = "\033[0m"
    
    try:
        close_price = float(datos_limpios['Close'].iloc[-1])
        rsi_value = float(datos_limpios['RSI'].iloc[-1])
        
        print(f"📊 Precio actual: ${close_price:.2f}")
        print(f"📈 RSI (14): {rsi_value:.2f}")
    except (KeyError, IndexError, TypeError):
        print("📊 Datos de precio no disponibles")
    
    print(f"🎯 {rec_color}Recomendación: {rec_text}{reset_color}")
    print(f"📊 {trend_color}Tendencia: {trend_text}{reset_color}")
    
    # Análisis de sentimientos
    from sentimiento import analizar_sentimiento_noticias
    sentimiento = analizar_sentimiento_noticias(ticker, name)
    
    if 'error' not in sentimiento:
        total_news = sentimiento.get('positivo', 0) + sentimiento.get('negativo', 0) + sentimiento.get('neutral', 0)
        print(f"📰 Noticias analizadas: {total_news}")
        if total_news > 0:
            print(f"   😊 Positivas: {sentimiento.get('positivo', 0)}")
            print(f"   😐 Neutrales: {sentimiento.get('neutral', 0)}")
            print(f"   😞 Negativas: {sentimiento.get('negativo', 0)}")

def show_portfolio_summary():
    """Muestra un resumen del portafolio completo"""
    db = TradingDatabase()
    stats = db.get_stats()
    
    print("\n📊 RESUMEN DEL PORTAFOLIO")
    print("=" * 30)
    print(f"💾 Acciones en BD: {stats['stocks_metadata']}")
    print(f"📈 Datos de precios: {stats['price_data']:,}")
    print(f"🎯 Recomendaciones: {stats['recommendations']}")
    print(f"📅 Última actualización: {stats['latest_price_date']}")
    
    # Top recomendaciones
    import sqlite3
    conn = sqlite3.connect(db.db_path)
    cursor = conn.cursor()
    
    print("\n🚀 OPORTUNIDADES DE COMPRA:")
    cursor.execute('''
        SELECT s.ticker, s.name, r.recommendation_text, r.close_price
        FROM recommendations r
        JOIN stocks_metadata s ON r.ticker = s.ticker
        WHERE r.recommendation_code IN (5, 6)
        ORDER BY r.date DESC
        LIMIT 5
    ''')
    
    buy_opportunities = cursor.fetchall()
    if buy_opportunities:
        for ticker, name, rec, price in buy_opportunities:
            print(f"   🟢 {ticker} ({name[:20]}...) - {rec} - ${price:.2f}")
    else:
        print("   ⚪ No hay oportunidades de compra detectadas")
    
    print("\n⚠️ SEÑALES DE VENTA:")
    cursor.execute('''
        SELECT s.ticker, s.name, r.recommendation_text, r.close_price
        FROM recommendations r
        JOIN stocks_metadata s ON r.ticker = s.ticker
        WHERE r.recommendation_code IN (4, 7)
        ORDER BY r.date DESC
        LIMIT 5
    ''')
    
    sell_signals = cursor.fetchall()
    if sell_signals:
        for ticker, name, rec, price in sell_signals:
            print(f"   🔴 {ticker} ({name[:20]}...) - {rec} - ${price:.2f}")
    else:
        print("   ⚪ No hay señales de venta detectadas")
    
    conn.close()

def main():
    """Función principal del trading bot"""
    parser = argparse.ArgumentParser(
        description='Trading Bot V1 - Análisis automático de acciones',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  python trading_bot.py                    # Analizar todas las acciones
  python trading_bot.py -s WALMEX.MX      # Analizar solo Walmart México
  python trading_bot.py --summary         # Mostrar resumen del portafolio
  python trading_bot.py --list            # Listar acciones disponibles
        """
    )
    
    parser.add_argument('-s', '--stock', 
                       help='Analizar una acción específica (ej: WALMEX.MX)')
    parser.add_argument('--summary', action='store_true',
                       help='Mostrar resumen del portafolio')
    parser.add_argument('--list', action='store_true',
                       help='Listar todas las acciones disponibles')
    parser.add_argument('--no-banner', action='store_true',
                       help='No mostrar banner de inicio')
    
    args = parser.parse_args()
    
    # Mostrar banner
    if not args.no_banner:
        show_banner()
    
    try:
        if args.list:
            print("\n📋 ACCIONES DISPONIBLES:")
            print("=" * 25)
            current_country = ""
            for ticker, name, country in ACCIONES_IPC_IBEX:
                if country != current_country:
                    current_country = country
                    flag = "🇲🇽" if country == "Mexico" else "🇪🇸"
                    print(f"\n{flag} {country.upper()}:")
                print(f"   {ticker:<15} - {name}")
        
        elif args.summary:
            show_portfolio_summary()
        
        elif args.stock:
            analyze_single_stock(args.stock)
        
        else:
            # Análisis completo de todas las acciones
            print("\n🔄 Iniciando análisis completo...")
            processor_main()
    
    except KeyboardInterrupt:
        print("\n\n⏹️ Análisis interrumpido por el usuario")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error durante el análisis: {str(e)}")
        sys.exit(1)
    
    if not args.no_banner:
        print("\n✅ Análisis completado exitosamente!")
        print("📊 Para ver estadísticas: python show_stats.py")

if __name__ == "__main__":
    main()