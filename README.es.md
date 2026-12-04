🇬🇧 [Read in English](README.md)

# Job Tracker API

![CI](https://github.com/EduardoRaffo/job-tracker-practice/actions/workflows/ci.yml/badge.svg)

API REST para llevar el seguimiento de candidaturas de empleo, con autenticación JWT, PostgreSQL y migraciones con Alembic, desplegada en Render + Neon.

🔗 **Demo en vivo:** https://job-tracker-api-ttov.onrender.com/docs
<br>(plan gratuito: la primera petición tras un rato sin uso puede tardar ~1 min mientras el servicio se despierta)

![Swagger UI de la API desplegada](docs/swagger-overview.png)

## Funcionalidades

- Registro e inicio de sesión de usuarios con **JWT** (tokens Bearer, contraseñas cifradas con Argon2).
- CRUD completo de candidaturas, con seguimiento del estado (`saved`, `applied`, `interview`, `offer`, `rejected`).
- **Aislamiento de datos por usuario**: cada usuario solo ve y modifica sus propias candidaturas.
- **PostgreSQL** con el esquema versionado mediante migraciones de **Alembic**.
- Imagen **Docker** y configuración de Docker Compose para desarrollo local.
- **21 tests** con pytest contra una base de datos PostgreSQL real, ejecutados en cada push con **GitHub Actions**.

## Probar la demo

1. Abre la [documentación en vivo](https://job-tracker-api-ttov.onrender.com/docs).
2. `POST /auth/register` → *Try it out* → regístrate con cualquier email inventado y una contraseña de al menos 8 caracteres.
3. Pulsa **Authorize**, escribe ese email en el campo `username` y tu contraseña, y pulsa **Authorize** otra vez.
4. Ya funcionan los endpoints con candado: crea una candidatura con `POST /applications` y consúltala con `GET /applications`.

> La demo es pública: no uses una contraseña real.

![Demo: registro, Authorize, crear y listar candidaturas](docs/demo.gif)

## Tecnologías

- Python 3.12, [FastAPI](https://fastapi.tiangolo.com/), Uvicorn, Pydantic v2
- PostgreSQL 17 (local) / Neon (producción), psycopg 3
- Alembic (migraciones)
- PyJWT + pwdlib (Argon2)
- pytest + httpx
- Docker, Docker Compose, GitHub Actions, Render

## Ejecutar en local

Requisitos: Docker Desktop (o Docker Engine con Compose).

```bash
git clone https://github.com/EduardoRaffo/job-tracker-practice.git
cd job-tracker-practice
cp .env.example .env        # después edita los valores de .env
```

| Variable | Qué es |
|----------|--------|
| `POSTGRES_PASSWORD` | Contraseña del contenedor local de PostgreSQL |
| `JWT_SECRET` | Clave para firmar los tokens (larga y aleatoria) |
| `DATABASE_URL` | Cadena de conexión, solo se usa cuando la API corre fuera de Docker (opción C); su contraseña debe coincidir con `POSTGRES_PASSWORD` |

### A. Todo en Docker, con un comando

```bash
docker compose up --build
```

El contenedor `app` ejecuta `alembic upgrade head` y después arranca Uvicorn en el puerto 8000. Abre http://localhost:8000/docs.

### B. En Docker, paso a paso (migraciones y Uvicorn a mano)

```bash
docker compose up -d db                                   # arranca solo PostgreSQL, en segundo plano
docker compose run --rm app alembic upgrade head          # aplica las migraciones
docker compose run --rm app alembic current               # comprueba: debe mostrar "(head)"
docker compose run --rm --service-ports app \
  uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

`--service-ports` publica el puerto 8000 en un contenedor lanzado con `run`, y `--host 0.0.0.0` hace que Uvicorn sea accesible desde fuera del contenedor. La carpeta del proyecto está montada como volumen, así que `--reload` reinicia el servidor cuando editas el código.

### C. API con tu Python local, base de datos en Docker

```bash
docker compose up -d db
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

La API lee `DATABASE_URL` de `.env` y se conecta al contenedor de la base de datos a través de `127.0.0.1:5432`.

### Parar

```bash
docker compose down        # añade -v para borrar también el volumen de la base de datos
```

## Endpoints

| Método | Ruta | Auth | Descripción | Respuestas |
|--------|------|:----:|-------------|------------|
| GET | `/health` | | Comprueba que la API está viva | 200 |
| POST | `/auth/register` | | Crea un usuario | 201 / 409 / 422 |
| POST | `/auth/login` | | Devuelve un JWT (formulario OAuth2: `username` = email) | 200 / 401 |
| GET | `/auth/me` | 🔒 | Devuelve el usuario actual | 200 / 401 |
| POST | `/applications` | 🔒 | Crea una candidatura | 201 / 401 / 422 |
| GET | `/applications` | 🔒 | Lista tus candidaturas | 200 / 401 |
| GET | `/applications/{id}` | 🔒 | Devuelve una de tus candidaturas | 200 / 401 / 404 |
| PATCH | `/applications/{id}` | 🔒 | Actualiza solo los campos enviados | 200 / 401 / 404 / 422 |
| DELETE | `/applications/{id}` | 🔒 | Elimina una de tus candidaturas | 204 / 401 / 404 |

### Ejemplo

```bash
# 1. Iniciar sesión y obtener un token
curl -X POST https://job-tracker-api-ttov.onrender.com/auth/login \
  -d "username=tu@ejemplo.com&password=tu-contraseña"

# 2. Usar el token
curl -X POST https://job-tracker-api-ttov.onrender.com/applications \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"company": "Lumen Data Solutions S.L.", "position": "Junior Backend Developer (Python)", "status": "applied"}'
```

## Modelo de datos

**users**

| Campo | Tipo | Notas |
|-------|------|-------|
| `id` | serial | Clave primaria |
| `email` | texto | Único, se guarda en minúsculas |
| `password_hash` | texto | Hash Argon2, nunca la contraseña en claro |
| `created_at` | timestamptz | Lo pone la base de datos |

**applications**

| Campo | Tipo | Notas |
|-------|------|-------|
| `id` | serial | Clave primaria |
| `company` | texto | Obligatorio, de 1 a 120 caracteres |
| `position` | texto | Obligatorio, de 1 a 120 caracteres |
| `status` | texto | `saved` (por defecto), `applied`, `interview`, `offer`, `rejected` |
| `user_id` | entero | Propietario, clave foránea a `users` |

## Tests

```bash
docker compose run --rm app pytest -q
```

Los tests usan una base de datos aparte, `tracker_test`: las fixtures reconstruyen su esquema con las migraciones de Alembic y vacían las tablas antes de cada test, así que nunca tocan tus datos de desarrollo. Cubren el registro y el login (incluidas credenciales erróneas y un token sin caducidad), los endpoints CRUD con sus casos de error y el aislamiento entre usuarios.

## Decisiones técnicas

- **SQL sin ORM (psycopg 3).** Consultas parametrizadas escritas a mano, para que el SQL quede explícito y aprenderlo bien.
- **Alembic para el esquema.** Cada cambio del esquema es una migración versionada, que se aplica sola al arrancar el contenedor.
- **404 en vez de 403 para datos ajenos.** Pedir la candidatura de otro usuario responde "no encontrada", así la API no revela que existe.
- **Tests sobre PostgreSQL real.** El mismo motor que en producción, en lugar de SQLite, para que los tests detecten los mismos errores.
- **Validación estricta del JWT.** Los tokens deben incluir `exp` y `sub`; los que no los tienen se rechazan.
- **Dos ficheros de dependencias.** La imagen de producción solo instala `requirements.txt`; pytest y las herramientas de test están en `requirements-dev.txt`.
- **Render + Neon en planes gratuitos.** La API se ejecuta desde el Dockerfile en Render, y los datos viven en Neon, fuera del contenedor, así que sobreviven a cada redespliegue.

## Qué he aprendido

- Diseñar una API REST con FastAPI: rutas, códigos de estado y modelos Pydantic para validar entradas y salidas.
- Migrar de SQLite a PostgreSQL y versionar el esquema con Alembic.
- Autenticación con JWT y cifrado de contraseñas, y proteger endpoints con dependencias (`Depends`).
- Actualizaciones parciales con PATCH (`model_dump(exclude_unset=True)`).
- Escribir tests aislados con fixtures de pytest y `dependency_overrides`.
- Contenerizar con Docker y Compose (healthchecks, imágenes separadas para desarrollo y producción).
- Configurar CI con GitHub Actions y desplegar a producción con variables de entorno y sin secretos en el repo.

## Licencia

[MIT](LICENSE)
