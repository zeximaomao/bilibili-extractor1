import axios from 'axios'
import type { VideoInfo, FileInfo } from '../types'

const BASE = import.meta.env.VITE_API_URL || ''

const http = axios.create({ baseURL: BASE })

export interface InfoResponse {
  task_id: string
  state: string
  message: string
}

export interface DownloadResponse {
  task_id: string
  message: string
}

export interface TaskStatusResponse {
  task_id: string
  state: 'pending' | 'fetching' | 'processing' | 'downloading' | 'completed' | 'failed'
  step: string
  progress: number
  message: string
  info?: VideoInfo | null
  files?: Array<{
    filename: string
    size_bytes: number
    size_human: string
    type: 'video' | 'audio'
  }>
  error?: string
}

export interface DownloadOptions {
  silent_video: boolean
  full_audio: boolean
  vocals: boolean
  instrumental: boolean
}

export async function fetchVideoInfo(url: string): Promise<InfoResponse> {
  const res = await http.post<InfoResponse>('/api/info', { url })
  return res.data
}

export async function startDownload(
  url: string,
  taskId: string,
  quality: string,
  options: DownloadOptions,
  savePath?: string,
): Promise<DownloadResponse> {
  const res = await http.post<DownloadResponse>('/api/download', {
    url,
    task_id: taskId,
    quality,
    options,
    save_path: savePath || "",
  })
  return res.data
}

export async function getTaskStatus(taskId: string): Promise<TaskStatusResponse> {
  const res = await http.get<TaskStatusResponse>(`/api/status/${taskId}`)
  return res.data
}

export async function listFiles(taskId: string): Promise<FileInfo[]> {
  const res = await http.get<FileInfo[]>(`/api/files/${taskId}`)
  return res.data
}

export function getFileUrl(taskId: string, filename: string): string {
  return `${BASE}/api/file/${taskId}/${encodeURIComponent(filename)}`
}
