import React from 'react';

const LoadingState = ({ title = "Loading", icon = "⏳", message = "Loading data..." }) => {
  return (
    <div className="message-element tool-result">
      <div style={{ 
        fontWeight: 'bold', 
        marginBottom: '12px', 
        color: '#666',
        display: 'flex',
        alignItems: 'center',
        gap: '8px'
      }}>
        <span>{icon}</span>
        {title}
      </div>
      <div style={{ padding: '20px', textAlign: 'center', color: '#666' }}>
        {message}
      </div>
    </div>
  );
};

export default React.memo(LoadingState);