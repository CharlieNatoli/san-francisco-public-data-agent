import React from 'react';

const EmptyState = ({ title = "No Data", icon = "📭", message = "No data found." }) => {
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

export default React.memo(EmptyState);