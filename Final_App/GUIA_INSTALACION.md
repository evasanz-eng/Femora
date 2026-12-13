# Guía de instalación de Femora (paso a paso)

Esta guía explica cómo poner en marcha **Femora** en un ordenador con Linux, desde cero. No hace falta saber programar: solo escribir los comandos que aparecen en recuadros, uno cada vez, y pulsar Intro.

> **Femora es una herramienta de apoyo a la investigación. No es un diagnóstico.**

---

## Índice

1. Qué necesitas
2. Paso 1: preparar el sistema
3. Paso 2: instalar Miniconda
4. Paso 3: instalar los entornos del análisis
5. Paso 4: conseguir la aplicación Femora
6. Paso 5: arrancar Femora
7. Paso 6: hacer tu primer análisis
8. Problemas frecuentes
9. Qué no incluye esta carpeta

---

## 1. Qué necesitas

- Un ordenador con **Linux** (probado en Ubuntu 24.04), de 64 bits.
- Unos **15 GB libres** en el disco (los entornos del análisis ocupan varios GB).
- **8 GB de RAM** como mínimo.
- Conexión a internet para la instalación (solo la primera vez).
- Una **carpeta con la resonancia en formato DICOM** que quieras analizar. Tu equipo te la tiene que facilitar; no viene en esta carpeta.

Abre una **terminal**: en Ubuntu, pulsa `Ctrl + Alt + T`.

---

## 2. Paso 1: preparar el sistema

Copia este comando en la terminal y pulsa Intro. Te pedirá tu contraseña (no se ve mientras escribes; es normal):

```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-gi gir1.2-webkit2-4.1 fonts-dejavu-core curl
```

Esto instala lo necesario para que la ventana de Femora se vea bien y para generar los PDF.

---

## 3. Paso 2: instalar Miniconda

Miniconda es un gestor que instala los programas de análisis en bloques aislados. Solo se hace una vez.

```bash
curl -O https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh -b -p $HOME/miniconda3
$HOME/miniconda3/bin/conda init bash
```

Cierra la terminal y abre otra nueva. Para comprobar que funciona, escribe:

```bash
conda --version
```

Debe aparecer algo como `conda 24.x.x`. Si aparece "orden no encontrada", revisa el Paso 2 de nuevo.

---

## 4. Paso 3: instalar los entornos del análisis

Femora usa tres entornos aislados (`muscledecode`, `totalseg`, `MuscleMap`). Hay dos formas de conseguirlos. **Usa la A**: es la que hemos probado de principio a fin.

### Opción A (recomendada): entornos ya empaquetados

Descarga los tres entornos desde la release `entornos-v1` (unos 1,8 GB en total): https://github.com/evasanz-eng/Femora/releases/tag/entornos-v1

Desde la carpeta donde descargaste los ficheros (`~/Descargas`), ejecuta esto. Crea cada entorno dentro de `Final_App/entornos/`:

```bash
cd ~/Descargas
sha256sum -c SHA256SUMS.txt
for e in muscledecode totalseg MuscleMap; do
    mkdir -p ~/femora_repo/Final_App/entornos/$e
    tar xzf $e.tar.gz -C ~/femora_repo/Final_App/entornos/$e
    ~/femora_repo/Final_App/entornos/$e/bin/conda-unpack
done
```

`sha256sum -c` debe responder `OK` tres veces. Si alguna línea dice `FAILED`, vuelve a descargar ese fichero.

Comprueba que MuscleMap trae sus pesos del modelo (si esta carpeta no existe, el análisis no segmenta):

```bash
ls ~/femora_repo/Final_App/entornos/MuscleMap/lib/python3.11/site-packages/scripts/models/wholebody/v1.4/
```

Debe aparecer `contrast_agnostic_wholebody_model.pth`.

### Opción B: crear los entornos desde las listas (más lenta)

Con Miniconda instalado, en la carpeta `Final_App/`, crea los tres entornos desde los ficheros `entornos/*.yml`. Cada uno tarda varios minutos. Esta opción no es la que hemos verificado de principio a fin: si falla, usa la A.

```bash
conda env create -f entornos/muscledecode.yml
conda env create -f entornos/totalseg.yml
conda env create -f entornos/MuscleMap.yml
```

Con la opción B, los pesos de MuscleMap se instalan con el paquete `scripts`. Comprueba la carpeta `models/` de arriba igualmente.

> **Atajo:** si ya tienes los entornos en otro ordenador, puedes copiar la carpeta completa `entornos/` dentro de `Final_App/`. Femora los busca ahí.

---

## 5. Paso 4: conseguir la aplicación Femora

Tienes dos opciones.

### Opción A: descargar el programa ya compilado (más fácil)

1. Entra en la página de la release: https://github.com/evasanz-eng/bits/releases/tag/v0.1-demo
2. Descarga el fichero **`femora`**.
3. Ponlo dentro de la carpeta `Final_App/`, al lado de `femora.sh`.
4. En la terminal, dentro de `Final_App/`, escribe:

```bash
chmod +x femora femora.sh
```

### Opción B: ejecutar el código directamente (para desarrolladores)

No necesitas el fichero `femora`. El lanzador prepara el entorno la primera vez, dentro de la misma carpeta. Sigue el Paso 5 igualmente.

---

## 6. Paso 5: arrancar Femora

Dentro de la carpeta `Final_App/`, escribe:

```bash
./femora.sh
```

- La primera vez, si no tienes el fichero `femora`, el lanzador crea un entorno propio y descarga lo necesario. Tarda unos minutos.
- Se abrirá la ventana de Femora. **El idioma por defecto es el catalán**; puedes cambiarlo con el selector de la cabecera (castellano o inglés).

También puedes hacer **doble clic** en `femora` (si el sistema te lo permite) después del paso de permisos.

### Si la ventana no se abre

Comprueba que estás en un escritorio gráfico (no en una terminal sin entorno gráfico). Si aparece el error `no hay pantalla gráfica`, lanza Femora desde el escritorio, no por SSH.

---

## 7. Paso 6: hacer tu primer análisis

1. **Inicio:** pulsa **elegir carpeta** y selecciona la carpeta DICOM de la resonancia.
2. Escribe un **alias**: un nombre corto para este análisis, por ejemplo `caso_01`. Solo letras sin acentos, números, `_` y `-`. **Nunca escribas el nombre del paciente.**
3. Pulsa **Analizar**.
4. **Progreso:** verás los pasos M1 a M8. El paso de segmentación (M3) tarda unos 70–90 segundos.
5. **Resultado:** estado global, calidad de la serie, imagen de control, tabla por músculo y ranking de candidatas.
6. **Historial:** te permite volver a abrir análisis anteriores.

Los resultados se guardan en `femora_app/resultados/<alias>/`.

### Atajo para la demo: segmentación ya hecha

Si quieres que vaya más rápido, usa la segmentación que ya está hecha, en `segmentacion_demo/dseg.nii.gz` (dentro de `Final_App/`):

1. En Inicio, pulsa **elegir segmentación** y selecciona ese fichero.
2. Analiza igual. Femora se salta el paso lento de segmentación.

Solo sirve para el caso de ejemplo; no la uses con otros pacientes.

---

## 8. Problemas frecuentes

| Qué ves | Qué hacer |
|---|---|
| `orden no encontrada` al escribir `conda` | Cierra la terminal y abre otra. Si sigue, repite el Paso 2. |
| `Permission denied` al ejecutar `./femora.sh` | Escribe `chmod +x femora.sh` y vuelve a intentarlo. |
| `no hay pantalla gráfica` | Lanza Femora desde el escritorio, no desde SSH. |
| `No existe el entorno de femora` | Es normal la primera vez: el lanzador lo crea solo. Espera a que termine. |
| Error que menciona un entorno (`muscledecode`, `totalseg` o `MuscleMap`) no encontrado | Falta el Paso 3. Revisa que la carpeta `entornos/<nombre>/bin/` existe. |
| `sha256sum` marca `FAILED` | La descarga está incompleta o corrupta. Vuelve a descargar ese fichero. |
| La segmentación falla al arrancar MuscleMap | Comprueba la carpeta de pesos del Paso 3 y que ejecutaste `conda-unpack`. |
| La ventana sale vacía o con errores de WebKit | Revisa que has instalado `gir1.2-webkit2-4.1` (Paso 1). |
| El análisis se queda parado mucho tiempo | Analiza **una serie cada vez**. Con poca RAM, cierra otros programas. |
| Aparece `dudoso` o `sin datos suficientes` | No es un error. Lee el motivo en el informe: indica que la serie no permite una conclusión fiable. |

Si algo no aparece aquí, copia el texto exacto del error y pídelo en el repositorio.

---

## 9. Qué no incluye esta carpeta

- **Las resonancias (DICOM) de pacientes.** No se suben a internet. Tu equipo te las facilita aparte.
- **Los entornos conda** no están en git por su tamaño. Se descargan de la release `entornos-v1` (Paso 3, opción A).
- **El binario `femora`** no está en git por su tamaño; se descarga de la release `v0.1-demo` (Paso 4).

Para más detalle técnico, mira `pipeline_completa/README.md` y `femora_app/README.md`.
