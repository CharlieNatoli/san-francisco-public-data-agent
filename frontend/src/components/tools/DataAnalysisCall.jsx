import React from 'react';

const DataAnalysisCall = ({ content, toolName }) => {
  return (
    <div className="message-element tool-result">
      <div style={{ fontWeight: 'bold', marginBottom: '8px', color: '#666' }}>
        Calling Tool: {toolName || 'Data Analysis'}
      </div>
      <div>
        {/* TODO: Implement specific data analysis call visualization */}
        <pre>{content}</pre>
      </div>
    </div>
  );
};

export default DataAnalysisCall;