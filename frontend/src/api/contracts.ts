export type DatabaseEngine = 'mongodb' | 'redis'
export type HealthStatus = 'healthy' | 'warning' | 'critical' | 'unknown'
export type MetricDiagnosticStatus = 'healthy' | 'warning' | 'critical' | 'informational'
export type MetricDiagnosticBasis = 'threshold' | 'heuristic' | 'informational'
export type AlertSeverity = 'warning' | 'critical'
export type AlertStatus = 'open' | 'acknowledged' | 'resolved'
export type HistoryTimeRange = '1h' | '6h' | '24h' | '7d' | 'all'

export interface User {
  id: string
  email: string
  is_active: boolean
  is_admin: boolean
  created_at: string
}

export type UsagePeriod = 'today' | '7d' | '30d'

export interface UsageSummary {
  start: string
  end: string
  users_logged_in: number
  failed_logins: number
  pages: { page: string; visits: number }[]
}

export interface AccountActivity {
  id: string
  email: string
  created_at: string
  last_login: string | null
  login_count: number
}

export interface AuditLog {
  client_ip: string | null
  channel: string | null
  browser: string | null
  device: string | null
  result: string | null
  id: string
  actor_user_id: string | null
  actor_email: string | null
  action: string
  resource_type: string
  resource_id: string | null
  details: Record<string, unknown> | null
  created_at: string
}

export type LegacyEventKind = 'account.registered' | 'database.added' | 'alert.opened'

export interface LegacyEvent {
  kind: LegacyEventKind
  occurred_at: string
  actor_user_id: string
  actor_email: string
  resource_name: string | null
  engine_id: string | null
  detail: string | null
}

export interface LegacyAccount {
  id: string
  email: string
  created_at: string
  databases_added: number
  first_database_at: string | null
  last_database_at: string | null
  samples_collected: number
  last_sample_at: string | null
  alerts_opened: number
}

export interface LegacyActivity {
  audit_started_at: string | null
  accounts: LegacyAccount[]
  events: LegacyEvent[]
}

export interface AccessTokenResponse {
  access_token: string
  token_type: 'bearer'
}

export interface AuthCredentials {
  email: string
  password: string
}

export interface GoogleLoginRequest {
  credential: string
}

export interface MonitoredDatabase {
  id: string
  name: string
  engine: DatabaseEngine
  interval_seconds: number
  is_enabled: boolean
  created_at: string
  telegram_notifications_enabled?: boolean
  telegram_chat_id?: string | null
  has_telegram_bot_token?: boolean
  notify_on_warning?: boolean
  notify_on_critical?: boolean
  notify_on_recovery?: boolean
  github_issues_enabled?: boolean
  github_repository?: string | null
  has_github_token?: boolean
}

export interface CreateMonitoredDatabase {
  name: string
  engine: DatabaseEngine
  connection_uri: string
  interval_seconds: number
}

export interface UpdateMonitoredDatabase {
  name?: string
  interval_seconds?: number
  is_enabled?: boolean
  telegram_notifications_enabled?: boolean
  telegram_chat_id?: string | null
  telegram_bot_token?: string | null
  clear_telegram_bot_token?: boolean
  notify_on_warning?: boolean
  notify_on_critical?: boolean
  notify_on_recovery?: boolean
  github_issues_enabled?: boolean
  github_repository?: string | null
  github_token?: string | null
  clear_github_token?: boolean
}

export interface TelegramTestNotificationRequest {
  chat_id?: string
  bot_token?: string
}

export interface TelegramTestNotificationResponse {
  success: boolean
  message: string
}

export interface GitHubTestIssueRequest {
  repository?: string
  token?: string
}

export interface GitHubTestIssueResponse {
  success: boolean
  message: string
  issue_url?: string
}

export interface TestConnectionRequest {
  engine: DatabaseEngine
  connection_uri: string
}

export interface TestConnectionResponse {
  success: boolean
  message: string
  latency_ms?: number | null
}

export interface MetricValue {
  code: string
  display_name: string
  unit: string
  value: number
  status: MetricDiagnosticStatus
  diagnostic_basis: MetricDiagnosticBasis
  message: string
}

export interface MonitoringHistory {
  sample_id: string
  collected_at: string
  collection_succeeded: boolean
  error_message: string | null
  health_score: number
  health_status: HealthStatus
  evaluated_at: string
  metrics: MetricValue[]
}

export interface MonitoringRun {
  sample_id: string
  collected_at: string
  collection_succeeded: boolean
  health_score: number
  health_status: HealthStatus
  metric_count: number
}

export interface ThresholdRule {
  metric_definition_id: string
  metric_code: string
  display_name: string
  unit: string
  alert_direction: 'above' | 'below'
  warning_value: number
  critical_value: number
}

export interface ThresholdProfile {
  id: string
  name: string
  engine: DatabaseEngine
  is_default: boolean
  rules: ThresholdRule[]
}

export interface Alert {
  id: string
  monitored_database_id: string
  sample_id: string | null
  threshold_rule_id: string | null
  severity: AlertSeverity
  status: AlertStatus
  message: string
  resolved_at: string | null
  created_at: string
  updated_at: string
}
