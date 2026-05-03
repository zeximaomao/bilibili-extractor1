import { Card, Image, Tag, Typography } from 'antd'
import type { VideoInfo } from '../types'

const { Text } = Typography

interface Props {
  info: VideoInfo
  quality: string
  onQualityChange: (q: string) => void
}

export default function VideoInfoCard({ info, quality, onQualityChange }: Props) {
  const formatDuration = (seconds: number) => {
    const h = Math.floor(seconds / 3600)
    const m = Math.floor((seconds % 3600) / 60)
    const s = seconds % 60
    if (h > 0) return `${h}小时${m}分${s}秒`
    if (m > 0) return `${m}分${s}秒`
    return `${s}秒`
  }

  const formatViews = (count: number) => {
    if (count >= 10000) return `${(count / 10000).toFixed(1)}万`
    return count.toString()
  }

  return (
    <Card size="small" style={{ marginBottom: 16 }}>
      <div style={{ display: 'flex', gap: 16, alignItems: 'flex-start' }}>
        {info.thumbnail && (
          <Image
            src={info.thumbnail}
            alt=""
            style={{ width: 160, height: 90, objectFit: 'cover', borderRadius: 4, flexShrink: 0 }}
            preview={false}
          />
        )}
        <div style={{ flex: 1, minWidth: 0 }}>
          <Text strong style={{ fontSize: 16, display: 'block', marginBottom: 4 }}>
            {info.title}
          </Text>
          <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'center' }}>
            <Tag color="blue">{info.uploader}</Tag>
            <Tag>时长 {formatDuration(info.duration)}</Tag>
            {info.view_count > 0 && <Tag>播放 {formatViews(info.view_count)}</Tag>}
            {info.upload_date && <Tag>上传 {info.upload_date}</Tag>}
          </div>

          {info.available_qualities && info.available_qualities.length > 0 && (
            <div style={{ marginTop: 8 }}>
              <Text type="secondary" style={{ marginRight: 8 }}>画质：</Text>
              {info.available_qualities.map((q) => (
                <Tag
                  key={q}
                  color={quality === q ? 'green' : 'default'}
                  style={{ cursor: 'pointer' }}
                  onClick={() => onQualityChange(q)}
                >
                  {q}
                </Tag>
              ))}
            </div>
          )}
        </div>
      </div>
    </Card>
  )
}
