# Campo visual computarizado para Oculus Go

[English](README.md)

Un test casero de campo visual (campimetría) que corre en el navegador de un Oculus Go, con un monitor en vivo en la computadora. No hace falta cuenta de desarrollador de Meta, desbloquear el visor ni instalar una app: el visor solo abre una página web.

> **No es un dispositivo médico. No está calibrado ni validado clínicamente.** No sirve para diagnosticar ni para descartar nada, y no reemplaza el campo visual del consultorio. Un resultado normal no garantiza nada. Ante un cambio en la visión, consultá a un médico.

**Campo normal (simulado)**

![Campo normal (simulado)](docs/normal-es.png)

**Defecto arriba, del lado temporal (examen de ejemplo, sin datos personales)**

![Defecto arriba, del lado temporal (examen de ejemplo, sin datos personales)](docs/defect-es.png)

*Resultados de tamizaje de un ojo izquierdo. Verde = visto, medio naranja = visto solo con la luz más fuerte, rojo = no visto. El triángulo marca la mancha ciega, donde no ver es normal.*

## Qué hace

- Patrones 24-2, 30-2 y 10-2. Tamizaje (2 a 4 min por ojo) o medición de umbral (unos 9 o 12 min).
- El operador carga el examen en la computadora; el participante solo aprieta **Comenzar el test**.
- Monitor en vivo: lo que se le muestra, cada vez que aprieta y el mapa parcial.
- El Go no tiene seguimiento ocular. Si el participante avisa que movió la vista, el operador anula esa luz y el punto se vuelve a medir.
- Resumen por cuadrante con su evolución y factor de fiabilidad según los controles.
- Historial por persona, comparación entre exámenes y exportación a PDF, JSON y CSV.
- Tablero y pantallas del participante en español o inglés, por separado.

## Cómo se usa

Hace falta Python 3 y `openssl`, con la computadora y el visor en la misma red Wi-Fi. Desarrollado en macOS; sin probar en Linux ni Windows.

```
python3 server.py
```

1. En la computadora abrí `http://localhost:8080`.
2. En el visor abrí la dirección `https://…:8443` que muestra el servidor. El certificado es propio, así que el navegador avisa una vez: continuá.
3. Completá el próximo examen, tocá **Cargar en el visor** y que el participante comience.

Las voces en español no se incluyen, por su licencia. En una Mac se generan con `node tools/voces_macos.mjs` (requiere ffmpeg). Los textos funcionan igual sin ellas.

### Con Docker

No hay que instalar nada más. En macOS o Linux:

```
./docker.sh
```

Busca la IP de tu computadora, arranca el servidor en segundo plano y muestra las dos direcciones. Se apaga con `./docker.sh down`. En Windows (sin probar), en PowerShell y con tu propia IP: `$env:VF_IP="192.168.1.20"; docker compose up --build`.

Los resultados quedan en `resultados/`, fuera del contenedor. Si cambia tu IP, volvé a correr `./docker.sh`. Usá el `compose.yaml` incluido y no un `docker run -p 8080:8080` suelto, que dejaría los resultados a la vista de tu red.

## Privacidad

Los resultados quedan en `resultados/`, en tu computadora, y git los ignora. El monitor solo se abre desde esa computadora. Cualquiera en tu Wi-Fi puede abrir la página del visor y ver el nombre del participante cargado: usá iniciales o un código. **Nunca adjuntes resultados reales ni informes médicos en un issue.**

## Límites conocidos

- La pantalla del Go tiene poca luz: una [revisión de 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12449022/) le asigna 25 cd/m², contra unos 3183 de un Humphrey. Los dB suponen una pantalla de 100 cd/m² y son solo nominales.
- La fijación se controla solo con la mancha ciega y con lo que avisa el participante.
- En el tamizaje, un punto cuenta como visto con apretar una sola vez, y las luces son bastante fuertes: se le escapan pérdidas leves y puede mostrar un defecto más chico de lo que es.

Lo que más ayudaría: medir la luminancia real del Go, comparaciones con campímetros de consultorio (con consentimiento y anonimizadas), una voz libre en español y pruebas en otros visores.

## Créditos y licencia

El motor del test es una copia modificada de [vf-quest](https://github.com/Ash-Pera/vf-quest), de Ash-Pera. Licencia Apache 2.0; ver [LICENSE](LICENSE) y [NOTICE](NOTICE).
