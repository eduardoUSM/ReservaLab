# ReservaLab

ReservaLab permite consultar, reservar y liberar bloques de una hora en dos salas de estudio. Los clientes de consola en Python comparten un servidor C++ mediante ZeroC Ice 3.7. El contrato [Reservas.ice](01_Codigo_fuente/Reservas.ice) define las tres operaciones remotas.

| Requisito | Operación | Ejemplo en consola |
|---|---|---|
| RF01 · Consultar disponibilidad | `consultarDisponibilidad()` | [Ver salas y horarios](03_Evidencias/Ejecucion/05_Consulta_RF01.png) |
| RF02 · Reservar | `reservar(sala, hora, idEstudiante)` | [Reservar la Sala 01 a las 10:00](03_Evidencias/Ejecucion/06_Reserva_RF02.png) |
| RF03 · Cancelar una reserva propia | `cancelar(sala, hora, idEstudiante)` | [Liberar el bloque](03_Evidencias/Ejecucion/07_Cancelacion_RF03.png) |

El prototipo representa una jornada con bloques a las 09:00 y las 10:00. El estudiante declara un ID sin contraseña. El servidor compara ese ID con el titular al cancelar y guarda las reservas en memoria. Al reiniciar el servidor se liberan todos los bloques.

## Cómo se evita la doble reserva

Si dos estudiantes ven libre la Sala 01 a las 10:00, ambos pueden solicitarla. El servidor usa la sala y la hora como clave y protege el registro con un `std::mutex`. La primera solicitud que inserta esa clave obtiene la reserva. La otra recibe el mensaje «El bloque ya está reservado».

## Archivos del proyecto

- [Código fuente](01_Codigo_fuente/). Incluye el contrato Slice, el [servidor](01_Codigo_fuente/Server.cpp), el [cliente](01_Codigo_fuente/client.py), la [prueba de concurrencia](01_Codigo_fuente/prueba_concurrencia.py) y los archivos generados para C++ y Python.
- [Modelamiento](02_Modelamiento/). Reúne los [tres requisitos](02_Modelamiento/Requerimientos_funcionales.docx), los [casos de uso](02_Modelamiento/Diagrama_casos_de_uso.png) y el [diagrama de clases](02_Modelamiento/Diagrama_de_clases.png). Los originales de los diagramas están en [Editables](02_Modelamiento/Editables/).
- [Evidencias](03_Evidencias/). Las capturas se agrupan en [desarrollo](03_Evidencias/Desarrollo/), [código](03_Evidencias/Codigo_fuente/), [ejecución](03_Evidencias/Ejecucion/) y [concurrencia](03_Evidencias/Concurrencia/).
- [Informe final en PDF](04_Informe/Informe_ReservaLab.pdf). También está disponible en [Word](04_Informe/Informe_ReservaLab.docx) y [LaTeX](04_Informe/LaTeX/Informe_ReservaLab.tex).

## Ejecutar ReservaLab

Clona el repositorio desde PowerShell y entra en la carpeta del proyecto.

```powershell
git clone https://github.com/eduardoUSM/ReservaLab.git
cd ReservaLab
```

**Entorno de la práctica.** Docker Desktop en Windows, contenedor `ice-practica` con Ubuntu 20.04.6 LTS, ZeroC Ice 3.7.3, Python 3.8.10 y G++ 9.4.0. El contenedor debe tener los paquetes `zeroc-ice-compilers`, `libzeroc-ice-dev`, `python3-zeroc-ice` y `g++`.

### 1. Preparar el contenedor

Abre Docker Desktop. Si ya tienes el contenedor de la práctica, usa `docker start ice-practica` y pasa al siguiente paso. Para crear uno desde cero, ejecuta estos comandos una sola vez.

```powershell
docker run -dit --name ice-practica ubuntu:20.04 bash
docker exec ice-practica apt-get update
docker exec -e DEBIAN_FRONTEND=noninteractive ice-practica apt-get install -y g++ python3 python3-zeroc-ice zeroc-ice-compilers libzeroc-ice-dev
```

### 2. Copiar el código

Desde la raíz del repositorio, copia el código y abre una sesión de Bash dentro del contenedor.

```powershell
docker exec ice-practica mkdir -p /practica
docker cp .\01_Codigo_fuente ice-practica:/practica/
docker exec -it -w /practica/01_Codigo_fuente ice-practica bash
```

La copia queda en `/practica/01_Codigo_fuente`. Si modificas el código en Windows, repite el comando `docker cp` antes de compilar.

### 3. Compilar e iniciar el servidor

En Bash, genera los archivos de enlace a partir del contrato y compila el servidor. Para cambiar las operaciones, edita `Reservas.ice` y vuelve a ejecutar los dos compiladores de Slice.

```bash
slice2py Reservas.ice
slice2cpp Reservas.ice
g++ -std=c++11 -Wall -Wextra -I. Server.cpp Reservas.cpp -o server -lIce -pthread
./server
```

Espera el mensaje `ReservaLab (C++) listo en el puerto 10000.` y deja esa consola abierta. Si otro servidor ya ocupa el puerto, detenlo en su consola con **Ctrl+C** antes de iniciar este. Al detener ReservaLab se pierde el estado de la sesión.

### 4. Abrir los clientes

En una segunda ventana de PowerShell ejecuta el siguiente comando. Repite el comando en una tercera ventana para abrir otro cliente.

```powershell
docker exec -it -w /practica/01_Codigo_fuente ice-practica python3 client.py
```

Usa `EST001` en una ventana y `EST002` en la otra. Ambos clientes buscan el objeto `ReservaLab` en `127.0.0.1:10000` por TCP dentro del mismo contenedor. La opción **4** cierra solo el cliente.

## Demostración con dos estudiantes

1. En ambos clientes, elige **2** para reservar y espera a que ambos vean libre el bloque **2**, Sala 01 a las 10:00.
2. Confirma el bloque **2** primero con EST001 y después con EST002. El segundo intento recibe [el aviso de bloque ocupado](03_Evidencias/Concurrencia/08_Reserva_duplicada.png).
3. Con EST002 elige **3** y luego **2**. El servidor [rechaza la cancelación](03_Evidencias/Concurrencia/09a_Cancelacion_ajena.png) porque el ID es distinto al del titular.
4. Con EST001 elige **3** y luego **2**. Vuelve a consultar con **1** en ambas ventanas para ver [el bloque disponible](03_Evidencias/Concurrencia/09b_Cancelacion_titular.png).

## Prueba automática de concurrencia

Con el servidor activo y el bloque de las 10:00 de la Sala 01 libre, ejecuta desde PowerShell lo siguiente.

```powershell
docker exec -w /practica/01_Codigo_fuente ice-practica python3 prueba_concurrencia.py
```

Dos clientes Ice esperan en una barrera antes de solicitar el mismo bloque. La prueba comprueba que haya una sola confirmación y que ambos clientes vean el bloque ocupado. Luego cancela la reserva y verifica que el horario vuelva a quedar libre.

La [captura de la prueba](03_Evidencias/Concurrencia/10_Prueba_concurrencia.png) muestra los intervalos medidos en los clientes. Cualquiera de los dos ID puede obtener el bloque.

| Código de salida | Interpretación |
|---|---|
| `0` | Las llamadas se solaparon y se confirmó una sola reserva. El bloque quedó libre. |
| `1` | El bloque ya estaba ocupado o surgió un error. Consulta el estado antes de repetir. |
| `2` | Las llamadas fueron sucesivas. Repite la prueba para observar el solapamiento. |

En PowerShell, `$LASTEXITCODE` muestra el código de salida del último comando de Docker.
