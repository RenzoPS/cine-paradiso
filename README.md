# Cine Paradiso

Sistema de venta de entradas para Cine Paradiso: una cadena de 3 locales con
salas de distintas capacidades que proyecta películas clásicas. Incluye la
cartelera, la compra de entradas y servicios con QR por mail, y un backoffice
para administrar películas, funciones y servicios, validar el ingreso y ver
dashboards.

Proyecto integrador de Introducción al Desarrollo de Software (FIUBA),
cátedra Lanzillotta, 2.º cuatrimestre 2026.

## Integrantes

| Nombre | Padrón | GitHub |
|--------|--------|--------|
| Alvaro Ricardo Avalos Aguilar | 114565 | [@Alvaro17-max](https://github.com/Alvaro17-max) |
| Gabriel Alexander Saavedra Gutierrez | 114419 | [@gsaavedrag-bot](https://github.com/gsaavedrag-bot) |
| Ivan Angulo Farias | 107047 | [@ivan-af9](https://github.com/ivan-af9) |
| Luis Gerardo Zambrano Vera | 97605 | [@luiszambrano-dev](https://github.com/luiszambrano-dev) |
| Martin Alejandro Campuzano Jorquera | 115327 | [@martin-bits](https://github.com/martin-bits) |
| Nicole Gómez Uriol | 112221 | [@nicolealison](https://github.com/nicolealison) |
| Renzo Piris Saporito | 116276 | [@RenzoPS](https://github.com/RenzoPS) |
| Samantha  Gonzales| 109622 | [@shadigonsalezazanero-debug](https://github.com/shadigonsalezazanero-debug) |
| Valentina Rivarola | 115957 | [@vrivarolaa](https://github.com/vrivarolaa) |

## Herramientas

| Componente | Uso | Versión |
|------------|-----|---------|
| Python | API y web | 3.10 o superior |
| Flask | API REST (JSON) y web (templates Jinja) | 3.1.3 |
| SQLAlchemy (solo Core, sin ORM) | Conexión y ejecución de SQL escrito a mano con `text()` | 2.1.5 |
| mysql-connector-python | Driver de MySQL que usa SQLAlchemy | 26.7.0 |
| requests | Comunicación del web con la API (y de la API con TMDB) | 2.34.2 |
| segno | Generación del QR de la compra | 1.6.6 |
| python-dotenv | Lectura del `.env` | 1.2.4 |
| MySQL | Base de datos | 8 (imagen `mysql:8`) |
| Docker Compose | Levantar MySQL, la API, el web y Mailpit en contenedores | v2 o superior |
| Mailpit | Servidor de mail de prueba: recibe los mails de compra sin enviarlos | imagen `axllent/mailpit` |

Las versiones de Python están fijadas en `api/requirements.txt` y
`web/requirements.txt`.

## Arquitectura

```
navegador  ──HTML──>  web (Flask + Jinja, :5001)  ──requests/JSON──>  API (Flask, :5000)  ──SQL──>  MySQL (:3306)
```

- La **API** expone recursos REST en JSON bajo `/cine_paradiso_api`.
- El **web** es otra app Flask que arma las páginas con templates Jinja y le
  pide los datos a la API con `requests`, desde Python.
- El navegador nunca habla con la API: la consigna prohíbe `fetch`, `axios` y
  `XMLHttpRequest`. El JavaScript del front es solo para interacción visual.
- Los mails de compra salen por SMTP. En desarrollo los recibe Mailpit
  (http://localhost:8025), así se ven sin mandar mails de verdad.
- Sin ORM: el SQL se escribe a mano en `repositories/`. SQLAlchemy se usa
  solo para la conexión y para ejecutar ese SQL con `text()`, sin modelos ni
  clases que mapeen tablas.

## Cómo levantarlo

### Opción rápida: `init.sh` (Linux, macOS, WSL)

Requisitos: Python 3.10+, Docker y Docker Compose.

```bash
git clone https://github.com/RenzoPS/cine-paradiso.git
cd cine-paradiso
./init.sh
```

El script va mostrando cada paso:

1. Verifica Python y Docker.
2. Crea el `.env` a partir de `.env.example`, si no existe.
3. Crea el entorno virtual `.venv` e instala las dependencias de la API y del web.
4. Levanta MySQL y Mailpit en Docker y espera a que MySQL termine de cargar el esquema.
5. Levanta la API y el web.

Con `./init.sh --instalar` solo instala, sin levantar nada. `Ctrl+C` frena la
API y el web; la base queda corriendo (`docker compose stop` para frenarla).

| Qué | URL |
|-----|-----|
| Web | http://localhost:5001 |
| Backoffice | http://localhost:5001/admin |
| API | http://localhost:5000/cine_paradiso_api |
| Mails (Mailpit) | http://localhost:8025 |

### Con Docker (todo en contenedores)

Requisitos: Docker y Docker Compose. No hace falta Python instalado.

```bash
cp .env.example .env              # completar API/WEB_SECRET_KEY y TMDB_API_KEY
docker compose up --build         # -d para dejarlo en segundo plano
```

Levanta cuatro contenedores: la base (`db`), la API (`api`), el web (`web`) y
Mailpit (`mailpit`), un servidor de mail de prueba que atrapa los mails de la
compra y los muestra en http://localhost:8025. La API espera a que MySQL esté
listo antes de arrancar. Las URL son las mismas de
la tabla de arriba. Para frenar todo: `docker compose down`. Si cambia el
código, `docker compose up --build` vuelve a construir solo lo que cambió.

### Paso a paso (o en Windows)

```bash
cp .env.example .env              # Windows: copy .env.example .env
docker compose up -d --wait db mailpit

python3 -m venv .venv             # Windows: python -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r api/requirements.txt -r web/requirements.txt
```

Después, en dos terminales con el entorno activado:

```bash
python api/app.py
python web/app.py
```

### Sin Docker

Con un MySQL 8 instalado localmente, cargar los scripts en orden y ajustar los
datos de conexión en el `.env`:

```bash
mysql -u root -p < api/db/init.sql       # crea la base cine_paradiso y las tablas
mysql -u root -p < api/db/seed.sql       # carga los datos fijos del sistema
```

### Si cambia el esquema

MySQL ejecuta `init.sql` y `seed.sql` **solo la primera vez**, cuando crea el
volumen. Si alguien mergea un cambio en esos archivos, hay que recrear la base
(borra los datos locales):

```bash
docker compose down -v && docker compose up -d --wait db
```

### Si algo falla

| Error | Solución |
|-------|----------|
| `ensurepip is not available` | Debian/Ubuntu: `sudo apt install python3-venv` |
| `externally-managed-environment` | Estás instalando fuera del `.venv`. Activalo primero |
| `port is already allocated` en el 3306 | Ya tenés otro MySQL corriendo. Cambiá `DB_PORT` en el `.env` |

## Estructura

```
cine-paradiso/
├── init.sh                      instala y levanta todo
├── docker-compose.yml           MySQL, la API, el web y Mailpit en contenedores
├── .env.example                 variables de entorno (copiar como .env)
├── docs/                        mockups e informe
├── api/
│   ├── app.py                   arranque de la API, registra los blueprints
│   ├── Dockerfile               imagen de la API
│   ├── requirements.txt
│   ├── db/
│   │   ├── init.sql             script de creación: base y tablas
│   │   └── seed.sql             script de carga: datos fijos del sistema
│   ├── docs/swagger.yaml        contrato de la API (OpenAPI 3)
│   └── cine_paradiso_api/
│       ├── constants.py         configuración, formatos y códigos de error
│       ├── utils.py             ErrorAPI y validaciones comunes
│       ├── paginacion.py        _limit, _offset y enlaces de los listados
│       ├── seguridad.py         token de sesión y verificación de rol
│       ├── routes/              endpoints HTTP (blueprints)
│       ├── validators/          validación del input
│       ├── services/            lógica de negocio
│       └── repositories/        SQL; __init__.py tiene la conexión y las primitivas
└── web/
    ├── app.py                   arranque del web, registra los blueprints
    ├── Dockerfile               imagen del web
    ├── requirements.txt
    ├── templates/               templates Jinja (base.html, páginas por recurso)
    │   └── components/          piezas reutilizables con {% include %}
    ├── static/
    │   ├── css/
    │   ├── js/                  solo interacción visual, nunca llamadas a la API
    │   └── images/
    └── cine_paradiso_web/
        ├── constants.py         configuración, incluida la URL de la API
        ├── seguridad.py         sesión del usuario y acceso al backoffice
        ├── routes/              páginas (blueprints)
        └── services/            llamadas a la API con requests
```

Un archivo por recurso en cada capa. El flujo de una request es:

```
web:  routes/  ->  services/  ──requests──>  api:  routes/  ->  services/  ->  repositories/
      (página)     (pide a la API)                  (HTTP)      (negocio)       (SQL)
```

## Endpoints

Todos cuelgan de `/cine_paradiso_api`. El contrato completo está en
[`api/docs/swagger.yaml`](api/docs/swagger.yaml), que se puede ver en
[editor.swagger.io](https://editor.swagger.io) o con la extensión "Swagger
Viewer" de VS Code.

| Método | Endpoint | Descripción | Acceso |
|--------|----------|-------------|--------|
| POST | `/auth/registro` | Alta de cliente | Público |
| POST | `/auth/login` | Devuelve un token firmado con el rol y la expiración, y lo deja en la cookie `token_sesion` | Público |
| GET | `/usuarios/me` | Datos del usuario logueado | Cliente o admin |
| GET | `/peliculas/tmdb?q=` | Busca películas en TMDB para importar al catálogo | Admin |
| POST | `/peliculas` | Recibe `{"tmdb_id": 11216}`; importa desde TMDB con su género principal y póster y responde `201` | Admin |
| GET | `/peliculas` | Listado paginado; filtros por título, género, clasificación, vigencia (`activa`), cartelera, local y fecha | Público |
| GET | `/peliculas/{id_pelicula}` | Detalle de película con su género | Público |
| PUT | `/peliculas/{id_pelicula}` | Reemplazar sinopsis, póster, clasificación y período en cartel | Admin |
| DELETE | `/peliculas/{id_pelicula}` | Baja lógica: cierra su período en cartel en el momento actual; conserva la película; repetible | Admin |
| GET | `/locales` | Locales activos (los que ve el público) | Público |
| GET | `/locales/admin` | Todos los locales, activos y dados de baja | Admin |
| POST | `/locales` | Crea un local con al menos una sala, en una sola transacción | Admin |
| PATCH | `/locales/{id_local}` | Edita el nombre y la dirección de un local | Admin |
| GET | `/locales/{id_local}/previsualizar-desactivacion` | Cuántas funciones y compras se cancelarían al dar de baja el local | Admin |
| DELETE | `/locales/{id_local}` | Baja lógica en cascada: cancela sus funciones futuras y sus compras, libera las butacas y avisa por mail | Admin |
| PATCH | `/locales/{id_local}/activar` | Reactiva un local dado de baja (lo cancelado no vuelve) | Admin |
| GET | `/salas` | Salas y locales disponibles para programar funciones | Admin |
| POST | `/salas` | Agrega una sala a un local activo | Admin |
| PATCH | `/salas/{id_sala}` | Edita el nombre de una sala | Admin |
| GET | `/salas/{id_sala}/previsualizar-desactivacion` | Cuántas funciones y compras se cancelarían al dar de baja la sala | Admin |
| DELETE | `/salas/{id_sala}` | Baja lógica en cascada: cancela sus funciones futuras y sus compras, libera las butacas y avisa por mail | Admin |
| PATCH | `/salas/{id_sala}/activar` | Reactiva una sala dada de baja (si su local está activo) | Admin |
| GET | `/salas/{id_sala}/butacas` | Butacas de la sala, activas y dadas de baja | Admin |
| POST | `/salas/{id_sala}/butacas` | Agrega una butaca (fila y número) | Admin |
| PUT | `/salas/{id_sala}/butacas/grilla` | Arma la grilla filas × columnas: crea, reactiva o da de baja butacas | Admin |
| PUT | `/butacas/{id_butaca}` | Edita una butaca (fila, número o estado) | Admin |
| GET | `/butacas/{id_butaca}/baja/preview` | Cuántas compras se cancelarían al dar de baja la butaca | Admin |
| POST | `/butacas/{id_butaca}/baja` | Baja lógica de la butaca: cancela las compras futuras que la tenían y avisa por mail | Admin |
| GET | `/funciones` | Listado paginado de funciones futuras; filtros por `id_pelicula`, `id_local` y `fecha` | Público |
| GET | `/funciones/{id_funcion}` | Detalle de una función con película, sala, local, fecha/hora y precio | Público |
| POST | `/funciones` | Programar una función con película, sala, fecha/hora y precio | Admin |
| PUT | `/funciones/{id_funcion}` | Reemplazar película, sala, fecha/hora y precio | Admin |
| GET | `/funciones/{id_funcion}/cancelar/preview` | Cuántas compras se cancelarían al cancelar la función | Admin |
| POST | `/funciones/{id_funcion}/cancelar` | Cancela la función y todas sus compras, libera las butacas y avisa por mail | Admin |
| GET | `/funciones/{id_funcion}/butacas` | Mapa de butacas de la función: libres y ocupadas | Público |
| GET | `/servicios` | Listado paginado de servicios; filtro `activo` (por defecto, los activos) | Público |
| GET | `/servicios/{id_servicio}` | Detalle de un servicio | Público |
| POST | `/servicios` | Alta de un servicio | Admin |
| PUT | `/servicios/{id_servicio}` | Modificar un servicio | Admin |
| DELETE | `/servicios/{id_servicio}` | Baja lógica de un servicio | Admin |
| POST | `/compras` | Reserva butacas y crea la compra `pendiente`. 409 si alguna ya se ocupó | Cliente |
| GET | `/compras` | Listado paginado de compras del usuario logueado | Cliente |
| GET | `/compras/{id_compra}` | Detalle de una compra | Cliente |
| DELETE | `/compras/{id_compra}` | Cancelar una compra pendiente antes de pagar: la borra y libera las butacas | Cliente |
| GET | `/compras/{id_compra}/servicios` | Servicios elegidos en la compra y su subtotal | Cliente |
| PUT | `/compras/{id_compra}/servicios` | Reemplaza los servicios y cantidades de una compra pendiente | Cliente |
| POST | `/compras/{id_compra}/confirmar` | Pasa la compra a `pagada`, genera la factura y envía el mail con el QR | Cliente |
| GET | `/compras/{id_compra}/factura` | Datos de la factura | Cliente |
| GET | `/compras/{id_compra}/qr` | Imagen PNG del QR de una compra pagada o usada (el admin puede ver el de cualquier compra) | Cliente o admin |
| POST | `/compras/{id_compra}/cancelar` | Cancela si está dentro del plazo y libera las butacas | Cliente |
| POST | `/compras/{id_compra}/cancelar-admin` | El admin cancela una compra pagada o pendiente (sin el límite de 24 h, antes de que empiece la función), libera las butacas y le avisa al cliente por mail | Admin |
| GET | `/compras/admin` | Compras pagadas, usadas y canceladas para validar el ingreso desde el backoffice | Admin |
| POST | `/compras/validar` | Valida el QR (token) en el ingreso a la sala y marca la compra como `usada` | Admin |
| POST | `/compras/{id_compra}/validar` | Valida el ingreso por número de compra ("Simular escaneo" del backoffice) | Admin |
| GET | `/dashboard` | Indicadores del backoffice: ocupación por función y por película, ventas por género, franjas horarias y cancelaciones | Admin |

Los endpoints públicos (cartelera, funciones, mapa de butacas, locales y
servicios) no piden sesión. Los de cliente y admin piden el token del login,
que viaja en la cookie `token_sesion`: sin token o con el token vencido o
inválido responden 401, y si el rol no alcanza, 403. Las compras de otro
usuario responden 404, como si no existieran.

Si un endpoint cambia al implementarlo, se actualiza acá en el mismo PR.

El esquema de tablas está en [`docs/esquema-de-tablas.png`](docs/esquema-de-tablas.png)
(fuente editable en `docs/esquema-de-tablas.drawio`, se abre en
[app.diagrams.net](https://app.diagrams.net)).

Los listados admiten `_limit` (entre 1 y 100, por defecto 10) y `_offset`
(mayor o igual a cero, por defecto 0), y devuelven los datos bajo una clave
descriptiva junto a `_total` y un objeto `_links` con `_first`, `_prev`,
`_next` y `_last`.

El `PUT /peliculas/{id_pelicula}` requiere enviar todos los campos editables
(`sinopsis`, `poster_url`, `clasificacion`, `disponible_desde` y
`disponible_hasta`) en el body. Cada campo admite `null`; el período de
disponibilidad debe tener ambas fechas nulas o ambas informadas, y la fecha de
inicio no puede ser posterior a la de fin. Las URL de póster deben usar HTTP o
HTTPS.

`GET /funciones` devuelve solo funciones futuras, ordenadas por fecha y hora.
Admite filtros por `id_pelicula`, `id_local` y `fecha` (`YYYY-MM-DD` en GMT-3).
Para hoy solo incluye funciones posteriores al momento actual; una fecha anterior
a hoy devuelve un listado vacío. Opcionalmente se puede pasar `incluir_canceladas=true`
para que el administrador vea también las funciones canceladas (por defecto `false`).
La respuesta incluye los identificadores y nombres de película, sala y local, la
dirección del local, el póster y duración de la película, la fecha/hora y el precio.
El campo `cancelada` indica si la función fue cancelada por el administrador.
`GET /funciones/{id_funcion}` devuelve el mismo formato para una función; si no
existe, responde `404`.

`POST /funciones/{id_funcion}/cancelar` (Admin) cancela una función completa:
marca la función como cancelada, cancela todas sus compras pagadas o pendientes
(estado `cancelada` con `cancelada_por = admin`), libera las butacas y envía
un mail a cada cliente afectado. Todo se ejecuta en una sola transacción; los
mails se envían después. Solo se pueden cancelar funciones que no hayan empezado.
Si la función no existe, responde `404`; si ya está cancelada o ya empezó,
responde `409`. Devuelve `200` con el número de compras canceladas y mails
enviados.

`GET /funciones/{id_funcion}/cancelar/preview` (Admin) devuelve una vista
previa de la cancelación sin ejecutarla: número de compras que se cancelarían
y detalle de cada una (id y estado). Útil para que el administrador confirme
antes de cancelar. Mismas validaciones que la cancelación real: `404` si no
existe, `409` si ya cancelada o ya empezó.

El `POST /funciones` y el `PUT /funciones/{id_funcion}` requieren los cuatro
campos `id_pelicula`, `id_sala`, `fecha_hora` y `precio`. La película debe tener
duración positiva y un período de disponibilidad configurado que incluya el
inicio de la función. La fecha/hora debe ser futura y usar el formato
`YYYY-MM-DDTHH:MM:SS-03:00`; el precio debe ser no negativo y tener como máximo
dos decimales. No se permiten superposiciones en una misma sala: se calcula el
fin de cada función con la duración de su película, y entre una función y la
siguiente tiene que quedar un margen de 30 minutos (15 de limpieza,
`MINUTOS_LIMPIEZA_SALA`, y 15 de apertura de sala, `MINUTOS_APERTURA_SALA`). `GET /salas` requiere rol Admin y devuelve las salas
con su local y dirección para elegirlas al programar.

`GET /funciones/{id_funcion}/butacas` devuelve el mapa de la sala para esa
función: los datos de la función (mismo formato que `GET /funciones/{id_funcion}`),
la `capacidad` de la sala, las butacas `disponibles` y las `filas`, cada una con
sus butacas (`id_butaca`, `numero` y `ocupada`). Una butaca está ocupada si
existe su entrada en esa función. Si la función no existe, responde `404`.

El hold de una compra pendiente dura 10 minutos (`MINUTOS_RESERVA`) y vence de
forma lazy, sin procesos en segundo plano: antes de mirar o reservar una
función se vencen sus compras pendientes que superaron ese tiempo (pasan a
`vencida` y se borran sus entradas, así las butacas quedan libres). Lo hace
`vencer_reservas_de_funcion(id_funcion)` del service de compras; lo llaman el
mapa, la reserva y la búsqueda de una compra del usuario. Lo que necesite el
estado real de las compras de una función (por ejemplo, los dashboards) la
llama antes de consultar.

`POST /compras` recibe `id_funcion` y `butacas` (lista de 1 a 4 `id_butaca`
sin repetir, de la sala de la función) y crea la compra `pendiente` con sus
entradas en una sola transacción. La reserva dura 10 minutos. Antes de reservar
se vencen los holds de esa función. Si otra compra ya tomó alguna butaca responde `409`, y si la
función ya empezó, también `409`. Devuelve `201` con el detalle de la compra.

`GET /compras` devuelve el listado paginado de las compras del cliente logueado,
ordenadas de la más reciente a la más antigua, con los datos de la función,
sus butacas, `subtotal_entradas`, `puede_cancelar` y `tiene_qr`. Si alguna
compra está `pendiente`, primero vence los holds expirados de su función para
informar el estado real.

`GET /compras/{id_compra}` devuelve la compra del usuario logueado: `estado`,
`fecha_hora`, `vence_en` (solo mientras está pendiente, para la cuenta regresiva),
la función, las butacas y `subtotal_entradas` (precio de la función por la
cantidad de butacas). Si la compra está pendiente, antes se vencen los holds de
su función, así devuelve el estado real. Si la compra no existe o es de otro
usuario, responde `404`.

`DELETE /compras/{id_compra}` cancela una compra pendiente antes de pagarla:
borra la compra, sus entradas y sus servicios, así las butacas quedan libres y
no cuenta como cancelación en los dashboards. Responde `204`, o `409` si la
compra no está pendiente.

`GET /dashboard` devuelve los cuatro indicadores de la consigna en una sola
respuesta, sin filtros. Una venta es una entrada de una compra pagada o usada:
las pendientes son reservas sin pagar y no cuentan. La ocupación es entradas
vendidas sobre butacas de la sala (por película, sumando sus funciones); las
ventas por género y las franjas horarias (hora de inicio de la función) solo
listan los grupos con ventas, de mayor a menor; las cancelaciones son las
compras canceladas, por película y en total.

Cada película se devuelve con su `genero` (el principal de TMDB) y con `activa`,
que no se guarda en la base: se calcula a partir del período en cartel. Una
película está activa si `disponible_hasta` es nulo o todavía no pasó. El
listado aplica `activa=true` por defecto, y `activa=false` devuelve las dadas de
baja. Los filtros `id_local` y `fecha` buscan películas con funciones futuras en
ese contexto; `fecha` usa `YYYY-MM-DD` en GMT-3 y una fecha anterior a hoy no
devuelve películas. `en_cartel=true` requiere un período de disponibilidad
vigente (ambas fechas informadas) y al menos una función futura. `en_cartel=false`
busca las películas que no cumplen esa regla en el contexto opcional de local y/o
fecha. La cartelera consulta la hora de MySQL en GMT-3, calculada a partir de
`UTC_TIMESTAMP()`, para no depender de la zona horaria de sesión del servidor.

El `DELETE /peliculas/{id_pelicula}` realiza una baja lógica: pone
`disponible_hasta` en el momento actual (y ajusta `disponible_desde` si era
posterior o nulo), sin eliminar la película. Desde ahí deja de estar activa y
sale de la cartelera. Si ya estaba dada de baja, devuelve igualmente el detalle
con `200`.

Las fechas viajan en ISO 8601 con desplazamiento fijo de GMT-3:
`2026-11-18T20:30:00-03:00`.

### Formato de error

```json
{
  "errors": [
    {
      "code": "invalid.min.value",
      "message": "Valor por debajo del minimo permitido",
      "level": "error",
      "description": "El parametro '_limit' debe ser mayor o igual a 1. Se recibio: 0"
    }
  ]
}
```

## Hitos

| Hito | Fecha | Entrega |
|------|-------|---------|
| 1 | 26/10 | Supuestos, alcance, backlog, mockups, esquema de tablas, endpoints y repositorio |
| 2 | 02/11 | Endpoints desarrollados, tablas SQL y templates |
| 3 | 09/11 | Integración front y back, login y acceso al backoffice |
| 4 | 18/11 | Primera versión funcional |
| 5 | 25/11 | Primera entrega y defensa |
| 6 | 30/11 | Defensas y consultas |
| 7 | 02/12 | Segunda entrega y defensa |

## Cómo trabajar en este repo

Ver [CONTRIBUTING.md](CONTRIBUTING.md).
