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
    <div className="tool-call-content">
      <div className="tool-call-icon">
        ⬇️
      </div>
      
      <div className="tool-call-text">
        <div className="tool-call-title">
          Downloading dataset (this may take a few seconds)
        </div>
        <div className="tool-call-details">
          Dataset: {datasetInfo}
        </div>
      </div>
    </div>
  );
};

export default DownloadDatasetCall;