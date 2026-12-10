import type {
  AccessTokenResponse,
  AccountActivity,
  LegacyActivity,
  UsagePeriod,
  UsageSummary,
  Alert,
  AlertStatus,
  AuditLog,
  AuthCredentials,
  CreateMonitoredDatabase,
  GitHubTestIssueRequest,
  GitHubTestIssueResponse,
  HistoryTimeRange,
  MonitoredDatabase,
  MonitoringHistory,
  MonitoringRun,
  TelegramTestNotificationRequest,
  TelegramTestNotificationResponse,
  TestConnectionRequest,
  TestConnectionResponse,
  ThresholdProfile,
  UpdateMonitoredDatabase,
  User,
} from './contracts'
import { httpClient } from './http-client'

const segment = (value: string) => encodeURIComponent(value)

export const authApi = {
  register: (credentials: AuthCredentials) => httpClient.post<User>('/auth/register', credentials),
  login: (credentials: AuthCredentials) =>
    httpClient.post<AccessTokenResponse>('/auth/login', credentials),
  googleLogin: (credential: string) =>
    httpClient.post<AccessTokenResponse>('/auth/google', { credential }),
  visit: (page: string) => httpClient.post<void>('/auth/page-visits', { page }),
  me: () => httpClient.get<User>('/auth/me'),
}

export const databasesApi = {
  list: () => httpClient.get<MonitoredDatabase[]>('/databases'),
  get: (databaseId: string) =>
    httpClient.get<MonitoredDatabase>(`/databases/${segment(databaseId)}`),
  create: (payload: CreateMonitoredDatabase) =>
    httpClient.post<MonitoredDatabase>('/databases', payload),
  testConnection: (payload: TestConnectionRequest) =>
    httpClient.post<TestConnectionResponse>('/databases/test-connection', payload),
  update: (databaseId: string, payload: UpdateMonitoredDatabase) =>
    httpClient.patch<MonitoredDatabase>(`/databases/${segment(databaseId)}`, payload),
  remove: (databaseId: string) => httpClient.delete(`/databases/${segment(databaseId)}`),
  history: (databaseId: string, limit = 100, range?: HistoryTimeRange) => {
    const rangeParam = range && range !== 'all' ? `&range=${encodeURIComponent(range)}` : ''
    return httpClient.get<MonitoringHistory[]>(
      `/databases/${segment(databaseId)}/history?limit=${Math.min(Math.max(limit, 1), 1000)}${rangeParam}`,
    )
  },
  collect: (databaseId: string) =>
    httpClient.post<MonitoringRun>(`/databases/${segment(databaseId)}/collect`),
  thresholds: (databaseId: string) =>
    httpClient.get<ThresholdProfile>(`/databases/${segment(databaseId)}/thresholds`),
  updateThreshold: (
    databaseId: string,
    metricCode: string,
    payload: { warning_value: number; critical_value: number },
  ) =>
    httpClient.put<ThresholdProfile>(
      `/databases/${segment(databaseId)}/thresholds/${segment(metricCode)}`,
      payload,
    ),
  exportReport: (
    databaseId: string,
    format: 'csv' | 'json' = 'csv',
    limit = 100,
    range?: HistoryTimeRange,
  ) => {
    const rangeParam = range && range !== 'all' ? `&range=${encodeURIComponent(range)}` : ''
    return httpClient.download(
      `/databases/${segment(databaseId)}/export?format=${format}&limit=${limit}${rangeParam}`,
      `reporte_salud_${databaseId}.${format}`,
    )
  },
  testTelegram: (databaseId: string, payload?: TelegramTestNotificationRequest) =>
    httpClient.post<TelegramTestNotificationResponse>(
      `/databases/${segment(databaseId)}/telegram-test`,
      payload ?? {},
    ),
  testGitHubIssue: (databaseId: string, payload?: GitHubTestIssueRequest) =>
    httpClient.post<GitHubTestIssueResponse>(
      `/databases/${segment(databaseId)}/github-issue-test`,
      payload ?? {},
    ),
}

export const alertsApi = {
  list: (status?: AlertStatus) =>
    httpClient.get<Alert[]>(`/alerts${status ? `?status=${segment(status)}` : ''}`),
  acknowledge: (alertId: string) =>
    httpClient.post<Alert>(`/alerts/${segment(alertId)}/acknowledge`),
}

export const adminApi = {
  summary: (period: UsagePeriod) => httpClient.get<UsageSummary>('/admin/usage-summary?period=' + period),
  accounts: (params: { limit: number; offset: number; actorEmail: string }) => {
    const query = new URLSearchParams({ limit: String(params.limit), offset: String(params.offset),
      actor_email: params.actorEmail })
    return httpClient.get<AccountActivity[]>('/admin/accounts?' + query)
  },
  legacyActivity: (params: { limit: number; offset: number; actorEmail: string }) => {
    const query = new URLSearchParams({ limit: String(params.limit), offset: String(params.offset) })
    if (params.actorEmail) query.set('actor_email', params.actorEmail)
    return httpClient.get<LegacyActivity>('/admin/legacy-activity?' + query)
  },
  auditLogs: (params?: { limit?: number; offset?: number; action?: string; actorId?: string; actorEmail?: string; channel?: string; result?: string }) => {
    const query = new URLSearchParams()
    query.set('limit', String(params?.limit ?? 200))
    query.set('offset', String(params?.offset ?? 0))
    if (params?.channel) query.set('channel', params.channel)
    if (params?.result) query.set('result', params.result)
    if (params?.action) query.set('action', params.action)
    if (params?.actorId) query.set('actor_id', params.actorId)
    if (params?.actorEmail) query.set('actor_email', params.actorEmail)
    return httpClient.get<AuditLog[]>(`/admin/audit-logs?${query.toString()}`)
  },
}
