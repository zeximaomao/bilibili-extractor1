import { Progress, Space, Tag, Typography } from 'antd'
import type { TaskStatusResponse } from '../services/api'

const { Text } = Typography

const stepLabels: Record<string, string> = {
  pending: '准备中',
  fetching: '获取视频信息',
  downloading: '下载视频',
  processing: '处理文件',
  audio_separation: 'AI 音轨分离',
  converting: '格式转换',
  completed: '完成',
  failed: '失败',
}

interface Props {
  task: TaskStatusResponse | null
}

export default function ProgressBar({ task }: Props) {
  if (!task || task.state === 'pending') return null

  const isFailed = task.state === 'failed'
  const isCompleted = task.state === 'completed'

  const statusMap: Record<string, 'normal' | 'active' | 'success' | 'exception'> = {
    pending: 'normal',
    fetching: 'active',
    downloading: 'active',
    processing: 'active',
    audio_separation: 'active',
    converting: 'active',
    completed: 'success',
    failed: 'exception',
  }

  const status = statusMap[task.state] || 'active'

  return (
    <div style={{ padding: '16px 0' }}>
      <Progress
        percent={task.progress}
        status={status}
        strokeColor={isFailed ? '#ff4d4f' : undefined}
      />
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 8 }}>
        <Space>
          <Tag color={isFailed ? 'red' : isCompleted ? 'green' : 'blue'}>
            {stepLabels[task.step] || stepLabels[task.state] || task.state}
          </Tag>
          <Text type={isFailed ? 'danger' : 'secondary'}>{task.message}</Text>
        </Space>
        {task.error && <Text type="danger" style={{ fontSize: 12 }}>{task.error}</Text>}
      </div>
    </div>
  )
}
