import yfinance as yf
import requests
from bs4 import BeautifulSoup
from textblob import TextBlob
from typing import Dict, List
import time
import random

def analizar_sentimiento_yahoo_news(ticker: str) -> Dict:
    """
    Obtiene noticias de Yahoo Finance para el ticker y analiza sentimiento.
    Usa la API oficial de yfinance que es más confiable.
    """
    try:
        # Obtener objeto de yfinance
        stock = yf.Ticker(ticker)
        
        # Intentar obtener noticias
        news = stock.news
        
        if not news:
            return {'positivo': 0, 'negativo': 0, 'neutral': 0, 'noticias': [], 
                   'sentiment_score': 0.0, 'source': 'yahoo_finance'}
        
        resultado = {
            'positivo': 0, 
            'negativo': 0, 
            'neutral': 0, 
            'noticias': [],
            'sentiment_score': 0.0,
            'source': 'yahoo_finance'
        }
        
        total_sentiment = 0.0
        
        for item in news[:10]:  # Limitar a 10 noticias más recientes
            titulo = item.get('title', '')
            if titulo:
                # Análisis de sentimiento con TextBlob
                analisis = TextBlob(titulo)
                pol = analisis.sentiment.polarity
                
                total_sentiment += pol
                
                if pol > 0.1:
                    resultado['positivo'] += 1
                elif pol < -0.1:
                    resultado['negativo'] += 1
                else:
                    resultado['neutral'] += 1
                
                resultado['noticias'].append({
                    'titulo': titulo,
                    'sentimiento': pol,
                    'link': item.get('link', ''),
                    'publisher': item.get('publisher', {}).get('name', 'Unknown')
                })
        
        # Calcular score promedio de sentimiento
        if len(resultado['noticias']) > 0:
            resultado['sentiment_score'] = total_sentiment / len(resultado['noticias'])
        
        return resultado
        
    except Exception as e:
        print(f"Error obteniendo noticias de Yahoo para {ticker}: {str(e)}")
        return {'error': str(e), 'noticias': [], 'sentiment_score': 0.0}

def analizar_sentimiento_google_news(ticker: str, nombre: str) -> Dict:
    """
    Busca noticias en Google News como respaldo.
    Método alternativo si Yahoo News falla.
    """
    try:
        # Usar Google News RSS
        query = f"{nombre} {ticker.replace('.MX', '').replace('.MC', '')}"
        url = f"https://news.google.com/rss/search?q={query}&hl=es&gl=ES&ceid=ES:es"
        
        # Headers para evitar bloqueos
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # Pequeña pausa para evitar rate limiting
        time.sleep(random.uniform(1, 3))
        
        resp = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(resp.content, 'xml')
        
        items = soup.find_all('item')[:5]  # Limitar a 5 noticias
        
        resultado = {
            'positivo': 0, 
            'negativo': 0, 
            'neutral': 0, 
            'noticias': [],
            'sentiment_score': 0.0,
            'source': 'google_news'
        }
        
        total_sentiment = 0.0
        
        for item in items:
            titulo = item.title.text if item.title else ''
            if titulo:
                analisis = TextBlob(titulo)
                pol = analisis.sentiment.polarity
                
                total_sentiment += pol
                
                if pol > 0.1:
                    resultado['positivo'] += 1
                elif pol < -0.1:
                    resultado['negativo'] += 1
                else:
                    resultado['neutral'] += 1
                
                resultado['noticias'].append({
                    'titulo': titulo,
                    'sentimiento': pol,
                    'link': item.link.text if item.link else '',
                    'publisher': 'Google News'
                })
        
        if len(resultado['noticias']) > 0:
            resultado['sentiment_score'] = total_sentiment / len(resultado['noticias'])
        
        return resultado
        
    except Exception as e:
        print(f"Error obteniendo noticias de Google para {ticker}: {str(e)}")
        return {'error': str(e), 'noticias': [], 'sentiment_score': 0.0}

def analizar_sentimiento_noticias(ticker: str, nombre: str) -> Dict:
    """
    Función principal que intenta múltiples fuentes de noticias.
    Primero Yahoo Finance, luego Google News como respaldo.
    """
    # Intentar con Yahoo Finance primero
    resultado = analizar_sentimiento_yahoo_news(ticker)
    
    # Si Yahoo falla o no tiene noticias, intentar Google News
    if 'error' in resultado or len(resultado['noticias']) == 0:
        print(f"Yahoo News falló para {ticker}, intentando Google News...")
        resultado = analizar_sentimiento_google_news(ticker, nombre)
    
    return resultado
