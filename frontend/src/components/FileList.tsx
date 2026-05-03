import { Button, List, Tag, Typography } from 'antd'
import { CloudDownloadOutlined, VideoCameraOutlined, AudioOutlined } from '@ant-design/icons'
import { getFileUrl } from '../services/api'
import type { FileInfo } from '../types'

const { Text } = Typography

interface Props {
  taskId: string
  files: FileInfo[]
}

export default function FileList({ taskId, files }: Props) {
  if (!files || files.length === 0) return null

  const handleDownload = (file: FileInfo) => {
    const url = getFileUrl(taskId, file.filename)
    const a = document.createElement('a')
    a.href = url
    a.download = file.filename
    a.target = '_blank'
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
  }

  return (
    <div>
      <Text strong style={{ display: 'block', marginBottom: 8 }}>
        可下载文件：
      </Text>
      <List
        size="small"
        dataSource={files}
        renderItem={(file) => (
          <List.Item
            actions={[
              <Button
                key="download"
                type="link"
                icon={<CloudDownloadOutlined />}
                onClick={() => handleDownload(file)}
              >
                下载
              </Button>,
            ]}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              {file.type === 'video' ? (
                <VideoCameraOutlined style={{ fontSize: 18, color: '#1890ff' }} />
              ) : (
                <AudioOutlined style={{ fontSize: 18, color: '#52c41a' }} />
              )}
              <div>
                <Text strong>{file.filename}</Text>
                <br />
                <Tag color="default">{file.size_human}</Tag>
              </div>
            </div>
          </List.Item>
        )}
      />
    </div>
  )
}
