import { Button, Checkbox, Input, Space, Typography } from 'antd'
import { FolderOpenOutlined, DownloadOutlined } from '@ant-design/icons'
import { useState } from 'react'
import type { DownloadOptions } from '../services/api'

const { Text } = Typography

interface Props {
  options: DownloadOptions
  onOptionsChange: (opts: DownloadOptions) => void
  onProcess: (savePath?: string) => void
  processing: boolean
}

export default function DownloadOptionsPanel({ options, onOptionsChange, onProcess, processing }: Props) {
  const [savePath, setSavePath] = useState('')

  const handleChange = (key: keyof DownloadOptions) => (e: any) => {
    onOptionsChange({ ...options, [key]: e.target.checked })
  }

  const hasSelection = options.silent_video || options.full_audio || options.vocals || options.instrumental

  const noteStyle: React.CSSProperties = { fontSize: 12, color: '#999', marginTop: 4 }

  const handleBrowse = async () => {
    // @ts-expect-error — showDirectoryPicker is not yet in standard lib
    if (window.showDirectoryPicker) {
      // @ts-expect-error
      const dirHandle = await window.showDirectoryPicker({ mode: 'readwrite' })
      setSavePath(dirHandle.name)
    } else {
      setSavePath('C:\\Users\\Public\\Downloads')
    }
  }

  return (
    <div>
      <Text strong style={{ display: 'block', marginBottom: 8 }}>
        请选择需要下载的内容：
      </Text>

      <Checkbox checked={options.silent_video} onChange={handleChange('silent_video')}>
        纯视频画面（无声 MP4）
      </Checkbox>
      <div style={noteStyle}>提取纯净视频轨道，适合二创或混剪素材</div>

      <Checkbox checked={options.full_audio} onChange={handleChange('full_audio')}>
        完整音频（MP3）
      </Checkbox>
      <div style={noteStyle}>包含人声与背景音乐的原声提取</div>

      <Checkbox checked={options.vocals} onChange={handleChange('vocals')}>
        人声提取（AI 分离 MP3）
      </Checkbox>
      <div style={noteStyle}>使用 Demucs AI 模型分离人声音轨（首次需下载模型）</div>

      <Checkbox checked={options.instrumental} onChange={handleChange('instrumental')}>
        背景音乐（AI 分离 MP3）
      </Checkbox>
      <div style={noteStyle}>使用 Demucs AI 模型分离伴奏/背景音乐（首次需下载模型）</div>

      <div style={{ marginTop: 24 }}>
        <Text strong style={{ display: 'block', marginBottom: 8 }}>
          保存路径（可选）：
        </Text>
        <Input
          placeholder="留则由浏览器控制，或输入自定义路径"
          value={savePath}
          onChange={(e) => setSavePath(e.target.value)}
          suffix={
            <Button
              type="text"
              icon={<FolderOpenOutlined />}
              onClick={handleBrowse}
            >
              浏览
            </Button>
          }
        />
        <div style={{ fontSize: 12, color: '#999', marginTop: 4 }}>
          填写路径后文件将自动保存到该目录；留空则使用浏览器默认下载
        </div>
      </div>

      <div style={{ marginTop: 16 }}>
        <Space>
          <Button
            type="primary"
            size="large"
            icon={<DownloadOutlined />}
            disabled={!hasSelection}
            loading={processing}
            onClick={() => onProcess(savePath || undefined)}
          >
            开始处理并下载
          </Button>
        </Space>
      </div>
    </div>
  )
}
