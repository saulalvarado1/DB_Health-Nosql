<center>

![logo-upt](./media/logo-upt.png)

**UNIVERSIDAD PRIVADA DE TACNA**  
**FACULTAD DE INGENIERÍA**  
**Escuela Profesional de Ingeniería de Sistemas**

# **INFORME DE FACTIBILIDAD (FD01)**
## **DB Health Monitor: Plataforma Multi-Inquilino de Observabilidad Proactiva y Diagnóstico de Salud para Bases de Datos NoSQL (MongoDB y Redis)**

**Curso:** SI-783 Base de Datos II (2026-II)  
**Docente:** Mag. Ing. Patrick Josué Cuadros Quiroga  
**Grupo:** Grupo 3  

**Integrantes:**  
- **ESTEBAN RAMOS, ANA CECILIA** (`2023078688`)  
- **ALVARADO URBANO, SAÚL JOSÉ** (`2023078332`)  

**Tacna – Perú**  
**2026**

</center>

---

## Control de Versiones

| Versión | Hecha por | Revisada por | Aprobada por | Fecha | Motivo |
| :---: | :---: | :---: | :---: | :---: | :--- |
| 1.0 | Grupo 3 (SAJAU / ACER) | Grupo 3 | Docente | 10/12/2026 | Consolidación oficial del estudio de factibilidad de DB Health Monitor v1.0 |

---

## Índice General

1. [Descripción del Proyecto](#1-descripción-del-proyecto)
2. [Riesgos](#2-riesgos)
3. [Análisis de la Situación Actual (Problema Detallado con Fuentes)](#3-análisis-de-la-situación-actual)
4. [Estudio de Factibilidad](#4-estudio-de-factibilidad)
5. [Análisis Financiero](#5-análisis-financiero)
6. [Conclusiones](#6-conclusiones)
7. [Referencias y Fuentes](#7-referencias-y-fuentes)

---

## 1. Descripción del Proyecto

### 1.1 Título del Proyecto
**DB Health Monitor: Plataforma Multi-Inquilino de Observabilidad Proactiva y Diagnóstico Determinista de Salud para Bases de Datos NoSQL y en Memoria (MongoDB y Redis).**

### 1.2 Duración del Proyecto
Horizonte académico de **12 semanas** durante el ciclo **2026-II**, abarcando análisis de requerimientos, diseño del esquema relacional en 3FN, implementación del monolito modular, despliegue automatizado en la nube, pruebas automatizadas, integraciones externas (Telegram, GitHub Issues, Google OAuth 2.0 y Visual Studio Code) y validación con usuarios reales.

### 1.3 Descripción
**DB Health Monitor** es una plataforma web y de escritorio (vía extensión de Visual Studio Code) que permite a administradores de bases de datos (DBAs), ingenieros DevOps y desarrolladores supervisar de forma centralizada, *agentless* (sin agentes instalados en el servidor cliente) y de **estricta solo lectura** sus instancias de **MongoDB** y **Redis**.

El sistema recolecta periódicamente (por defecto cada **30 segundos**, configurable entre 10 s y 86 400 s) **47 métricas operativas normalizadas** (20 de MongoDB mediante `ping` y `serverStatus`; 27 de Redis mediante `PING` e `INFO`), las evalúa mediante un motor determinista de reglas que genera un **Puntaje de Salud (Health Score de 0 a 100)** y despacha alertas deduplicadas en tiempo real a Telegram y GitHub Issues. Toda la configuración, usuarios, historial de muestras, evaluaciones, alertas y auditoría se persisten en **PostgreSQL en Tercera Forma Normal (3FN, 13 tablas)**.

### 1.4 Objetivos de Investigación y Solución (Medibles)

#### 1.4.1 Objetivo General
Diseñar, construir y desplegar una plataforma multiusuario de observabilidad *agentless* en producción capaz de evaluar continuamente la salud de instancias MongoDB y Redis cada 30 segundos, reduciendo el tiempo de detección de incidentes críticos a menos de 1 minuto con un costo operativo mensual inferior al 10 % de las suites comerciales SaaS.

#### 1.4.2 Objetivos Específicos e Indicadores Medibles

| Código | Tipo | Objetivo Específico | Indicador Verificable / Meta |
| :---: | :---: | :--- | :--- |
| **OE-01** | Investigación | Analizar las métricas críticas de disponibilidad, memoria, conexiones, caché y bloqueos de MongoDB y Redis para definir un modelo determinista de salud. | Catálogo formal de **47 métricas normalizadas** (20 MongoDB + 27 Redis) con diagnóstico explicable y puntaje `0–100`. |
| **OE-02** | Solución (BD) | Diseñar e implementar un esquema relacional en **PostgreSQL en 3FN** con control de versiones de esquema, respaldo cifrado/verificado y concurrencia segura. | **13 tablas normalizadas** (9 migraciones Alembic + 8 changelogs Liquibase), coordinación con `SKIP LOCKED` sin duplicación y RTO verificado **< 5 segundos** con SHA-256. |
| **OE-03** | Solución (Seguridad) | Garantizar aislamiento multiusuario y seguridad *Zero-Trust* sin modificar datos del cliente. | **100 %** de credenciales cifradas con Fernet, contraseñas con Argon2id, protección SSRF/`unix://`, validación estricta OAuth `aud` y **0** operaciones de escritura sobre BD monitoreadas. |
| **OE-04** | Solución (Integración) | Integrar la observabilidad en el flujo real del desarrollador y operador mediante herramientas externas e IDE. | **4 integraciones activas** (Telegram Bot bidireccional, GitHub Issues, Google OAuth 2.0 y Extensión VS Code publicada + `@dbhealth` Copilot + Agent Skill). |
| **OE-05** | Calidad y Validación | Verificar el sistema mediante automatización CI/CD, despliegue público en la nube y evaluación con usuarios reales. | **>= 150 pruebas automatizadas** en verde (backend, frontend y VS Code), despliegue vivo en `https://dbhealth.alvarado1.tech`, 1 video explicativo (<= 10 min) y 50 videos de validación con usuarios. |

---

## 2. Riesgos

| ID | Riesgo | Probabilidad | Impacto | Mitigación Implementada |
| :---: | :--- | :---: | :---: | :--- |
| **R-01** | Exposición de cadenas de conexión o tokens de clientes. | Baja | Crítico | Cifrado Fernet en reposo, exclusión total en presenters/logs, validación de secretos con `SecretStr` y permisos de solo lectura. |
| **R-02** | Abuso de conectores para escaneo de red interna (SSRF) o sockets locales. | Media | Alto | Módulo `network_safety.py`: bloqueo permanente de `unix://` y metadatos cloud (`169.254.169.254`), y control de IPs privadas vía `ALLOW_PRIVATE_DB_HOSTS`. |
| **R-03** | Duplicación de recolecciones o spam de alertas al escalar workers. | Media | Alto | `SELECT ... FOR UPDATE OF monitoring_schedules SKIP LOCKED`, validación de `lease_owner` e índice único parcial `uq_alerts_active_deduplication`. |
| **R-04** | Restricción de `serverStatus` en planes gratuitos (MongoDB Atlas M0). | Alta | Medio | Fallback seguro que registra únicamente `availability = 1.0` sin fabricar ceros falsos que disparen falsos positivos. |
| **R-05** | Pérdida de datos de la plataforma ante fallo del contenedor o host. | Baja | Alto | Respaldos automatizados `pg_dump -Fc` con verificación SHA-256, rotación de 7 días y pruebas periódicas de DRP en GitHub Actions. |

---

## 3. Análisis de la Situación Actual

### 3.1 Planteamiento del Problema (con Fuentes)
Las bases de datos NoSQL y en memoria como **MongoDB** y **Redis** sustentan hoy capas críticas de aplicaciones web modernas (gestión de sesiones, cachés distribuidas, catálogos de productos y colas en tiempo real). Según el ranking histórico de **DB-Engines (2025/2026)** y la **Stack Overflow Developer Survey**, MongoDB y Redis se mantienen consistentemente entre los 6 motores más utilizados en desarrollo profesional.

Sin embargo, los equipos pequeños, startups y entornos académicos enfrentan **tres problemas operativos documentados**:
1. **Degradación silenciosa sin diagnóstico oportuno:** Tanto la documentación oficial de **MongoDB (`serverStatus`, WiredTiger cache y límites de conexiones)** como la de **Redis (`INFO`, `maxmemory`, `evicted_keys`, `mem_fragmentation_ratio` y `SLOWLOG`)** advierten que la saturación de caché, la fragmentación de memoria o los comandos bloqueantes degradan progresivamente la latencia antes de provocar una caída total. Sin monitoreo continuo, las fallas solo se descubren cuando el usuario final reporta el incidente (*MTTD elevado*).
2. **Barrera económica y complejidad de herramientas empresariales:** Plataformas SaaS como **Datadog Database Monitoring** o **New Relic** implican costos recurrentes elevados (desde US\$ 150 a US\$ 300+ mensuales en producción) y suelen requerir instalación de agentes residentes con privilegios en cada servidor cliente, lo cual resulta inviable en servicios gestionados (MongoDB Atlas Free Tier, Redis Cloud) o presupuestos reducidos.
3. **Desconexión con el flujo de trabajo diario:** Como señala la literatura de **Site Reliability Engineering (Beyer et al., Google SRE)**, un tablero web pasivo que nadie observa permanentemente no reduce el tiempo de respuesta; las alertas accionables deben llegar a los canales donde trabaja el equipo (mensajería móvil, gestor de incidencias e IDE).

### 3.2 Consideraciones de Hardware y Software
- **Servidor de despliegue:** VPS Linux (2 vCPU, 2–4 GB RAM, 20 GB SSD) o instancia AWS EC2 `t3.small` aprovisionada vía Terraform con Docker Compose.
- **Stack abierto (Open Source):** Python 3.13 + FastAPI, React 19 + TypeScript 5.9 + Vite, Nginx Unprivileged, PostgreSQL, PyMongo, `redis-py`, Alembic y Liquibase.

---

## 4. Estudio de Factibilidad

### 4.1 Factibilidad Técnica
El proyecto es plenamente factible técnicamente:
- Utiliza protocolos nativos oficiales de solo lectura (`serverStatus`/`ping` en MongoDB; `INFO`/`PING`/`SLOWLOG` en Redis) sin instalar software en los servidores monitoreados.
- La arquitectura de **Monolito Modular** separa rutas, servicios, repositorios y conectores, permitiendo mantener **164 pruebas automatizadas** con tiempos de ejecución inferiores a 30 segundos.
- Todos los componentes están contenerizados con imágenes multi-stage no-root y despliegue reproducible vía Docker Compose y Terraform.

### 4.2 Factibilidad Económica
Al emplear exclusivamente software de código abierto (licencias MIT/BSD/PSF/PostgreSQL) y un VPS económico (o AWS EC2 `t3.small`), el costo operativo en la nube es **~US\$ 6 a US\$ 20.43/mes** (ver detalle en [`terraform/COSTOS_ESTIMACION.md`](terraform/COSTOS_ESTIMACION.md)), logrando un ahorro superior al **85–90 %** frente a soluciones SaaS comerciales.

| Categoría de Costo Referencial (12 semanas) | Detalle | Costo Estimado (S/) |
| :--- | :--- | :---: |
| Costos generales (equipos existentes y materiales) | 2 laptops + materiales académicos | 320.00 |
| Costos operativos (internet y energía) | 3 meses de desarrollo y pruebas | 390.00 |
| Infraestructura cloud (VPS + dominio `alvarado1.tech` / pruebas AWS) | 3 meses de operación en producción | 140.00 |
| Costo de oportunidad del equipo (2 estudiantes × 120 h × S/ 15/h) | Ana Esteban + Saúl Alvarado (240 h) | 3,600.00 |
| Contingencia (10 %) | Margen de imprevistos | 445.00 |
| **Costo Total Referencial de Desarrollo** | | **S/ 4,895.00** |

### 4.3 Factibilidad Operativa
La plataforma está diseñada para operar con curva de aprendizaje mínima:
- Inicio de sesión en 1 clic con Google OAuth 2.0 o correo electrónico.
- Validación previa de conectividad (*Probar conexión*) antes de guardar una instancia.
- Puntaje de salud visual (`0–100`) comprensible en segundos, acompañado de alertas en Telegram, tickets automáticos en GitHub y monitoreo directo dentro de Visual Studio Code.

### 4.4 Factibilidad Legal
- **Licenciamiento:** Todas las librerías y motores utilizados (Python PSF, FastAPI MIT, React MIT, PostgreSQL License, Docker) permiten uso académico y despliegue sin pago de licencias propietarias.
- **Protección de datos (Ley N.° 29733 y D.S. N.° 016-2024-JUS — Perú):** La plataforma aplica minimización de datos: nunca lee ni modifica colecciones o valores de negocio de las bases de datos monitoreadas (solo metadatos administrativos de rendimiento) y redacta argumentos/filtros en inspecciones forenses (`SLOWLOG`/`currentOp`).

### 4.5 Factibilidad Social y Ambiental
- **Social:** Democratiza prácticas profesionales de observabilidad SRE para estudiantes, PYMEs y equipos de desarrollo en Latinoamérica sin depender de licencias costosas.
- **Ambiental:** Al ejecutarse como monolito modular liviano en contenedores consolidados y sin agentes adicionales en servidores clientes, minimiza el consumo energético y evita el sobredimensionamiento de infraestructura.

---

## 5. Análisis Financiero

Bajo un escenario piloto conservador para un equipo de desarrollo de 4 integrantes (ahorro de 20 min/día en revisiones manuales y reducción de incidentes no detectados, tasa de oportunidad S/ 15/h, costo anual de VPS y mantenimiento S/ 900, horizonte de 3 años y COK = 10 %):

- **Inversión inicial referencial:** `S/ 4,895.00`
- **Flujo neto anual estimado:** `S/ 4,800.00`
- **Valor Actual Neto (VAN al 10 %):** `S/ 7,041.88` (> 0 → viable)
- **Tasa Interna de Retorno (TIR):** `~81.4 %` (> COK 10 % → rentable)
- **Relación Beneficio / Costo (B/C):** `1.98` (> 1 → beneficios superan los costos)

---

## 6. Conclusiones

1. **DB Health Monitor** es técnica, económica, operativa y legalmente factible como plataforma multiusuario de observabilidad NoSQL desplegada en producción.
2. El enfoque *agentless* de solo lectura sobre MongoDB y Redis respaldado por PostgreSQL en 3FN permite cobertura de 47 métricas con mínima huella operativa y alta seguridad.
3. La integración con Telegram, GitHub Issues, Google OAuth 2.0 y Visual Studio Code resuelve el problema real de detección tardía de incidentes en el flujo diario del equipo.

---

## 7. Referencias y Fuentes

- Beyer, B., Jones, C., Petoff, J., & Murphy, N. R. (2016). *Site Reliability Engineering: How Google Runs Production Systems*. O'Reilly Media.
- DB-Engines. (2026). *DB-Engines Ranking of Database Management Systems*. https://db-engines.com/en/ranking
- MongoDB Documentation. *`serverStatus` & `currentOp` Database Commands*. https://www.mongodb.com/docs/manual/reference/command/serverStatus/
- Redis Documentation. *`INFO`, `SLOWLOG` & ACL Security Reference*. https://redis.io/docs/latest/commands/info/
- Congreso de la República del Perú. *Ley N.° 29733 — Ley de Protección de Datos Personales* y *D.S. N.° 016-2024-JUS*.
- PostgreSQL Global Development Group. *PostgreSQL Explicit Locking (`FOR UPDATE SKIP LOCKED`)*. https://www.postgresql.org/docs/current/explicit-locking.html
