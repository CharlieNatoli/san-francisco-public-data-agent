import React from 'react';

const ErrorState = ({ title = "Error", error, icon = "❌" }) => {
  return (
    <div className="message-element tool-result">
      <div className="message-header message-header--error">
        <span>{icon}</span>
        {title}
      </div>
      <div className="message-content message-content--error">
        {error}
      </div>
    </div>
  );
};

export default React.memo(ErrorState);