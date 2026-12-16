import random
import re


def _limpiar_frase(texto):
    return texto.strip(" \n\t.,;:()\"'")


def _extraer_sujeto_y_predicado(oracion):
    """Analiza la estructura de la oración para formular una pregunta natural."""
    # 1. Patrón de definición: "X es Y" / "X son Y" / "X define Y" / "X permite Y"
    patron_verbos = re.search(
        r'^(.+?)\s+(es|son|define|definen|permite|permiten|separa|separan|consiste en|representa|representan)\s+(.+)$',
        oracion,
        re.IGNORECASE
    )
    if patron_verbos:
        sujeto = _limpiar_frase(patron_verbos.group(1))
        verbo = patron_verbos.group(2).lower()
        predicado = _limpiar_frase(patron_verbos.group(3))

        if len(sujeto.split()) <= 7 and len(predicado.split()) >= 3:
            if verbo in ("es", "son", "consiste en"):
                pregunta = f"Según el documento, ¿qué {verbo} {sujeto.lower()}?"
            elif verbo in ("define", "definen"):
                pregunta = f"¿Qué {verbo} {sujeto.lower()}?"
            elif verbo in ("permite", "permiten"):
                pregunta = f"¿Qué {verbo} hacer {sujeto.lower()}?"
            else:
                pregunta = f"¿Cuál es la función de {sujeto.lower()}?"

            return pregunta, predicado

    # 2. Patrón general si no hay verbo definitorio claro
    palabras = oracion.split()
    tema = " ".join(palabras[:4]) if len(palabras) >= 4 else oracion
    tema = _limpiar_frase(tema)
    pregunta = f"¿Qué se afirma en el texto respecto a \"{tema}...\"?"
    return pregunta, oracion


def procesar_documento(titulo, texto):
    oraciones = [_limpiar_frase(o) for o in re.split(r'[.!?]+', texto) if len(_limpiar_frase(o)) > 20]
    if not oraciones:
        oraciones = [_limpiar_frase(texto)]

    # Extraer hasta 3 ideas clave para el resumen
    resumen_puntos = oraciones[:3]
    resumen_formateado = "\n\n".join([f"• {o}." for o in resumen_puntos])

    # Pool de predicados / ideas del mismo texto para crear distractores coherentes
    pares_qa = [_extraer_sujeto_y_predicado(o) for o in oraciones]
    pool_respuestas = list({resp for _, resp in pares_qa if len(resp) > 8})

    distractores_respaldo = [
        "Un proceso secundario que no afecta la estructura principal.",
        "Una regla opcional utilizada únicamente en entornos de prueba.",
        "Un componente externo encargado de almacenar archivos temporales.",
        "Una metodología antigua que fue reemplazada por sistemas manuales."
    ]

    preguntas = []
    for i in range(3):
        pregunta_texto, respuesta_correcta = pares_qa[i % len(pares_qa)]

        # Acortar ligeramente si la respuesta es muy larga para que quepa bien en el botón
        if len(respuesta_correcta) > 75:
            respuesta_correcta = respuesta_correcta[:72].rsplit(" ", 1)[0] + "..."

        # Buscar otras respuestas del documento como distractores
        candidatos_distractores = []
        for r in pool_respuestas:
            r_corto = r[:72].rsplit(" ", 1)[0] + "..." if len(r) > 75 else r
            if r_corto.lower() != respuesta_correcta.lower():
                candidatos_distractores.append(r_corto)

        random.shuffle(candidatos_distractores)
        opciones = [respuesta_correcta] + candidatos_distractores[:2]

        # Completar con distractores de respaldo si el texto original tenía pocas oraciones
        idx_respaldo = 0
        while len(opciones) < 3:
            extra = distractores_respaldo[idx_respaldo % len(distractores_respaldo)]
            if extra not in opciones:
                opciones.append(extra)
            idx_respaldo += 1

        random.shuffle(opciones)

        preguntas.append({
            "pregunta": pregunta_texto,
            "opciones": opciones,
            "correcta": respuesta_correcta
        })

    return {
        "titulo": titulo if titulo else "Apunte sin título",
        "resumen": resumen_formateado,
        "preguntas": preguntas
    }