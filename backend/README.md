# Backend — DB Health Monitor

API y worker de monitoreo para MongoDB y Redis. PostgreSQL es el almacén
interno de usuarios, configuración, historial, evaluaciones y alertas.

## Preparación local

Desde `backend`, crea el entorno virtual, instala las dependencias y crea un
archivo `.env` a partir de `.env.example`. No confirmes ese archivo: contiene
secretos propios de tu entorno.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m pytest
```

## Procesos locales

En una terminal inicia la API:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

La documentación interactiva queda disponible en `http://127.0.0.1:8000/docs`.

## Acceso desde el frontend

Los orígenes web permitidos se configuran explícitamente como una lista JSON:

```dotenv
CORS_ALLOWED_ORIGINS=["http://localhost:5173"]
```

La lista está vacía por defecto, por lo que no se habilita acceso entre orígenes
accidentalmente. No uses `"*"` cuando se envían credenciales.

En otra terminal inicia el worker. Es un proceso independiente de la API:

```powershell
.\.venv\Scripts\python.exe -m app.workers.monitoring
```

El worker busca programaciones vencidas cada `MONITORING_WORKER_POLL_SECONDS`
segundos. PostgreSQL reserva cada programación temporalmente, de modo que se
pueden ejecutar varias réplicas del worker sin que dos de ellas procesen la
misma tarea. Si un proceso se detiene, la reserva vence y otro worker puede
retomarla.

## Variables del worker

| Variable | Valor por defecto | Uso |
|---|---:|---|
| `MONITORING_WORKER_POLL_SECONDS` | 5 | Espera entre ciclos del worker. |
| `MONITORING_LEASE_SECONDS` | 90 | Tiempo máximo de una reserva de programación. |
| `MONITORING_WORKER_BATCH_SIZE` | 25 | Máximo de instancias tomadas por ciclo. |

Los valores de producción se definirán mediante variables de entorno del
servicio de despliegue, no dentro del código ni del repositorio.

## Alertas

Cada evaluación abre o actualiza una alerta por condición activa. Cuando la
condición desaparece, la alerta se conserva como `resolved`; el usuario puede
reconocer una alerta activa con `POST /api/v1/alerts/{alert_id}/acknowledge`.

El historial de una instancia se consulta con
`GET /api/v1/databases/{database_id}/history?limit=50`. Cada muestra devuelve
sus valores atómicos, resultado de salud y un mensaje seguro cuando la
conexión falló.

La instancia se configura con `PATCH /api/v1/databases/{database_id}` (nombre,
intervalo o estado) y se elimina con `DELETE /api/v1/databases/{database_id}`.

## Métricas

Cada recolección correcta guarda 20 métricas para MongoDB o 27 para Redis. Los
conectores solo ejecutan `ping` y operaciones administrativas de lectura
(`serverStatus` en MongoDB e `INFO` en Redis). El significado, la unidad y la
interpretación de cada indicador están documentados en
[`docs/metric-catalog.md`](../docs/metric-catalog.md).

El historial añade a cada valor un estado, la base del diagnóstico y un mensaje
explicativo. La interpretación usa primero los umbrales configurados; cuando no
existen, aplica reglas orientativas conservadoras o marca el dato como
informativo. Los contadores acumulados se comparan con la muestra anterior.

Ampliar el catálogo no cambia automáticamente la puntuación. Los umbrales
predeterminados continúan limitados a disponibilidad en ambos motores y uso de
memoria en Redis; así se evita generar alertas falsas con contadores acumulados
o indicadores cuyo valor saludable depende de cada instalación.

## Umbrales

Consulta las reglas asignadas con `GET /api/v1/databases/{database_id}/thresholds`.
Actualiza una regla con `PUT /api/v1/databases/{database_id}/thresholds/{metric_code}`.
La primera personalización clona el perfil predeterminado para que el cambio no
afecte a otras instancias del mismo usuario y motor.

## Administración y auditoría

Solo una cuenta con `is_admin = true` accede a estas rutas; el resto recibe `403`.
La cuenta administradora se define con el ajuste `admin_user_email` de `app/core/config.py`
(variable `ADMIN_USER_EMAIL`; `compose.yaml` no la pasa hoy a los contenedores, así que
en Docker rige el valor por defecto).

| Ruta | Uso |
| :--- | :--- |
| `GET /api/v1/admin/audit-logs` | Bitácora global, filtrable por acción, canal, resultado y usuario. |
| `GET /api/v1/admin/accounts` | Cuentas con su fecha de registro, último inicio de sesión y número de inicios. |
| `GET /api/v1/admin/usage-summary?period=today\|7d\|30d` | Usuarios que iniciaron sesión, accesos fallidos y pantallas más visitadas. |
| `GET /api/v1/admin/legacy-activity` | Actividad anterior a la bitácora, reconstruida desde fechas de cuentas, instancias, muestras y alertas. |

La bitácora (`audit_logs`) empezó vacía al aplicarse la migración `20261205_0008`.
Lo anterior no tiene inicios de sesión, IP, navegador ni pantallas visitadas; la
ruta `legacy-activity` lo marca como reconstruido y nunca expone URI ni credenciales.

## Pruebas de integración aisladas

La forma recomendada de ejecutar todas las pruebas de integración es:

```powershell
.\scripts\run_real_services_integration.ps1
```

Por defecto utiliza los puertos aislados `55432` (PostgreSQL), `6381` (Redis)
y `27019` (MongoDB), de modo que puede convivir con los contenedores locales
documentados. Si alguno está ocupado, se puede reemplazar sin editar el script:

```powershell
.\scripts\run_real_services_integration.ps1 -MongoPort 27020
```

El script crea contenedores temporales con versiones fijadas de PostgreSQL,
Redis y MongoDB, genera contraseñas aleatorias en memoria, migra únicamente
`db_health_monitor_test`, ejecuta `pytest -m integration` y elimina los
contenedores en un bloque `finally`. Se niega a reemplazar contenedores que ya
tengan sus nombres reservados.

Si solo se dispone de PostgreSQL, las pruebas de aislamiento entre usuarios y
concurrencia de workers pueden ejecutarse manualmente. No inician el worker y
emplean URI ficticias para Redis o MongoDB. Antes de ejecutarlas, migra solo la
base de prueba desde PowerShell en `backend`:

```powershell
$testPassword = Read-Host "Contraseña de db_health_test_app" -AsSecureString
$testPasswordText = [System.Net.NetworkCredential]::new('', $testPassword).Password
$encodedTestPassword = [uri]::EscapeDataString($testPasswordText)
$env:TEST_DATABASE_URL = "postgresql+psycopg://db_health_test_app:$encodedTestPassword@localhost:5432/db_health_monitor_test"
Remove-Variable testPasswordText, encodedTestPassword

if ($env:TEST_DATABASE_URL -notmatch '/db_health_monitor_test(?:\?.*)?$') {
    throw 'TEST_DATABASE_URL no apunta a db_health_monitor_test.'
}

$previousDatabaseUrl = $env:DATABASE_URL
$env:DATABASE_URL = $env:TEST_DATABASE_URL
.\.venv\Scripts\python.exe -m alembic upgrade head
if ($null -eq $previousDatabaseUrl) {
    Remove-Item Env:DATABASE_URL
} else {
    $env:DATABASE_URL = $previousDatabaseUrl
}
Remove-Variable previousDatabaseUrl

.\.venv\Scripts\python.exe -m pytest -m integration
Remove-Item Env:TEST_DATABASE_URL
Remove-Variable testPassword
```

El caso crea dos usuarios temporales. El segundo recibe `404` al intentar ver,
editar, eliminar, recolectar, consultar historial o umbrales, y reconocer una
alerta de la instancia del primero. Además, comprueba en PostgreSQL que la URI
queda cifrada. Al terminar, borra únicamente los usuarios temporales cuyo correo
empieza por `integration-`.

El caso de concurrencia abre dos sesiones independientes. Mientras el primer
worker conserva un bloqueo real, el segundo debe reclamar otra programación con
`FOR UPDATE SKIP LOCKED`. También comprueba que una reserva vigente no se duplica
y que otro worker puede recuperarla después de su vencimiento.

El caso de servicios reales comprueba usuarios de monitoreo de solo lectura,
recolección de métricas Redis y MongoDB, tres muestras históricas independientes,
cifrado de las URI y el ciclo de alerta `open` → `acknowledged` → `resolved`.

## Contenedor de despliegue

`backend/Dockerfile` construye una sola imagen para la API, el worker y la tarea
de migración. Instala el proyecto como wheel en una etapa separada y lo ejecuta
con el usuario no privilegiado `10001`, sin incluir pruebas, archivos `.env` ni
el entorno virtual local.

La composición raíz configura tres usos de esa imagen:

- `migrate`: aplica `alembic upgrade head` y debe terminar correctamente;
- `api`: publica FastAPI solo dentro de las redes de Docker;
- `worker`: ejecuta el monitoreo periódico como proceso independiente.

Las credenciales se reciben por variables de entorno. En un proveedor cloud se
deben inyectar desde su gestor de secretos y no almacenarlas en la imagen, en el
repositorio ni en los logs. Consulta la ejecución completa en
[`docs/deployment-audit.md`](../docs/deployment-audit.md).
