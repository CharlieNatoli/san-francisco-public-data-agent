import React from 'react';

const DataAnalysisResult = ({ content, toolName }) => {
  return (
    <div className="message-element tool-result">
      <div style={{ fontWeight: 'bold', marginBottom: '8px', color: '#666' }}>
        Tool: {toolName || 'Data Analysis'}
      </div>
      <div>
        {/* TODO: Implement specific data analysis visualization */}
        <pre>{JSON.stringify(content, null, 2)}</pre>
      </div>
    </div>
  );
};

export default DataAnalysisResult;