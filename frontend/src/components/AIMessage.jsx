import React from 'react';

const AIMessage = ({ content, isFinal }) => {
  if (isFinal) {
    return (
      <div className="message-element ai-summary">
        {content}
      </div>
    );
  }

  return (
    <div className="message-element ai-message">
      {content}
    </div>
  );
};

export default AIMessage;