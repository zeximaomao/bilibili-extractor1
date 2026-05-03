import { useCallback, useEffect, useState } from 'react'
import { Button, Card, Divider, message, Space } from 'antd'
import { ReloadOutlined } from '@ant-design/icons'
import UrlInput from './components/UrlInput'
import VideoInfoCard from './components/VideoInfo'
import DownloadOptionsPanel from './components/DownloadOptions'
import ProgressBar from './components/ProgressBar'
import FileList from './components/FileList'
import useTaskPolling from './hooks/useTaskPolling'
import { startDownload } from './services/api'
import type { DownloadOptions } from './services/api'
import type { VideoInfo } from './types'

const defaultOptions: DownloadOptions = {
  silent_video: true,
  full_audio: true,
  vocals: false,
  instrumental: false,
}

export default function App() {
  const [taskId, setTaskId] = useState<string | null>(null)
  const [videoInfo, setVideoInfo] = useState<VideoInfo | null>(null)
  const [quality, setQuality] = useState('1080P')
  const [options, setOptions] = useState<DownloadOptions>(defaultOptions)
  const [loading, setLoading] = useState(false)

  const { task, reset: resetPolling } = useTaskPolling(taskId)

  // 当轮询返回 video info 后同步到本地状态
  useEffect(() => {
    if (task?.info) {
      setVideoInfo(task.info)
    }
  }, [task?.info])

  const handleInfoFetched = useCallback((newTaskId: string) => {
    setTaskId(newTaskId)
    setVideoInfo(null)
    resetPolling()
    message.info('正在获取视频信息，请稍候...')
  }, [resetPolling])

  const handleProcess = useCallback(async (savePath?: string) => {
    if (!taskId) {
      message.warning('请先获取视频信息')
      return
    }

    setLoading(true)
    try {
      await startDownload(
        videoInfo?.webpage_url || '',
        taskId,
        quality,
        options,
        savePath,
      )
      message.success('任务已提交，正在处理中...')
    } catch {
      message.error('提交任务失败，请重试')
    } finally {
      setLoading(false)
    }
  }, [taskId, videoInfo, quality, options])

  const handleReset = useCallback(() => {
    setTaskId(null)
    setVideoInfo(null)
    setQuality('1080P')
    setOptions(defaultOptions)
    resetPolling()
  }, [resetPolling])

  return (
    <div className="app">
      <div className="app-header">
        <h1>B站视频内容提取工具</h1>
        <p className="subtitle">输入视频链接 → 选择下载内容 → 一键下载</p>
      </div>

      <Card style={{ maxWidth: 640, margin: '0 auto' }}>
        <div style={{ marginBottom: 16 }}>
          <UrlInput
            onInfoFetched={handleInfoFetched}
            onLoadingChange={setLoading}
          />
        </div>

        {videoInfo && (
          <VideoInfoCard
            info={videoInfo}
            quality={quality}
            onQualityChange={setQuality}
          />
        )}

        {taskId && !videoInfo && !task?.info && (
          <div style={{ textAlign: 'center', padding: '16px 0', color: '#999' }}>
            正在获取视频信息...
          </div>
        )}

        {task && <ProgressBar task={task} />}

        {videoInfo && (
          <>
            <Divider />
            <DownloadOptionsPanel
              options={options}
              onOptionsChange={setOptions}
              onProcess={handleProcess}
              processing={loading || !!(task && ['fetching', 'processing', 'downloading'].includes(task.state))}
            />
          </>
        )}

        {task?.files && task.files.length > 0 && (
          <>
            <Divider />
            <FileList taskId={task.task_id} files={task.files} />
          </>
        )}

        {task && (
          <div style={{ marginTop: 16, textAlign: 'right' }}>
            <Button icon={<ReloadOutlined />} onClick={handleReset}>
              重新开始
            </Button>
          </div>
        )}
      </Card>

      <div className="footer">
        <p>仅供个人学习研究使用 · 请遵守 B 站相关法规与服务条款</p>
      </div>
    </div>
  )
}
