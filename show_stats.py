#!/usr/bin/env python3
"""
Script para mostrar estadísticas finales del sistema de persistencia
"""

from database import TradingDatabase
import sqlite3

def show_database_stats():
    """Muestra estadísticas detalladas de la base de datos"""
    
    db = TradingDatabase()
    stats = db.get_stats()
    
    print("🚀 === RESUMEN FINAL: SISTEMA DE PERSISTENCIA ===")
    print()
    
    print("📊 **ESTADÍSTICAS GENERALES:**")
    for table, count in stats.items():
        if table != 'latest_price_date':
            emoji = "💾" if count > 0 else "❌"
            print(f"   {emoji} {table}: {count:,} registros")
    
    print(f"   📅 Última fecha de datos: {stats.get('latest_price_date', 'N/A')}")
    print()
    
    # Detalles específicos
    conn = sqlite3.connect(db.db_path)
    cursor = conn.cursor()
    
    # Top 5 acciones con más datos
    print("📈 **TOP 5 ACCIONES CON MÁS DATOS:**")
    cursor.execute('''
        SELECT ticker, COUNT(*) as registros
        FROM price_data
        GROUP BY ticker
        ORDER BY registros DESC
        LIMIT 5
    ''')
    
    for ticker, count in cursor.fetchall():
        cursor.execute('SELECT name, country FROM stocks_metadata WHERE ticker = ?', (ticker,))
        meta = cursor.fetchone()
        if meta:
            name, country = meta
            print(f"   🏆 {ticker} ({name}, {country}): {count:,} registros")
    
    print()
    
    # Recomendaciones por tipo
    print("🎯 **DISTRIBUCIÓN DE RECOMENDACIONES:**")
    cursor.execute('''
        SELECT recommendation_text, COUNT(*) as cantidad
        FROM recommendations
        GROUP BY recommendation_text
        ORDER BY cantidad DESC
    ''')
    
    for rec_type, count in cursor.fetchall():
        emoji = "🔴" if rec_type in ["Sobrecompra", "Venta"] else "🟢" if rec_type in ["Sobreventa", "Compra"] else "⚪"
        print(f"   {emoji} {rec_type}: {count}")
    
    print()
    
    # Análisis de sentimientos
    print("💭 **ANÁLISIS DE SENTIMIENTOS:**")
    cursor.execute('''
        SELECT 
            AVG(positive_count) as avg_positive,
            AVG(negative_count) as avg_negative, 
            AVG(neutral_count) as avg_neutral
        FROM sentiment_analysis
        WHERE positive_count + negative_count + neutral_count > 0
    ''')
    
    sentiment_avg = cursor.fetchone()
    if sentiment_avg and any(sentiment_avg):
        pos, neg, neu = sentiment_avg
        total_avg = pos + neg + neu
        if total_avg > 0:
            print(f"   📰 Promedio de noticias por acción: {total_avg:.1f}")
            print(f"   😊 Sentimiento positivo: {(pos/total_avg)*100:.1f}%")
            print(f"   😐 Sentimiento neutral: {(neu/total_avg)*100:.1f}%") 
            print(f"   😞 Sentimiento negativo: {(neg/total_avg)*100:.1f}%")
    
    print()
    
    # Espacio usado
    cursor.execute("SELECT page_count * page_size as size FROM pragma_page_count(), pragma_page_size()")
    db_size = cursor.fetchone()[0]
    print(f"💾 **TAMAÑO DE BASE DE DATOS:** {db_size / 1024 / 1024:.1f} MB")
    
    conn.close()
    
    print()
    print("✅ === SISTEMA DE PERSISTENCIA IMPLEMENTADO EXITOSAMENTE ===")
    print()
    print("🚀 **PRÓXIMOS PASOS RECOMENDADOS:**")
    print("   1. 🤖 Crear agente de alertas automatizado")
    print("   2. 📊 Dashboard web con Flask/FastAPI") 
    print("   3. 🔔 Sistema de notificaciones")
    print("   4. 🧠 Modelos de Machine Learning")
    print("   5. 📱 API REST para acceso externo")

if __name__ == "__main__":
    show_database_stats()