import React from 'react';

const LoadingState = ({ title = "Loading", icon = "⏳", message = "Loading data..." }) => {
  return (
    <div className="message-element tool-result">
      <div className="message-header message-header--neutral">
        <span>{icon}</span>
        {title}
      </div>
      <div className="state-container">
        {message}
      </div>
    </div>
  );
};

export default React.memo(LoadingState);