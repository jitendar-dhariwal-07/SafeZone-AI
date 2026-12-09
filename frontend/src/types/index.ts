export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH'
export type IncidentStatus = 'New' | 'Under Review' | 'Resolved' | 'False Positive'

export interface AuthUser {
  username: string
  role: 'admin' | 'viewer'
  token: string
}

export interface Camera {
  id: string
  name: string
  source_type: 'webcam' | 'rtsp' | 'video' | 'demo'
  source_uri: string
  location: string
  is_active: boolean
  status: string
  fps: number
  latency_ms: number
  created_at: string
}

export interface Zone {
  id: string
  camera_id: string
  name: string
  severity: RiskLevel
  is_restricted: boolean
  is_hazardous: boolean
  required_ppe: string[]
  polygon: number[][]
  created_at: string
}

export interface Incident {
  id: string
  camera_id: string
  zone_id: string | null
  worker_track_id: number | null
  violation_type: string
  risk_level: RiskLevel
  risk_score: number
  confidence: number
  explanation: string
  risk_breakdown: Record<string, number>
  recommended_action: string
  has_evidence_image: boolean
  has_evidence_video: boolean
  status: IncidentStatus
  is_demo: boolean
  reviewer_notes: string
  created_at: string
  updated_at: string
}

export interface OverviewAnalytics {
  total_workers_detected: number
  total_incidents_today: number
  total_incidents: number
  ppe_compliance_percentage: number
  high_risk_incidents: number
  active_cameras: number
  total_cameras: number
  system_fps: number
  risk_distribution: { name: string; value: number }[]
}

export interface TrendPoint {
  date: string
  total: number
  high: number
  medium: number
  low: number
}

export interface ViolationsAnalytics {
  by_violation_type: { name: string; count: number }[]
  by_zone: { name: string; count: number }[]
  repeat_offenders: { worker_track_id: number; incidents: number }[]
  camera_performance: {
    camera_id: string
    name: string
    status: string
    fps: number
    latency_ms: number
    incidents: number
  }[]
}

export interface RuntimeSettings {
  vision_mode: string
  ppe_model_path: string
  confidence_threshold: number
  process_width: number
  process_height: number
  frame_skip: number
  verification_frames: number
  alert_cooldown_seconds: number
  evidence_retention_days: number
  blur_faces_in_evidence: boolean
  risk_weight_missing_helmet: number
  risk_weight_missing_vest: number
  risk_weight_restricted_zone: number
  risk_weight_vehicle_proximity: number
  risk_weight_repeat_violation: number
  proximity_warning_px: number
  database_mode: string
  model_weights_present: boolean
}

export interface LiveWorkerState {
  track_id: number
  has_helmet: boolean | null
  has_vest: boolean | null
  risk_level: RiskLevel
  risk_score: number
  zones: string[]
  violations: string[]
}

export interface LiveTelemetry {
  type: 'telemetry'
  camera_id: string
  fps: number
  inference_latency_ms: number
  resolution: string
  active_workers: number
  compliant_workers: number
  compliance_rate: number
  vision_mode: string
  is_demo: boolean
  timestamp: string
  workers: LiveWorkerState[]
}
