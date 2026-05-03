import { useState, useCallback } from 'react'
import { Button, Input, Space, message } from 'antd'
import { SearchOutlined } from '@ant-design/icons'
import { fetchVideoInfo } from '../services/api'

interface Props {
  onInfoFetched: (taskId: string) => void
  onLoadingChange: (loading: boolean) => void
}

export default function UrlInput({ onInfoFetched, onLoadingChange }: Props) {
  const [url, setUrl] = useState('')
  const [loading, setLoading] = useState(false)

  const handleFetch = useCallback(async () => {
    const trimmed = url.trim()
    if (!trimmed) {
      message.warning('请输入 B 站视频链接')
      return
    }
    if (!trimmed.includes('bilibili.com') && !trimmed.includes('b23.tv')) {
      message.warning('请输入有效的 B 站视频链接')
      return
    }

    setLoading(true)
    onLoadingChange(true)
    try {
      const res = await fetchVideoInfo(trimmed)
      // 后端异步返回 info，前端通过轮询 /api/status 获取
      onInfoFetched(res.task_id)
    } catch {
      message.error('获取视频信息失败，请检查链接是否正确')
    } finally {
      setLoading(false)
      onLoadingChange(false)
    }
  }, [url, onInfoFetched, onLoadingChange])

  return (
    <Space.Compact style={{ width: '100%' }}>
      <Input
        size="large"
        placeholder="粘贴 B 站视频链接，例如：https://www.bilibili.com/video/BV1xxxxxxx"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        onPressEnter={handleFetch}
        allowClear
      />
      <Button
        type="primary"
        size="large"
        icon={<SearchOutlined />}
        loading={loading}
        onClick={handleFetch}
      >
        获取信息
      </Button>
    </Space.Compact>
  )
}
