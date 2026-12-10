const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const Module = require('node:module');

function loadExtensionWithMockedVscode(vscodeMock) {
  const originalLoad = Module._load;
  const extensionPath = require.resolve('./extension.js');
  delete require.cache[extensionPath];

  Module._load = function patchedLoad(request, parent, isMain) {
    if (request === 'vscode') {
      return vscodeMock;
    }
    return originalLoad.call(this, request, parent, isMain);
  };

  try {
    return require('./extension.js');
  } finally {
    Module._load = originalLoad;
  }
}

function createBaseVscodeMock(extras = {}) {
  return {
    TreeItem: class {
      constructor(label, collapsibleState) {
        this.label = label;
        this.collapsibleState = collapsibleState;
      }
    },
    TreeItemCollapsibleState: { None: 0, Collapsed: 1 },
    EventEmitter: class {
      constructor() {
        this.event = () => {};
      }
      fire() {}
    },
    StatusBarAlignment: { Right: 2 },
    Uri: {
      joinPath: (...parts) => parts.join('/'),
      parse: (val) => val
    },
    workspace: {
      getConfiguration: () => ({ get: () => '' })
    },
    window: {
      registerTreeDataProvider: () => ({ dispose() {} }),
      createStatusBarItem: () => ({ show() {}, dispose() {} }),
      showInformationMessage: () => {},
      showErrorMessage: () => {},
      showInputBox: async () => undefined,
      showQuickPick: async () => undefined
    },
    commands: {
      registerCommand: () => ({ dispose() {} }),
      executeCommand: () => {}
    },
    env: {
      openExternal: () => {}
    },
    ...extras
  };
}

test('package.json declara @dbhealth chatParticipant y herramientas de solo lectura', () => {
  const pkg = JSON.parse(fs.readFileSync(path.join(__dirname, 'package.json'), 'utf8'));
  assert.equal(pkg.version, '1.3.0');
  assert.ok(Array.isArray(pkg.contributes.chatParticipants));
  assert.equal(pkg.contributes.chatParticipants[0].id, 'dbhealth.assistant');
  assert.equal(pkg.contributes.chatParticipants[0].name, 'dbhealth');

  const commandNames = pkg.contributes.chatParticipants[0].commands.map((c) => c.name);
  assert.deepEqual(commandNames, ['status', 'alerts', 'diagnose']);

  const toolNames = pkg.contributes.languageModelTools.map((t) => t.name);
  assert.deepEqual(toolNames, ['dbhealth_get_databases_health', 'dbhealth_get_open_alerts']);
});

test('formatters generan markdown limpio para estado y alertas', () => {
  const ext = loadExtensionWithMockedVscode(createBaseVscodeMock());

  const snapshots = [
    {
      id: 'db-1',
      name: 'ejemplo redis',
      engine: 'redis',
      is_enabled: true,
      interval_seconds: 30,
      health_score: 0,
      health_status: 'critical',
      summary: 'Sin conectividad',
      error_message: 'Connection refused',
      collected_at: '2026-11-20T21:00:00Z',
      metrics: []
    }
  ];
  const alerts = [
    {
      id: 'a-1',
      monitored_database_id: 'db-1',
      severity: 'critical',
      status: 'open',
      message: 'Redis no responde al PING',
      created_at: '2026-11-20T21:00:00Z'
    }
  ];

  const statusMd = ext.formatStatusMarkdown(snapshots);
  assert.match(statusMd, /ejemplo redis/);
  assert.match(statusMd, /0\/100/);
  assert.match(statusMd, /Connection refused/);

  const alertsMd = ext.formatAlertsMarkdown(alerts, snapshots);
  assert.match(alertsMd, /ejemplo redis \(REDIS\)/);
  assert.match(alertsMd, /Redis no responde al PING/);

  const ctx = JSON.parse(ext.buildTelemetryContext(snapshots, alerts));
  assert.equal(ctx.databases[0].name, 'ejemplo redis');
  assert.equal(ctx.open_alerts[0].database, 'ejemplo redis');
});

test('activate registra @dbhealth y herramientas de Copilot cuando la API está disponible', () => {
  const registeredParticipants = [];
  const registeredTools = [];

  const vscodeMock = createBaseVscodeMock({
    chat: {
      createChatParticipant: (id, handler) => {
        registeredParticipants.push({ id, handler });
        return { dispose() {} };
      }
    },
    lm: {
      registerTool: (name, tool) => {
        registeredTools.push({ name, tool });
        return { dispose() {} };
      }
    },
    LanguageModelToolResult: class {
      constructor(parts) {
        this.parts = parts;
      }
    },
    LanguageModelTextPart: class {
      constructor(value) {
        this.value = value;
      }
    }
  });

  const ext = loadExtensionWithMockedVscode(vscodeMock);
  const subscriptions = [];
  const context = {
    extensionUri: '/ext',
    secrets: { get: async () => null, store: async () => {}, delete: async () => {} },
    subscriptions
  };

  ext.activate(context);
  // Limpiar el setInterval registrado
  for (const sub of subscriptions) {
    if (sub && typeof sub.dispose === 'function') sub.dispose();
  }

  assert.deepEqual(
    registeredParticipants.map((p) => p.id),
    ['dbhealth.assistant']
  );
  assert.deepEqual(
    registeredTools.map((t) => t.name),
    ['dbhealth_get_databases_health', 'dbhealth_get_open_alerts']
  );
});

test('activate funciona sin error cuando vscode.chat o vscode.lm no están disponibles', () => {
  const ext = loadExtensionWithMockedVscode(createBaseVscodeMock());
  const subscriptions = [];
  const context = {
    extensionUri: '/ext',
    secrets: { get: async () => null, store: async () => {}, delete: async () => {} },
    subscriptions
  };

  assert.doesNotThrow(() => ext.activate(context));
  for (const sub of subscriptions) {
    if (sub && typeof sub.dispose === 'function') sub.dispose();
  }
});

test('buildTrendChartSeries lee health_score/collected_at en orden cronológico y buildTrendChartHtml escapa XSS', () => {
  const ext = loadExtensionWithMockedVscode(createBaseVscodeMock());

  const history = [
    { collected_at: '2026-12-10T10:05:00Z', health_score: 50 },
    { collected_at: '2026-12-10T10:00:00Z', health_score: 100 }
  ];
  const series = ext.buildTrendChartSeries(history, 80);
  assert.deepEqual(series.scores, [100, 50]);
  assert.equal(series.count, 2);

  const html = ext.buildTrendChartHtml(
    { name: '<script>alert(1)</script>', engine: 'redis', score: 50, status: 'warning' },
    history
  );
  assert.match(html, /Content-Security-Policy/);
  assert.doesNotMatch(html, /<script>alert\(1\)<\/script>/);
  assert.match(html, /&lt;script&gt;alert\(1\)&lt;\/script&gt;/);
});
