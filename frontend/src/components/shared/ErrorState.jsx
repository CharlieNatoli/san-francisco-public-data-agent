import React from 'react';

const ErrorState = ({ title = "Error", error, icon = "❌" }) => {
  return (
    <div className="message-element tool-result">
      <div style={{ 
        fontWeight: 'bold', 
        marginBottom: '12px', 
        color: '#d73a49',
        display: 'flex',
        alignItems: 'center',
        gap: '8px'
      }}>
        <span>{icon}</span>
        {title}
      </div>
      <div style={{
        backgroundColor: '#fdf2f2',
        border: '1px solid #f5c6cb',
        borderRadius: '8px',
        padding: '16px',
        color: '#721c24'
      }}>
        {error}
      </div>
    </div>
  );
};

export default React.memo(ErrorState);