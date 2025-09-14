import React from 'react';

const DownloadDatasetCall = ({ content, toolName }) => {
  // Parse the content to extract dataset info
  let datasetInfo = '';
  try {
    // Try to extract dataset ID or other relevant info
    const match = content.match(/Arguments:\s*{\s*"([^"]+)":\s*"([^"]+)"/);
    if (match) {
      datasetInfo = match[2];
    } else {
      // Fallback: try to parse as JSON
      const lines = content.split('\n');
      const argsLine = lines.find(line => line.includes('Arguments:'));
      if (argsLine) {
        const jsonStr = argsLine.replace('Arguments:', '').trim();
        const args = JSON.parse(jsonStr);
        datasetInfo = args.dataset_id || args.id || Object.values(args)[0] || '';
      }
    }
  } catch (error) {
    // If parsing fails, show the raw content
    datasetInfo = content;
  }

  return (
    <div style={{
      display: 'flex',
      alignItems: 'center',
      padding: '12px 16px',
      margin: '8px 0',
      backgroundColor: '#f8f9fa',
      border: '1px solid #e9ecef',
      borderRadius: '8px',
      gap: '12px'
    }}>
      {/* Download arrow icon */}
      <div style={{
        fontSize: '18px',
        color: '#6c757d',
        flexShrink: 0
      }}>
        ⬇️
      </div>
      
      <div style={{
        flex: 1,
        fontSize: '14px',
        color: '#495057'
      }}>
        <div style={{ fontWeight: '500', marginBottom: '4px' }}>
          Downloading dataset
        </div>
        <div style={{ color: '#6c757d' }}>
          Dataset: {datasetInfo}
        </div>
      </div>
    </div>
  );
};

export default DownloadDatasetCall;