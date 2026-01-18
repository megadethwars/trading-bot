import requests
from bs4 import BeautifulSoup
from textblob import TextBlob

def analizar_sentimiento_noticias(ticker, nombre, fuente='https://es.investing.com/search/?q='):
    """
    Busca noticias recientes sobre la acción y analiza el sentimiento.
    Retorna: {'positivo': X, 'negativo': Y, 'neutral': Z, 'noticias': [lista de titulares]}
    """
    url = f"{fuente}{nombre}"
    try:
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(resp.text, 'html.parser')
        # Ejemplo: buscar titulares en Investing
        titulares = [a.text for a in soup.select('a.title')]
        resultado = {'positivo': 0, 'negativo': 0, 'neutral': 0, 'noticias': []}
        for t in titulares:
            analisis = TextBlob(t)
            pol = analisis.sentiment.polarity
            if pol > 0.1:
                resultado['positivo'] += 1
            elif pol < -0.1:
                resultado['negativo'] += 1
            else:
                resultado['neutral'] += 1
            resultado['noticias'].append(t)
        return resultado
    except Exception as e:
        return {'error': str(e), 'noticias': []}
