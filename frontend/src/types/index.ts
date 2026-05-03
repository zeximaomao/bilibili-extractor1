export interface VideoInfo {
  title: string
  uploader: string
  duration: number
  thumbnail: string
  webpage_url: string
  view_count: number
  upload_date: string
  available_qualities: string[]
}

export interface FileInfo {
  filename: string
  size_bytes: number
  size_human: string
  type: 'video' | 'audio'
}
