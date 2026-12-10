const vscode = require('vscode');
const crypto = require('crypto');
const https = require('https');
const http = require('http');

function escapeHtml(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function buildTrendChartSeries(history, fallbackScore = 100) {
  const rawSamples = Array.isArray(history) && history.length > 0
    ? history
    : [{ health_score: fallbackScore, collected_at: new Date().toISOString() }];

  const ordered = [...rawSamples].sort((a, b) => {
    const timeA = Date.parse(a.collected_at || a.evaluated_at || '');
    const timeB = Date.parse(b.collected_at || b.evaluated_at || '');
    if (Number.isNaN(timeA) || Number.isNaN(timeB)) return 0;
    return timeA - timeB;
  });

  const labels = ordered.map((sample, index) => {
    const rawDate = sample.collected_at || sample.evaluated_at;
    if (!rawDate) return `#${index + 1}`;
    const parsed = new Date(rawDate);
    return Number.isNaN(parsed.getTime()) ? String(rawDate) : parsed.toLocaleTimeString();
  });

  const scores = ordered.map((sample) => {
    const value = sample.health_score ?? sample.score ?? fallbackScore ?? 100;
    const numeric = Number(value);
    return Number.isFinite(numeric) ? numeric : 100;
  });

  return { labels, scores, count: ordered.length };
}

function buildTrendChartHtml(db, history) {
  const nonce = crypto.randomBytes(16).toString('base64');
  const score = Number.isFinite(Number(db.score)) ? Number(db.score) : 100;
  const engine = String(db.engine || 'nosql');
  const status = String(db.status || 'OK').toUpperCase();
  const safeName = escapeHtml(db.name || 'Base de datos');
  const safeEngine = escapeHtml(engine.toUpperCase());
  const safeStatus = escapeHtml(status);
  const { labels, scores, count } = buildTrendChartSeries(history, score);
  const labelsJson = JSON.stringify(labels).replace(/</g, '\\u003c');
  const scoresJson = JSON.stringify(scores).replace(/</g, '\\u003c');
  const engineColor = engine === 'redis' ? '#ef4444' : '#10b981';

  return `<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-${nonce}' https://cdn.jsdelivr.net;">
  <title>Tendencia de Salud - ${safeName}</title>
  <style>
    body {
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
      padding: 24px;
      color: var(--vscode-foreground, #ccc);
      background-color: var(--vscode-editor-background, #1e1e1e);
      margin: 0;
    }
    .header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid var(--vscode-panel-border, #333);
      padding-bottom: 16px;
      margin-bottom: 24px;
    }
    .title {
      font-size: 22px;
      font-weight: 600;
      color: var(--vscode-editor-foreground, #fff);
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .badge {
      font-size: 13px;
      padding: 4px 10px;
      border-radius: 9999px;
      font-weight: 600;
      background: ${score >= 80 ? 'rgba(16, 185, 129, 0.2)' : score >= 50 ? 'rgba(245, 158, 11, 0.2)' : 'rgba(239, 68, 68, 0.2)'};
      color: ${score >= 80 ? '#34d399' : score >= 50 ? '#fbbf24' : '#f87171'};
      border: 1px solid currentColor;
    }
    .chart-box {
      background: var(--vscode-editorWidget-background, #252526);
      border: 1px solid var(--vscode-widget-border, #3c3c3c);
      border-radius: 12px;
      padding: 20px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    canvas {
      width: 100% !important;
      height: 280px !important;
    }
    .stats {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 16px;
      margin-top: 24px;
    }
    .stat-card {
      background: var(--vscode-editorWidget-background, #252526);
      border: 1px solid var(--vscode-widget-border, #3c3c3c);
      border-radius: 8px;
      padding: 16px;
    }
    .stat-label { font-size: 12px; opacity: 0.7; }
    .stat-val { font-size: 20px; font-weight: 700; margin-top: 4px; color: ${engineColor}; }
  </style>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body>
  <div class="header">
    <div class="title">
      <span>${engine === 'redis' ? '⚡' : '🍃'} ${safeName}</span>
      <span class="badge">Score: ${score}/100 (${safeStatus})</span>
    </div>
    <div style="font-size:12px; opacity:0.6;">Rango: Última 1h</div>
  </div>

  <div class="chart-box">
    <canvas id="healthChart"></canvas>
  </div>

  <div class="stats">
    <div class="stat-card">
      <div class="stat-label">Motor NoSQL</div>
      <div class="stat-val">${safeEngine}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Último Health Score</div>
      <div class="stat-val">${score}/100</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Muestras Analizadas</div>
      <div class="stat-val">${count} puntos</div>
    </div>
  </div>

  <script nonce="${nonce}">
    const ctx = document.getElementById('healthChart').getContext('2d');
    new Chart(ctx, {
      type: 'line',
      data: {
        labels: ${labelsJson},
        datasets: [{
          label: 'Health Score (0-100)',
          data: ${scoresJson},
          borderColor: '${engineColor}',
          backgroundColor: 'rgba(16, 185, 129, 0.1)',
          fill: true,
          tension: 0.35,
          pointRadius: 4,
          pointBackgroundColor: '${engineColor}'
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            min: 0,
            max: 100,
            grid: { color: 'rgba(255, 255, 255, 0.08)' }
          },
          x: {
            grid: { display: false }
          }
        },
        plugins: {
          legend: { display: false }
        }
      }
    });
  </script>
</body>
</html>`;
}

/**
 * Petición HTTP/HTTPS promisificada nativa (sin dependencias externas)
 */
function apiRequest(urlStr, method = 'GET', data = null, token = null) {
  return new Promise((resolve, reject) => {
    try {
      const parsedUrl = new URL(urlStr);
      const isHttps = parsedUrl.protocol === 'https:';
      const client = isHttps ? https : http;

      const headers = {
        'User-Agent': 'VSCode-DBHealthMonitor/1.3',
        Accept: 'application/json'
      };

      let bodyData = null;
      if (data) {
        bodyData = JSON.stringify(data);
        headers['Content-Type'] = 'application/json';
        headers['Content-Length'] = Buffer.byteLength(bodyData);
      }

      if (token) {
        headers['Authorization'] = `Bearer ${token.trim()}`;
      }

      const options = {
        hostname: parsedUrl.hostname,
        port: parsedUrl.port || (isHttps ? 443 : 80),
        path: parsedUrl.pathname + parsedUrl.search,
        method,
        headers,
        timeout: 6000
      };

      const req = client.request(options, (res) => {
        let responseBody = '';
        res.on('data', (chunk) => (responseBody += chunk));
        res.on('end', () => {
          let parsed = null;
          try {
            parsed = responseBody ? JSON.parse(responseBody) : null;
          } catch {
            parsed = responseBody;
          }

          if (res.statusCode >= 200 && res.statusCode < 300) {
            resolve(parsed);
          } else {
            const error = new Error((parsed && parsed.detail) || `HTTP Error ${res.statusCode}`);
            error.statusCode = res.statusCode;
            reject(error);
          }
        });
      });

      req.on('timeout', () => {
        req.destroy();
        reject(new Error('Tiempo de espera agotado al conectar con DB Health Monitor'));
      });

      req.on('error', (err) => reject(err));

      if (bodyData) {
        req.write(bodyData);
      }
      req.end();
    } catch (err) {
      reject(err);
    }
  });
}

/**
 * Árbol de elementos para la barra lateral de VS Code
 */
class DatabaseTreeItem extends vscode.TreeItem {
  constructor(label, collapsibleState, data = null, command = null) {
    super(label, collapsibleState);
    this.data = data;
    if (command) {
      this.command = command;
    }
  }
}

class DBHealthTreeDataProvider {
  constructor(context) {
    this.context = context;
    this._onDidChangeTreeData = new vscode.EventEmitter();
    this.onDidChangeTreeData = this._onDidChangeTreeData.event;
    this.databases = [];
    this.hasActiveSession = false;
  }

  refresh() {
    this._onDidChangeTreeData.fire();
  }

  getTreeItem(element) {
    return element;
  }

  async getToken() {
    // Primero revisa el almacenamiento seguro de secretos, luego la configuración
    let token = await this.context.secrets.get('dbhealth_token');
    if (!token) {
      const config = vscode.workspace.getConfiguration('dbhealth');
      token = (config.get('apiToken') || '').trim();
    }
    return token ? token.trim() : null;
  }

  async setToken(token) {
    if (token) {
      await this.context.secrets.store('dbhealth_token', token.trim());
    } else {
      await this.context.secrets.delete('dbhealth_token');
      const config = vscode.workspace.getConfiguration('dbhealth');
      if (typeof config.update === 'function' && (config.get('apiToken') || '').trim()) {
        const target = vscode.ConfigurationTarget ? vscode.ConfigurationTarget.Global : true;
        await config.update('apiToken', '', target);
      }
    }
    this.refresh();
  }

  getBaseUrl() {
    const config = vscode.workspace.getConfiguration('dbhealth');
    return (config.get('apiUrl') || 'https://dbhealth.alvarado1.tech').replace(/\/+$/, '');
  }

  async getChildren(element) {
    const token = await this.getToken();
    const apiUrl = this.getBaseUrl();

    // 1. Nivel Raíz (Si no hay token guardado)
    if (!element) {
      if (!token) {
        this.hasActiveSession = false;
        return [
          new DatabaseTreeItem(
            '🔑 Conectar con Token de Acceso (Web/Google)',
            vscode.TreeItemCollapsibleState.None,
            null,
            { command: 'dbhealth.setToken', title: 'Conectar Token' }
          ),
          new DatabaseTreeItem(
            '✉️ Iniciar Sesión con Correo y Contraseña',
            vscode.TreeItemCollapsibleState.None,
            null,
            { command: 'dbhealth.login', title: 'Iniciar Sesión' }
          ),
          new DatabaseTreeItem(
            '🌐 Abrir Plataforma Web (alvarado1.tech)',
            vscode.TreeItemCollapsibleState.None,
            null,
            { command: 'dbhealth.openDashboard', title: 'Abrir Web' }
          )
        ];
      }

      // Si hay token: Consultar bases de datos reales del usuario
      try {
        const dbs = await apiRequest(`${apiUrl}/api/v1/databases`, 'GET', null, token);
        this.hasActiveSession = true;
        this.databases = Array.isArray(dbs) ? dbs : [];

        if (this.databases.length === 0) {
          return [
            new DatabaseTreeItem(
              'ℹ️ Aún no tienes bases de datos registradas',
              vscode.TreeItemCollapsibleState.None
            ),
            new DatabaseTreeItem(
              '➕ Registrar nueva base de datos en la web',
              vscode.TreeItemCollapsibleState.None,
              null,
              { command: 'dbhealth.createDatabase', title: 'Nueva Base de Datos' }
            ),
            new DatabaseTreeItem(
              '🚪 Cerrar Sesión',
              vscode.TreeItemCollapsibleState.None,
              null,
              { command: 'dbhealth.logout', title: 'Cerrar Sesión' }
            )
          ];
        }

        // Consultar telemetría de cada base de datos en paralelo
        const items = await Promise.all(
          this.databases.map(async (db) => {
            let score = 100;
            let status = 'healthy';
            let metrics = [];

            try {
              const history = await apiRequest(
                `${apiUrl}/api/v1/databases/${db.id}/history?range=1h`,
                'GET',
                null,
                token
              );
              if (Array.isArray(history) && history.length > 0) {
                const latest = history[0];
                score = latest.health_score ?? 100;
                status = latest.health_status ?? 'healthy';
                metrics = latest.metrics || [];
              }
            } catch {
              // Si no tiene historial aún, se muestra como activa
              status = db.is_enabled ? 'healthy' : 'unknown';
            }

            const statusIcon = status === 'critical' ? '🔴' : status === 'warning' ? '🟡' : '🟢';
            const engineIcon = db.engine === 'mongodb' ? '🍃' : '⚡';

            const treeItem = new DatabaseTreeItem(
              `${engineIcon} ${db.name} (${statusIcon} ${score}/100)`,
              vscode.TreeItemCollapsibleState.Collapsed,
              { ...db, score, status, metrics }
            );
            treeItem.description = `${db.engine.toUpperCase()} • cada ${db.interval_seconds}s`;
            treeItem.tooltip = `Instancia: ${db.name} | Motor: ${db.engine} | Score: ${score}/100`;
            return treeItem;
          })
        );

        return items;
      } catch (err) {
        if (err.statusCode === 401) {
          this.hasActiveSession = false;
          return [
            new DatabaseTreeItem(
              '⚠️ Sesión expirada o token inválido',
              vscode.TreeItemCollapsibleState.None
            ),
            new DatabaseTreeItem(
              '🔑 Volver a conectar token de acceso',
              vscode.TreeItemCollapsibleState.None,
              null,
              { command: 'dbhealth.setToken', title: 'Reconectar Token' }
            )
          ];
        }

        return [
          new DatabaseTreeItem(
            `❌ Error al conectar con ${apiUrl}`,
            vscode.TreeItemCollapsibleState.None
          ),
          new DatabaseTreeItem(
            '🔄 Intentar de nuevo',
            vscode.TreeItemCollapsibleState.None,
            null,
            { command: 'dbhealth.refresh', title: 'Refrescar' }
          )
        ];
      }
    }

    // 2. Nivel Hijo: Métricas en vivo de la base de datos seleccionada
    const db = element.data;
    if (!db) return [];

    const children = [
      new DatabaseTreeItem(`📊 Health Score: ${db.score}/100 (${db.status.toUpperCase()})`, vscode.TreeItemCollapsibleState.None),
      new DatabaseTreeItem(`⏱️ Muestreo: cada ${db.interval_seconds} segundos`, vscode.TreeItemCollapsibleState.None)
    ];

    if (Array.isArray(db.metrics) && db.metrics.length > 0) {
      db.metrics.forEach((m) => {
        const mark = m.status === 'critical' ? '🔴' : m.status === 'warning' ? '🟡' : '🟢';
        children.push(
          new DatabaseTreeItem(
            `${mark} ${m.display_name}: ${m.value} ${m.unit}`,
            vscode.TreeItemCollapsibleState.None
          )
        );
      });
    } else {
      children.push(
        new DatabaseTreeItem('ℹ️ Esperando primera muestra de telemetría…', vscode.TreeItemCollapsibleState.None)
      );
    }

    children.push(
      new DatabaseTreeItem(
        '📈 Ver Gráfica de Tendencia en VS Code',
        vscode.TreeItemCollapsibleState.None,
        null,
        {
          command: 'dbhealth.showTrendChart',
          title: 'Ver Gráfica de Tendencia',
          arguments: [db]
        }
      )
    );

    children.push(
      new DatabaseTreeItem(
        '🌐 Ver gráficos e historial en la web',
        vscode.TreeItemCollapsibleState.None,
        null,
        {
          command: 'dbhealth.openDatabaseDetail',
          title: 'Ver en la Web',
          arguments: [db.id]
        }
      )
    );

    return children;
  }
}

/**
 * Activación de la extensión
 * @param {vscode.ExtensionContext} context
 */
function activate(context) {
  const treeDataProvider = new DBHealthTreeDataProvider(context);
  vscode.window.registerTreeDataProvider('dbhealth.databasesView', treeDataProvider);

  // Barra de estado inferior
  const statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
  statusBarItem.command = 'dbhealth.quickStatus';
  statusBarItem.show();
  context.subscriptions.push(statusBarItem);

  async function updateStatusBar() {
    const token = await treeDataProvider.getToken();
    if (!token) {
      statusBarItem.text = '$(key) DB Health: Conectar Cuenta';
      statusBarItem.tooltip = 'Haz clic para conectar tu cuenta de DB Health Monitor.';
    } else {
      const count = treeDataProvider.databases.length;
      statusBarItem.text = `$(database) DB Health: ${count} BD Monitoreadas`;
      statusBarItem.tooltip = `DB Health Monitor: Conectado a ${treeDataProvider.getBaseUrl()} (${count} instancias activas).`;
    }
  }

  updateStatusBar();

  // Comando: Refrescar
  const refreshCommand = vscode.commands.registerCommand('dbhealth.refresh', async () => {
    treeDataProvider.refresh();
    await updateStatusBar();
    vscode.window.showInformationMessage('DB Health Monitor: Estado de bases de datos actualizado.');
  });

  // Comando: Iniciar sesión con correo y contraseña
  const loginCommand = vscode.commands.registerCommand('dbhealth.login', async () => {
    const email = await vscode.window.showInputBox({
      title: 'Iniciar Sesión en DB Health Monitor',
      prompt: 'Ingresa tu correo electrónico registrado',
      placeHolder: 'usuario@ejemplo.com'
    });
    if (!email) return;

    const password = await vscode.window.showInputBox({
      title: 'Iniciar Sesión en DB Health Monitor',
      prompt: 'Ingresa tu contraseña',
      password: true
    });
    if (!password) return;

    try {
      vscode.window.showInformationMessage('Autenticando con DB Health Monitor…');
      const apiUrl = treeDataProvider.getBaseUrl();
      const res = await apiRequest(`${apiUrl}/api/v1/auth/login`, 'POST', {
        email: email.trim(),
        password
      });

      if (res && res.access_token) {
        await treeDataProvider.setToken(res.access_token);
        await updateStatusBar();
        vscode.window.showInformationMessage(`¡Bienvenido! Sesión iniciada como ${email}.`);
      }
    } catch (err) {
      vscode.window.showErrorMessage(`Error al iniciar sesión: ${err.message}`);
    }
  });

  // Comando: Ingresar token JWT directo (para usuarios de Google OAuth o Web)
  const setTokenCommand = vscode.commands.registerCommand('dbhealth.setToken', async () => {
    const token = await vscode.window.showInputBox({
      title: 'Conectar Token de Acceso de DB Health Monitor',
      prompt: 'Pega tu Token JWT (puedes copiarlo desde tu perfil en https://dbhealth.alvarado1.tech)',
      placeHolder: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...',
      password: true,
      ignoreFocusOut: true
    });

    if (token !== undefined) {
      await treeDataProvider.setToken(token.trim());
      await updateStatusBar();
      if (token.trim()) {
        vscode.window.showInformationMessage('¡Token de acceso conectado correctamente!');
      } else {
        vscode.window.showInformationMessage('Sesión cerrada.');
      }
    }
  });

  // Comando: Cerrar sesión
  const logoutCommand = vscode.commands.registerCommand('dbhealth.logout', async () => {
    await treeDataProvider.setToken(null);
    await updateStatusBar();
    vscode.window.showInformationMessage('DB Health Monitor: Sesión cerrada.');
  });

  // Comando: Abrir Dashboard Web
  const openDashboardCommand = vscode.commands.registerCommand('dbhealth.openDashboard', () => {
    vscode.env.openExternal(vscode.Uri.parse(treeDataProvider.getBaseUrl()));
  });

  // Comando: Abrir formulario de nueva base de datos en la web
  const createDatabaseCommand = vscode.commands.registerCommand('dbhealth.createDatabase', () => {
    vscode.env.openExternal(vscode.Uri.parse(`${treeDataProvider.getBaseUrl()}/databases/new`));
  });

  // Comando: Abrir detalle de una base de datos específica
  const openDatabaseDetailCommand = vscode.commands.registerCommand('dbhealth.openDatabaseDetail', (dbId) => {
    vscode.env.openExternal(vscode.Uri.parse(`${treeDataProvider.getBaseUrl()}/databases/${dbId}`));
  });

  // Comando: Mostrar Gráfica de Tendencia Webview nativa dentro de VS Code
  const showTrendChartCommand = vscode.commands.registerCommand('dbhealth.showTrendChart', async (targetDb) => {
    let db = targetDb;
    if (!db) {
      if (treeDataProvider.databases.length === 0) {
        vscode.window.showInformationMessage('DB Health Monitor: No hay bases de datos registradas.');
        return;
      }
      const items = treeDataProvider.databases.map((d) => ({
        label: `$(database) ${d.name}`,
        description: `Score: ${d.score}/100 • ${d.engine.toUpperCase()}`,
        db: d
      }));
      const selected = await vscode.window.showQuickPick(items, {
        placeHolder: 'Selecciona la base de datos para ver su gráfica de salud'
      });
      if (!selected) return;
      db = selected.db;
    }

    const panel = vscode.window.createWebviewPanel(
      'dbhealthChart',
      `📈 Tendencia: ${db.name}`,
      vscode.ViewColumn.One,
      { enableScripts: true }
    );

    const token = await treeDataProvider.getToken();
    const apiUrl = treeDataProvider.getBaseUrl();
    let history = [];
    try {
      history = await apiRequest(`${apiUrl}/api/v1/databases/${db.id}/history?range=1h`, 'GET', null, token);
    } catch {
      history = [];
    }

    panel.webview.html = buildTrendChartHtml(db, history);
  });

  // Comando: QuickStatus
  const quickStatusCommand = vscode.commands.registerCommand('dbhealth.quickStatus', async () => {
    const token = await treeDataProvider.getToken();
    if (!token) {
      const choice = await vscode.window.showInformationMessage(
        'DB Health Monitor: No has iniciado sesión.',
        'Conectar Token',
        'Iniciar Sesión'
      );
      if (choice === 'Conectar Token') vscode.commands.executeCommand('dbhealth.setToken');
      if (choice === 'Iniciar Sesión') vscode.commands.executeCommand('dbhealth.login');
      return;
    }

    if (treeDataProvider.databases.length === 0) {
      const choice = await vscode.window.showInformationMessage(
        'DB Health Monitor: Aún no tienes bases de datos registradas.',
        'Registrar en la Web'
      );
      if (choice === 'Registrar en la Web') vscode.commands.executeCommand('dbhealth.createDatabase');
      return;
    }

    const items = treeDataProvider.databases.map((d) => ({
      label: `${d.engine === 'mongodb' ? '🍃' : '⚡'} ${d.name}`,
      description: `${d.engine.toUpperCase()} • cada ${d.interval_seconds}s`,
      detail: `ID: ${d.id}`
    }));

    const selected = await vscode.window.showQuickPick(items, {
      placeHolder: 'Selecciona una base de datos para ver en la web'
    });

    if (selected) {
      const dbId = selected.detail.replace('ID: ', '');
      vscode.commands.executeCommand('dbhealth.openDatabaseDetail', dbId);
    }
  });

  context.subscriptions.push(
    refreshCommand,
    loginCommand,
    setTokenCommand,
    logoutCommand,
    openDashboardCommand,
    createDatabaseCommand,
    openDatabaseDetailCommand,
    showTrendChartCommand,
    quickStatusCommand
  );

  registerCopilotAssistant(context, treeDataProvider);

  // Auto-refresh en segundo plano según configuración dbhealth.autoRefreshSeconds
  const configuredSeconds = Number(
    vscode.workspace.getConfiguration('dbhealth').get('autoRefreshSeconds')
  );
  const refreshMs = Math.max(5, Number.isFinite(configuredSeconds) && configuredSeconds > 0 ? configuredSeconds : 30) * 1000;
  const interval = setInterval(async () => {
    treeDataProvider.refresh();
    await updateStatusBar();
  }, refreshMs);

  context.subscriptions.push({ dispose: () => clearInterval(interval) });
}

/**
 * Obtiene en modo solo lectura el estado más reciente de todas las bases monitoreadas.
 */
async function fetchDatabasesTelemetry(apiUrl, token) {
  const dbs = await apiRequest(`${apiUrl}/api/v1/databases`, 'GET', null, token);
  const list = Array.isArray(dbs) ? dbs : [];

  return Promise.all(
    list.map(async (db) => {
      let score = 100;
      let status = db.is_enabled ? 'healthy' : 'unknown';
      let summary = '';
      let errorMessage = null;
      let collectedAt = null;
      let metrics = [];

      try {
        const history = await apiRequest(
          `${apiUrl}/api/v1/databases/${db.id}/history?range=1h`,
          'GET',
          null,
          token
        );
        if (Array.isArray(history) && history.length > 0) {
          const latest = history[0];
          score = latest.health_score ?? 100;
          status = latest.health_status ?? status;
          summary = latest.summary || '';
          errorMessage = latest.error_message || null;
          collectedAt = latest.collected_at || null;
          metrics = Array.isArray(latest.metrics) ? latest.metrics : [];
        }
      } catch {
        // Mantiene estado base si aún no hay muestras registradas
      }

      return {
        id: db.id,
        name: db.name,
        engine: db.engine,
        is_enabled: db.is_enabled,
        interval_seconds: db.interval_seconds,
        health_score: score,
        health_status: status,
        summary,
        error_message: errorMessage,
        collected_at: collectedAt,
        metrics: metrics.map((m) => ({
          code: m.code,
          display_name: m.display_name,
          value: m.value,
          unit: m.unit,
          status: m.status
        }))
      };
    })
  );
}

/**
 * Obtiene en modo solo lectura las alertas abiertas del usuario.
 */
async function fetchOpenAlerts(apiUrl, token) {
  const alerts = await apiRequest(`${apiUrl}/api/v1/alerts?status=open`, 'GET', null, token);
  return Array.isArray(alerts) ? alerts : [];
}

function statusEmoji(status) {
  if (status === 'critical') return '🔴';
  if (status === 'warning') return '🟡';
  if (status === 'healthy') return '🟢';
  return '⚪';
}

function formatStatusMarkdown(snapshots) {
  if (!snapshots.length) {
    return 'ℹ️ Aún no tienes bases de datos registradas en **DB Health Monitor**.';
  }

  const lines = [
    '### 📊 Estado de tus Bases de Datos Monitoreadas',
    '',
    '| Instancia | Motor | Estado | Health Score | Diagnóstico |',
    '| :--- | :---: | :---: | :---: | :--- |'
  ];

  for (const db of snapshots) {
    const engineIcon = db.engine === 'mongodb' ? '🍃' : '⚡';
    const detail = db.error_message
      ? db.error_message
      : db.summary || (db.metrics.length ? `${db.metrics.length} métricas saludables` : 'Sin muestras aún');
    lines.push(
      `| **${db.name}** | ${engineIcon} ${String(db.engine || '').toUpperCase()} | ${statusEmoji(db.health_status)} ${db.health_status} | **${db.health_score}/100** | ${detail} |`
    );
  }

  return lines.join('\n');
}

function formatAlertsMarkdown(alerts, snapshots) {
  if (!alerts.length) {
    return '✅ No tienes **alertas abiertas** en este momento.';
  }

  const dbNames = new Map(snapshots.map((db) => [db.id, `${db.name} (${String(db.engine || '').toUpperCase()})`]));
  const lines = ['### 🚨 Alertas Abiertas', ''];

  for (const alert of alerts) {
    const icon = alert.severity === 'critical' ? '🔴' : '🟡';
    const dbLabel = dbNames.get(alert.monitored_database_id) || alert.monitored_database_id;
    lines.push(`- ${icon} **${dbLabel}** [${String(alert.severity || '').toUpperCase()}]: ${alert.message}`);
  }

  return lines.join('\n');
}

function buildTelemetryContext(snapshots, alerts) {
  const dbNames = new Map(snapshots.map((db) => [db.id, db.name]));
  return JSON.stringify(
    {
      databases: snapshots.map((db) => ({
        name: db.name,
        engine: db.engine,
        enabled: db.is_enabled,
        interval_seconds: db.interval_seconds,
        health_score: db.health_score,
        health_status: db.health_status,
        summary: db.summary,
        error_message: db.error_message,
        collected_at: db.collected_at,
        notable_metrics: db.metrics.filter((m) => m.status !== 'healthy').slice(0, 10),
        sample_metrics: db.metrics.slice(0, 8)
      })),
      open_alerts: alerts.map((a) => ({
        database: dbNames.get(a.monitored_database_id) || a.monitored_database_id,
        severity: a.severity,
        status: a.status,
        message: a.message,
        created_at: a.created_at
      }))
    },
    null,
    2
  );
}

/**
 * Registra el participante de Copilot Chat (@dbhealth) y las herramientas de solo lectura.
 */
function registerCopilotAssistant(context, treeDataProvider) {
  if (vscode.chat && typeof vscode.chat.createChatParticipant === 'function') {
    const participant = vscode.chat.createChatParticipant(
      'dbhealth.assistant',
      async (request, _chatContext, stream, cancellationToken) => {
        const token = await treeDataProvider.getToken();
        const apiUrl = treeDataProvider.getBaseUrl();

        if (!token) {
          stream.markdown(
            '🔑 Aún no has conectado tu cuenta de **DB Health Monitor** en VS Code.\n\n' +
              'Conecta tu Token JWT (desde tu perfil web) o inicia sesión para consultar tus bases de datos en vivo.'
          );
          stream.button({ command: 'dbhealth.setToken', title: '🔑 Conectar Token de Acceso' });
          stream.button({ command: 'dbhealth.login', title: '✉️ Iniciar Sesión' });
          return;
        }

        stream.progress('Consultando telemetría en vivo desde DB Health Monitor…');

        let snapshots = [];
        let alerts = [];
        try {
          [snapshots, alerts] = await Promise.all([
            fetchDatabasesTelemetry(apiUrl, token),
            fetchOpenAlerts(apiUrl, token)
          ]);
        } catch (err) {
          if (err.statusCode === 401) {
            stream.markdown('⚠️ Tu sesión de **DB Health Monitor** expiró o el token no es válido.');
            stream.button({ command: 'dbhealth.setToken', title: '🔑 Reconectar Token' });
            return;
          }
          stream.markdown(`❌ No se pudo consultar \`${apiUrl}\`: ${err.message}`);
          return;
        }

        const command = request.command || '';
        const userPrompt = (request.prompt || '').trim();

        if (command === 'status' && !userPrompt) {
          stream.markdown(formatStatusMarkdown(snapshots));
          return;
        }

        if (command === 'alerts' && !userPrompt) {
          stream.markdown(formatAlertsMarkdown(alerts, snapshots));
          return;
        }

        // Si Copilot model está disponible, genera un diagnóstico guiado con la telemetría real
        if (request.model && typeof request.model.sendRequest === 'function' && vscode.LanguageModelChatMessage) {
          const telemetryJson = buildTelemetryContext(snapshots, alerts);
          const taskInstruction =
            command === 'diagnose'
              ? 'Realiza un diagnóstico claro de las bases de datos y alertas abiertas, indicando causa probable y pasos manuales de verificación.'
              : command === 'status'
                ? 'Resume el estado de las bases de datos respondiendo también la consulta del usuario.'
                : command === 'alerts'
                  ? 'Analiza las alertas abiertas respondiendo también la consulta del usuario.'
                  : 'Responde la pregunta del usuario usando exclusivamente la telemetría real proporcionada.';

          const messages = [
            vscode.LanguageModelChatMessage.User(
              'Eres el asistente de solo lectura de DB Health Monitor para MongoDB y Redis. ' +
                'Responde siempre en español claro y conciso. ' +
                'Usa únicamente los datos reales del JSON adjunto; no inventes métricas ni hagas predicciones especulativas. ' +
                'No sugieras ejecutar cambios destructivos ni automatizados sobre la base de datos; recomienda únicamente verificaciones manuales del DBA o mejoras en el código de la aplicación.\n\n' +
                `Tarea: ${taskInstruction}\n` +
                `Consulta del usuario: ${userPrompt || 'Resumen general de salud e incidentes.'}\n\n` +
                `Telemetría real (solo lectura):\n\`\`\`json\n${telemetryJson}\n\`\`\``
            )
          ];

          try {
            const response = await request.model.sendRequest(messages, {}, cancellationToken);
            for await (const fragment of response.text) {
              stream.markdown(fragment);
            }
            return;
          } catch {
            // Respaldo determinista si el modelo no está disponible o el usuario cancela
          }
        }

        stream.markdown(`${formatStatusMarkdown(snapshots)}\n\n${formatAlertsMarkdown(alerts, snapshots)}`);
      }
    );

    if (context.extensionUri) {
      participant.iconPath = vscode.Uri.joinPath(context.extensionUri, 'resources', 'icon.png');
    }
    context.subscriptions.push(participant);
  }

  if (vscode.lm && typeof vscode.lm.registerTool === 'function' && vscode.LanguageModelToolResult && vscode.LanguageModelTextPart) {
    const statusTool = vscode.lm.registerTool('dbhealth_get_databases_health', {
      async invoke() {
        const token = await treeDataProvider.getToken();
        if (!token) {
          return new vscode.LanguageModelToolResult([
            new vscode.LanguageModelTextPart(
              'No hay sesión iniciada en DB Health Monitor. Pide al usuario ejecutar el comando "DB Health: Conectar con Token de Acceso".'
            )
          ]);
        }
        const snapshots = await fetchDatabasesTelemetry(treeDataProvider.getBaseUrl(), token);
        return new vscode.LanguageModelToolResult([
          new vscode.LanguageModelTextPart(JSON.stringify(snapshots, null, 2))
        ]);
      }
    });

    const alertsTool = vscode.lm.registerTool('dbhealth_get_open_alerts', {
      async invoke() {
        const token = await treeDataProvider.getToken();
        if (!token) {
          return new vscode.LanguageModelToolResult([
            new vscode.LanguageModelTextPart(
              'No hay sesión iniciada en DB Health Monitor. Pide al usuario ejecutar el comando "DB Health: Conectar con Token de Acceso".'
            )
          ]);
        }
        const apiUrl = treeDataProvider.getBaseUrl();
        const [snapshots, alerts] = await Promise.all([
          fetchDatabasesTelemetry(apiUrl, token),
          fetchOpenAlerts(apiUrl, token)
        ]);
        const dbNames = new Map(snapshots.map((db) => [db.id, db.name]));
        const enriched = alerts.map((a) => ({
          ...a,
          database_name: dbNames.get(a.monitored_database_id) || a.monitored_database_id
        }));
        return new vscode.LanguageModelToolResult([
          new vscode.LanguageModelTextPart(JSON.stringify(enriched, null, 2))
        ]);
      }
    });

    context.subscriptions.push(statusTool, alertsTool);
  }
}

function deactivate() {}

module.exports = {
  activate,
  deactivate,
  escapeHtml,
  buildTrendChartSeries,
  buildTrendChartHtml,
  formatStatusMarkdown,
  formatAlertsMarkdown,
  buildTelemetryContext
};

